"""Shared fixtures for the backend tests. Each test gets its own empty database and artifact folders."""

import pytest
from fastapi.testclient import TestClient

from backend.app.main import create_app
from backend.app.settings import Settings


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
