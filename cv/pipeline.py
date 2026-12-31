"""Count vehicles in one section of a recorded team clip (TT-050).

    .venv\\Scripts\\python -m cv.pipeline cv/configs/pettah-a.json --section validation

Writes a VideoAnalysis JSON, a list of the crossings and an annotated video to TT_DATA_DIR/team-cctv/analyses,
outside the repository.
"""

import argparse
import csv
import hashlib
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
import supervision as sv
from jsonschema import Draft202012Validator
from trackers import ByteTrackTracker

from cv.counting import CLASSES, COCO_CLASSES, OWN_CLASSES, Line, LineCounter
from cv.steady import CameraMotionError, Steadier, move

ROOT = Path(__file__).resolve().parents[1]
MAX_UNMATCHED_SHARE = 0.02  # stop when the camera position is unknown in more frames than this
DETECTORS = {"nano": "RFDETRNano", "small": "RFDETRSmall", "medium": "RFDETRMedium"}


class ClipError(ValueError):
    """The clip is missing, damaged or not the one in the config."""


@dataclass
class Section:
    name: str
    start_s: int
    end_s: int


def load_config(path: Path) -> dict:
    config = json.loads(Path(path).read_text(encoding="utf-8"))
    sections = sorted((tuple(times), name) for name, times in config["sections"].items())
    for (times, name), following in zip(sections, [*sections[1:], None], strict=True):
        if times[0] < 0 or times[1] <= times[0] or (times[1] - times[0]) % config["interval_s"]:
            raise ValueError(f"Section {name} must hold a whole number of intervals")
        if following and following[0][0] - times[1] < config["gap_s"]:
            raise ValueError(f"Sections {name} and {following[1]} are closer than {config['gap_s']} s")
    return config


def choose_section(config: dict, name: str, *, final_test: bool = False) -> Section:
    if name not in config["sections"]:
        raise ValueError(f"Unknown section {name}")
    if name == "test" and not final_test:
        raise PermissionError("The test section is used once, after the settings are final (TT-052)")
    return Section(name, *config["sections"][name])


def sha256(path: Path) -> str:
    with Path(path).open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def read_frames(clip: Path, start_s: float, end_s: float):
    """Yield (time in the clip, frame) for start_s <= time < end_s."""
    video = cv2.VideoCapture(str(clip))
    try:
        fps = video.get(cv2.CAP_PROP_FPS)
        if not video.isOpened() or fps <= 0:
            raise ClipError(f"Cannot open the clip {Path(clip).name}")
        first, last = (int(np.ceil(t * fps - 1e-6)) for t in (start_s, end_s))
        for index in range(last):
            # Frames before the section are skipped one by one: jumping can land on the wrong frame.
            if not video.grab():
                raise ClipError(f"The clip ends or is damaged at {index / fps:.1f} s, before {end_s} s")
            if index >= first:
                ok, frame = video.retrieve()
                if not ok:
                    raise ClipError(f"Damaged frame at {index / fps:.1f} s")
                yield index / fps, frame
    finally:
        video.release()


def clip_fps(clip: Path) -> float:
    video = cv2.VideoCapture(str(clip))
    fps = video.get(cv2.CAP_PROP_FPS)
    video.release()
    if fps <= 0:
        raise ClipError(f"Cannot open the clip {Path(clip).name}")
    return fps


class RfDetr:
    """RF-DETR (Apache-2.0 sizes only), pretrained or with our own weights. Returns supervision Detections."""

    def __init__(self, size: str, weights: Path | None = None):
        import rfdetr  # slow to import, so only when a real model is needed

        own = {"pretrain_weights": str(weights), "num_classes": len(OWN_CLASSES)} if weights else {}
        model = getattr(rfdetr, DETECTORS[size])(**own)
        if weights and tuple(model.class_names) != OWN_CLASSES:
            raise ValueError(f"{Path(weights).name} was trained with other types: {model.class_names}")
        # The optimised predictor is about twice as fast as the plain model, with nearly the same boxes.
        self._model = model.inference()

    def __call__(self, frame_bgr: np.ndarray, confidence: float) -> sv.Detections:
        frame = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        return self._model.predict(frame, threshold=confidence, include_source_image=False)


def load_detector(config: dict, data_dir: Path) -> RfDetr:
    """The detector of a config. `model` in the config names our own weights in TT_DATA_DIR and their checksum."""
    if "model" not in config:
        return RfDetr(config["detector"])
    weights = Path(data_dir) / config["model"]["file"]
    if not weights.is_file() or sha256(weights) != config["model"]["sha256"]:
        raise ValueError(f"{weights.name} is missing or is not the model in the config")
    return RfDetr(config["detector"], weights)


def class_ids(config: dict) -> dict[int, str]:
    """Which type each class number of the detector means."""
    return dict(enumerate(OWN_CLASSES)) if "model" in config else COCO_CLASSES


