"""Synthetic arithmetic and leakage tests for origin-time speed features."""

import hashlib
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from ingestion.sensors.grid import STEP
from ingestion.sensors.run import ROOT, SCHEMA
from ingestion.sensors.sources import SPEED, SR87
from ml.forecast_speed.features import FEATURE_NAMES, SPEED_FEATURES, build_features, run


def data(count=30):
    times = [SPEED.start + i * STEP for i in range(count)]
    speeds = np.column_stack([np.arange(count) + 1, np.arange(count) + 101]).astype(float)
    return times, speeds


def features(times, speeds):
    return build_features(times, speeds, stations=("a", "b"), scheme="70-15-15", label="synthetic")


def test_lags_and_strict_past_rolling_means_are_hand_computed():
    times, speeds = data()
    original = speeds.copy()
    table = features(times, speeds)
    row = table.to_pylist()[12 * 2]
    assert row["speed_lag_0_kmh"] == 13
    assert [row[f"speed_lag_{lag}_kmh"] for lag in (1, 2, 3, 6, 12)] == [12, 11, 10, 7, 1]
    assert [row[f"speed_mean_previous_{width}_kmh"] for width in (3, 6, 12)] == [11, 9.5, 6.5]
    assert row["feature_eligible"] and row["label"] == "synthetic"
    assert row["origin_utc"] == "2017-01-01T09:00:00Z"
    first = table.to_pylist()[0]
    assert first["speed_lag_0_kmh"] == 1 and first["speed_lag_1_kmh"] is None
    assert not first["feature_eligible"]
    np.testing.assert_array_equal(speeds, original)


def test_changing_every_future_value_cannot_change_features_at_or_before_origin():
    times, speeds = data()
    before = features(times, speeds)
    cutoff = 18
    changed = speeds.copy()
    changed[cutoff + 1 :] = 1_000_000
    after = features(times, changed)
    assert before.slice(0, (cutoff + 1) * 2).equals(after.slice(0, (cutoff + 1) * 2))


def test_current_reading_changes_only_lag_zero_at_that_origin():
    times, speeds = data()
    before = features(times, speeds).to_pylist()[12 * 2]
    changed = speeds.copy()
    changed[12, 0] = 999
    after = features(times, changed).to_pylist()[12 * 2]
    assert before["speed_lag_0_kmh"] != after["speed_lag_0_kmh"]
    assert all(before[name] == after[name] for name in FEATURE_NAMES if name != "speed_lag_0_kmh")


def test_stations_are_never_mixed():
    times, speeds = data()
    before = [row for row in features(times, speeds).to_pylist() if row["location_id"] == "a"]
    changed = speeds.copy()
    changed[:, 1] += 1000
    after = [row for row in features(times, changed).to_pylist() if row["location_id"] == "a"]
    assert before == after


def test_missing_history_is_not_imputed_or_averaged_away():
    times, speeds = data()
    speeds[14, 0] = np.nan
    rows = features(times, speeds).to_pylist()
    assert rows[14 * 2]["speed_lag_0_kmh"] is None
    assert rows[15 * 2]["speed_mean_previous_3_kmh"] is None
    assert all(not rows[i * 2]["feature_eligible"] for i in range(14, 27))
    assert rows[27 * 2]["feature_eligible"]
    assert all(rows[i * 2 + 1]["feature_eligible"] for i in range(12, 30))


def test_calendar_encoding_uses_origin_pacific_time_across_midnight():
    times = [datetime(2017, 1, 2, 7, 55, tzinfo=UTC), datetime(2017, 1, 2, 8, tzinfo=UTC)]
    rows = features(times, np.ones((2, 2))).to_pylist()
    assert rows[0]["hour_sin"] == pytest.approx(np.sin(2 * np.pi * (23 + 55 / 60) / 24))
    assert rows[0]["weekday_sin"] == pytest.approx(np.sin(2 * np.pi * 6 / 7))
    assert rows[2]["hour_sin"] == pytest.approx(0)
    assert rows[2]["hour_cos"] == pytest.approx(1)
    assert rows[2]["weekday_sin"] == pytest.approx(0)
    assert rows[2]["weekday_cos"] == pytest.approx(1)


def test_dst_jump_changes_calendar_but_not_utc_lag_adjacency():
    times = [datetime(2017, 3, 12, 9, 55, tzinfo=UTC), datetime(2017, 3, 12, 10, tzinfo=UTC)]
    rows = features(times, np.array([[10, 20], [30, 40]])).to_pylist()
    assert rows[2]["speed_lag_1_kmh"] == 10
    assert rows[2]["hour_sin"] == pytest.approx(np.sin(2 * np.pi * 3 / 24))


