"""Synthetic TT-063 checks for request-only features, selection, and model output."""

import csv
import hashlib
import json
import pickle
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pytest

from ml.gps_travel_time.baselines import Trip, analyse, evaluation_artifact, load_trips
from ml.gps_travel_time.train import (
    _check_model_path,
    candidate_specs,
    duration_predictions,
    feature_row,
    rank_trial,
    train,
)


class FixedCandidate:
    """Pickleable synthetic estimator with recorded fit rows."""

    def __init__(self, name: str, seconds: float):
        self.name = name
        self.seconds = seconds
        self.fit_targets = None

    def fit(self, matrix, target):
        self.fit_rows = len(matrix)
        self.fit_targets = list(target)
        return self

    def predict(self, matrix):
        return np.full(len(matrix), self.seconds)

    def get_params(self):
        return {"name": self.name, "seconds": self.seconds}


def test_features_ignore_duration_and_realised_path_distance():
    start = datetime(2013, 8, 13, 10, 30, tzinfo=UTC)
    first = Trip("a", start, 10, 600, 2, 99, "porto-g01--862-4114", "porto-g01--864-4115")
    second = Trip("b", start, 10, 9999, 999, 0, "porto-g01--862-4114", "porto-g01--864-4115")
    assert feature_row(first) == feature_row(second)
    assert len(feature_row(first)) == 9
    assert feature_row(first)[4] > 0


def test_missing_destination_or_non_utc_departure_is_rejected():
    start = datetime(2013, 8, 13, 10, tzinfo=UTC)
    with pytest.raises(ValueError, match="Origin and destination"):
        feature_row(Trip("a", start, 10, 600, 2, 1))
    with pytest.raises(ValueError, match="Departure must be UTC"):
        feature_row(Trip("a", start.replace(tzinfo=None), 10, 600, 2, 1, "porto-g01--862-4114", "porto-g01--864-4115"))


def test_candidate_order_and_mae_then_rmse_selection():
    assert [name for name, _, _ in candidate_specs()] == [
        "linear_raw",
        "linear_log",
        "hgb_log_100_15",
        "hgb_log_200_31",
    ]
    assert rank_trial({"MAE": 5, "RMSE": 100}, 0) < rank_trial({"MAE": 6, "RMSE": 1}, 1)
    assert rank_trial({"MAE": 5, "RMSE": 3}, 1) < rank_trial({"MAE": 5, "RMSE": 4}, 0)


def test_prediction_inverse_transform_and_nonnegative_floor():
    class DummyEstimator:
        def predict(self, matrix):
            return [-1, np.log1p(10)]

    matrix = np.ones((2, 9))
    assert duration_predictions(DummyEstimator(), "raw", matrix).tolist() == [0, np.log1p(10)]
    assert duration_predictions(DummyEstimator(), "log1p", matrix).tolist() == pytest.approx([0, 10])


def test_model_binary_must_be_outside_repo_under_data_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("TT_DATA_DIR", str(tmp_path))
    _check_model_path(tmp_path / "porto" / "models" / "model.pkl")
    with pytest.raises(ValueError, match="under TT_DATA_DIR"):
        _check_model_path(tmp_path / "elsewhere" / "model.pkl")


def test_training_rejects_unmanifested_input_before_writing_model(tmp_path, monkeypatch):
    monkeypatch.setenv("TT_DATA_DIR", str(tmp_path))
    features = tmp_path / "porto" / "synthetic.csv"
    features.parent.mkdir()
    with features.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "label",
                "workspace",
                "trip_id",
                "start_utc",
                "origin_cell",
                "destination_cell",
                "hour_utc",
                "duration_s",
                "distance_km",
            ]
        )
        writer.writerow(
            [
                "observed",
                "porto",
                "synthetic",
                "2013-08-13T10:00:00Z",
                "porto-g01--862-4114",
                "porto-g01--864-4115",
                "10",
                "600",
                "2",
            ]
        )
    model = tmp_path / "porto" / "models" / "model.pkl"
    with pytest.raises(ValueError, match="Input checksum"):
        train(features, model, tmp_path / "manifest.json", tmp_path / "trials.json", tmp_path / "evaluation.json")
    assert not model.exists()


