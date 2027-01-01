"""Read-only TT-043 evidence through the TT-044 API."""

import json
import shutil

import pytest

from backend.app.services.contracts import contract_problems
from backend.app.settings import REPO_ROOT

URL = "/api/v1/calibrations/sr87-hourly-2019"


@pytest.fixture
def saved(settings):
    directory = settings.artifacts_dir / "calibration"
    directory.mkdir(parents=True)
    for name in ("calibration-result.json", "holdout-analysis.json"):
        shutil.copyfile(REPO_ROOT / "artifacts" / "calibration" / name, directory / name)
    return directory


def test_calibration_api_exposes_saved_contract_and_lane_mismatch_evidence(client, saved):
    response = client.get(URL)
    assert response.status_code == 200
    assert not contract_problems("CalibrationResult", response.json())
    assert response.json() == json.loads((saved / "calibration-result.json").read_text(encoding="utf-8"))
    evidence = client.get(f"{URL}/evidence")
    assert evidence.status_code == 200
    payload = evidence.json()
    assert payload["temporal_n"] == 200
    assert len(payload["sites"]) == 11
    assert {site["edge_id"] for site in payload["sites"]} == {site["edge_id"] for site in response.json()["mapping"]}
    assert all(37.26 < site["latitude"] < 37.32 and -121.89 < site["longitude"] < -121.85 for site in payload["sites"])
    mismatch = payload["lane_mismatch"]
    assert mismatch["sensor_ids"] == ["400178", "404452"]
    assert mismatch["n"] == 40
    assert mismatch["count_mae"] == pytest.approx({"uncalibrated": 807.55, "calibrated": 1161.13333})


def test_calibration_routes_fail_clearly_for_unknown_id_or_missing_evidence(client, saved):
    assert client.get("/api/v1/calibrations/unknown").status_code == 404
    (saved / "holdout-analysis.json").write_text("{}", encoding="utf-8")
    response = client.get(f"{URL}/evidence")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "calibration_unavailable"
    assert str(saved) not in response.text
