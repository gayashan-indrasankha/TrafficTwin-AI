"""Shared objects that a route can ask for, for example: def my_route(runner: JobRunnerDep)."""

from typing import Annotated

from fastapi import Depends, Request

from backend.app.db import Database
from backend.app.jobs.runner import JobRunner
from backend.app.services.artifacts import ArtifactStore
from backend.app.settings import Settings


def _settings(request: Request) -> Settings:
    return request.app.state.settings


def _database(request: Request) -> Database:
    return request.app.state.database


def _job_runner(request: Request) -> JobRunner:
    return request.app.state.job_runner


def _artifacts(request: Request) -> ArtifactStore:
    return request.app.state.artifacts


SettingsDep = Annotated[Settings, Depends(_settings)]
DatabaseDep = Annotated[Database, Depends(_database)]
JobRunnerDep = Annotated[JobRunner, Depends(_job_runner)]
ArtifactsDep = Annotated[ArtifactStore, Depends(_artifacts)]
