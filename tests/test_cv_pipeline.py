"""The whole counting pipeline on small made-up videos (TT-050). A stand-in replaces the AI model."""

import copy
import json
import shutil
from pathlib import Path

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2", reason="needs the cv packages")
sv = pytest.importorskip("supervision", reason="needs the cv packages")
pytest.importorskip("trackers", reason="needs the cv packages")

from cv import counting_page, pipeline
from cv.steady import CameraMotionError, Steadier, move

ROOT = Path(__file__).resolve().parents[1]
FPS = 10
SIZE = (640, 360)
CONFIG = {
    "clip_id": "made-up",
    "file": "made-up.mp4",
    "sha256": "",
    "reference_s": 0,
    "interval_s": 5,
    "gap_s": 1,
    "sections": {"train": [0, 5], "validation": [6, 11], "test": [12, 17]},
    "lines": [{"id": "road", "start_px": [100, 200], "end_px": [540, 200], "to_left": "away", "to_right": "towards"}],
    "detector": "nano",
    "thresholds": {
        "confidence": 0.5,
        "nms_iou": 0.7,
        "track_activation": 0.7,
        "track_high_confidence": 0.6,
        "track_iou": 0.1,
    },
    "tracker_settings": {
        "lost_track_buffer": 30,
        "minimum_consecutive_frames": 2,
        "confirm_frames": 3,
        "margin_px": 4,
    },
}


def scene():
    """A detailed still background, so the camera movement can be measured."""
    rng = np.random.default_rng(42)
    image = cv2.resize(rng.integers(60, 200, (45, 80, 3), np.uint8), (800, 520), interpolation=cv2.INTER_NEAREST)
    for _ in range(60):
        x, y = (int(v) for v in rng.integers(0, [760, 480]))
        cv2.rectangle(image, (x, y), (x + 25, y + 18), [int(c) for c in rng.integers(0, 255, 3)], -1)
    return image


def camera(i):
    """The hand moves up to 20 px, slowly."""
    return round(20 * np.sin(i / 9)), round(15 * np.sin(i / 13))


@pytest.fixture(scope="module")
def clip(tmp_path_factory):
    path = tmp_path_factory.mktemp("clip") / "made-up.mp4"
    video = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), FPS, SIZE)
    background = scene()
    for i in range(12 * FPS):
        dx, dy = camera(i)
        video.write(background[60 + dy : 60 + dy + SIZE[1], 60 + dx : 60 + dx + SIZE[0]])
    video.release()
    return path


def boxes(*rows):
    if not rows:
        return sv.Detections.empty()
    xyxy, kinds, scores = zip(*rows, strict=True)
    return sv.Detections(np.array(xyxy, float), class_id=np.array(kinds), confidence=np.array(scores, np.float32))


class Traffic:
    """One car driving down, one bus driving up, a person, and a parked car just above the line."""

    def __init__(self):
        self.i = -1

    def __call__(self, frame, confidence):
        self.i += 1
        dx, dy = camera(self.i)

        def box(x, bottom, w=60, h=40):
            return (x - w / 2 - dx, bottom - h - dy, x + w / 2 - dx, bottom - dy)

        down, up = 120 + 4 * self.i, 330 - 5 * self.i
        found = [(box(480, 190), 3, 0.9), (box(300, 250, 20, 40), 1, 0.9)]
        if down < 340:
            # The same car is also reported as a truck.
            found += [(box(200, down), 3, 0.9), (box(201, down), 8, 0.6)]
        if up > 60:
            found.append((box(400, up, 70, 50), 6, 0.9))
        return boxes(*found)


def test_counts_replay_and_contract_with_a_moving_camera(clip, tmp_path):
    section = pipeline.choose_section(CONFIG, "train")
    result = pipeline.analyse(CONFIG, clip, section, tmp_path, Traffic())
    found = {(r["direction"], r["class"]): r["count"] for r in result["counts"] if r["count"]}
    assert found == {("towards", "car"): 1, ("away", "bus"): 1}
    assert result["label"] == "ml_estimate" and result["processing_fps"] > 0
    assert json.loads((tmp_path / f"{result['analysis_id']}.json").read_text()) == result
    replay = cv2.VideoCapture(str(tmp_path / result["annotated_video_ref"]))
    assert replay.get(cv2.CAP_PROP_FRAME_COUNT) == 5 * FPS
    replay.release()


