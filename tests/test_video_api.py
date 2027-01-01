"""Counting on approved clips through the API (TT-054). The clip, the counts and the detector are made up."""

import copy
import csv
import hashlib
import json
import shutil
import struct
import threading
import time
from types import SimpleNamespace

import anyio
import pytest
from fastapi.testclient import TestClient

cv2 = pytest.importorskip("cv2", reason="needs the cv packages")
pytest.importorskip("supervision", reason="needs the cv packages")
pytest.importorskip("trackers", reason="needs the cv packages")

from test_cv_pipeline import CONFIG, Traffic, clip  # noqa: F401  (clip is a fixture)

from backend.app.jobs.runner import JobFailed
from backend.app.main import create_app
from backend.app.routers import video as routes
from backend.app.services import video
from backend.app.services.contracts import contract_problems
from backend.app.settings import REPO_ROOT
from cv import live
from cv.ground_truth import COLUMNS
from cv.pipeline import ClipError
from cv.steady import CameraMotionError

API = "/api/v1/video"
RUN = {"clip_id": "made-up", "version": "tuned"}
MP4 = {"Content-Type": "video/mp4"}


def assert_error(response, status, code):
    assert response.status_code == status, response.text
    error = response.json()["error"]
    assert error["code"] == code and error["message"]
    assert "TrafficTwin" not in response.text and "\\" not in error["message"]
    return error


@pytest.fixture
def ready(clip, tmp_path, settings, monkeypatch):  # noqa: F811
    """A computer with the approved clip and a stand-in for the detector. Returns the prepared clip."""
    config = copy.deepcopy(CONFIG)
    config["sha256"] = hashlib.sha256(clip.read_bytes()).hexdigest()
    config["sections"] = {"validation": [0, 5], "test": [6, 11]}
    config["lines"][0]["usual"] = "towards"
    configs = tmp_path / "configs"
    configs.mkdir()
    (configs / "made-up.json").write_text(json.dumps(config))
    manual = tmp_path / "manual.csv"
    with manual.open("w", newline="") as file:
        # A person counted two cars going down. The stand-in finds one, and one bus going up.
        rows = [("made-up", "validation", "Person", t, "road", "towards", "car") for t in (1.9, 4.0)]
        csv.writer(file).writerows([COLUMNS, *rows])
    monkeypatch.setattr(video, "CONFIGS", configs)
    monkeypatch.setattr(video, "MANUAL_COUNTS", {"made-up": manual})
    versions = {name: video.Version(name, "made up", "made-up.json") for name in video.VERSIONS}
    monkeypatch.setattr(video, "VERSIONS", versions)
    monkeypatch.setattr(video, "missing_programs", list)
    monkeypatch.setattr(video, "load_detector", lambda config, data_dir: Traffic())
    monkeypatch.setattr(video, "_loaded", {})
    monkeypatch.setattr(video, "_references", {})
    if shutil.which("ffmpeg") is None:  # GitHub has no FFmpeg. The conversion has its own test below.
        monkeypatch.setattr(video, "convert_for_browser", shutil.copyfile)
    settings.data_dir = tmp_path / "data"
    prepared = settings.data_dir / "team-cctv/prepared/made-up.mp4"
    prepared.parent.mkdir(parents=True)
    shutil.copyfile(clip, prepared)
    return prepared


def finish(client, response):
    assert response.status_code == 202, response.text
    job_id = response.json()["job_id"]
    for _ in range(600):
        job = client.get(f"/api/v1/jobs/{job_id}").json()
        assert contract_problems("JobStatus", job) == []
        if job["state"] in ("succeeded", "failed"):
            return job
        time.sleep(0.05)
    raise AssertionError("The job did not finish")


def web_files(settings):
    return sorted(p.name for p in (settings.data_dir / "team-cctv/analyses/web").rglob("*") if p.is_file())


