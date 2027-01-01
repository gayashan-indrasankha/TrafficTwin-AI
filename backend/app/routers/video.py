"""Vehicle counting on approved clips. Owner: Gayashan (TT-054)."""

import threading
from collections.abc import AsyncIterator
from typing import Any

import anyio
from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, ConfigDict
from starlette.concurrency import run_in_threadpool

from backend.app.dependencies import ArtifactsDep, DatabaseDep, JobRunnerDep, SettingsDep
from backend.app.errors import ApiError
from backend.app.jobs.models import JobStatus
from backend.app.jobs.runner import JobContext
from backend.app.services import video

router = APIRouter(tags=["video"])
# Held while a start checks that the detector is free and takes it. Counting and playing use the same lock, so two
# starts at the same moment can never both find it free.
_starting = threading.Lock()


class AnalysisRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    clip_id: str
    version: video.VersionId


@router.get("/video/clips")
def list_clips(settings: SettingsDep) -> dict[str, Any]:
    """The approved clips, the model versions and what this computer can do."""
    service = video.VideoService(settings.data_dir)
    clips = []
    for clip_id, config in video.approved_clips().items():
        start_s, end_s = config["sections"][video.SECTION]
        section = {"start_s": start_s, "end_s": end_s}
        clips.append({"clip_id": clip_id, "available": service.has_clip(clip_id), "section": section})
    return {
        "workspace": "team-cctv",
        "clips": clips,
        "versions": [{"id": key, "name": v.name, "description": v.description} for key, v in video.VERSIONS.items()],
        "can_count": not video.missing_programs(),
        "upload_limits": {"max_mb": video.MAX_UPLOAD_BYTES // 1_000_000, "max_minutes": video.MAX_CLIP_S // 60},
    }


@router.post("/video/clips", status_code=201)
async def upload_clip(request: Request, settings: SettingsDep) -> dict[str, str]:
    """The body is the MP4 file itself. Only a clip from the approved list is kept."""
    length = request.headers.get("content-length", "")
    announced = int(length) if length.isdecimal() else 0
    content_type = request.headers.get("content-type", "")
    clip_id = await video.VideoService(settings.data_dir).save_upload(content_type, announced, request.stream())
    return {"clip_id": clip_id}


def _reserve_live_slot(runner: JobRunnerDep) -> bool:
    with _starting:
        return not runner.store.has_unfinished("video_analysis") and video.live_slot.acquire(blocking=False)


def _refuse_when_busy(runner: JobRunnerDep) -> None:
    if runner.store.has_unfinished("video_analysis") or video.live_slot.locked():
        raise ApiError(409, "counting_busy", "Another clip is being counted. Wait until it is finished.")


@router.post("/video/live", response_class=StreamingResponse)
def play_with_detection(
    body: AnalysisRequest, request: Request, runner: JobRunnerDep, settings: SettingsDep
) -> StreamingResponse:
    """Play the approved recording and detect while it plays. The stream format is described at `video.pack`."""
    if body.clip_id not in video.approved_clips():
        raise ApiError(422, "unsupported_domain", "Choose a clip from the approved list.")
    service = video.VideoService(settings.data_dir)
    service.check_ready(body.clip_id, body.version)
    _refuse_when_busy(runner)  # an early answer. A count can still start before the stream, so `play` checks again.

    async def stream() -> AsyncIterator[bytes]:
        messages = service.play(body.clip_id, body.version, lambda: _reserve_live_slot(runner))
        try:
            while not await request.is_disconnected():
                data = await run_in_threadpool(next, messages, None)
                if data is None:
                    return
                yield data
        finally:
            # Also when the user closes the page: the detector must stop and become free again.
            with anyio.CancelScope(shield=True):
                await run_in_threadpool(messages.close)

    # The pictures can show faces and number plates, so a browser or proxy must not keep a copy.
    headers = {"Cache-Control": "no-store", "X-Data-Label": "ml_estimate"}
    return StreamingResponse(stream(), media_type="application/octet-stream", headers=headers)


@router.post("/video/analyses", status_code=202)
def start_video_analysis(
    request: AnalysisRequest, runner: JobRunnerDep, database: DatabaseDep, settings: SettingsDep
) -> JobStatus:
    if request.clip_id not in video.approved_clips():
        raise ApiError(422, "unsupported_domain", "Choose a clip from the approved list.")
    service = video.VideoService(settings.data_dir)
    service.check_ready(request.clip_id, request.version)

    def work(job: JobContext) -> str:
        result = service.count(request.clip_id, request.version, job)
        database.save_run(result["analysis_id"], job.job_id, request.model_dump(), result)
        return result["analysis_id"]

    with _starting:
        _refuse_when_busy(runner)
        return runner.submit("video_analysis", "ml_estimate", work)


@router.get("/video/analyses")
def list_video_analyses(database: DatabaseDep) -> dict[str, Any]:
    """All finished analyses as VideoAnalysis, newest first."""
    return {"workspace": "team-cctv", "analyses": database.list_run_results("video_analysis")}


def _analysis(database: DatabaseDep, analysis_id: str) -> dict[str, Any]:
    result = database.get_run_result(analysis_id)
    if result is None or result.get("analysis_id") != analysis_id:
        raise ApiError(404, "analysis_not_found", "No video analysis has this ID.")
    return result


@router.get("/video/analyses/{analysis_id}")
def get_video_analysis(analysis_id: str, database: DatabaseDep) -> dict[str, Any]:
    return _analysis(database, analysis_id)


@router.get("/video/analyses/{analysis_id}/replay", response_class=FileResponse)
def get_replay(analysis_id: str, database: DatabaseDep, settings: SettingsDep) -> FileResponse:
    """The video with boxes and lines. FileResponse answers range requests, so the user can jump in the video."""
    _analysis(database, analysis_id)
    path = video.VideoService(settings.data_dir).replay(analysis_id)
    # The replay can show faces and number plates, so a browser or proxy must not keep a copy.
    return FileResponse(path, media_type="video/mp4", headers={"Cache-Control": "no-store"})


@router.get("/video/analyses/{analysis_id}/accuracy")
def get_accuracy(analysis_id: str, database: DatabaseDep, settings: SettingsDep) -> dict[str, Any]:
    """This run against the manual count of the same section."""
    _analysis(database, analysis_id)
    return video.VideoService(settings.data_dir).accuracy(analysis_id)


@router.get("/video/accuracy")
def get_final_accuracy(artifacts: ArtifactsDep) -> dict[str, Any]:
    """The saved EvaluationArtifact of the single final test, with all model versions. It is never run again here."""
    model_id = video.read_config("finetuned")["model"]["model_id"]
    for evaluation in artifacts.evaluations():
        if evaluation["experiment"] == "RQ3" and evaluation["model_id"] == model_id:
            return evaluation
    raise ApiError(404, "accuracy_not_found", "The saved test results are not on this computer.")
