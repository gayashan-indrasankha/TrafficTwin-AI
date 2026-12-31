"""Builds the API. Start it with: python -m uvicorn backend.app.main:create_app --factory"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI

from backend.app.db import Database
from backend.app.errors import ERROR_RESPONSES, add_error_handlers
from backend.app.jobs.runner import JobRunner
from backend.app.jobs.store import JobStore
from backend.app.routers import calibration, evaluation, forecasts, gps, health, jobs, scenarios, sensors, video
from backend.app.services.artifacts import ArtifactStore
from backend.app.services.video import VideoService
from backend.app.settings import Settings
from backend.app.version import API_VERSION

MODULES = (health, jobs, scenarios, forecasts, sensors, calibration, video, gps, evaluation)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        # Runs once when the server starts, and after "yield" when it stops.
        database = Database(settings.database_path)
        database.create_tables()
        store = JobStore(database)
        store.fail_interrupted_jobs()
        VideoService(settings.data_dir).remove_unfinished(store.failed_job_ids("video_analysis"))
        app.state.settings = settings
        app.state.database = database
        app.state.job_runner = JobRunner(store)
        app.state.artifacts = ArtifactStore(settings.manifests_dir, settings.artifacts_dir)
        yield
        app.state.job_runner.stop()

    app = FastAPI(title="TrafficTwin AI API", version=API_VERSION, lifespan=lifespan)
    add_error_handlers(app)
    api = APIRouter(prefix="/api/v1", responses=ERROR_RESPONSES)
    for module in MODULES:
        api.include_router(module.router)
    app.include_router(api)
    return app