def test_the_whole_journey(client, ready, settings):
    offer = client.get(f"{API}/clips").json()
    assert offer["clips"] == [{"clip_id": "made-up", "available": True, "section": {"start_s": 0, "end_s": 5}}]
    assert offer["can_count"] and offer["upload_limits"] == {"max_mb": 200, "max_minutes": 5}

    job = finish(client, client.post(f"{API}/analyses", json=RUN))
    assert (job["state"], job["type"], job["label"], job["error"]) == (
        "succeeded",
        "video_analysis",
        "ml_estimate",
        None,
    )
    assert job["result_ref"].endswith(f"-{job['job_id']}")  # the clean-up at startup needs the full ID
    address = f"{API}/analyses/{job['result_ref']}"

    result = client.get(address).json()
    assert contract_problems("VideoAnalysis", result) == []
    assert result["analysis_id"] == job["result_ref"] and result["label"] == "ml_estimate"
    found = {(row["direction"], row["class"]): row["count"] for row in result["counts"] if row["count"]}
    assert found == {("towards", "car"): 1, ("away", "bus"): 1}
    assert client.get(f"{API}/analyses").json()["analyses"] == [result]

    accuracy = client.get(f"{address}/accuracy").json()
    assert (accuracy["manual_label"], accuracy["detected_label"]) == ("observed", "ml_estimate")
    assert (accuracy["manual_total"], accuracy["detected_total"], accuracy["relative_error"]) == (2, 2, 0)
    # The equal totals hide that one of the two cars was missed. The error per interval shows it.
    assert accuracy["mae"] == 1 and accuracy["mae_by_type"] == 1
    assert accuracy["intervals"] == [
        {"start_s": 0, "zone_id": "road", "direction": "towards", "manual": 2, "detected": 1}
    ]

    replay = client.get(f"{address}/replay")
    assert replay.headers["content-type"] == "video/mp4" and replay.headers["cache-control"] == "no-store"
    part = client.get(f"{address}/replay", headers={"Range": "bytes=0-99"})
    assert part.status_code == 206 and part.content == replay.content[:100]
    assert "accuracy.json" in web_files(settings) and "replay.mp4" in web_files(settings)
    assert len(web_files(settings)) == 3  # and the list of crossings: the unplayable video is deleted


def test_running_again_keeps_the_first_result(client, ready):
    first = finish(client, client.post(f"{API}/analyses", json=RUN))["result_ref"]
    second = finish(client, client.post(f"{API}/analyses", json=RUN))["result_ref"]
    assert first != second
    assert [a["analysis_id"] for a in client.get(f"{API}/analyses").json()["analyses"]] == [second, first]
    assert client.get(f"{API}/analyses/{first}/replay").status_code == 200


def test_only_one_clip_is_counted_at_a_time(client, ready, monkeypatch):
    go = threading.Event()

    def wait_for_go(config, data_dir):
        assert go.wait(30)
        return Traffic()

    monkeypatch.setattr(video, "load_detector", wait_for_go)
    first = client.post(f"{API}/analyses", json=RUN)
    try:
        assert_error(client.post(f"{API}/analyses", json=RUN), 409, "counting_busy")
    finally:
        go.set()
    assert finish(client, first)["state"] == "succeeded"
    assert finish(client, client.post(f"{API}/analyses", json=RUN))["state"] == "succeeded"


@pytest.mark.parametrize(
    ("body", "status", "code"),
    [
        ({"clip_id": "../secret", "version": "tuned"}, 422, "unsupported_domain"),
        ({"clip_id": "made-up", "version": "newest"}, 400, "invalid_input"),
        ({"clip_id": "made-up", "version": "tuned", "section": "test"}, 400, "invalid_input"),
        ({}, 400, "invalid_input"),
    ],
)
def test_other_clips_versions_and_the_test_section_are_refused(client, ready, body, status, code):
    assert_error(client.post(f"{API}/analyses", json=body), status, code)


def test_a_computer_that_cannot_count_says_why(client, ready, settings, monkeypatch):
    ready.rename(ready.with_name("other.mp4"))
    assert client.get(f"{API}/clips").json()["clips"][0]["available"] is False
    assert_error(client.post(f"{API}/analyses", json=RUN), 503, "clip_unavailable")
    monkeypatch.setattr(video, "missing_programs", lambda: ["rfdetr"])
    assert client.get(f"{API}/clips").json()["can_count"] is False
    error = assert_error(client.post(f"{API}/analyses", json=RUN), 503, "detector_unavailable")
    assert error["details"] == {"missing": ["rfdetr"]}


def test_without_a_data_folder_the_page_still_gets_an_answer(client):
    offer = client.get(f"{API}/clips").json()
    assert [item["available"] for item in offer["clips"]] == [False]
    assert client.get(f"{API}/analyses").json() == {"workspace": "team-cctv", "analyses": []}
    assert_error(client.post(f"{API}/clips", content=b"x", headers=MP4), 503, "storage_unavailable")


def changed_clip(ready, monkeypatch):
    ready.write_bytes(ready.read_bytes() + b"x")


