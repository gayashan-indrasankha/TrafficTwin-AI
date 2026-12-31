"""Background jobs move through their states, run at most two at a time, and always explain a failure."""

import shutil
import sqlite3
import threading
import time

import pytest
from fastapi.testclient import TestClient

from backend.app.db import Database
from backend.app.jobs.models import JobError
from backend.app.jobs.runner import MAX_CONCURRENT_JOBS, JobFailed
from backend.app.jobs.store import JobStore
from backend.app.main import create_app
from backend.app.services.contracts import contract_problems

TIMEOUT_S = 10


def get_job(client, job_id):
    """Read a job through the API and check every response against the JobStatus contract."""
    response = client.get(f"/api/v1/jobs/{job_id}")
    assert response.status_code == 200
    assert contract_problems("JobStatus", response.json()) == []
    return response.json()


def wait_for(client, job_id, state):
    deadline = time.monotonic() + TIMEOUT_S
    while (job := get_job(client, job_id))["state"] != state:
        assert time.monotonic() < deadline, f"Job is still {job['state']}, expected {state}"
        time.sleep(0.01)
    return job


class DummyJob:
    """A job that reports half its progress, then waits until the test lets it finish."""

    def __init__(self, result="run-1"):
        self.halfway = threading.Event()
        self.release = threading.Event()
        self.result = result

    def __call__(self, context):
        context.report_progress(0.5)
        self.halfway.set()
        assert self.release.wait(TIMEOUT_S)
        return self.result


@pytest.fixture
def runner(client):
    return client.app.state.job_runner


def test_dummy_job_goes_from_queued_to_running_to_succeeded(client, runner):
    assert MAX_CONCURRENT_JOBS == 2  # the limit in ARCHITECTURE.md section 7
    blockers = [DummyJob() for _ in range(MAX_CONCURRENT_JOBS)]
    dummy = DummyJob(result="run-42")
    try:
        blocker_ids = [runner.submit("simulation", "synthetic", job).job_id for job in blockers]
        for job_id, blocker in zip(blocker_ids, blockers, strict=True):
            assert blocker.halfway.wait(TIMEOUT_S)
            wait_for(client, job_id, "running")

        # Both workers are busy, so the third job has to wait.
        job_id = runner.submit("simulation", "synthetic", dummy).job_id
        queued = get_job(client, job_id)
        assert (queued["state"], queued["progress"], queued["started_utc"]) == ("queued", 0, None)
        assert not dummy.halfway.is_set()

        blockers[0].release.set()
        assert dummy.halfway.wait(TIMEOUT_S)
        running = get_job(client, job_id)
        assert (running["state"], running["progress"], running["result_ref"]) == ("running", 0.5, None)

        dummy.release.set()
        done = wait_for(client, job_id, "succeeded")
        assert (done["progress"], done["result_ref"], done["error"]) == (1, "run-42", None)
        assert done["created_utc"] <= done["started_utc"] <= done["finished_utc"]
    finally:
        for job in [*blockers, dummy]:
            job.release.set()


def test_a_job_can_fail_with_a_reason_for_the_user(client, runner):
    def work(_):
        raise JobFailed("clip_too_long", "The clip is longer than 5 minutes.", {"limit_s": 300})

    job = wait_for(client, runner.submit("video_analysis", "ml_estimate", work).job_id, "failed")
    assert job["error"] == {
        "code": "clip_too_long", "message": "The clip is longer than 5 minutes.", "details": {"limit_s": 300}
    }
    assert job["result_ref"] is None


def test_an_unexpected_job_error_is_reported_without_details(client, runner, caplog):
    def work(_):
        raise RuntimeError("secret path D:/private/clip.mp4")

    job = wait_for(client, runner.submit("simulation", "synthetic", work).job_id, "failed")
    assert job["error"]["code"] == "internal_error"
    assert "private" not in str(job)
    assert "secret path" in caplog.text


@pytest.mark.parametrize("work", [
    lambda context: "",
    lambda context: context.report_progress(1.5) or "run-1",
    lambda context: context.report_progress(float("nan")) or "run-1",
])
def test_a_job_that_breaks_the_rules_fails(client, runner, work):
    job_id = runner.submit("simulation", "synthetic", work).job_id
    assert wait_for(client, job_id, "failed")["error"]["code"] == "internal_error"


def test_a_failed_job_does_not_block_the_next_one(client, runner):
    def work(_):
        raise RuntimeError("boom")

    for _ in range(MAX_CONCURRENT_JOBS + 1):
        runner.submit("simulation", "synthetic", work)
    job_id = runner.submit("simulation", "synthetic", lambda _: "run-ok").job_id
    assert wait_for(client, job_id, "succeeded")["result_ref"] == "run-ok"


@pytest.mark.parametrize("job_id", ["missing", "' OR '1'='1"])
def test_unknown_job_is_404(client, job_id):
    response = client.get(f"/api/v1/jobs/{job_id}")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "job_not_found"


