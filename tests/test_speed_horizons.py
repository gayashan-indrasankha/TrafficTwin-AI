"""Synthetic exact-offset targets and target-time partition leakage checks."""

from datetime import UTC, datetime

import numpy as np
import pytest

from ingestion.sensors.grid import STEP
from ml.forecast_speed.features import FEATURE_NAMES, HORIZONS_STEPS, build_horizons


def example(count=40):
    times = [datetime(2017, 1, 1, 8, tzinfo=UTC) + i * STEP for i in range(count)]
    speeds = np.column_stack([np.arange(count) + 1, np.arange(count) + 101]).astype(float)
    return times, speeds


def samples(times, speeds, *, start=None, end=None):
    return build_horizons(
        times,
        speeds,
        start=start or times[0],
        end=end or times[-1] + STEP,
        stations=("a", "b"),
        scheme="70-15-15",
        label="synthetic",
    )


def test_exact_same_sensor_targets_and_minutes_are_hand_computed():
    times, speeds = example()
    original = speeds.copy()
    tables = samples(times, speeds)
    assert tuple(tables) == HORIZONS_STEPS == (3, 6, 12)
    for horizon, expected in ((3, 16), (6, 19), (12, 25)):
        rows = tables[horizon].to_pylist()
        a, b = rows[24:26]
        assert a["target_speed_kmh"] == expected
        assert b["target_speed_kmh"] == expected + 100
        assert a["horizon_steps"] == horizon and a["horizon_min"] == horizon * 5
        assert a["target_utc"] == (times[12] + horizon * STEP).strftime("%Y-%m-%dT%H:%M:%SZ")
        assert a["sample_eligible"] and a["label"] == "synthetic"
        assert a["speed_lag_0_kmh"] == 13
        assert tables[horizon].num_rows == 80
    np.testing.assert_array_equal(speeds, original)


@pytest.mark.parametrize("horizon", HORIZONS_STEPS)
def test_partition_membership_uses_target_with_inclusive_start_exclusive_end(horizon):
    times, speeds = example()
    rows = samples(times, speeds, start=times[20], end=times[30])[horizon].to_pylist()[::2]
    assert not rows[19 - horizon]["target_in_partition"]
    assert rows[20 - horizon]["target_in_partition"]
    assert rows[20 - horizon]["target_speed_kmh"] == 21
    assert rows[29 - horizon]["target_speed_kmh"] == 30
    assert not rows[30 - horizon]["target_in_partition"]
    assert rows[30 - horizon]["target_speed_kmh"] is None
    assert not rows[30 - horizon]["sample_eligible"]
    # The origin before partition start is retained; prior history is legal.
    assert rows[29 - horizon]["sample_eligible"]


def test_targets_in_adjacent_partitions_never_overlap():
    times, speeds = example()
    train = samples(times, speeds, end=times[25])
    validation = samples(times, speeds, start=times[25])
    for horizon in HORIZONS_STEPS:
        keys = []
        for table in (train[horizon], validation[horizon]):
            keys.append({(r["location_id"], r["target_utc"]) for r in table.to_pylist() if r["target_in_partition"]})
        assert not keys[0] & keys[1]


def test_missing_target_is_not_filled_and_other_sensor_is_unchanged():
    times, speeds = example()
    speeds[24, 0] = np.nan
    rows = samples(times, speeds)[12].to_pylist()
    assert rows[24]["feature_eligible"]
    assert rows[24]["target_in_partition"]
    assert rows[24]["target_speed_kmh"] is None
    assert not rows[24]["sample_eligible"]
    assert rows[25]["target_speed_kmh"] == 125 and rows[25]["sample_eligible"]


def test_changing_future_truth_changes_target_but_never_origin_features():
    times, speeds = example()
    before = samples(times, speeds)[12].to_pylist()[24]
    speeds[24, 0] = 999
    after = samples(times, speeds)[12].to_pylist()[24]
    assert before["target_speed_kmh"] != after["target_speed_kmh"]
    assert all(before[name] == after[name] for name in FEATURE_NAMES)
    assert not set(FEATURE_NAMES) & {"target_speed_kmh", "sample_eligible", "target_in_partition"}


def test_short_history_unavailable_future_and_warmup_stay_ineligible():
    times, speeds = example(2)
    for table in samples(times, speeds, end=times[-1] + 20 * STEP).values():
        assert table["target_speed_kmh"].null_count == 4
        assert not any(table["sample_eligible"].to_pylist())
        assert all(table["target_in_partition"].to_pylist())
    times, speeds = example()
    rows = samples(times, speeds)[3].to_pylist()
    assert rows[0]["target_speed_kmh"] == 4 and not rows[0]["sample_eligible"]
    assert all(r["target_speed_kmh"] is None for r in rows[-6:])


@pytest.mark.parametrize("fault", ["naive", "empty", "off_grid"])
def test_invalid_target_partition_rejected(fault):
    times, speeds = example()
    start, end = times[0], times[-1] + STEP
    if fault == "naive":
        start = start.replace(tzinfo=None)
    elif fault == "empty":
        end = start
    else:
        end = end.replace(second=1)
    with pytest.raises(ValueError, match="partition bounds"):
        samples(times, speeds, start=start, end=end)
