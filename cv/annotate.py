"""Export frames for labelling and check the finished labels (TT-053).

    .venv\\Scripts\\python -m cv.annotate export
    .venv\\Scripts\\python -m cv.annotate check <saved file> --section train --labelled-by NAME --checked-by NAME

`export` writes the frames and one labelling page per section to TT_DATA_DIR/team-cctv/labels, outside the
repository. The page is VGG Image Annotator 2.0.12 (BSD-2-Clause) with our key bar (cv/annotate_bar.js).
The guide is in docs/research/RQ3_FINETUNING.md.
"""

import argparse
import json
import os
import re
import shutil
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

import cv2
import numpy as np

from cv import pipeline
from cv.counting import COCO_CLASSES
from cv.counting import OWN_CLASSES as TYPES

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "cv/configs/pettah-a.json"
LABELS = ROOT / "data/ground_truth/team-cctv"
VIA_SHA256 = "aefc9559f60e5b2245cb90425d9b8aa841f5c73fd5c3071fa7857cdd12e3a3be"  # via-2.0.12.zip
CLIP_B = ("pettah-b-1080p.mp4", "32724b0229d1aa95d15b4a83fcf11dd932e0a180274dfbe288007966113b36a2")
MIN_SIDE_PX = 30  # vehicles whose longest side is shorter are too far away: not drawn and not used
SAME_BOX_IOU = 0.8


@dataclass(frozen=True)
class Sample:
    """Every `step_s` seconds one frame of a clip, from start_s up to but not including end_s."""

    section: str
    clip_id: str
    start_s: int
    end_s: int
    step_s: int

    def times(self) -> list[int]:
        return list(range(self.start_s, self.end_s, self.step_s))


SAMPLES = (
    Sample("train", "pettah-a", 0, 75, 1),
    Sample("train", "pettah-b", 0, 97, 2),
    Sample("validation", "pettah-a", 90, 165, 5),
)


def check_sample(sample: Sample, config: dict) -> None:
    """Refuse frames outside the section, so the test section can never be labelled or trained on."""
    if sample.section == "test":
        raise PermissionError("Frames of the test section are never labelled")
    if sample.clip_id != config["clip_id"]:
        if sample.section != "train":
            raise PermissionError(f"{sample.clip_id} is only for training")
        return
    start, end = config["sections"][sample.section]
    if sample.start_s < start or sample.end_s > end:
        raise PermissionError(f"{sample.start_s}-{sample.end_s} s is outside the {sample.section} section")


def frame_name(clip_id: str, time_s: int) -> str:
    return f"{clip_id}-{time_s:03d}s.jpg"


def expected_frames(section: str) -> dict[str, tuple[str, int]]:
    """File name -> (clip, second) of every frame that must be labelled."""
    frames = {frame_name(s.clip_id, t): (s.clip_id, t) for s in SAMPLES if s.section == section for t in s.times()}
    if not frames:
        raise ValueError(f"No frames are planned for section {section}")
    return frames


# Frames per person, counted over the training frames and then the validation frames. The parts have different
# numbers of frames but nearly the same number of boxes (300 to 311).
SHARES = {"gayashan": (0, 21), "lasal": (21, 47), "yasith": (47, 78), "hesara": (78, 112), "pasindu": (112, 139)}


def share_frames(name: str) -> list[tuple[str, str]]:
    """(section, file name) of every frame that one person labels."""
    frames = [(section, file) for section in ("train", "validation") for file in expected_frames(section)]
    return frames[slice(*SHARES[name])]


def long_enough(width: float, height: float) -> bool:
    return max(width, height) >= MIN_SIDE_PX


def pick_frames(clip: Path, times: list[int]):
    """Yield (second, frame) for the first frame at or after each second. The other frames are only skipped."""
    video = cv2.VideoCapture(str(clip))
    try:
        fps, index = pipeline.clip_fps(clip), -1
        for time_s in times:
            wanted = int(np.ceil(time_s * fps - 1e-6))
            while index < wanted:  # one by one: jumping can land on the wrong frame
                if not video.grab():
                    raise pipeline.ClipError(f"{Path(clip).name} ends or is damaged before {time_s} s")
                index += 1
            ok, frame = video.retrieve()
            if not ok:
                raise pipeline.ClipError(f"Damaged frame at {time_s} s")
            yield time_s, frame
    finally:
        video.release()


