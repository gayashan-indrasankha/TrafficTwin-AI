"""Detection while the clip plays must give the same counts as the saved analysis. Video and detector are made up."""

import time

import pytest

pytest.importorskip("cv2", reason="needs the cv packages")
pytest.importorskip("supervision", reason="needs the cv packages")
pytest.importorskip("trackers", reason="needs the cv packages")

from test_cv_pipeline import CONFIG, FPS, Traffic, boxes, clip, cv2, scene  # noqa: F401  (clip is a fixture)

from cv import live, pipeline
from cv.steady import CameraMotionError, Steadier

SECTION = pipeline.Section("train", 0, 5)


def watch(path, detect, **options):
    return live.watch(CONFIG, path, SECTION, detect, live.read_reference(CONFIG, path), **{"real_time": False} | options)


def test_every_frame_is_detected_and_the_counts_equal_the_saved_analysis(clip, tmp_path):  # noqa: F811
    saved = pipeline.analyse(CONFIG, clip, SECTION, tmp_path, Traffic())
    frames = list(watch(clip, Traffic()))
    assert [round(f.time_s * FPS) for f in frames] == list(range(5 * FPS))
    assert frames[-1].counter.counts(0, 5, 5) == saved["counts"]
    assert sum(row["count"] for row in saved["counts"]) == 2
    picture = cv2.imdecode(live.np.frombuffer(frames[20].jpeg, live.np.uint8), cv2.IMREAD_COLOR)
    assert picture.shape == (720, 1280, 3)
    # The made-up video is 640 x 360, so the boxes are twice as large in the picture that is shown.
    car = next(box for box in frames[20].boxes if box["class"] == "car")
    assert car["box_px"][2] - car["box_px"][0] == pytest.approx(120, abs=2)


def test_the_clip_never_plays_faster_than_it_was_recorded(clip):  # noqa: F811
    frames = watch(clip, lambda *_: boxes(), real_time=True)
    next(frames)
    began = time.perf_counter()
    for _ in range(10):
        frame = next(frames)
    assert time.perf_counter() - began >= 0.95 * 10 / FPS
    assert 0 < frame.speed <= 1.05
    frames.close()


def test_closing_stops_reading_and_a_detector_error_reaches_the_caller(clip):  # noqa: F811
    seen = []
    frames = watch(clip, lambda *_: seen.append(1) or boxes())
    next(frames)
    frames.close()
    assert len(seen) == 1

    def fail(frame, confidence):
        raise RuntimeError("broken")

    with pytest.raises(RuntimeError, match="broken"):
        next(watch(clip, fail))


def test_a_short_clip_and_an_unknown_view_are_refused(clip, monkeypatch):  # noqa: F811
    monkeypatch.setattr(live, "read_frames", lambda *_: (_ for _ in ()).throw(pipeline.ClipError("ends")))
    with pytest.raises(pipeline.ClipError):
        next(live.watch(CONFIG, clip, SECTION, Traffic(), scene()[60:420, 60:700]))
    monkeypatch.undo()

    def lost(self, frame):
        raise CameraMotionError("no match")

    monkeypatch.setattr(Steadier, "to_reference", lost)
    with pytest.raises(CameraMotionError):
        next(watch(clip, Traffic()))