def changed_model(ready, monkeypatch):
    def refuse(config, data_dir):
        raise ValueError("A.pth is missing or is not the model in the config")

    monkeypatch.setattr(video, "load_detector", refuse)


def broken_detector(ready, monkeypatch):
    def fail(frame, confidence):
        raise RuntimeError("secret path D:/private")

    monkeypatch.setattr(video, "load_detector", lambda config, data_dir: fail)


def broken_ffmpeg(ready, monkeypatch):
    def fail(source, target):
        raise JobFailed("replay_failed", "FFmpeg could not prepare the replay for the browser.")

    monkeypatch.setattr(video, "convert_for_browser", fail)


@pytest.mark.parametrize(
    ("problem", "code"),
    [
        (changed_clip, "clip_changed"),
        (changed_model, "model_changed"),
        (broken_detector, "internal_error"),
        (broken_ffmpeg, "replay_failed"),
    ],
)
def test_a_failed_job_explains_itself_and_leaves_no_files(client, ready, settings, monkeypatch, problem, code):
    problem(ready, monkeypatch)
    job = finish(client, client.post(f"{API}/analyses", json=RUN))
    assert (job["state"], job["error"]["code"], job["result_ref"]) == ("failed", code, None)
    assert "private" not in job["error"]["message"]
    assert web_files(settings) == []
    assert client.get(f"{API}/analyses").json()["analyses"] == []


def unpack(content):
    messages = []
    while content:
        text, picture = struct.unpack(">II", content[:8])
        messages.append((json.loads(content[8 : 8 + text]), content[8 + text : 8 + text + picture]))
        content = content[8 + text + picture :]
    return messages


@pytest.fixture
def fast(monkeypatch):
    """Do not wait for the real time between two frames."""
    watch = live.watch
    monkeypatch.setattr(live, "watch", lambda *args: watch(*args, real_time=False))


def test_the_clip_is_detected_while_it_plays(client, ready, settings, fast):
    response = client.post(f"{API}/live", json=RUN)
    assert response.status_code == 200 and response.headers["cache-control"] == "no-store"
    messages = unpack(response.content)
    frames = [(m, picture) for m, picture in messages if m["type"] == "frame"]
    assert len(frames) == 50 and all(picture[:2] == b"\xff\xd8" for _, picture in frames)
    crossings = [item for m, _ in frames for item in m["crossings"]]
    assert sorted((c["direction"], c["class"]) for c in crossings) == [("away", "bus"), ("towards", "car")]
    # The counts change in the frame that shows the crossing, not at the end.
    totals = [(m["time_s"], sum(row["count"] for row in m["counts"])) for m, _ in frames if "counts" in m]
    assert [total for _, total in totals] == [0, 1, 2] and totals[0][0] == 0 < totals[1][0] < totals[2][0] < 4.9
    done = messages[-1][0]
    assert done["type"] == "done"
    assert (done["accuracy"]["manual_total"], done["accuracy"]["detected_total"]) == (2, 2)
    assert web_files(settings) == [] and client.get(f"{API}/analyses").json()["analyses"] == []
    assert not video.live_slot.locked()


def test_detection_stops_when_the_user_leaves_and_blocks_other_counts(client, ready, settings):
    playing = video.VideoService(settings.data_dir).play("made-up", "tuned", lambda: video.live_slot.acquire(blocking=False))
    while unpack(next(playing))[0][0]["type"] != "frame":
        pass
    for path in ("live", "analyses"):
        assert_error(client.post(f"{API}/{path}", json=RUN), 409, "counting_busy")
    playing.close()
    assert not video.live_slot.locked()
    assert finish(client, client.post(f"{API}/analyses", json=RUN))["state"] == "succeeded"


def test_detection_refuses_what_counting_refuses(client, ready, settings, monkeypatch, caplog):
    assert_error(client.post(f"{API}/live", json=RUN | {"clip_id": "../secret"}), 422, "unsupported_domain")
    assert_error(client.post(f"{API}/live", json=RUN | {"section": "test"}), 400, "invalid_input")
    broken_detector(ready, monkeypatch)
    last = unpack(client.post(f"{API}/live", json=RUN).content)[-1][0]
    assert last == {"type": "error", "message": "Detection stopped because of an unexpected error."}
    changed_clip(ready, monkeypatch)
    last = unpack(client.post(f"{API}/live", json=RUN).content)[-1][0]
    assert last["type"] == "error" and "not the approved file" in last["message"]
    monkeypatch.setattr(video, "missing_programs", lambda: ["rfdetr"])
    assert_error(client.post(f"{API}/live", json=RUN), 503, "detector_unavailable")
    assert not video.live_slot.locked()


