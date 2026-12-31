"""The API image holds only the files that its Dockerfile copies. These tests run the API from such a copy (TA-71)."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CALLS = """
import json, sys
from pathlib import Path
from fastapi.testclient import TestClient
import backend
from backend.app.main import create_app
assert Path(backend.__path__[0]).parent == Path.cwd(), "the API must come from the copied files"
with TestClient(create_app(), raise_server_exceptions=False) as client:
    print(json.dumps({path: [r.status_code, r.json()] for path in sys.argv[1:] for r in [client.get(path)]}))
"""


@pytest.fixture(scope="module")
def answers(tmp_path_factory):
    app = tmp_path_factory.mktemp("image")
    copied = []
    for line in (ROOT / "infrastructure/api.Dockerfile").read_text(encoding="utf-8").splitlines():
        words = line.split()
        if not words or words[0] != "COPY":
            continue
        *sources, target = words[1:]
        for source in sources:
            path = ROOT / source
            if path.is_dir():
                shutil.copytree(path, app / target, ignore=shutil.ignore_patterns("__pycache__"))
            else:
                shutil.copy(path, app / target)
            copied.append(source)
    assert "backend" in copied

    settings = {name: value for name, value in os.environ.items() if not name.startswith("TT_")}
    settings |= {
        "PYTHONPATH": str(app),
        "TT_ARTIFACTS_DIR": str(ROOT / "artifacts"),  # docker compose adds this folder when the image starts
        "TT_DATABASE_PATH": str(app / "state/app.sqlite3"),
    }
    paths = ["/api/v1/health", "/api/v1/video/clips", "/api/v1/video/accuracy", "/api/v1/forecasts/options"]
    run = subprocess.run(
        [sys.executable, "-c", CALLS, *paths],
        cwd=app,
        env=settings,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert run.returncode == 0, run.stderr[-2000:]
    return json.loads(run.stdout.splitlines()[-1])


def test_the_api_starts_from_the_copied_files(answers):
    assert answers["/api/v1/health"][0] == 200


def test_forecast_options_include_the_copied_station_metadata(answers):
    status, body = answers["/api/v1/forecasts/options"]
    assert status == 200, body
    assert body["source_id"] == "pems-bay"
    assert body["workspace"] == "bay-area"
    assert len(body["sensors"]) == 11
    assert body["sensors"][0]["location_id"] == "401129"


def test_the_cctv_page_can_list_the_clip_and_the_model_versions(answers):
    status, body = answers["/api/v1/video/clips"]
    assert status == 200, body
    assert [clip["clip_id"] for clip in body["clips"]] == ["pettah-a"]
    assert [version["id"] for version in body["versions"]] == ["finetuned", "tuned", "default"]


def test_the_cctv_page_can_show_the_saved_test_results(answers):
    status, body = answers["/api/v1/video/accuracy"]
    assert status == 200, body
    assert body["experiment"] == "RQ3"
    assert body["model_id"] == "rf-detr-nano-pettah-A"
