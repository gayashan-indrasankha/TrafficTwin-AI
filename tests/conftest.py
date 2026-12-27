"""Shared test setup: the SUMO skip rule, and an empty database and artifact folders for each backend test."""

import importlib.util
import os
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.main import create_app
from backend.app.settings import Settings


def find_sumo() -> str | None:
    """Path of the SUMO program: the one in the eclipse-sumo package, else the one on PATH, else None."""
    package = importlib.util.find_spec("sumo")
    for folder in (package and package.submodule_search_locations) or []:
        program = Path(folder) / "bin" / ("sumo.exe" if os.name == "nt" else "sumo")
        if program.is_file():
            return str(program)
    return shutil.which("sumo")


def pytest_runtest_setup(item):
    if item.get_closest_marker("sumo") and find_sumo() is None:
        pytest.skip("SUMO is not installed")


@pytest.fixture
def sumo_program():
    return find_sumo()


@pytest.fixture
def settings(tmp_path):
    # _env_file=None keeps a member's own .env from changing the results.
    return Settings(
        _env_file=None,
        artifacts_dir=tmp_path / "artifacts",
        manifests_dir=tmp_path / "manifests",
        database_path=tmp_path / "state" / "app.sqlite3",
    )


@pytest.fixture
def client(settings):
    # raise_server_exceptions=False: see the 500 response a user would see, not the Python error.
    with TestClient(create_app(settings), raise_server_exceptions=False) as test_client:
        yield test_client
