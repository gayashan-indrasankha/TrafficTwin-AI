"""Synthetic arithmetic, availability and leakage tests for speed baselines."""

from datetime import UTC, datetime

import numpy as np
import pytest

from ingestion.sensors.grid import STEP
from ml.forecast_speed.baselines import WEEK_STEPS, build_baselines
from ml.forecast_speed.features import HORIZONS_STEPS


def example(count=2030, start=datetime(2017, 1, 1, tzinfo=UTC)):
    times = [start + i * STEP for i in range(count)]
    speeds = np.column_stack([np.arange(count) + 1, np.arange(count) + 10001]).astype(float)
    return times, speeds


def predictions(times, speeds, scheme="70-15-15", label="synthetic"):
    return build_baselines(times, speeds, stations=("a", "b"), scheme=scheme, label=label)


@pytest.mark.parametrize("horizon", HORIZONS_STEPS)
def test_hand_computed_target_week_offset_and_sensor_alignment(horizon):
    times, speeds = example()
    original = speeds.copy()
    rows = predictions(times, speeds)[horizon].to_pylist()
    a, b = rows[2 * WEEK_STEPS : 2 * WEEK_STEPS + 2]
    assert a["persistence_speed_kmh"] == 2017
    assert a["seasonal_speed_kmh"] == horizon + 1
    assert b["persistence_speed_kmh"] == 12017
    assert b["seasonal_speed_kmh"] == 10001 + horizon
    assert a["horizon_min"] == horizon * 5
    assert a["target_utc"] == (times[WEEK_STEPS] + horizon * STEP).strftime("%Y-%m-%dT%H:%M:%SZ")
    assert a["both_baselines_available"] and a["label"] == "synthetic"
    first = WEEK_STEPS - horizon
    assert rows[first * 2]["seasonal_speed_kmh"] == 1
    assert rows[(first - 1) * 2]["seasonal_speed_kmh"] is None
    np.testing.assert_array_equal(speeds, original)


def test_future_changes_cannot_change_earlier_predictions():
    times, speeds = example()
    before = predictions(times, speeds)
    speeds[2018:] = 1_000_000
    after = predictions(times, speeds)
    for horizon in HORIZONS_STEPS:
        assert before[horizon].slice(0, 2018 * 2).equals(after[horizon].slice(0, 2018 * 2))


def test_missing_current_and_seasonal_history_stay_missing_without_fallback():
    times, speeds = example()
    speeds[3, 0] = np.nan
    speeds[WEEK_STEPS, 1] = np.nan
    rows = predictions(times, speeds)[3].to_pylist()
    a, b = rows[2 * WEEK_STEPS : 2 * WEEK_STEPS + 2]
    assert a["persistence_speed_kmh"] == 2017 and a["seasonal_speed_kmh"] is None
    assert b["persistence_speed_kmh"] is None and b["seasonal_speed_kmh"] == 10004
    assert not a["both_baselines_available"] and not b["both_baselines_available"]


def test_short_series_preserves_all_origins_and_does_not_require_future_truth():
    times, speeds = example(2)
    for table in predictions(times, speeds).values():
        assert table.num_rows == 4
        assert table["persistence_speed_kmh"].to_pylist() == [1, 10001, 2, 10002]
        assert table["seasonal_speed_kmh"].null_count == 4
        assert not any(table["both_baselines_available"].to_pylist())
        assert "target_speed_kmh" not in table.column_names


def test_schemes_are_explicit_and_observed_inputs_get_forecast_replay_label():
    times, speeds = example(2)
    for scheme in ("70-15-15", "70-10-20"):
        table = predictions(times, speeds, scheme=scheme, label="observed")[3]
        assert table["scheme"].unique().to_pylist() == [scheme]
        assert table["label"].unique().to_pylist() == ["forecast_replay"]
    with pytest.raises(ValueError):
        predictions(times, speeds, scheme="unknown")


def test_week_is_exact_utc_steps_across_pacific_dst_transition():
    times, speeds = example(start=datetime(2017, 3, 6, 8, tzinfo=UTC))
    row = predictions(times, speeds)[12].to_pylist()[WEEK_STEPS * 2]
    assert row["seasonal_speed_kmh"] == 13
    assert row["target_utc"] == "2017-03-13T09:00:00Z"


def test_invalid_grid_or_zero_speed_is_rejected():
    times, speeds = example(2)
    speeds[0, 0] = 0
    with pytest.raises(ValueError):
        predictions(times, speeds)
    speeds[0, 0] = 1
    times[-1] += STEP
    with pytest.raises(ValueError):
        predictions(times, speeds)
