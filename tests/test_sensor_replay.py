"""TT-044 route coverage using fabricated records only."""

import json
from datetime import datetime

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from backend.app.services import flow_forecasts
from backend.app.services.contracts import contract_problems
from backend.app.services.sensor_observations import utc_stamp
from ingestion.sensors.grid import STEP
from ingestion.sensors.sources import FLOW, PACIFIC, SR87
from ml.forecast_flow.train import design
from ml.forecast_speed.features import LOOKBACK_STEPS

ORIGIN = datetime.fromisoformat("2019-11-01T07:00:00Z")
STATION = SR87[0]


@pytest.fixture
def prepared(settings, tmp_path):
    settings.data_dir = tmp_path / "external"
    path = settings.data_dir / "sensors" / f"{FLOW.version}.parquet"
    path.parent.mkdir(parents=True)
    settings.manifests_dir.mkdir()
    (settings.manifests_dir / "largest.json").write_text(json.dumps({
        "dataset_id": FLOW.version,
        "source_url": "https://example.com",
        "licence": "CC0",
        "period": {"start_utc": utc_stamp(FLOW.start), "end_utc": utc_stamp(FLOW.end)},
        "splits": {"test": f"{utc_stamp(ORIGIN)}/{utc_stamp(FLOW.end)}"},
    }), encoding="utf-8")
    return path


def write_rows(path, samples):
    rows = [
        FLOW.observation(STATION, timestamp, value, flag, "observed") for timestamp, value, flag in samples
    ]
    pq.write_table(pa.Table.from_pylist(rows), path)


def test_observations_keep_missing_and_suspect_zero_separate(client, prepared):
    write_rows(prepared, [(ORIGIN, 0.0, "suspect"), (ORIGIN + STEP, None, "missing"), (ORIGIN + 2 * STEP, 21.0, "valid")])
    params = {"workspace": "bay-area", "location_id": STATION, "metric": "flow",
              "start_utc": utc_stamp(ORIGIN), "end_utc": utc_stamp(ORIGIN + 2 * STEP)}
    response = client.get("/api/v1/observations", params=params)
    assert response.status_code == 200, response.text
    rows = response.json()["observations"]
    assert [(row["value"], row["quality_flag"]) for row in rows] == [(0, "suspect"), (None, "missing")]
    assert all(not contract_problems("Observation", row) for row in rows)
    assert client.get("/api/v1/observations", params={**params, "workspace": "porto"}).status_code == 422
    assert client.get("/api/v1/observations", params={**params, "end_utc": utc_stamp(ORIGIN + 4 * STEP)}).status_code == 503


def test_replay_never_uses_observations_after_origin(client, prepared, monkeypatch):
    samples = [(ORIGIN - k * STEP, float(40 - k), "valid") for k in range(LOOKBACK_STEPS, -1, -1)]
    write_rows(prepared, [*samples, (ORIGIN + STEP, 999.0, "valid")])
    calls = []

    def predict(settings, history, index, origin):
        calls.append(history.tolist())
        assert index == 0
        assert origin == ORIGIN
        return [15.0, 30.0, 60.0]

    monkeypatch.setattr(flow_forecasts, "predict", predict)
    assert client.get("/api/v1/forecasts/options", params={"metric": "flow"}).json()["source_id"] == FLOW.name
    body = {
        "schema_version": "1.0", "label": "forecast_replay", "source_id": FLOW.name,
        "location_id": STATION, "metric": "flow", "origin_utc": utc_stamp(ORIGIN), "horizons_min": [15, 30, 60],
    }
    response = client.post("/api/v1/forecasts", json=body)
    assert response.status_code == 200, response.text
    payload = response.json()
    assert not contract_problems("ForecastResult", payload)
    assert calls == [[value for _, value, _ in samples]]
    assert payload["history"][-1] == {"timestamp_utc": utc_stamp(ORIGIN), "value": 40}
    assert client.post("/api/v1/forecasts", json={**body, "origin_utc": utc_stamp(ORIGIN - STEP)}).status_code == 422
    assert len(calls) == 1


@pytest.mark.parametrize("horizon", [3, 6, 12])
def test_replay_features_match_the_frozen_training_design(horizon):
    n = LOOKBACK_STEPS + 1 + horizon
    times = [(ORIGIN + (i - LOOKBACK_STEPS) * STEP).astimezone(PACIFIC) for i in range(n)]
    samples = np.arange(n * 2, dtype=float).reshape(n, 2)
    features, valid = design(times, samples, horizon)
    assert valid[-1, 1]
    point = flow_forecasts.origin_features(samples[:LOOKBACK_STEPS + 1, 1], 1, ORIGIN + horizon * STEP)
    np.testing.assert_array_equal(point[0], features[-1, 1])
