"""Synthetic checks for TT-062 split, leakage and baseline arithmetic."""

import csv
from datetime import UTC, datetime, timedelta

import pytest

from ml.gps_travel_time.baselines import (
    TRAIN_END,
    Trip,
    analyse,
    evaluation_artifact,
    load_trips,
    split_trips,
    start_distance_km,
)


def trip(name, day, hour, duration, start_distance, realised_distance=1):
    return Trip(name, datetime(2013, 8, day, hour, tzinfo=UTC), hour, duration, realised_distance, start_distance)


def test_cell_distance_is_from_requested_cells_only():
    assert start_distance_km("porto-g01--862-4114", "porto-g01--862-4114") == 0
    assert start_distance_km("porto-g01--862-4114", "porto-g01--862-4115") == pytest.approx(1.111951, rel=0.01)
    with pytest.raises(ValueError, match="Invalid Porto cell"):
        start_distance_km("porto-g01--862-4114", "not-a-cell")


def test_split_excludes_boundary_crossing_trip_and_keeps_test_unscored():
    rows = [
        trip("train", 13, 10, 600, 1),
        Trip("cross", TRAIN_END - timedelta(seconds=30), 23, 60, 1, 1),
        trip("validation", 14, 10, 600, 1),
        trip("test", 23, 10, 600, 1),
    ]
    splits, crossing = split_trips(rows)
    assert {key: [row.trip_id for row in value] for key, value in splits.items()} == {
        "train": ["train"],
        "validation": ["validation"],
        "test": ["test"],
    }
    assert crossing == 1


def test_baselines_fit_training_only_and_use_start_distance():
    rows = [
        trip("train-a", 13, 10, 3600, 10, 100),
        trip("train-b", 13, 10, 7200, 20, 100),
        trip("validation", 14, 10, 3600, 10, 999),
        trip("test", 23, 10, 10000, 10, 999),
    ]
    report = analyse(rows, "sha256:synthetic")
    assert report["baseline_fit"]["median_cell_distance_speed_kmh"] == 10
    assert report["baseline_fit"]["global_train_mean_duration_s"] == 5400
    assert report["validation_baselines"]["mean_by_hour"]["overall"]["MAE"] == 1800
    assert report["validation_baselines"]["cell_distance_over_median_speed"]["overall"]["MAE"] == 0
    assert report["validation_baselines"]["mean_by_start_distance_range"]["overall"]["MAE"] == 1800
    assert report["validation_baselines"]["median_by_start_distance_range"]["overall"]["MAE"] == 1800
    assert report["baseline_fit"]["start_distance_range_train_count"] == {">=5 km": 2}
    assert len(evaluation_artifact(report)["baselines"]) == 3
    assert report["test_scored"] is False
    assert report["eda"]["duration_s"]["max"] == 7200
    assert evaluation_artifact(report)["metrics"][0]["value"] == 1800


def test_unseen_start_distance_range_falls_back_to_training_mean():
    rows = [
        trip("train", 13, 10, 100, 10),
        trip("validation", 14, 10, 150, 0, 50),
        trip("test", 23, 10, 9999, 0, 50),
    ]
    report = analyse(rows, "sha256:synthetic")
    assert report["baseline_fit"]["validation_unseen_start_distance_range_count"] == 1
    assert report["validation_baselines"]["mean_by_start_distance_range"]["overall"]["MAE"] == 50
    assert report["validation_baselines"]["median_by_start_distance_range"]["overall"]["MAE"] == 50
    assert report["validation_baselines"]["cell_distance_over_median_speed"]["overall"]["MAE"] == 150
    assert report["eda"]["duration_s"]["max"] == 100


def test_distance_range_median_uses_uneven_training_durations():
    rows = [
        trip("train-short", 13, 10, 10, 10),
        trip("train-middle", 13, 10, 20, 10),
        trip("train-long", 13, 10, 100, 10),
        trip("validation", 14, 10, 20, 10),
        trip("test", 23, 10, 1000, 10),
    ]
    report = analyse(rows, "sha256:synthetic")
    assert report["baseline_fit"]["start_distance_range_train_median_duration_s"] == {">=5 km": 20}
    assert report["baseline_fit"]["start_distance_range_train_mean_duration_s"][">=5 km"] == pytest.approx(130 / 3)
    assert report["validation_baselines"]["median_by_start_distance_range"]["overall"]["MAE"] == 0
    assert report["validation_baselines"]["mean_by_start_distance_range"]["overall"]["MAE"] > 0


def test_missing_destination_and_duplicate_ids_are_excluded(tmp_path):
    path = tmp_path / "features.csv"
    columns = [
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
    row = [
        "observed",
        "porto",
        "one",
        "2013-08-13T10:00:00Z",
        "porto-g01--862-4114",
        "porto-g01--862-4115",
        "10",
        "600",
        "2",
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(columns)
        writer.writerow(row)
        writer.writerow(row)
    trips, _, duplicate_rows = load_trips(path)
    assert trips == []
    assert duplicate_rows == 2
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(columns[:-3])
        writer.writerow(row[:-3])
    with pytest.raises(ValueError, match="Missing required feature columns"):
        load_trips(path)
