"""Synthetic TT-063 checks for request-only features, selection, and model output."""

import csv
from datetime import UTC, datetime

import numpy as np
import pytest

from ml.gps_travel_time.baselines import Trip
from ml.gps_travel_time.train import (
    _check_model_path,
    candidate_specs,
    duration_predictions,
    feature_row,
    rank_trial,
    train,
)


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
