"""JobStatus as a Python model. The shape comes from contracts/JobStatus.schema.json."""

from typing import Any, Literal

from pydantic import AwareDatetime, BaseModel, Field

JobType = Literal["simulation", "video_analysis"]
JobLabel = Literal["simulated", "observed", "synthetic", "ml_estimate"]
JobState = Literal["queued", "running", "succeeded", "failed", "canceled"]


class JobError(BaseModel):
    code: str = Field(min_length=1)
    message: str = Field(min_length=1)
    details: dict[str, Any]


class JobStatus(BaseModel):
    schema_version: Literal["1.0"] = "1.0"
    label: JobLabel
    job_id: str
    type: JobType
    state: JobState
    progress: float = Field(ge=0, le=1)
    error: JobError | None
    result_ref: str | None
    created_utc: AwareDatetime
    started_utc: AwareDatetime | None
    finished_utc: AwareDatetime | None
