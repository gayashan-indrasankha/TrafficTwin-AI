"""GET /jobs/{job_id}: the state of a background job. Owner: Gayashan."""

from fastapi import APIRouter

from backend.app.dependencies import JobRunnerDep
from backend.app.errors import ApiError
from backend.app.jobs.models import JobStatus

router = APIRouter(tags=["jobs"])


@router.get("/jobs/{job_id}")
def get_job(job_id: str, runner: JobRunnerDep) -> JobStatus:
    job = runner.store.get(job_id)
    if job is None:
        raise ApiError(404, "job_not_found", "No job has this ID.", {"job_id": job_id})
    return job
