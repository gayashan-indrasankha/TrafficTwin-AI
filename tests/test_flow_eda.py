"""Synthetic inputs for the TT-041 training analysis."""

from datetime import datetime, timedelta

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from ingestion.sensors.grid import STEP
from ingestion.sensors.sources import FLOW, PACIFIC
from ml.forecast_flow.eda import longest, profiles, training_grid


def reading(t, value, flag):
    return FLOW.observation("a", t, value, flag, "observed")


def test_only_training_keeps_null_and_zero_across_spring_jump(tmp_path):
    start = datetime(2019, 3, 10, 1, 55, tzinfo=PACIFIC).astimezone(FLOW.start.tzinfo)
    path = tmp_path / "flow.parquet"
    rows = [
        reading(start - STEP, 999, "valid"),
        reading(start + 2 * STEP, 999, "valid"),
        reading(start + STEP, None, "missing"),
        reading(start, 0, "suspect"),
    ]
    pq.write_table(pa.Table.from_pylist(rows), path)
    times, grid = training_grid(path, start, start + 2 * STEP, ["a"])
    assert [t.hour for t in times] == [1, 3]
    np.testing.assert_equal(grid, [[0], [np.nan]])


@pytest.mark.parametrize(
    "change", [{"metric": "speed"}, {"quality_flag": "missing"}, {"timestamp_utc": "2019-01-01T08:00:00Z"}]
)
def test_bad_grid_rejected(tmp_path, change):
    path = tmp_path / "flow.parquet"
    rows = [reading(FLOW.start, 1, "valid"), reading(FLOW.start + STEP, 2, "valid") | change]
    pq.write_table(pa.Table.from_pylist(rows), path)
    with pytest.raises(ValueError):
        training_grid(path, FLOW.start, FLOW.start + 2 * STEP, ["a"])


def test_profiles_pool_station_readings_by_local_hour():
    friday = datetime(2019, 1, 4, tzinfo=PACIFIC)
    times = [friday + timedelta(hours=h) for h in range(48)]
    values = np.ones((48, 2))
    values[6] = [0, 10]
    values[30] = [np.nan, 14]
    curves = profiles(times, values)
    np.testing.assert_equal(curves[:, 6], [5, 14])
    assert longest(np.array([True, False, True, True])) == 2
    assert longest(np.array([False])) == 0