def keep_vehicles(found: sv.Detections, nms_iou: float, classes: dict[int, str] = COCO_CLASSES) -> sv.Detections:
    """Drop people and other objects, and one of two boxes when a vehicle was found as two classes."""
    if len(found) == 0:
        return sv.Detections.empty()
    clean = sv.Detections(xyxy=found.xyxy, confidence=found.confidence, class_id=found.class_id)
    clean = clean[np.isin(clean.class_id, list(classes))]
    return clean.with_nms(threshold=nms_iou, class_agnostic=True)


class Drawing:
    """The annotated replay: boxes, the counting lines and running totals, in 720p."""

    SIZE = (1280, 720)

    def __init__(self, path: Path, fps: float):
        self._video = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, self.SIZE)
        if not self._video.isOpened():
            raise OSError("Cannot write the annotated video")
        self._boxes = sv.BoxAnnotator(thickness=2)
        self._labels = sv.LabelAnnotator(text_scale=0.5)

    def add(self, frame, tracked, matrix, counter: LineCounter):
        frame = frame.copy()
        if len(tracked):
            names = [f"{i} {counter.vehicle_class(i)}" for i in map(int, tracked.tracker_id)]
            frame = self._labels.annotate(self._boxes.annotate(frame, tracked), tracked, names)
        back = cv2.invertAffineTransform(matrix)
        totals = {}
        for item in counter.crossings:
            totals[item.line_id, item.direction] = totals.get((item.line_id, item.direction), 0) + 1
        for line in counter.lines:
            start, end = (tuple(int(v) for v in p) for p in move(back, [line.start_px, line.end_px]).round())
            cv2.line(frame, start, end, (0, 255, 255), 4)
        rows = ["ML estimate, not checked by a person"]
        rows += [f"{ln.id} {d}: {totals.get((ln.id, d), 0)}" for ln in counter.lines for d in (ln.to_left, ln.to_right)]
        for i, text in enumerate(rows):
            for colour, width in (((0, 0, 0), 5), ((255, 255, 255), 2)):
                cv2.putText(frame, text, (30, 50 + 40 * i), cv2.FONT_HERSHEY_SIMPLEX, 1, colour, width)
        self._video.write(cv2.resize(frame, self.SIZE, interpolation=cv2.INTER_AREA))

    def close(self):
        self._video.release()


def analysis_id(config: dict, section: Section) -> str:
    settings_id = hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()[:8]
    return f"{config['clip_id']}-{section.name}-{config['detector']}-{settings_id}"


def make_counter(config: dict) -> LineCounter:
    settings = config["tracker_settings"]
    lines = [
        Line(z["id"], tuple(z["start_px"]), tuple(z["end_px"]), z["to_left"], z["to_right"]) for z in config["lines"]
    ]
    return LineCounter(
        lines,
        margin_px=settings["margin_px"],
        confirm_frames=settings["confirm_frames"],
        classes=OWN_CLASSES if "model" in config else CLASSES,
    )


def make_tracker(config: dict, fps: float) -> ByteTrackTracker:
    limits, settings = config["thresholds"], config["tracker_settings"]
    return ByteTrackTracker(
        lost_track_buffer=settings["lost_track_buffer"],
        frame_rate=fps,
        track_activation_threshold=limits["track_activation"],
        minimum_consecutive_frames=settings["minimum_consecutive_frames"],
        minimum_iou_threshold=limits["track_iou"],
        high_conf_det_threshold=limits["track_high_confidence"],
    )


def follow(
    tracker: ByteTrackTracker, found: sv.Detections, nms_iou: float, classes: dict[int, str] = COCO_CLASSES
) -> sv.Detections:
    """Give the vehicles of the next frame their track numbers. Boxes without a track are left out."""
    tracked = tracker.update(keep_vehicles(found, nms_iou, classes))
    return tracked[tracked.tracker_id >= 0] if len(tracked) else tracked


def count_frame(
    counter: LineCounter,
    time_s: float,
    tracked: sv.Detections,
    matrix: np.ndarray,
    classes: dict[int, str] = COCO_CLASSES,
) -> None:
    """Give the counter the place where each tracked vehicle touches the road, corrected for camera movement."""
    if len(tracked):
        road_points = move(matrix, tracked.get_anchors_coordinates(sv.Position.BOTTOM_CENTER))
        for point, track, kind, score in zip(
            road_points, tracked.tracker_id, tracked.class_id, tracked.confidence, strict=True
        ):
            counter.add(time_s, int(track), tuple(point), classes[int(kind)], float(score))


def write_crossings(path: Path, config: dict, section: Section, counter: LineCounter, model_id: str) -> None:
    """One row per counted vehicle, in the format of the manual counts (cv/ground_truth.py)."""
    with path.open("w", encoding="utf-8", newline="") as file:
        rows = csv.writer(file)
        rows.writerow(("clip_id", "section", "counter", "time_s", "line_id", "direction", "class"))
        for c in counter.crossings:
            kind = counter.vehicle_class(c.track_id)
            rows.writerow((config["clip_id"], section.name, model_id, c.time_s, c.line_id, c.direction, kind))


