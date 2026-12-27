"""Synthetic API checks for Porto aggregate and frozen-model routes."""

import hashlib
import json
import math
import pickle

import numpy as np
import pytest
from jsonschema import Draft202012Validator
from sklearn.dummy import DummyRegressor

from backend.app.routers import gps
from ml.gps_travel_time.train import FEATURE_NAMES


def checksum(path):
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def test_supported_cells_exclude_lisbon():
    cells = gps._supported()
    assert cells
    assert all(gps._cell_centre(cell)[1] >= 41 for cell in cells)
    assert "porto-g01--915-3870" not in cells


def test_gps_routes_with_synthetic_files(client, settings, tmp_path, monkeypatch):
    cell_a, cell_b = "porto-g01--861-4114", "porto-g01--860-4115"
    data_dir = tmp_path / "external"
    aggregate = data_dir / "porto" / "aggregates.jsonl"
    aggregate.parent.mkdir(parents=True)
    row = {"schema_version": "1.0", "label": "observed", "workspace": "porto", "cell_id": cell_a, "timestamp_utc": "2013-07-01T13:00:00Z", "interval_s": 3600, "mean_speed_kmh": 20.0, "count": 5}
    aggregate.write_text(json.dumps(row) + "\n", encoding="utf-8")
    model = data_dir / "porto" / "model.pkl"
    estimator = DummyRegressor(strategy="constant", constant=math.log1p(120))
    estimator.fit(np.zeros((1, len(FEATURE_NAMES))), [math.log1p(120)])
    model.write_bytes(pickle.dumps({"model_id": "synthetic-model", "feature_names": FEATURE_NAMES, "target_transform": "log1p", "estimator": estimator}))
    support_manifest = tmp_path / "support.json"
    support_manifest.write_text(json.dumps({"supported_cells": [cell_a, cell_b]}), encoding="utf-8")
    aggregate_manifest = tmp_path / "aggregates.json"
    aggregate_manifest.write_text(json.dumps({"checksum": checksum(aggregate)}), encoding="utf-8")
    model_manifest = tmp_path / "model.json"
    model_manifest.write_text(json.dumps({"checksum": checksum(model), "file_relative_to_TT_DATA_DIR": "porto/model.pkl", "model_id": "synthetic-model", "model_version": "synthetic-v1"}), encoding="utf-8")
    monkeypatch.setattr(gps, "SUPPORT_MANIFEST", support_manifest)
    monkeypatch.setattr(gps, "AGGREGATES_MANIFEST", aggregate_manifest)
    monkeypatch.setattr(gps, "MODEL_MANIFEST", model_manifest)
    monkeypatch.setattr(gps, "AGGREGATES_FILE", "porto/aggregates.jsonl")
    settings.data_dir = data_dir
    response = client.get("/api/v1/gps/aggregates", params={"hour_utc": "2013-07-01T13:00:00Z"})
    assert response.status_code == 200
    assert response.json()["aggregates"] == [row]
    short_hour = client.get("/api/v1/gps/aggregates", params={"hour_utc": "2013-07-01T13:00Z"})
    assert short_hour.status_code == 200
    assert short_hour.json()["aggregates"] == [row]
    request = {"origin_cell": cell_a, "destination_cell": cell_b, "departure_utc": "2013-08-24T13:00:00Z"}
    prediction = client.post("/api/v1/gps/predictions", json=request)
    assert prediction.status_code == 200
    assert prediction.json()["travel_time_s"] == pytest.approx(120)
    schema = json.loads((gps.ROOT / "contracts/TravelTimePrediction.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER).validate(prediction.json())
    assert client.post("/api/v1/gps/predictions", json={**request, "origin_cell": "porto-g01--915-3870"}).status_code == 422
    assert client.post("/api/v1/gps/predictions", json={**request, "departure_utc": "2026-12-27T13:00:00Z"}).status_code == 422
    assert client.get("/api/v1/gps/aggregates", params={"hour_utc": "2013-07-01T13:30:00Z"}).status_code == 400
    model.write_bytes(b"corrupt")
    assert client.post("/api/v1/gps/predictions", json=request).status_code == 503
