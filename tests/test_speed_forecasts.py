"""Synthetic API inputs and tiny local models; no real-data evaluation.

Observation labels below exercise the production observed-data schema only.
All values and weights in this test are made up.
"""

import json
import pickle
from importlib.metadata import version

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator

from backend.app.main import create_app
from backend.app.services import speed_forecasts
from backend.app.services.contracts import contract_problems
from backend.app.settings import REPO_ROOT
from ingestion.sensors.grid import STEP
from ingestion.sensors.run import SCHEMA
from ingestion.sensors.sources import SPEED, SR87
from ml.forecast_speed.features import FEATURE_NAMES, build_features
from ml.forecast_speed.package import feature_schema
from ml.forecast_speed.train import estimators
from ml.forecast_speed.validation import checksum


@pytest.fixture(params=["70-15-15", "70-10-20"])
def replay(settings, tmp_path, request):
    scheme = settings.speed_forecast_scheme = request.param
    settings.data_dir = tmp_path / "external"
    settings.data_dir.mkdir()
    settings.manifests_dir.mkdir()
    folder = settings.artifacts_dir / "forecast_speed" / scheme / "tt033"
    folder.mkdir(parents=True)
    data = settings.data_dir / "forecast_speed/pems-bay-corridor-step1.parquet"
    data.parent.mkdir()
    times = [SPEED.start + i * STEP for i in range(30)]
    speeds = np.array([[20 + i + j for j in range(len(SR87))] for i in range(30)], dtype=float)
    rows = [
        SPEED.observation(s, t, speeds[i, j], "valid", "observed")
        for i, t in enumerate(times)
        for j, s in enumerate(SR87)
    ]
    pq.write_table(pa.Table.from_pylist(rows, schema=SCHEMA), data)
    dataset = {
        "dataset_id": "synthetic-api-fixture",
        "source_url": "https://example.com/synthetic",
        "licence": "CC0-1.0",
        "checksum": checksum(data),
        "splits": {
            "70-15-15.test": f"{times[18].isoformat()}/{(times[-1] + STEP).isoformat()}",
            "70-10-20.test": f"{times[16].isoformat()}/{(times[-1] + STEP).isoformat()}",
        },
        "period": {
            "start_utc": times[0].isoformat().replace("+00:00", "Z"),
            "end_utc": (times[-1] + STEP).isoformat().replace("+00:00", "Z"),
        },
    }
    dataset_path = settings.manifests_dir / "pems-bay-corridor.json"
    dataset_path.write_text(json.dumps(dataset))
    manifest = {
        "scheme": scheme,
        "dataset_id": dataset["dataset_id"],
        "model_version": "synthetic-test-v1",
        "supported_sensors": list(SR87),
        "feature_schema": feature_schema(),
        "packages": {name: version(name) for name in ("numpy", "scikit-learn", "pyarrow")},
        "models": [],
        "primary_models": {},
    }
    features = build_features(times, speeds, scheme=scheme, label="synthetic")
    X = np.array(
        [[features[name][i].as_py() for name in FEATURE_NAMES] for i in range(12 * len(SR87), features.num_rows)]
    )
    expected = []
    for h in (15, 30, 60):
        model = estimators()["rf"].set_params(n_estimators=2, min_samples_leaf=1, max_samples=None)
        model.fit(X, X[:, 0] + h)
        path = settings.data_dir / f"model-{h}.pkl"
        path.write_bytes(pickle.dumps(model))
        model_id = f"synthetic-{h}"
        manifest["models"].append(
            {
                "model_id": model_id,
                "family": "rf",
                "horizon_min": h,
                "relative_path": path.name,
                "checksum": checksum(path),
                "params": model.get_params(),
            }
        )
        manifest["primary_models"][str(h)] = model_id
        origin_row = 20 * len(SR87)
        expected.append(float(model.predict([[features[name][origin_row].as_py() for name in FEATURE_NAMES]])[0]))
    manifest_path = folder / "model_manifest.json"
    manifest_path.write_text(json.dumps(manifest))
    body = {
        "schema_version": "1.0",
        "label": "forecast_replay",
        "source_id": SPEED.name,
        "location_id": SR87[0],
        "metric": "speed",
        "origin_utc": times[20].isoformat().replace("+00:00", "Z"),
        "horizons_min": [15, 30, 60],
    }
    with TestClient(create_app(settings)) as client:
        yield client, body, expected, data, dataset_path, manifest_path


