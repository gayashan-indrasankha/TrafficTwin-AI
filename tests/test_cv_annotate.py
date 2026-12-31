"""Frames and labels for fine-tuning (TT-053), on small made-up videos."""

import copy
import json
from zipfile import ZipFile

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2", reason="needs the cv packages")
sv = pytest.importorskip("supervision", reason="needs the cv packages")
pytest.importorskip("trackers", reason="needs the cv packages")

from cv import annotate, pipeline

CONFIG = pipeline.load_config(annotate.CONFIG)
VIA = (
    "<html><head><script>keep()</script><script type='text/javascript'>load('https://www.google-analytics.com/a.js')"
    "</script></head><body><script>via()</script></body></html>"
)


def box(x=100, y=100, width=80, height=60, kind="car"):
    shape = {"name": "rect", "x": x, "y": y, "width": width, "height": height}
    return {"shape_attributes": shape, "region_attributes": {"type": kind}}


@pytest.fixture
def saved():
    """A finished validation file with one car in every frame."""
    data = annotate.project("labels-validation", {name: [box()] for name in annotate.expected_frames("validation")})
    for item in data["_via_img_metadata"].values():
        item["file_attributes"]["finished"] = "yes"
    return data


def first(saved):
    return next(iter(saved["_via_img_metadata"].values()))


def test_planned_frames_stay_inside_their_sections_and_far_from_the_test():
    for sample in annotate.SAMPLES:
        annotate.check_sample(sample, CONFIG)
    test_start = CONFIG["sections"]["test"][0]
    times = [t for s in annotate.SAMPLES if s.clip_id == "pettah-a" for t in s.times()]
    assert max(times) <= test_start - CONFIG["gap_s"]
    assert len(annotate.expected_frames("train")) == 124
    assert len(annotate.expected_frames("validation")) == 15
    assert not annotate.expected_frames("train").keys() & annotate.expected_frames("validation").keys()


@pytest.mark.parametrize(
    "sample",
    [
        annotate.Sample("test", "pettah-a", 180, 300, 5),
        annotate.Sample("train", "pettah-a", 180, 300, 5),
        annotate.Sample("train", "pettah-a", 0, 76, 1),
        annotate.Sample("validation", "pettah-a", 90, 181, 5),
        annotate.Sample("validation", "pettah-b", 0, 50, 5),
    ],
)
def test_frames_outside_their_section_are_refused(sample, tmp_path):
    with pytest.raises(PermissionError):
        annotate.export(tmp_path, tmp_path / "labels", VIA, None, samples=[sample])
    assert not (tmp_path / "labels").exists()


def test_the_test_section_has_no_label_file():
    with pytest.raises(ValueError, match="No frames are planned"):
        annotate.expected_frames("test")


@pytest.fixture
def clip(tmp_path):
    """A 6 second video at 10 frames per second. The brightness of each frame is 4 x its number."""
    path = tmp_path / "made-up.mp4"
    video = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 10, (320, 240))
    for number in range(60):
        video.write(np.full((240, 320, 3), 4 * number, np.uint8))
    video.release()
    return path


def find_two(frame, confidence):
    """One vehicle that reaches outside the picture and one that is too small."""
    boxes = np.array([[250.4, 100, 330, 160], [10, 10, 30, 25]], float)
    return sv.Detections(xyxy=boxes, confidence=np.array([0.9, 0.8]), class_id=np.array([3, 3]))


def test_export_writes_the_right_frames_and_a_page_without_analytics(clip, tmp_path):
    samples = [annotate.Sample("train", "pettah-b", 1, 6, 2)]
    clips = {"pettah-b": (clip.name, pipeline.sha256(clip))}
    labels = tmp_path / "labels"
    assert annotate.export(tmp_path, labels, VIA, find_two, samples, clips) == {"train": 3}
    names = sorted(path.name for path in (labels / "train/images").iterdir())
    assert names == ["pettah-b-001s.jpg", "pettah-b-003s.jpg", "pettah-b-005s.jpg"]
    for name, number in zip(names, (10, 30, 50), strict=True):
        assert cv2.imread(str(labels / "train/images" / name)).mean() == pytest.approx(4 * number, abs=3)
    html = (labels / "train/label.html").read_text(encoding="utf-8")
    assert "google-analytics" not in html and "keep()" in html and "via()" in html
    data = json.loads(html.split("const TT = ")[1].split(";\n")[0])["project"]
    regions = first(data)["regions"]
    assert [r["shape_attributes"] for r in regions] == [{"name": "rect", "x": 250, "y": 100, "width": 70, "height": 60}]
    with pytest.raises(FileExistsError):  # never overwrite a page somebody is working with
        annotate.export(tmp_path, labels, VIA, find_two, samples, clips)