@pytest.mark.parametrize("bad", [0, -1, float("inf"), float("-inf")])
def test_unprepared_speeds_rejected(bad):
    times, speeds = data()
    speeds[0, 0] = bad
    with pytest.raises(ValueError):
        features(times, speeds)


@pytest.mark.parametrize("fault", ["naive", "gap", "duplicate", "off_grid"])
def test_bad_origin_grid_rejected(fault):
    times, speeds = data()
    if fault == "naive":
        times[0] = times[0].replace(tzinfo=None)
    elif fault == "gap":
        times[-1] += STEP
    elif fault == "duplicate":
        times[-1] = times[-2]
    else:
        times = [time + timedelta(seconds=1) for time in times]
    with pytest.raises(ValueError):
        features(times, speeds)


def test_runner_reads_only_selected_training_file_and_keeps_schemes_separate(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    manifest_dir = root / "data/manifests"
    manifest_dir.mkdir(parents=True)
    base = tmp_path / "external"
    start, end = SPEED.start, SPEED.start + 30 * STEP
    window = f"{start.isoformat()}/{end.isoformat()}"
    (manifest_dir / "pems-bay-corridor.json").write_text(
        json.dumps(
            {
                "source_url": "https://example.com/synthetic",
                "licence": "Apache-2.0",
                "splits": {f"{scheme}.train": window for scheme in ("70-15-15", "70-10-20")},
            }
        )
    )
    rows = [
        SPEED.observation(station, start + i * STEP, 10 + i, "valid", "synthetic")
        for i in range(30)
        for station in SR87
    ]
    for scheme in ("70-15-15", "70-10-20"):
        folder = base / "forecast_speed/splits" / scheme
        folder.mkdir(parents=True)
        pq.write_table(pa.Table.from_pylist(rows, schema=SCHEMA), folder / "train.parquet")
        for held_out in ("validation", "test"):
            (folder / f"{held_out}.parquet").write_bytes(b"Must not be opened")
    monkeypatch.setattr("ml.forecast_speed.features.ROOT", root)
    original_reader = pq.read_table
    opened = []

    def training_only(path, *args, **kwargs):
        assert Path(path) == current_input
        opened.append(Path(path))
        return original_reader(path, *args, **kwargs)

    monkeypatch.setattr(pq, "read_table", training_only)
    for scheme in ("70-15-15", "70-10-20"):
        current_input = base / "forecast_speed/splits" / scheme / "train.parquet"
        report = run(base, scheme, label="synthetic")
        assert report["label"] == "synthetic" and report["split"] == "train"
        assert report["scheme"] == scheme and report["eligible_origins"] == 18 * 11
        output = base / "forecast_speed/features" / scheme / "train.parquet"
        assert original_reader(output)["scheme"].unique().to_pylist() == [scheme]
        assert report["feature_file_checksum"] == "sha256:" + hashlib.sha256(output.read_bytes()).hexdigest()
        for horizon in (3, 6, 12):
            horizon_report = report["horizons"][str(horizon)]
            horizon_file = output.parent / horizon_report["file"]
            sample_table = original_reader(horizon_file)
            assert sample_table["horizon_min"].unique().to_pylist() == [horizon * 5]
            assert horizon_report["checksum"] == "sha256:" + hashlib.sha256(horizon_file.read_bytes()).hexdigest()
            assert sum(sample_table["sample_eligible"].to_pylist()) == (18 - horizon) * 11
            for counts in horizon_report["stations"].values():
                assert counts["origins"] == (
                    counts["eligible"]
                    + counts["target_outside_partition"]
                    + counts["target_missing_or_unavailable"]
                    + counts["feature_ineligible_with_valid_target"]
                )
        for counts in report["stations"].values():
            assert (
                counts["origins"]
                == counts["eligible"]
                + counts["warmup"]
                + counts["origin_missing_after_warmup"]
                + counts["history_missing_after_warmup"]
            )
    assert len(opened) == 2


def test_scheme_and_external_directory_guards():
    with pytest.raises(ValueError, match="scheme"):
        run(ROOT, "random")
    with pytest.raises(ValueError, match="external"):
        run(ROOT, "70-15-15")


def test_all_missing_and_short_histories_remain_unavailable():
    times, speeds = data(2)
    speeds[:] = np.nan
    table = features(times, speeds)
    assert not any(table["feature_eligible"].to_pylist())
    assert all(table[name].null_count == table.num_rows for name in SPEED_FEATURES)
