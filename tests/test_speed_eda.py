"""Synthetic checks for training-only speed plots; no observed data required."""

import json
from datetime import UTC, datetime, timedelta

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from matplotlib.figure import Figure

from ingestion.sensors.grid import STEP
from ingestion.sensors.run import ROOT, SCHEMA
from ingestion.sensors.sources import SPEED
from ml.forecast_speed.eda import anomaly_summary, pairwise_correlation, plot_training, profiles, read_training, run


def source_rows(start):
    return [
        SPEED.observation(station, start + i * STEP, 10 + i, "valid", "synthetic")
        for i in range(2)
        for station in ("a", "b")
    ]


def test_read_only_training_keeps_nulls_and_ignores_future_rows(tmp_path):
    start = SPEED.start
    end = start + 2 * STEP
    rows = source_rows(start)
    rows[0].update(value=None, quality_flag="missing")
    # Deliberately wrong source/label beyond the training boundary must never
    # influence the training grid or its source checks.
    rows.append(SPEED.observation("future", end, 999, "valid", "observed") | {"metric": "flow"})
    path = tmp_path / "speed.parquet"
    pq.write_table(pa.Table.from_pylist(list(reversed(rows)), schema=SCHEMA), path)
    times, values = read_training(path, start, end, stations=("a", "b"), label="synthetic")
    assert times == [start, start + STEP]
    np.testing.assert_equal(values, [[np.nan, 10], [11, 11]])


@pytest.mark.parametrize("fault", ["gap", "duplicate", "off_grid", "station", "unit", "zero", "flag"])
def test_bad_training_data_rejected(tmp_path, fault):
    rows = source_rows(SPEED.start)
    if fault == "gap":
        rows.pop()
    elif fault == "duplicate":
        rows[-1] = rows[1].copy()
    elif fault == "off_grid":
        rows[-1]["timestamp_utc"] = "2017-01-01T08:06:00Z"
    elif fault == "station":
        rows[-1]["location_id"] = "other"
    elif fault == "unit":
        rows[0]["unit"] = "mph"
    elif fault == "zero":
        rows[0]["value"] = 0
    else:
        rows[0]["quality_flag"] = "missing"
    path = tmp_path / "speed.parquet"
    pq.write_table(pa.Table.from_pylist(rows, schema=SCHEMA), path)
    with pytest.raises(ValueError):
        read_training(path, SPEED.start, SPEED.start + 2 * STEP, stations=("a", "b"), label="synthetic")


def test_profiles_have_hand_computed_missing_aware_means():
    times = [datetime(2017, 1, day, 8, tzinfo=UTC) for day in (6, 7, 8)]
    result = profiles(times, [[10, np.nan], [20, 40], [np.nan, np.nan]])
    np.testing.assert_equal(result["daily"][0], [15, 40])
    np.testing.assert_equal(result["daytype"][:, 0], [10, 30])
    assert result["weekday_hour"][4, 0] == 10
    assert result["weekday_hour"][5, 0] == 30
    assert np.isnan(result["weekday_hour"][6, 0])
    assert np.isnan(result["daily"][1:]).all()  # Unobserved groups remain missing.


def test_pacific_dates_not_utc_dates_control_groups():
    times = [datetime(2017, 1, 6, 7, 55, tzinfo=UTC), datetime(2017, 1, 6, 8, tzinfo=UTC)]
    result = profiles(times, [[10], [20]])
    assert result["weekday_hour"][3, 23] == 10  # Thursday in Pacific time.
    assert result["weekday_hour"][4, 0] == 20
    with pytest.raises(ValueError, match="timezone-aware"):
        profiles([datetime(2017, 1, 6)], [[10]])


def test_pairwise_correlation_uses_only_matching_nonmissing_times():
    result, counts = pairwise_correlation([[1, 4, 5], [2, 3, 5], [np.nan, 2, 5], [4, 1, 5]])
    assert result[0, 1] == pytest.approx(-1)
    assert result[0, 0] == pytest.approx(1)
    np.testing.assert_equal(counts, [[3, 3, 3], [3, 4, 4], [3, 4, 4]])
    assert np.isnan(result[2]).all()  # Constant station: undefined, even on diagonal.
    result, counts = pairwise_correlation([[1, np.nan], [2, np.nan]])
    assert np.isnan(result[1]).all()
    assert counts[0, 1] == 0


@pytest.mark.parametrize("values", [[[0]], [[-1]], [[float("inf")]], [], [1, 2]])
def test_invalid_speed_matrices_rejected(values):
    with pytest.raises(ValueError):
        pairwise_correlation(values)