def test_export_refuses_the_repository_and_a_changed_clip(clip, tmp_path):
    samples = [annotate.Sample("train", "pettah-b", 1, 6, 2)]
    with pytest.raises(ValueError, match="outside the repository"):
        annotate.export(tmp_path, annotate.ROOT / "data/labels", VIA, find_two, samples)
    with pytest.raises(pipeline.ClipError, match="not the prepared clip"):
        annotate.export(tmp_path, tmp_path / "labels", VIA, find_two, samples, {"pettah-b": (clip.name, "0" * 64)})


def test_a_clip_that_is_too_short_is_an_error(clip):
    with pytest.raises(pipeline.ClipError, match="before 9 s"):
        list(annotate.pick_frames(clip, [1, 9]))


@pytest.mark.parametrize("html", ["<html><body></body></html>", VIA.replace("</body>", "")])
def test_an_unknown_annotator_file_is_refused(html):
    with pytest.raises(ValueError, match="Unexpected VIA file"):
        annotate.page(html, annotate.project("x", {}))


def test_good_labels_are_read_and_converted_to_coco(saved):
    first(saved)["regions"] = [box(kind="three_wheeler"), box(x=1900, width=60), box(x=500, width=29, height=20)]
    frames, small, problems = annotate.read_labels(saved, "validation")
    assert problems == [] and small == 1 and len(frames) == 15
    assert frames[0] == {
        "file": "pettah-a-090s.jpg",
        "clip_id": "pettah-a",
        "time_s": 90,
        "boxes": [{"type": "three_wheeler", "xywh": [100, 100, 80, 60]}, {"type": "car", "xywh": [1900, 100, 20, 60]}],
    }
    data = annotate.coco(frames)
    assert [c["name"] for c in data["categories"]] == list(annotate.TYPES)
    assert data["annotations"][0]["category_id"] == 1 and data["annotations"][0]["bbox"] == [100, 100, 80, 60]
    assert len({a["id"] for a in data["annotations"]}) == len(data["annotations"]) == 16


@pytest.mark.parametrize(
    ("spoil", "message"),
    [
        (lambda item: item["file_attributes"].clear(), "not marked as finished"),
        (lambda item: item["regions"].append(box(x=400, kind="")), "has no type"),
        (lambda item: item["regions"].append(box(x=400, kind="tuk")), "has no type"),
        (lambda item: item["regions"].append(box(x=2000)), "outside the picture"),
        (lambda item: item["regions"].append(box(x=102, kind="three_wheeler")), "two boxes on the same vehicle"),
        (lambda item: item["regions"][0]["shape_attributes"].update(name="circle"), "not a rectangle"),
        (lambda item: item.update(filename="images/pettah-a-200s.jpg"), "does not belong"),
    ],
)
def test_bad_labels_are_reported(saved, spoil, message):
    spoil(first(saved))
    problems = annotate.read_labels(saved, "validation")[2]
    assert any(message in problem for problem in problems)


def test_a_missing_frame_is_reported(saved):
    saved["_via_img_metadata"].pop(next(iter(saved["_via_img_metadata"])))
    assert annotate.read_labels(saved, "validation")[2] == ["pettah-a-090s.jpg: not in the file"]


