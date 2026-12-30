"""Synthetic repetition counts and hand-computed frozen-row sensitivity."""

from copy import deepcopy

import numpy as np
import pytest

from ingestion.sensors.grid import STEP
from ingestion.sensors.sources import SPEED
from ml.forecast_speed.sensitivity import aggregate_without_sensor, weekly_repetition


def test_exact_week_pairs_exclude_missing_and_keep_near_matches_unequal():
    times = [SPEED.start + i * STEP for i in range(8)]
    values = np.array([[1, 10], [2, 20], [1, 10], [2, 20.0001], [1, 10], [np.nan, 20], [1, 10], [2, 20]])
    counts = weekly_repetition(times, values, stations=("a", "b"), week_steps=2)
    assert counts["a"]["candidate_pairs"] == 6
    assert counts["a"]["finite_pairs"] == counts["a"]["exact_pairs"] == 4
    assert counts["a"]["missing_pairs"] == 2
    assert counts["a"]["exact_fraction"] == 1
    assert counts["a"]["last_unequal_target_utc"] is None
    assert counts["b"]["exact_pairs"] == 4 and counts["b"]["finite_pairs"] == 6
    assert counts["b"]["last_unequal_target_utc"] == times[5].strftime("%Y-%m-%dT%H:%M:%SZ")
    assert counts["b"]["finite_exact_pairs_after_last_unequal"] == 2


def test_all_missing_week_pairs_have_no_fraction_and_bad_grids_fail():
    times = [SPEED.start + i * STEP for i in range(4)]
    result = weekly_repetition(times, np.full((4, 1), np.nan), stations=("a",), week_steps=2)
    assert result["a"]["finite_pairs"] == 0 and result["a"]["exact_fraction"] is None
    times[-1] += STEP
    with pytest.raises(ValueError, match="consecutive"):
        weekly_repetition(times, np.ones((4, 1)), stations=("a",), week_steps=2)


def frozen():
    stations = {"a": {"scored": 1}, "b": {"scored": 3}, "404452": {"scored": 2}}
    rows = []
    for name in ("rf", "seasonal"):
        for sensor, n, mae, rmse in (("a", 1, 2, 2), ("b", 3, 4, 6), ("404452", 2, 0, 0)):
            rows.append(
                {
                    "model_id": name,
                    "sensor": sensor,
                    "horizon_min": 60,
                    "n": n,
                    "MAE_kmh": mae,
                    "RMSE_kmh": rmse,
                    "R2": 999,
                }
            )
        rows.append(
            {
                "model_id": name,
                "sensor": "overall",
                "horizon_min": 60,
                "n": 6,
                "MAE_kmh": 999,
                "RMSE_kmh": 999,
                "R2": 999,
            }
        )
    return {"coverage": {"12": {"horizon_min": 60, "stations": stations}}, "rows": rows}


def test_sensitivity_is_pair_weighted_rmse_uses_squared_errors_and_r2_not_averaged():
    report = frozen()
    before = deepcopy(report)
    rows = aggregate_without_sensor(report)
    assert report == before
    for row in rows:
        assert row["n"] == 4 and row["sensors"] == 2
        assert row["MAE_kmh"] == 3.5
        assert row["RMSE_kmh"] == pytest.approx(28**0.5)
        assert "R2" not in row


@pytest.mark.parametrize("fault", ["missing", "duplicate", "counts", "absent_exclusion"])
def test_sensitivity_rejects_changed_or_incomplete_comparison_cohorts(fault):
    report = frozen()
    if fault == "missing":
        report["rows"].pop(0)
    elif fault == "duplicate":
        report["rows"].append(report["rows"][0])
    elif fault == "counts":
        report["rows"][0]["n"] = 99
    else:
        report["coverage"]["12"]["stations"].pop("404452")
    with pytest.raises(ValueError):
        aggregate_without_sensor(report)