def test_replays_three_real_estimators_with_shared_origin_features(replay):
    client, body, expected, *_ = replay
    response = client.post("/api/v1/forecasts", json=body)
    assert response.status_code == 200, response.text
    result = response.json()
    assert not contract_problems("ForecastResult", result)
    assert result["values"] == expected
    assert result["model_id"] == "synthetic-15+synthetic-30+synthetic-60"
    assert result["model_version"] == "synthetic-test-v1"
    assert len(result["history"]) == 13
    assert result["history"][0]["value"] == 28
    assert result["history"][-1] == {"timestamp_utc": body["origin_utc"], "value": 40}
    assert all(row["timestamp_utc"] <= body["origin_utc"] for row in result["history"])


def test_speed_api_request_and_response_against_independent_contract_validators(replay):
    client, body, *_ = replay
    response = client.post("/api/v1/forecasts", json=body)
    assert response.status_code == 200
    for name, document in (("ForecastRequest", body), ("ForecastResult", response.json())):
        schema = json.loads((REPO_ROOT / "contracts" / f"{name}.schema.json").read_text(encoding="utf-8"))
        Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER).validate(document)


def test_page_options_match_the_configured_split_and_supported_sensors(replay):
    client, _, _, _, dataset_path, manifest_path = replay
    response = client.get("/api/v1/forecasts/options")
    assert response.status_code == 200, response.text
    result = response.json()
    model = json.loads(manifest_path.read_text())
    dataset = json.loads(dataset_path.read_text())
    assert result["scheme"] == model["scheme"]
    assert {s["location_id"] for s in result["sensors"]} == set(model["supported_sensors"])
    assert result["workspace"] == "bay-area"
    assert result["source_id"] == SPEED.name
    start, end = map(speed_forecasts.datetime.fromisoformat, dataset["splits"][f"{model['scheme']}.test"].split("/"))
    assert result["test_start_utc"] == start.isoformat().replace("+00:00", "Z")
    assert result["test_end_utc_exclusive"] == end.isoformat().replace("+00:00", "Z")
    assert all(37.263 <= s["latitude"] <= 37.311 and -121.888 <= s["longitude"] <= -121.853 for s in result["sensors"])


def test_future_readings_never_change_origin_predictions(replay):
    client, body, _, data, dataset_path, _ = replay
    before = client.post("/api/v1/forecasts", json=body).json()
    rows = pq.read_table(data).to_pylist()
    for row in rows:
        if row["timestamp_utc"] > body["origin_utc"]:
            row["value"] = 9999
    pq.write_table(pa.Table.from_pylist(rows, schema=SCHEMA), data)
    dataset = json.loads(dataset_path.read_text())
    dataset["checksum"] = checksum(data)
    dataset_path.write_text(json.dumps(dataset))
    assert client.post("/api/v1/forecasts", json=body).json() == before


@pytest.mark.parametrize(
    "field,value,status",
    [
        ("source_id", "porto", 422),
        ("location_id", "unknown", 422),
        ("origin_utc", "2017-01-01T09:41:00Z", 400),
        ("horizons_min", [15], 400),
        ("extra", 1, 400),
        ("label", "synthetic", 400),
        ("origin_utc", "2017-01-01T09:40:00", 400),
        ("origin_utc", "not-a-dateZ", 400),
        ("metric", "travel_time", 400),
    ],
)
def test_unsupported_and_invalid_requests(replay, field, value, status):
    client, body, *_ = replay
    body[field] = value
    assert client.post("/api/v1/forecasts", json=body).status_code == status


def test_missing_history_is_not_imputed(replay):
    client, body, _, data, dataset_path, _ = replay
    rows = pq.read_table(data).to_pylist()
    for row in rows:
        if row["timestamp_utc"] == body["origin_utc"] and row["location_id"] == body["location_id"]:
            row.update(value=None, quality_flag="missing")
    pq.write_table(pa.Table.from_pylist(rows, schema=SCHEMA), data)
    dataset = json.loads(dataset_path.read_text())
    dataset["checksum"] = checksum(data)
    dataset_path.write_text(json.dumps(dataset))
    response = client.post("/api/v1/forecasts", json=body)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "history_unavailable"