def test_labels_are_saved_only_when_another_person_checked_them(saved, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(annotate, "LABELS", tmp_path)
    first_half, second_half = copy.deepcopy(saved), copy.deepcopy(saved)
    for number, name in enumerate(saved["_via_img_metadata"]):
        (second_half if number < 5 else first_half)["_via_img_metadata"].pop(name)
    for number, part in enumerate((first_half, second_half)):
        (tmp_path / f"{number}.json").write_text(json.dumps(part), encoding="utf-8")
    command = ["annotate", "check", "--section", "validation", "--part", str(tmp_path / "0.json"), "One", "Two"]
    command += ["--part", str(tmp_path / "1.json"), "Two"]
    monkeypatch.setattr("sys.argv", [*command, "two"])
    with pytest.raises(SystemExit, match="another person must check the labels of Two"):
        annotate.main()
    assert not (tmp_path / "boxes_validation.json").exists()
    monkeypatch.setattr("sys.argv", [*command, "Three"])
    annotate.main()
    result = json.loads((tmp_path / "boxes_validation.json").read_text(encoding="utf-8"))
    assert result["label"] == "observed" and len(result["frames"]) == 15
    people = [(frame["labelled_by"], frame["checked_by"]) for frame in result["frames"]]
    assert people == [("One", "Two")] * 5 + [("Two", "Three")] * 10
    assert "15 boxes" in capsys.readouterr().out


def test_frames_corrected_or_checked_by_the_ai_say_so(saved, tmp_path, monkeypatch):
    monkeypatch.setattr(annotate, "LABELS", tmp_path)
    one, two = list(saved["_via_img_metadata"].values())[:2]
    one["file_attributes"].update(checked_by="AI assistant", corrected_by="AI assistant")
    two["file_attributes"].update(corrected_by="AI assistant")
    (tmp_path / "all.json").write_text(json.dumps(saved), encoding="utf-8")
    command = ["annotate", "check", "--section", "validation", "--part", str(tmp_path / "all.json"), "One", "Two"]
    monkeypatch.setattr("sys.argv", command)
    annotate.main()
    frames = json.loads((tmp_path / "boxes_validation.json").read_text(encoding="utf-8"))["frames"]
    assert [frame["checked_by"] for frame in frames] == ["AI assistant"] + ["Two"] * 14
    assert [frame.get("corrected_by") for frame in frames] == ["AI assistant"] * 2 + [None] * 13


def test_every_planned_frame_belongs_to_exactly_one_person():
    shared = [frame for name in annotate.SHARES for frame in annotate.share_frames(name)]
    planned = [(s, file) for s in ("train", "validation") for file in annotate.expected_frames(s)]
    assert shared == planned and len(planned) == 139


def test_split_gives_each_person_only_their_own_frames(tmp_path):
    for section in ("train", "validation"):
        images = tmp_path / section / "images"
        images.mkdir(parents=True)
        frames = {name: [box()] for name in annotate.expected_frames(section)}
        for name in frames:
            (images / name).write_bytes(name.encode())
        html = annotate.page(VIA, annotate.project(f"labels-{section}", frames))
        (tmp_path / section / "label.html").write_text(html, encoding="utf-8")
    sizes = annotate.split(tmp_path, VIA)
    assert sizes == {
        "gayashan": (21, 21),
        "lasal": (26, 26),
        "yasith": (31, 31),
        "hesara": (34, 34),
        "pasindu": (27, 27),
    }
    for name in annotate.SHARES:
        files = sorted(file for _, file in annotate.share_frames(name))
        assert sorted(path.name for path in (tmp_path / "parts" / f"labels-{name}" / "images").iterdir()) == files
        with ZipFile(tmp_path / "parts" / f"labels-{name}.zip") as archive:
            assert {f"labels-{name}/label.html", *(f"labels-{name}/images/{file}" for file in files)} <= set(
                archive.namelist()
            )
    html = (tmp_path / "parts/labels-pasindu/label.html").read_text(encoding="utf-8")
    assert '"name": "labels-pasindu"' in html and "google-analytics" not in html
    with pytest.raises(FileExistsError):  # never overwrite pages people are working with
        annotate.split(tmp_path, VIA)
    with pytest.raises(ValueError, match="outside the repository"):
        annotate.write_parts(annotate.ROOT / "data", VIA, {}, "parts", "labels")


def test_finished_frames_win_and_a_frame_finished_twice_is_reported(saved):
    unfinished = copy.deepcopy(saved)
    for item in unfinished["_via_img_metadata"].values():
        item["file_attributes"].clear()
        item["regions"] = []
    for order in ([unfinished, saved], [saved, unfinished]):
        joined, source, problems = annotate.join(order, "validation")
        assert problems == [] and annotate.read_labels(joined, "validation")[2] == []
        assert set(source.values()) == {order.index(saved)}
    assert len(annotate.join([saved, saved], "validation")[2]) == 15
    assert annotate.join([saved], "train")[0]["_via_img_metadata"] == {}  # validation frames never reach training


def test_the_checking_round_hides_doubtful_types_and_starts_with_no_finished_frame(tmp_path):
    returned = []
    for name in annotate.SHARES:
        frames = {file: [box(), box(x=400, kind="bus")] for _, file in annotate.share_frames(name)}
        part = annotate.project(f"labels-{name}", frames)
        for item in part["_via_img_metadata"].values():
            item["file_attributes"]["finished"] = "yes"
        returned.append(part)
    for section in ("train", "validation"):
        (tmp_path / section / "images").mkdir(parents=True)
        for file in annotate.expected_frames(section):
            (tmp_path / section / "images" / file).write_bytes(b"made-up")
    doubtful = {"pettah-a-000s.jpg": [[100, 100, 80, 60], [900, 500, 40, 40]]}  # one labelled as car, one not drawn
    with pytest.raises(ValueError, match="Nobody returned pettah-b-074s.jpg"):
        annotate.recheck(tmp_path, VIA, returned[:-1], doubtful)
    assert annotate.recheck(tmp_path, VIA, returned, doubtful)["gayashan"] == (21, 43)
    html = (tmp_path / "checking/checked-gayashan/label.html").read_text(encoding="utf-8")
    items = json.loads(html.split("const TT = ")[1].split(";\n")[0])["project"]["_via_img_metadata"]
    assert not any(item["file_attributes"] for item in items.values())
    first_frame, second_frame, *_ = items.values()
    assert [r["region_attributes"].get("type") for r in first_frame["regions"]] == ["bus", None, None]
    assert [r["region_attributes"].get("type") for r in second_frame["regions"]] == ["car", "bus"]