def test_jobs_left_by_a_stopped_server_are_marked_as_failed(settings):
    database = Database(settings.database_path)
    database.create_tables()
    store = JobStore(database)
    queued, running, finished = (store.create("simulation", "synthetic").job_id for _ in range(3))
    store.mark_running(running)
    store.mark_running(finished)
    store.mark_succeeded(finished, "run-1")

    with TestClient(create_app(settings)) as client:
        assert get_job(client, queued)["error"]["code"] == "interrupted"
        assert get_job(client, running)["state"] == "failed"
        assert get_job(client, finished)["state"] == "succeeded"


def test_only_the_allowed_state_changes_are_possible(client, runner):
    store = runner.store
    job_id = store.create("simulation", "synthetic").job_id
    with pytest.raises(RuntimeError, match="not running"):
        store.mark_succeeded(job_id, "run-1")
    store.mark_running(job_id)
    store.mark_succeeded(job_id, "run-1")
    with pytest.raises(RuntimeError, match="not queued"):
        store.mark_running(job_id)
    with pytest.raises(ValueError, match="video_analysis"):
        store.create("simulation", "ml_estimate")


def test_the_store_refuses_an_empty_result_reference(client, runner):
    job_id = runner.store.create("simulation", "synthetic").job_id
    runner.store.mark_running(job_id)
    with pytest.raises(ValueError, match="result reference"):
        runner.store.mark_succeeded(job_id, "")
    job = get_job(client, job_id)
    assert (job["state"], job["result_ref"]) == ("running", None)  # nothing was saved


def test_runs_are_saved_and_need_an_existing_job(client, runner):
    database = client.app.state.database
    job_id = runner.store.create("simulation", "synthetic").job_id
    database.save_run("run-1", job_id, {"seed": 42}, {"mean_speed_kmh": None})
    assert database.get_run_result("run-1") == {"mean_speed_kmh": None}  # missing stays missing, not zero
    assert database.get_run_result("run-2") is None
    with pytest.raises(sqlite3.IntegrityError):
        database.save_run("run-2", "no-such-job", {}, {})
    with pytest.raises(ValueError):
        database.save_run("run-3", job_id, {}, {"mean_speed_kmh": float("nan")})


@pytest.fixture
def replays(settings):
    """Result folders of a job that was cut off, a failed one, a finished one, and a finished one from another database.

    The job from the other database starts with the same 8 characters as the job that was cut off.
    """
    settings.data_dir = settings.database_path.parent.parent / "data"
    database = Database(settings.database_path)
    database.create_tables()
    store = JobStore(database)
    jobs = {name: store.create("video_analysis", "ml_estimate").job_id for name in ("cut off", "failed", "finished")}
    for job_id in jobs.values():
        store.mark_running(job_id)
    store.mark_failed(jobs["failed"], JobError(code="interrupted", message="From an earlier start", details={}))
    store.mark_succeeded(jobs["finished"], "a-result")
    folders = {}
    jobs["other database"] = jobs["cut off"][:8] + "0" * 24
    for name, job_id in jobs.items():
        folders[name] = settings.data_dir / "team-cctv/analyses/web" / f"clip-validation-nano-394cb47f-{job_id}"
        folders[name].mkdir(parents=True)
        (folders[name] / "video.mp4").write_bytes(b"private")
    return folders


def test_a_restart_deletes_the_video_of_jobs_that_did_not_finish(settings, replays):
    with TestClient(create_app(settings)):
        assert {name for name, folder in replays.items() if folder.exists()} == {"finished", "other database"}
        assert (replays["finished"] / "video.mp4").read_bytes() == b"private"


def test_a_restart_keeps_old_folders_that_name_only_the_start_of_a_job_id(settings, replays, caplog):
    """Two clips, one unfinished and one finished: the short ID cannot tell which one belongs to the failed job."""
    short_id = replays["cut off"].name.rpartition("-")[2][:8]
    old = [replays["cut off"].with_name(f"{clip}-validation-nano-394cb47f-{short_id}") for clip in ("clip-a", "clip-b")]
    for folder in old:
        folder.mkdir()
        (folder / "replay.mp4").write_bytes(b"private")
    with TestClient(create_app(settings)):
        assert [(folder / "replay.mp4").read_bytes() for folder in old] == [b"private", b"private"]
        assert not replays["cut off"].exists()
    assert all(f"Kept {folder.name}" in caplog.text for folder in old)
    assert str(settings.data_dir) not in caplog.text


def test_the_server_starts_before_anything_was_counted(settings, tmp_path):
    settings.data_dir = tmp_path / "empty"
    with TestClient(create_app(settings)) as client:
        assert client.get("/api/v1/health").status_code == 200


def test_the_server_starts_when_a_video_cannot_be_deleted(settings, replays, monkeypatch, caplog):
    monkeypatch.setattr(shutil, "rmtree", lambda path, ignore_errors: None)  # for example a read-only folder in Docker
    with TestClient(create_app(settings)) as client:
        assert client.get("/api/v1/health").status_code == 200
    assert caplog.text.count("Could not delete") == 2
    assert str(settings.data_dir) not in caplog.text