def test_binary_tampering_is_refused_without_path_disclosure(replay):
    client, body, _, data, _, _ = replay
    (data.parents[1] / "model-30.pkl").write_bytes(b"corrupt synthetic model")
    response = client.post("/api/v1/forecasts", json=body)
    assert response.status_code == 503
    assert "external" not in response.text


def test_flow_remains_unbuilt_and_unconfigured_speed_is_clear(client):
    body = {
        "schema_version": "1.0",
        "label": "forecast_replay",
        "source_id": SPEED.name,
        "location_id": SR87[0],
        "metric": "speed",
        "origin_utc": "2017-06-05T12:00:00Z",
        "horizons_min": [15, 30, 60],
    }
    assert client.post("/api/v1/forecasts", json=body).status_code == 503
    body["metric"] = "flow"
    assert client.post("/api/v1/forecasts", json=body).status_code == 501
    assert client.post("/api/v1/forecasts").status_code == 400


@pytest.mark.parametrize("edge", ["start", "last_slot"])
def test_test_window_accepts_start_and_last_origin(replay, edge):
    client, body, _, _, dataset_path, manifest_path = replay
    dataset = json.loads(dataset_path.read_text())
    scheme = json.loads(manifest_path.read_text())["scheme"]
    start, end = map(speed_forecasts.datetime.fromisoformat, dataset["splits"][f"{scheme}.test"].split("/"))
    origin = start if edge == "start" else end - STEP
    body["origin_utc"] = origin.isoformat().replace("+00:00", "Z")
    response = client.post("/api/v1/forecasts", json=body)
    assert response.status_code == 200, response.text
    assert response.json()["history"][-1]["timestamp_utc"] == body["origin_utc"]


@pytest.mark.parametrize("edge", ["train", "before_start", "end", "after_end"])
def test_outside_test_window_rejected_before_data_or_model_access(replay, monkeypatch, edge):
    client, body, _, _, dataset_path, manifest_path = replay
    dataset = json.loads(dataset_path.read_text())
    scheme = json.loads(manifest_path.read_text())["scheme"]
    window = dataset["splits"][f"{scheme}.test"]
    start, end = map(speed_forecasts.datetime.fromisoformat, window.split("/"))
    origin = {"train": SPEED.start, "before_start": start - STEP, "end": end, "after_end": end + STEP}[edge]
    body["origin_utc"] = origin.isoformat().replace("+00:00", "Z")

    def forbidden(*args, **kwargs):
        pytest.fail("Out-of-test requests must not read observations or load models")

    for name in ("checksum", "read_training", "load_model"):
        monkeypatch.setattr(speed_forecasts, name, forbidden)
    response = client.post("/api/v1/forecasts", json=body)
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "unsupported_domain"
    assert error["details"] == {"split": f"{scheme}.test", "test_window_utc": window}


def test_each_scheme_uses_its_own_test_start(replay):
    client, body, _, _, _, manifest_path = replay
    # This synthetic slot is test in 70-10-20 but validation in 70-15-15.
    body["origin_utc"] = (SPEED.start + 17 * STEP).isoformat().replace("+00:00", "Z")
    scheme = json.loads(manifest_path.read_text())["scheme"]
    response = client.post("/api/v1/forecasts", json=body)
    assert response.status_code == (200 if scheme == "70-10-20" else 422)


@pytest.mark.parametrize(
    "window", [None, "not-a-window", "2017-01-01/2017-01-02", "2017-01-02T00:00:00Z/2017-01-01T00:00:00Z"]
)
def test_invalid_test_metadata_fails_closed(replay, window):
    client, body, _, _, dataset_path, manifest_path = replay
    dataset = json.loads(dataset_path.read_text())
    scheme = json.loads(manifest_path.read_text())["scheme"]
    if window is None:
        del dataset["splits"][f"{scheme}.test"]
    else:
        dataset["splits"][f"{scheme}.test"] = window
    dataset_path.write_text(json.dumps(dataset))
    response = client.post("/api/v1/forecasts", json=body)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "speed_data_unavailable"