def test_four_plots_render_with_data_label_and_units(tmp_path, monkeypatch):
    titles = []
    savefig = Figure.savefig

    def capture(self, *args, **kwargs):
        titles.append(self._suptitle.get_text())
        assert "Synthetic test data" in self._supxlabel.get_text()
        if self.axes[0].get_title() == "Daily speed profile by sensor":
            assert len({tuple(line.get_color()) for line in self.axes[0].lines}) == 2
        assert "km/h" in " ".join(axis.get_ylabel() for axis in self.axes) or "Pearson r" in self.axes[-1].get_ylabel()
        return savefig(self, *args, **kwargs)

    monkeypatch.setattr(Figure, "savefig", capture)
    times = [datetime(2017, 1, 6, 8, tzinfo=UTC) + timedelta(hours=i) for i in range(48)]
    values = np.column_stack([np.arange(48) + 1, np.arange(48)[::-1] + 2])
    paths, counts = plot_training(times, values, ("a", "b"), tmp_path, label="synthetic")
    assert set(paths) == {"daily_profile", "weekday_weekend", "sensor_correlation", "peak_periods"}
    assert len(titles) == 4 and all("synthetic" in title and "training only" in title for title in titles)
    assert (counts == 48).all()
    assert all(path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n") for path in paths.values())


def test_bad_label_and_repo_data_path_rejected_without_writing(tmp_path):
    output = tmp_path / "plots"
    with pytest.raises(ValueError):
        plot_training([SPEED.start], [[10]], ("a",), output, label="live")
    assert not output.exists()
    with pytest.raises(ValueError, match="external"):
        run(ROOT)


def test_different_training_windows_are_not_silently_combined(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    manifest_dir = root / "data/manifests"
    manifest_dir.mkdir(parents=True)
    (manifest_dir / "pems-bay-corridor.json").write_text(
        json.dumps(
            {
                "splits": {
                    "70-15-15.train": "2017-01-01T08:00:00Z/2017-05-08T00:05:00Z",
                    "70-10-20.train": "2017-01-01T08:00:00Z/2017-05-01T00:00:00Z",
                }
            }
        )
    )
    monkeypatch.setattr("ml.forecast_speed.eda.ROOT", root)
    with pytest.raises(ValueError, match="Training windows differ"):
        run(tmp_path / "external")


def test_gap_runs_flat_runs_and_changes_have_hand_computed_counts():
    times = [SPEED.start + i * STEP for i in range(8)]
    values = [
        [10, np.nan],
        [10, np.nan],
        [np.nan, np.nan],
        [10, np.nan],
        [10, np.nan],
        [10, np.nan],
        [40, np.nan],
        [np.nan, np.nan],
    ]
    audit = anomaly_summary(times, values, ("a", "b"), label="synthetic")
    a, b = audit["stations"]["a"], audit["stations"]["b"]
    assert a["missing"] == 2 and a["missing_runs"] == 2
    assert a["longest_missing_run"] == {
        "slots": 1,
        "start_utc": "2017-01-01T08:10:00Z",
        "end_utc_exclusive": "2017-01-01T08:15:00Z",
    }
    assert a["longest_exact_flat_run"] == {
        "slots": 3,
        "start_utc": "2017-01-01T08:15:00Z",
        "end_utc_exclusive": "2017-01-01T08:30:00Z",
    }
    assert a["adjacent_valid_pairs"] == 4
    assert a["largest_adjacent_change"] == {
        "absolute_change_kmh": 30,
        "signed_change_kmh": 30,
        "from_utc": "2017-01-01T08:25:00Z",
        "to_utc": "2017-01-01T08:30:00Z",
    }
    assert a["minimum_speed_kmh"] == 10 and a["maximum_speed_kmh"] == 40
    assert b["missing"] == 8 and b["longest_missing_run"]["slots"] == 8
    assert b["minimum_speed_kmh"] is None and b["maximum_speed_kmh"] is None
    assert b["longest_exact_flat_run"] is None and b["largest_adjacent_change"] is None
    assert audit["missing_events"][2]["stations"] == ["a", "b"]
    json.dumps(audit, allow_nan=False)


def test_changes_do_not_bridge_missing_values_and_flat_ties_choose_earliest():
    times = [SPEED.start + i * STEP for i in range(5)]
    audit = anomaly_summary(times, [[10], [10], [np.nan], [100], [100]], ("a",), label="synthetic")
    station = audit["stations"]["a"]
    assert station["largest_adjacent_change"]["absolute_change_kmh"] == 0
    assert station["longest_exact_flat_run"]["start_utc"] == "2017-01-01T08:00:00Z"
    single = anomaly_summary(times[:1], [[10]], ("a",), label="synthetic")["stations"]["a"]
    assert single["missing_runs"] == 0 and single["longest_missing_run"] is None
    assert single["largest_adjacent_change"] is None


def test_spring_clock_jump_is_not_a_missing_utc_interval():
    times = [datetime(2017, 3, 12, 9, 55, tzinfo=UTC), datetime(2017, 3, 12, 10, tzinfo=UTC)]
    audit = anomaly_summary(times, [[10], [20]], ("a",), label="synthetic")
    assert audit["utc_grid_complete"] and audit["missing_events"] == []
    assert audit["local_clock_changes"] == [
        {
            "previous_utc": "2017-03-12T09:55:00Z",
            "current_utc": "2017-03-12T10:00:00Z",
            "previous_local": "2017-03-12T01:55:00-08:00",
            "current_local": "2017-03-12T03:00:00-07:00",
            "wall_clock_delta_min": 65,
            "utc_delta_s": 300,
        }
    ]


def test_nonconsecutive_grid_is_not_mistaken_for_adjacent_changes():
    with pytest.raises(ValueError, match="consecutive"):
        anomaly_summary([SPEED.start, SPEED.start + 2 * STEP], [[10], [100]], ("a",), label="synthetic")
