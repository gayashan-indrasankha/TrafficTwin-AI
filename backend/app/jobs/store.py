"""Saves job states in SQLite. Only the moves queued -> running -> succeeded or failed are allowed."""

import json
import sqlite3
from uuid import uuid4

from backend.app.db import Database, utc_now
from backend.app.jobs.models import JobError, JobLabel, JobStatus, JobType


class JobStore:
    def __init__(self, database: Database) -> None:
        self._database = database

    def create(self, job_type: JobType, label: JobLabel) -> JobStatus:
        if label == "ml_estimate" and job_type != "video_analysis":
            raise ValueError("Only video_analysis jobs can use the ml_estimate label")
        job_id = uuid4().hex
        with self._database.connect() as connection:
            connection.execute(
                "INSERT INTO jobs (job_id, type, label, state, progress, created_utc) VALUES (?, ?, ?, 'queued', 0, ?)",
                (job_id, job_type, label, utc_now()),
            )
        job = self.get(job_id)
        assert job is not None
        return job

    def get(self, job_id: str) -> JobStatus | None:
        with self._database.connect() as connection:
            row = connection.execute("SELECT * FROM jobs WHERE job_id = ?", (job_id,)).fetchone()
        return None if row is None else _to_job(row)

    def has_unfinished(self, job_type: JobType) -> bool:
        with self._database.connect() as connection:
            query = "SELECT 1 FROM jobs WHERE type = ? AND state IN ('queued', 'running') LIMIT 1"
            return connection.execute(query, (job_type,)).fetchone() is not None

    def failed_job_ids(self, job_type: JobType) -> list[str]:
        with self._database.connect() as connection:
            query = "SELECT job_id FROM jobs WHERE type = ? AND state = 'failed'"
            return [row["job_id"] for row in connection.execute(query, (job_type,))]

    def mark_running(self, job_id: str) -> None:
        self._change(job_id, "queued", "state = 'running', started_utc = ?", utc_now())

    def set_progress(self, job_id: str, progress: float) -> None:
        self._change(job_id, "running", "progress = ?", progress)

    def mark_succeeded(self, job_id: str, result_ref: str) -> None:
        if not result_ref:
            raise ValueError("A succeeded job needs a result reference")
        self._change(
            job_id, "running", "state = 'succeeded', progress = 1, result_ref = ?, finished_utc = ?", result_ref, utc_now()
        )

    def mark_failed(self, job_id: str, error: JobError) -> None:
        self._change(
            job_id, "running", "state = 'failed', error_json = ?, finished_utc = ?", error.model_dump_json(), utc_now()
        )

    def fail_interrupted_jobs(self) -> int:
        """Call at startup. Jobs left over from a stopped server can never finish, so say so."""
        error = JobError(code="interrupted", message="The server stopped before this job finished.", details={})
        with self._database.connect() as connection:
            return connection.execute(
                "UPDATE jobs SET state = 'failed', error_json = ?, finished_utc = ? WHERE state IN ('queued', 'running')",
                (error.model_dump_json(), utc_now()),
            ).rowcount

    def _change(self, job_id: str, from_state: str, assignments: str, *values: object) -> None:
        # "assignments" is always fixed text from this file. Values go in separately, so SQL injection is not possible.
        with self._database.connect() as connection:
            changed = connection.execute(
                f"UPDATE jobs SET {assignments} WHERE job_id = ? AND state = ?", (*values, job_id, from_state)
            ).rowcount
        if changed != 1:
            raise RuntimeError(f"Job {job_id} is not {from_state}")


def _to_job(row: sqlite3.Row) -> JobStatus:
    values = dict(row)
    error = values.pop("error_json")
    return JobStatus(**values, error=json.loads(error) if error else None)