def draw_first(frame, detect) -> list[dict]:
    """Boxes of the pretrained detector as a start. It has no three-wheeler, so people must correct the types."""
    height, width = frame.shape[:2]
    found = pipeline.keep_vehicles(detect(frame, 0.3), 0.7)
    regions = []
    for (x0, y0, x1, y1), kind in zip(found.xyxy, found.class_id, strict=True):
        x0, y0, x1, y1 = (round(float(v)) for v in (max(x0, 0), max(y0, 0), min(x1, width), min(y1, height)))
        if long_enough(x1 - x0, y1 - y0):
            shape = {"name": "rect", "x": x0, "y": y0, "width": x1 - x0, "height": y1 - y0}
            regions.append({"shape_attributes": shape, "region_attributes": {"type": COCO_CLASSES[int(kind)]}})
    return regions


def project(name: str, frames: dict[str, list[dict]]) -> dict:
    """A VIA 2 project. `frames` gives the regions of every image file."""
    images = {
        f"images/{file}-1": {"filename": f"images/{file}", "size": -1, "regions": regions, "file_attributes": {}}
        for file, regions in frames.items()
    }
    return {
        "_via_settings": {
            "ui": {
                "image": {
                    "region_label": "type",
                    "region_color": "type",
                    "region_label_font": "14px Sans",
                    "on_image_annotation_editor_placement": "DISABLE",
                }
            },
            "core": {"buffer_size": 18, "filepath": {}, "default_filepath": ""},
            "project": {"name": name},
        },
        "_via_img_metadata": images,
        "_via_attributes": {
            "region": {
                "type": {"type": "dropdown", "description": "", "options": {t: t for t in TYPES}, "default_options": {}}
            },
            "file": {},
        },
        "_via_data_format_version": "2.0.10",
        "_via_image_id_list": list(images),
    }


def page(via_html: str, data: dict) -> str:
    """VIA with our project and key bar inside. Its Google Analytics script is removed: nothing leaves the computer."""
    html, removed = re.subn(
        r"<script[^>]*>(?:(?!</script>).)*google-analytics(?:(?!</script>).)*</script>", "", via_html, flags=re.DOTALL
    )
    if removed != 1 or "google-analytics" in html:
        raise ValueError("Unexpected VIA file: the analytics script was not found once")
    bar = (ROOT / "cv/annotate_bar.js").read_text(encoding="utf-8")
    values = json.dumps({"project": data, "types": TYPES}).replace("<", "\\u003c")
    before, end, after = html.rpartition("</body>")
    if not end:
        raise ValueError("Unexpected VIA file: no </body>")
    return f"{before}<script>\nconst TT = {values};\n{bar}\n</script>\n{end}{after}"


def export(prepared: Path, output: Path, via_html: str, detect, samples=SAMPLES, clips=None) -> dict[str, int]:
    """Write the frames and pages. Returns the number of drawn boxes per section."""
    output = Path(output).resolve()
    if output.is_relative_to(ROOT):
        raise ValueError("Write frames outside the repository: they can show faces and number plates")
    config = pipeline.load_config(CONFIG)
    clips = clips or {config["clip_id"]: (config["file"], config["sha256"]), "pettah-b": CLIP_B}
    for sample in samples:
        check_sample(sample, config)
    sections: dict[str, dict] = {}
    for sample in samples:
        folder = output / sample.section
        if (folder / "label.html").exists():
            raise FileExistsError(f"{folder} already has a labelling page. Move it away first")
    for sample in samples:
        file, checksum = clips[sample.clip_id]
        if pipeline.sha256(prepared / file) != checksum:
            raise pipeline.ClipError(f"{file} is not the prepared clip in the manifest")
        images = output / sample.section / "images"
        images.mkdir(parents=True, exist_ok=True)
        for time_s, frame in pick_frames(prepared / file, sample.times()):
            name = frame_name(sample.clip_id, time_s)
            if not cv2.imwrite(str(images / name), frame, [cv2.IMWRITE_JPEG_QUALITY, 92]):
                raise OSError(f"Cannot write {name}")
            sections.setdefault(sample.section, {})[name] = draw_first(frame, detect)
    for section, frames in sections.items():
        html = page(via_html, project(f"labels-{section}", frames))
        (output / section / "label.html").write_text(html, encoding="utf-8")
    return {section: sum(map(len, frames.values())) for section, frames in sections.items()}


