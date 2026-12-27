"""Synthetic checks for the frozen one-time RQ6 test evaluator."""

import csv
import json
import math
import pickle
from datetime import UTC, datetime

import numpy as np
import pytest
from sklearn.dummy import DummyRegressor

from ml.gps_travel_time.baselines import Trip
from ml.gps_travel_time.test_evaluate import baseline_predictions, checksum, evaluate
from ml.gps_travel_time.train import FEATURE_NAMES


def test_baselines_fit_train_only_and_use_median():
    train = [
        Trip("a", datetime(2013, 7, 2, tzinfo=UTC), 1, 100, 1, 1),
        Trip("b", datetime(2013, 7, 3, tzinfo=UTC), 1, 300, 2, 1),
        Trip("c", datetime(2013, 7, 4, tzinfo=UTC), 1, 1000, 3, 1),
    ]
    test = [Trip("t", datetime(2013, 8, 24, tzinfo=UTC), 1, 9999, 1, 1)]
    first = baseline_predictions(train, test)
    test[0] = Trip("t", test[0].start, 1, 1, 1, 1)
    assert baseline_predictions(train, test) == first
    assert first["median_by_start_distance_range_baseline"] == [300]
    assert first["mean_by_start_distance_range_baseline"] == [1400 / 3]


def test_evaluate_once_writes_contract_and_rejects_rescore(tmp_path, monkeypatch):
    features = tmp_path / "features.csv"
    rows = [
        ("train", "2013-07-02T01:00:00Z", 100),
        ("validation", "2013-08-15T01:00:00Z", 200),
        ("test", "2013-08-24T01:00:00Z", 300),
    ]
    with features.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["label", "workspace", "trip_id", "start_utc", "origin_cell", "destination_cell", "hour_utc", "duration_s", "distance_km"])
        writer.writeheader()
        for trip_id, start, duration in rows:
            writer.writerow({"label": "observed", "workspace": "porto", "trip_id": trip_id, "start_utc": start, "origin_cell": "porto-g01--900-4100", "destination_cell": "porto-g01--899-4100", "hour_utc": 1, "duration_s": duration, "distance_km": 1})
    data_dir = tmp_path / "external"
    model = data_dir / "porto" / "models" / "tt063_model.pkl"
    model.parent.mkdir(parents=True)
    estimator = DummyRegressor(strategy="constant", constant=math.log1p(150))
    estimator.fit(np.zeros((1, len(FEATURE_NAMES))), [math.log1p(150)])
    model.write_bytes(pickle.dumps({"model_id": "synthetic_model", "estimator": estimator, "target_transform": "log1p", "feature_names": FEATURE_NAMES}))
    source = tmp_path / "source.json"
    source.write_text(json.dumps({"checksum": checksum(features)}), encoding="utf-8")
    manifest = tmp_path / "model.json"
    manifest.write_text(json.dumps({"source_checksum": checksum(features), "source_dataset_id": "synthetic-data", "training_rows": 1, "file_relative_to_TT_DATA_DIR": "porto/models/tt063_model.pkl", "checksum": checksum(model), "feature_schema": [{"name": name} for name in FEATURE_NAMES], "model_id": "synthetic_model", "model_version": "synthetic-v1", "target_transform": "log1p", "seed": 42, "split_manifest": "synthetic split"}), encoding="utf-8")
    monkeypatch.setenv("TT_DATA_DIR", str(data_dir))
    artifact_path, run_path = tmp_path / "evaluation.json", tmp_path / "run.json"
    artifact = evaluate(features, model, manifest, source, artifact_path, run_path, expected_counts=(1, 1, 1), expected_duplicates=0, expected_crossing=0)
    assert artifact["split"] == "test"
    assert len(artifact["baselines"]) == 4
    assert any(row["metric"] == "MAE" and row["value"] == pytest.approx(150) for row in artifact["metrics"])
    assert any(row.get("group") == "length:<2 km" for row in artifact["metrics"])
    assert any(row.get("group") == "departure_utc:00-05" for row in artifact["metrics"])
    assert not any(row["metric"] == "R2" for row in artifact["metrics"])
    assert artifact_path.exists() and run_path.exists()
    assert json.loads(run_path.read_text(encoding="utf-8"))["status"].startswith("completed")
    with pytest.raises(FileExistsError, match="never rescore"):
        evaluate(features, model, manifest, source, artifact_path, run_path, expected_counts=(1, 1, 1))
    model.write_bytes(b"corrupt synthetic model")
    second_artifact, second_run = tmp_path / "second.json", tmp_path / "second_run.json"
    with pytest.raises(ValueError, match="checksum mismatch"):
        evaluate(features, model, manifest, source, second_artifact, second_run, expected_counts=(1, 1, 1), expected_duplicates=0, expected_crossing=0)
    assert not second_artifact.exists() and not second_run.exists()