def test_an_empty_road_gives_zero_counts(clip, tmp_path):
    result = pipeline.analyse(CONFIG, clip, pipeline.Section("train", 0, 5), tmp_path, lambda *_: boxes())
    assert result["counts"] and all(row["count"] == 0 for row in result["counts"])


def test_section_times_are_times_in_the_clip(clip):
    times = [t for t, _ in pipeline.read_frames(clip, 6, 11)]
    assert times[0] == 6 and times[-1] == pytest.approx(10.9) and len(times) == 50


def test_short_missing_and_broken_clips_are_refused(clip, tmp_path):
    with pytest.raises(pipeline.ClipError, match="ends or is damaged"):
        list(pipeline.read_frames(clip, 11, 20))
    broken = tmp_path / "broken.mp4"
    broken.write_bytes(b"not a video")
    for path in (broken, tmp_path / "missing.mp4"):
        with pytest.raises(pipeline.ClipError):
            pipeline.analyse(CONFIG, path, pipeline.Section("train", 0, 5), tmp_path, Traffic())


def test_videos_are_never_written_into_the_repository(clip):
    with pytest.raises(ValueError, match="outside the repository"):
        pipeline.analyse(CONFIG, clip, pipeline.Section("train", 0, 5), ROOT / "artifacts", Traffic())


def test_the_test_section_is_locked():
    with pytest.raises(PermissionError):
        pipeline.choose_section(CONFIG, "test")
    assert pipeline.choose_section(CONFIG, "test", final_test=True).start_s == 12


@pytest.mark.parametrize("validation", [[5, 10], [6, 12], [6, 6]])
def test_sections_that_touch_or_do_not_fit_are_refused(tmp_path, validation):
    config = copy.deepcopy(CONFIG)
    config["sections"]["validation"] = validation
    path = tmp_path / "config.json"
    path.write_text(json.dumps(config))
    with pytest.raises(ValueError):
        pipeline.load_config(path)


def test_camera_movement_is_measured_and_a_different_view_is_refused():
    view = scene()[60:420, 60:700]
    turned = cv2.getRotationMatrix2D((320, 180), 2, 1.01) + np.array([[0, 0, 12], [0, 0, -8]])
    moved = cv2.warpAffine(view, turned, SIZE, borderMode=cv2.BORDER_REFLECT)
    steadier = Steadier(view)
    corners = np.array([[100, 100], [500, 100], [300, 300]])
    assert np.abs(move(steadier.to_reference(moved), move(turned, corners)) - corners).max() < 1.5
    other = np.random.default_rng(7).integers(0, 255, view.shape, np.uint8)
    for frame in (other, np.zeros_like(view)):
        with pytest.raises(CameraMotionError):
            steadier.to_reference(frame)


def test_people_are_dropped_and_double_boxes_merged():
    kept = pipeline.keep_vehicles(
        boxes(((0, 0, 50, 50), 1, 0.9), ((0, 0, 100, 60), 3, 0.6), ((1, 0, 100, 60), 8, 0.8)), 0.7
    )
    assert kept.class_id.tolist() == [8]


def test_the_counting_page_has_the_section_settings_and_no_detections(clip, tmp_path, monkeypatch):
    if shutil.which("ffmpeg") is None:
        pytest.skip("needs FFmpeg")
    config = copy.deepcopy(CONFIG)
    config["lines"][0]["usual"] = "towards"
    monkeypatch.setattr(pipeline, "RfDetr", None)  # any use of the detector would fail
    page = counting_page.make(config, clip, "validation", tmp_path)
    text = page.read_text(encoding="utf-8")
    settings = json.loads(text.split("const S = ", 1)[1].split(";\n", 1)[0])
    assert (settings["start_s"], settings["end_s"], settings["first_frame_s"]) == (6, 11, 6)
    assert settings["lines"] == [{"id": "road", "usual": "towards", "wrong": "away"}]
    video = cv2.VideoCapture(str(tmp_path / settings["video"]))
    assert video.get(cv2.CAP_PROP_FRAME_COUNT) == 5 * FPS
    video.release()
    with pytest.raises(ValueError, match="outside the repository"):
        counting_page.make(config, clip, "validation", ROOT / "artifacts")