def write_parts(labels: Path, via_html: str, regions: dict, folder: str, prefix: str) -> dict[str, tuple[int, int]]:
    """One folder and zip per person with the page and images. Returns the frames and boxes of each."""
    labels, sizes = Path(labels).resolve(), {}
    if labels.is_relative_to(ROOT):
        raise ValueError("Write frames outside the repository: they can show faces and number plates")
    if (labels / folder).exists():
        raise FileExistsError(f"{folder} already exists. Move it away first")
    for name in SHARES:
        files, target = share_frames(name), labels / folder / f"{prefix}-{name}"
        (target / "images").mkdir(parents=True)
        for section, file in files:
            shutil.copy(labels / section / "images" / file, target / "images")
        own = {file: regions[file] for _, file in files}
        (target / "label.html").write_text(page(via_html, project(f"{prefix}-{name}", own)), encoding="utf-8")
        shutil.make_archive(str(target), "zip", labels / folder, target.name)
        sizes[name] = (len(files), sum(map(len, own.values())))
    return sizes


def split(labels: Path, via_html: str) -> dict[str, tuple[int, int]]:
    """The labelling round: every person gets their own frames with the boxes the detector has drawn."""
    drawn = {}
    for section in ("train", "validation"):
        html = (Path(labels) / section / "label.html").read_text(encoding="utf-8")
        values = json.loads(re.search(r"^const TT = (.*);$", html, re.MULTILINE)[1])
        for item in values["project"]["_via_img_metadata"].values():
            drawn[Path(item["filename"]).name] = item["regions"]
    return write_parts(labels, via_html, drawn, "parts", "labels")


def recheck(labels: Path, via_html: str, saved: list[dict], doubtful: dict[str, list]) -> dict[str, tuple[int, int]]:
    """The checking round: the returned labels, with no frame finished yet.

    `doubtful` holds [x, y, width, height] boxes per file. They lose their type, or are added when nobody drew them.
    The checker must then choose a type or delete the box, and does not see what was there before."""
    regions = {Path(i["filename"]).name: i["regions"] for part in saved for i in part["_via_img_metadata"].values()}
    missing = [file for name in SHARES for _, file in share_frames(name) if file not in regions]
    if missing:
        raise ValueError(f"Nobody returned {', '.join(missing)}")
    for file, boxes in doubtful.items():
        for x, y, width, height in boxes:
            shape = {"name": "rect", "x": x, "y": y, "width": width, "height": height}
            kept = [region for region in regions[file] if region["shape_attributes"] != shape]
            regions[file] = [*kept, {"shape_attributes": shape, "region_attributes": {}}]
    return write_parts(labels, via_html, regions, "checking", "checked")


def join(parts: list[dict], section: str) -> tuple[dict, dict[str, int], list[str]]:
    """Put the saved files of several people together.

    Returns one project, which part each finished frame came from, and frames that two people finished."""
    others = {file for s in ("train", "validation") if s != section for file in expected_frames(s)}
    items, source, problems = {}, {}, []
    for number, part in enumerate(parts):
        for item in part["_via_img_metadata"].values():
            file = Path(item["filename"]).name
            finished = item["file_attributes"].get("finished") == "yes"
            if file in others:  # one person's part can hold frames of both sections
                continue
            if finished and file in source:
                problems.append(f"{file}: finished in two files")
            if finished or file not in items:
                items[file] = item
            if finished:
                source[file] = number
    return {"_via_img_metadata": items}, source, problems


def overlap(a, b) -> float:
    """Intersection over union of two [x, y, width, height] boxes."""
    wide = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
    high = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
    both = max(wide, 0) * max(high, 0)
    return both / (a[2] * a[3] + b[2] * b[3] - both)


def read_labels(saved: dict, section: str, size=(1920, 1080)) -> tuple[list[dict], int, list[str]]:
    """Frames with their boxes, the number of boxes left out as too small, and every problem found."""
    expected, problems, frames, small = expected_frames(section), [], [], 0
    found = {Path(item["filename"]).name: item for item in saved["_via_img_metadata"].values()}
    problems += [f"{name}: not in the file" for name in expected if name not in found]
    problems += [f"{name}: does not belong to section {section}" for name in found if name not in expected]
    for name, (clip_id, time_s) in expected.items():
        if name not in found:
            continue
        item, boxes = found[name], []
        if item["file_attributes"].get("finished") != "yes":
            problems.append(f"{name}: not marked as finished")
        for number, region in enumerate(item["regions"], 1):
            shape, kind = region["shape_attributes"], region["region_attributes"].get("type")
            where = f"{name} box {number}"
            if shape["name"] != "rect":
                problems.append(f"{where}: is not a rectangle")
                continue
            x0, y0 = max(shape["x"], 0), max(shape["y"], 0)
            x1, y1 = min(shape["x"] + shape["width"], size[0]), min(shape["y"] + shape["height"], size[1])
            if x1 <= x0 or y1 <= y0:
                problems.append(f"{where}: is outside the picture")
                continue
            if not long_enough(x1 - x0, y1 - y0):
                small += 1
                continue
            if kind not in TYPES:
                problems.append(f"{where}: has no type")
                continue
            boxes.append({"type": kind, "xywh": [round(v) for v in (x0, y0, x1 - x0, y1 - y0)]})
        for a, b in combinations(boxes, 2):
            if overlap(a["xywh"], b["xywh"]) > SAME_BOX_IOU:
                problems.append(f"{name}: two boxes on the same vehicle at {a['xywh']}")
        frames.append({"file": name, "clip_id": clip_id, "time_s": time_s, "boxes": boxes})
    return frames, small, problems