def test_playing_and_counting_share_one_detector(client, ready, monkeypatch):
    loaded = []
    monkeypatch.setattr(video, "load_detector", lambda config, data_dir: loaded.append(1) or Traffic())
    assert unpack(client.post(f"{API}/live", json=RUN).content)[-1][0]["type"] == "done"
    assert finish(client, client.post(f"{API}/analyses", json=RUN))["state"] == "succeeded"
    assert len(loaded) == 1  # a second copy can fill the memory
    other = {**RUN, "version": "default" if RUN["version"] != "default" else "tuned"}
    assert unpack(client.post(f"{API}/live", json=other).content)[-1][0]["type"] == "done"
    assert len(loaded) == 2 and list(video._loaded) == [other["version"]]


def accepted_live_request(client, settings, version):
    """A live request that passed its checks, but whose stream was not read yet. Returns a function that reads it."""

    async def connected():
        return False

    body = routes.AnalysisRequest(clip_id="made-up", version=version)
    request = SimpleNamespace(is_disconnected=connected)
    response = routes.play_with_detection(body, request, client.app.state.job_runner, settings)

    async def read():
        return b"".join([part async for part in response.body_iterator])

    return lambda: [message for message, _ in unpack(anyio.run(read))]


BUSY = [{"type": "error", "message": "Another clip is being counted. Wait until it is finished."}]


def test_a_count_that_starts_before_the_stream_is_read_keeps_the_detector(client, ready, settings, monkeypatch):
    go, loaded = threading.Event(), []

    def load(config, data_dir):
        loaded.append(1)
        assert go.wait(5)
        return Traffic()

    monkeypatch.setattr(video, "load_detector", load)
    read = accepted_live_request(client, settings, "default")
    count = client.post(f"{API}/analyses", json=RUN)
    try:
        assert read() == BUSY
    finally:
        go.set()
    assert finish(client, count)["state"] == "succeeded"
    assert len(loaded) == 1 and not video.live_slot.locked()


def test_playing_waits_while_a_count_is_being_submitted(client, ready, settings, monkeypatch):
    runner = client.app.state.job_runner
    checked, go, answers = threading.Event(), threading.Event(), {}
    submit = runner.submit

    def slow_submit(*args):  # the count found a free detector, but its job is not saved yet
        checked.set()
        assert go.wait(10)
        return submit(*args)

    monkeypatch.setattr(runner, "submit", slow_submit)
    read = accepted_live_request(client, settings, "default")
    count = threading.Thread(target=lambda: answers.update(count=client.post(f"{API}/analyses", json=RUN)))
    play = threading.Thread(target=lambda: answers.update(play=read()))
    count.start()
    assert checked.wait(10)
    play.start()
    play.join(0.5)
    waited = play.is_alive() and not video.live_slot.locked()
    go.set()
    count.join(30)
    play.join(30)
    assert waited and answers["play"] == BUSY
    assert finish(client, answers["count"])["state"] == "succeeded"


@pytest.mark.parametrize(
    ("error", "code", "text"),
    [
        (ClipError("Damaged frame at 1.0 s"), "clip_not_readable", "could not be decoded"),
        (CameraMotionError("The camera position is unknown in 9 of 10 frames"), "camera_not_matched", "camera view"),
        (MemoryError("1.0 s"), "out_of_memory", "free memory"),
        (RuntimeError("CUDA out of memory. Tried to allocate 20.00 MiB"), "out_of_memory", "free memory"),
        (cv2.error("(-4:Insufficient memory) Failed to allocate 6220800 bytes"), "out_of_memory", "free memory"),
    ],
)
def test_a_run_that_stops_halfway_names_the_right_cause(client, ready, settings, monkeypatch, caplog, error, code, text):
    def stop(*_):
        raise error
        yield

    monkeypatch.setattr(live, "watch", stop)
    last = unpack(client.post(f"{API}/live", json=RUN).content)[-1][0]
    assert last["type"] == "error" and text in last["message"]
    assert ("free memory" in last["message"]) == (code == "out_of_memory")
    assert str(error) in caplog.text and not video.live_slot.locked()

    monkeypatch.setattr("cv.pipeline.analyse", lambda *_: next(stop()))
    job = finish(client, client.post(f"{API}/analyses", json=RUN))
    assert (job["state"], job["error"]["code"], job["error"]["message"]) == ("failed", code, last["message"])
    assert web_files(settings) == []