def analyse(config: dict, clip: Path, section: Section, output: Path, detect, report=None) -> dict:
    """Count one section. `detect(frame, confidence)` returns Detections with the class IDs of `class_ids`.

    `report(share)` is called after each frame with the part of the section that is done, from 0 to 1.
    """
    output = Path(output).resolve()
    if output.is_relative_to(ROOT):
        raise ValueError("Write annotated videos outside the repository: they can show faces and number plates")
    limits, settings, classes = config["thresholds"], config["tracker_settings"], class_ids(config)
    fps = clip_fps(clip)
    counter, tracker = make_counter(config), make_tracker(config, fps)
    reference_s = config["reference_s"]
    _, reference = next(read_frames(clip, reference_s, reference_s + 1))
    steadier = Steadier(reference)

    name = analysis_id(config, section)
    output.mkdir(parents=True, exist_ok=True)
    drawing = Drawing(output / f"{name}.mp4", fps)
    frames = unmatched = 0
    matrix = None
    drawing_s = 0.0
    helper = ThreadPoolExecutor(max_workers=1)
    began = time.perf_counter()
    try:
        for time_s, frame in read_frames(clip, section.start_s, section.end_s):
            frames += 1
            camera = helper.submit(steadier.to_reference, frame)  # runs while the detector works
            tracked = follow(tracker, detect(frame, limits["confidence"]), limits["nms_iou"], classes)
            try:
                matrix = camera.result()
            except CameraMotionError:
                unmatched += 1  # keep the last known position for this frame
                if matrix is None:
                    raise
            count_frame(counter, time_s, tracked, matrix, classes)
            pause = time.perf_counter()
            drawing.add(frame, tracked, matrix, counter)
            if report:
                report(min(1.0, frames / ((section.end_s - section.start_s) * fps)))
            drawing_s += time.perf_counter() - pause
    finally:
        helper.shutdown()
        drawing.close()
    if unmatched > MAX_UNMATCHED_SHARE * frames:
        raise CameraMotionError(f"The camera position is unknown in {unmatched} of {frames} frames")

    model_id = config["model"]["model_id"] if "model" in config else f"rf-detr-{config['detector']}-coco"
    result = {
        "schema_version": "1.0",
        "label": "ml_estimate",
        "analysis_id": name,
        "clip_id": config["clip_id"],
        "line_zones": [{"id": ln.id, "start_px": list(ln.start_px), "end_px": list(ln.end_px)} for ln in counter.lines],
        "counts": counter.counts(section.start_s, section.end_s, config["interval_s"]),
        "clip_fps": round(fps, 3),
        # Reading, detecting, tracking, steadying and counting. Drawing the replay is left out.
        "processing_fps": round(frames / (time.perf_counter() - began - drawing_s), 2),
        "model_id": model_id,
        "thresholds": limits,
        "tracker_settings": settings,
        "annotated_video_ref": f"{name}.mp4",
    }
    schema = json.loads((ROOT / "contracts/VideoAnalysis.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator(schema).validate(result)
    (output / f"{name}.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    write_crossings(output / f"{name}-crossings.csv", config, section, counter, model_id)
    return result


def main():
    parser = argparse.ArgumentParser(description="Count vehicles in one section of a team clip")
    parser.add_argument("config", type=Path)
    parser.add_argument("--section", required=True)
    parser.add_argument("--detector", choices=DETECTORS, help="use another model size than the config")
    parser.add_argument("--final-test", action="store_true", help="allow the test section; use it once (TT-052)")
    args = parser.parse_args()
    config = load_config(args.config)
    if args.detector:
        if "model" in config:
            parser.error("--detector cannot change the size of a fine-tuned model")
        config["detector"] = args.detector
    section = choose_section(config, args.section, final_test=args.final_test)
    data_dir = Path(os.environ["TT_DATA_DIR"])
    folder = data_dir / "team-cctv"
    clip = folder / "prepared" / config["file"]
    if not clip.is_file():
        raise ClipError(f"Clip not found: {clip}")
    if sha256(clip) != config["sha256"]:
        raise ClipError("The clip is not the one in the config")
    result = analyse(config, clip, section, folder / "analyses", load_detector(config, data_dir))
    totals = {}
    for row in result["counts"]:
        key = (row["zone_id"], row["direction"], row["class"])
        totals[key] = totals.get(key, 0) + row["count"]
    print(f"{result['analysis_id']} (ml_estimate) at {result['processing_fps']} frames per second")
    for key, count in totals.items():
        if count:
            print(*key, count)


if __name__ == "__main__":
    main()