def coco(frames: list[dict], size=(1920, 1080)) -> dict:
    """The labels in COCO format, which RF-DETR trains on. Category IDs follow the order of TYPES."""
    images, annotations = [], []
    for number, frame in enumerate(frames, 1):
        images.append({"id": number, "file_name": frame["file"], "width": size[0], "height": size[1]})
        for box in frame["boxes"]:
            x, y, w, h = box["xywh"]
            annotations.append(
                {
                    "id": len(annotations) + 1,
                    "image_id": number,
                    "category_id": TYPES.index(box["type"]),
                    "bbox": [x, y, w, h],
                    "area": w * h,
                    "iscrowd": 0,
                }
            )
    categories = [{"id": i, "name": name, "supercategory": "vehicle"} for i, name in enumerate(TYPES)]
    return {"images": images, "annotations": annotations, "categories": categories}


def main():
    parser = argparse.ArgumentParser(description="Export frames for labelling and check the labels")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("export")
    commands.add_parser("split", help="one folder per person")
    command = commands.add_parser("recheck", help="one folder per person for the checking round")
    command.add_argument("saved", type=Path, nargs="+")
    command.add_argument("--doubtful", type=Path, required=True, help="JSON: file name -> [x, y, width, height] boxes")
    command = commands.add_parser("check")
    command.add_argument("--section", choices=("train", "validation"), required=True)
    command.add_argument(
        "--part", nargs=3, action="append", required=True, metavar=("FILE", "LABELLED_BY", "CHECKED_BY")
    )
    args = parser.parse_args()
    if args.command == "check":
        saved = [json.loads(Path(file).read_text(encoding="utf-8")) for file, _, _ in args.part]
        joined, source, twice = join(saved, args.section)
        frames, small, problems = read_labels(joined, args.section)
        problems += twice
        problems += [
            f"{file}: another person must check the labels of {labelled}"
            for file, labelled, checked in args.part
            if labelled.lower() == checked.lower()
        ]
        if problems:
            raise SystemExit("\n".join([*problems, f"{len(problems)} problems. Nothing was saved."]))
        for frame in frames:
            _, frame["labelled_by"], checked = args.part[source[frame["file"]]]
            notes = joined["_via_img_metadata"][frame["file"]]["file_attributes"]
            frame["checked_by"] = notes.get("checked_by", checked)  # who really checked this frame
            if "corrected_by" in notes:
                frame["corrected_by"] = notes["corrected_by"]
        rows = ",\n".join(json.dumps(frame) for frame in frames)
        head = {"label": "observed", "section": args.section, "min_side_px": MIN_SIDE_PX}
        path = LABELS / f"boxes_{args.section}.json"
        path.write_text(f'{json.dumps(head)[:-1]}, "frames": [\n{rows}\n]}}\n', encoding="utf-8")
        kinds = [box["type"] for frame in frames for box in frame["boxes"]]
        print(f"{path}: {len(frames)} frames, {len(kinds)} boxes, {small} too small and left out")
        print({kind: kinds.count(kind) for kind in TYPES})
        return
    folder = Path(os.environ["TT_DATA_DIR"]) / "team-cctv"
    via = folder / "labels/via-2.0.12.zip"
    if pipeline.sha256(via) != VIA_SHA256:
        raise SystemExit("labels/via-2.0.12.zip is not the VIA version we checked")
    from zipfile import ZipFile

    html = ZipFile(via).read("via-2.0.12/via.html").decode("utf-8")
    if args.command == "split":
        print(split(folder / "labels", html))
        return
    if args.command == "recheck":
        saved = [json.loads(file.read_text(encoding="utf-8")) for file in args.saved]
        print(recheck(folder / "labels", html, saved, json.loads(args.doubtful.read_text(encoding="utf-8"))))
        return
    print(export(folder / "prepared", folder / "labels", html, pipeline.RfDetr("small")))


if __name__ == "__main__":
    main()
