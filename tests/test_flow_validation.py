"""Synthetic checks of RQ5 validation masks, alignment and reporting."""

import json
from datetime import datetime

import numpy as np
import pytest

from ingestion.sensors.grid import STEP
from ingestion.sensors.sources import PACIFIC, SR87
from ml.forecast_flow import validation as flow


def example():
    # Friday through Sunday in train, Monday in validation.
    start = datetime(2019, 1, 4, tzinfo=PACIFIC)
    times = [start + i * STEP for i in range(3 * 288 + 24)]
    train = np.repeat([10.0, 40.0, 70.0], 288)[:, None]
    return times, train, np.full((24, 1), 20.0)


def test_station_clock_slot_and_day_type_ignore_nulls_but_keep_zeros():
    times, train, val = example()
    train[3] = 0
    train[291] = np.nan
    train = np.column_stack([train, np.full(len(train), 90.0)])
    val = np.column_stack([val, val])
    val[3:] = 999
    minutes, truth, pred, keep, _, _ = next(flow.samples(times, train, val))
    assert minutes == 15 and truth[0, 0] == 999 and keep[0].all()
    np.testing.assert_equal(pred["persistence"][0], [20, 20])
    np.testing.assert_equal(pred["historical_mean"][0], [35, 90])
    np.testing.assert_equal(pred["weekday_weekend_mean"][0], [0, 90])


def test_missing_origin_target_history_and_unavailable_mean():
    times, train, val = example()
    train[3] = np.nan  # No weekday mean at 00:15.
    val[5] = np.nan
    for minutes, truth, _, keep, _, counts in flow.samples(times, train, val):
        h = minutes // 5
        assert len(truth) == len(val) - h
        assert counts["outside"][0] == h
        assert sum(v[0] for v in counts.values()) + keep.sum() == len(val)
        assert not keep[5:18].any()
        if h == 3:
            assert not keep[0] and not keep[2]
            assert counts["mean"][0] == 1 and keep[18]


def test_zero_runs_filter_targets_only_and_primary_selection_stays_fixed():
    times, train, val = example()
    val[:12] = 0
    _, audit = flow.score(times, train, val, ["a"])
    for h in (3, 6, 12):
        row = audit[str(5 * h)]
        assert row["all"]["n"] == 24 - h and row["without_long_zeros"]["n"] == 12
        assert row["stations"]["a"]["removed"] == 12 - h
        assert row["all"]["scores"]["persistence"]["MAE"] == pytest.approx(20 * h / (24 - h))
    assert audit["15"]["selected"] == "persistence"
    assert audit["60"]["selected"] == "weekday_weekend_mean"


def test_tie_order_and_unavailable_sensitivity():
    times, train, val = example()
    train[:] = val[:] = 0
    _, audit = flow.score(times, train, val, ["a"])
    assert audit["15"]["selected"] == "persistence"
    assert audit["15"]["without_long_zeros"] == {"n": 0, "scores": None}
    val[:] = np.nan
    with pytest.raises(ValueError, match="No eligible"):
        flow.score(times, train, val, ["a"])


def test_run_reads_only_approved_windows_and_writes_both_views(tmp_path, monkeypatch):
    times, train, val = example()
    windows = []

    def fake_grid(path, start, end):
        windows.append((start.isoformat(), end.isoformat()))
        data = train if len(windows) == 1 else val
        return (times[: len(train)] if data is train else times[len(train) :]), np.repeat(data, len(SR87), axis=1)

    monkeypatch.setattr(flow, "read_grid", fake_grid)
    flow.run(tmp_path, tmp_path)
    assert windows == [
        ("2019-01-01T08:00:00+00:00", "2019-09-01T07:00:00+00:00"),
        ("2019-09-01T07:00:00+00:00", "2019-11-01T07:00:00+00:00"),
    ]
    for view in ("all", "without_long_zeros"):
        artifact = json.loads((tmp_path / f"evaluation_validation_{view}.json").read_text())
        assert artifact["split"] == "validation" and len(artifact["baselines"]) == 2
        assert {r["horizon_min"] for r in artifact["metrics"]} == {15, 30, 60}
