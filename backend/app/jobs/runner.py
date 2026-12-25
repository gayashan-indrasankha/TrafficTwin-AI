"""Runs long work, such as SUMO or video counting, in the background. At most two jobs run at once."""

import logging
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any

from backend.app.jobs.models import JobError, JobLabel, JobStatus, JobType
from backend.app.jobs.store import JobStore

MAX_CONCURRENT_JOBS = 2
logger = logging.getLogger(__name__)


class JobFailed(Exception):
    """Raise this inside a job when it fails for a reason the user should read."""

    def __init__(self, code: str, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.error = JobError(code=code, message=message, details=details or {})


@dataclass(frozen=True)
class JobContext:
    """What a job function receives: its own ID and a way to report progress from 0 to 1."""

    job_id: str
    report_progress: Callable[[float], None]


# A job function does the work and returns a reference to its result, such as a run ID.
JobFunction = Callable[[JobContext], str]


class JobRunner:
    def __init__(self, store: JobStore) -> None:
        self.store = store
        self._pool = ThreadPoolExecutor(max_workers=MAX_CONCURRENT_JOBS, thread_name_prefix="job")

    def submit(self, job_type: JobType, label: JobLabel, work: JobFunction) -> JobStatus:
        """Save the job as queued and return at once. A free worker thread picks it up."""
        job = self.store.create(job_type, label)
        self._pool.submit(self._run, job.job_id, work)
        return job

    def stop(self) -> None:
        """Drop waiting jobs and let running ones finish. The next start marks dropped jobs as failed."""
        self._pool.shutdown(wait=True, cancel_futures=True)

    def _run(self, job_id: str, work: JobFunction) -> None:
        try:
            self.store.mark_running(job_id)
            try:
                result_ref = work(JobContext(job_id, lambda progress: self.store.set_progress(job_id, progress)))
                if not result_ref:
                    raise ValueError("A job must return a result reference")
            except JobFailed as failure:
                self.store.mark_failed(job_id, failure.error)
            except Exception:
                # The log keeps the cause. The user must not see file paths or code.
                logger.exception("Job %s failed", job_id)
                message = "The job stopped because of an unexpected error."
                self.store.mark_failed(job_id, JobError(code="internal_error", message=message, details={}))
            else:
                self.store.mark_succeeded(job_id, result_ref)
        except Exception:
            # Without this, an error while saving the state would disappear silently in the thread.
            logger.exception("Could not save the state of job %s", job_id)