def test_unknown_and_deleted_results_are_not_found(client, ready, settings):
    for path in ("nothing", "nothing/replay", "nothing/accuracy", "..%2F..%2Fsecret/replay"):
        assert client.get(f"{API}/analyses/{path}").status_code == 404
    analysis_id = finish(client, client.post(f"{API}/analyses", json=RUN))["result_ref"]
    shutil.rmtree(settings.data_dir / "team-cctv/analyses/web")
    assert_error(client.get(f"{API}/analyses/{analysis_id}/replay"), 404, "replay_not_found")
    assert_error(client.get(f"{API}/analyses/{analysis_id}/accuracy"), 404, "accuracy_not_found")


def test_uploading_the_approved_clip_makes_it_available(client, ready):
    content = ready.read_bytes()
    ready.unlink()
    response = client.post(f"{API}/clips", content=content, headers=MP4)
    assert response.status_code == 201 and response.json() == {"clip_id": "made-up"}
    assert ready.read_bytes() == content
    assert client.get(f"{API}/clips").json()["clips"][0]["available"] is True


@pytest.mark.parametrize(
    ("change", "status", "code"),
    [
        ({"headers": {"Content-Type": "text/html"}}, 415, "wrong_file_type"),
        ({"content": b"<html>not a video</html>"}, 415, "wrong_file_type"),
        ({"content": b"\0\0\0\x18ftypmp42 but damaged"}, 415, "wrong_file_type"),
        ({"content": b""}, 415, "wrong_file_type"),
        ({"max_bytes": 1000}, 413, "clip_too_large"),
        ({"max_bytes": 1000, "stream": True}, 413, "clip_too_large"),
        ({"max_s": 5}, 413, "clip_too_long"),
        ({"other_clip": True}, 422, "clip_not_approved"),
    ],
)
def test_uploads_outside_the_limits_are_refused(client, ready, monkeypatch, change, status, code):
    content = change.get("content", ready.read_bytes())
    before = ready.read_bytes()
    if "max_bytes" in change:
        monkeypatch.setattr(video, "MAX_UPLOAD_BYTES", change["max_bytes"])
    if "max_s" in change:
        monkeypatch.setattr(video, "MAX_CLIP_S", change["max_s"])
    if change.get("other_clip"):
        content += b"x"
    if change.get("stream"):  # no announced size, so the server has to count
        content = iter([content[:600], content[600:]])
    response = client.post(f"{API}/clips", content=content, headers=change.get("headers", MP4))
    assert_error(response, status, code)
    assert [p.name for p in ready.parent.iterdir()] == ["made-up.mp4"] and ready.read_bytes() == before


def test_the_real_approved_clip_fits_the_limits():
    assert list(video.approved_clips()) == ["pettah-a"]
    assert 8992 / (30000 / 1001) <= video.MAX_CLIP_S + video.CLIP_LENGTH_TOLERANCE_S  # frames in the manifest
    assert 187_837_610 <= video.MAX_UPLOAD_BYTES
    for path in (*video.MANUAL_COUNTS.values(), *(video.CONFIGS / v.config for v in video.VERSIONS.values())):
        assert path.is_file()


def test_the_final_accuracy_is_the_saved_test_result(client, settings):
    assert_error(client.get(f"{API}/accuracy"), 404, "accuracy_not_found")
    settings.artifacts_dir = REPO_ROOT / "artifacts"
    with TestClient(create_app(settings)) as other:
        saved = other.get(f"{API}/accuracy").json()
    source = REPO_ROOT / "artifacts/cctv_counting/finetuned/evaluation_test.json"
    assert saved == json.loads(source.read_text(encoding="utf-8"))
    assert contract_problems("EvaluationArtifact", saved) == []


def test_the_replay_is_converted_to_h264(clip, tmp_path):  # noqa: F811
    if shutil.which("ffmpeg") is None:
        pytest.skip("needs FFmpeg")
    video.convert_for_browser(clip, tmp_path / "replay.mp4")
    converted = cv2.VideoCapture(str(tmp_path / "replay.mp4"))
    code = int(converted.get(cv2.CAP_PROP_FOURCC)).to_bytes(4, "little")
    assert code in (b"avc1", b"h264") and converted.get(cv2.CAP_PROP_FRAME_COUNT) == 120
    converted.release()
    with pytest.raises(JobFailed):
        video.convert_for_browser(tmp_path / "missing.mp4", tmp_path / "other.mp4")