def test_train_end_to_end_uses_train_only_and_saves_lowest_validation_mae(tmp_path, monkeypatch):
    monkeypatch.setenv("TT_DATA_DIR", str(tmp_path))
    created = []

    def fixed_candidates():
        candidates = [FixedCandidate("bad", 100), FixedCandidate("best", 12), FixedCandidate("worst", 300)]
        created.extend(candidates)
        return [(candidate.name, candidate, "raw") for candidate in candidates]

    monkeypatch.setattr("ml.gps_travel_time.train.candidate_specs", fixed_candidates)

    def run_case(name: str, test_duration: int):
        case = tmp_path / name
        case.mkdir()
        features = case / "features.csv"
        with features.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(
                [
                    "label",
                    "workspace",
                    "trip_id",
                    "start_utc",
                    "origin_cell",
                    "destination_cell",
                    "hour_utc",
                    "duration_s",
                    "distance_km",
                ]
            )
            for trip_id, start, duration in [
                ("train-1", "2013-08-13T10:00:00Z", 10),
                ("train-2", "2013-08-13T11:00:00Z", 20),
                ("train-3", "2013-08-13T12:00:00Z", 40),
                ("validation-1", "2013-08-14T10:00:00Z", 11),
                ("validation-2", "2013-08-14T11:00:00Z", 13),
                ("test", "2013-08-23T10:00:00Z", test_duration),
            ]:
                writer.writerow(
                    [
                        "observed",
                        "porto",
                        trip_id,
                        start,
                        "porto-g01--862-4114",
                        "porto-g01--864-4115",
                        start[11:13].lstrip("0"),
                        duration,
                        2,
                    ]
                )
        checksum = "sha256:" + hashlib.sha256(features.read_bytes()).hexdigest()
        source_manifest = case / "source_manifest.json"
        source_manifest.write_text(
            json.dumps({"checksum": checksum, "licence": "synthetic test fixture"}), encoding="utf-8"
        )
        trips, _, duplicate_rows = load_trips(features)
        baseline = evaluation_artifact(analyse(trips, checksum, duplicate_rows))
        baseline_path = case / "baseline.json"
        baseline_path.write_text(json.dumps(baseline), encoding="utf-8")
        model = tmp_path / "porto" / "models" / f"{name}.pkl"
        manifest = case / "manifest.json"
        trials = case / "trials.json"
        evaluation = case / "evaluation.json"
        result = train(
            features,
            model,
            manifest,
            trials,
            evaluation,
            source_manifest_path=source_manifest,
            baseline_artifact_path=baseline_path,
        )
        return result, json.loads(manifest.read_text()), json.loads(evaluation.read_text()), model

    first, first_manifest, first_evaluation, first_model = run_case("first", 50)
    second, second_manifest, second_evaluation, _ = run_case("second", 5000)
    assert all(candidate.fit_rows == 3 and candidate.fit_targets == [10, 20, 40] for candidate in created)
    assert first["train_rows"] == second["train_rows"] == 3
    assert first["validation_rows"] == second["validation_rows"] == 2
    assert first["test_scored"] is second["test_scored"] is False
    assert first["selected_candidate"] == second["selected_candidate"] == "best"
    assert [trial["validation"] for trial in first["trials"]] == [trial["validation"] for trial in second["trials"]]
    assert first["baseline_overall"] == second["baseline_overall"]
    assert first_manifest["checksum"] == second_manifest["checksum"]
    assert first_evaluation["model_id"] == second_evaluation["model_id"] == "porto_travel_time_best"
    assert first_evaluation["metrics"] == second_evaluation["metrics"]
    assert first_evaluation["baselines"] == second_evaluation["baselines"]
    assert (
        next(
            metric["value"]
            for metric in first_evaluation["metrics"]
            if metric["metric"] == "MAE" and "group" not in metric
        )
        == 1
    )
    with Path(first_model).open("rb") as handle:
        saved = pickle.load(handle)
    assert saved["estimator"].name == "best"
    assert saved["estimator"].fit_targets == [10, 20, 40]
