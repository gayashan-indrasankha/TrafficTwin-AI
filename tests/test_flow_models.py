"""Synthetic RQ5 data. Never open the held-out release in tests."""

from datetime import datetime

import numpy as np
import pytest

from ingestion.sensors.grid import STEP
from ingestion.sensors.sources import PACIFIC
from ml.forecast_flow import train


@pytest.mark.parametrize("h", [3, 6, 12])
def test_direct_design_has_no_future_values(h):
    times = [datetime(2019, 1, 4, 23, tzinfo=PACIFIC) + i * STEP for i in range(40)]
    values = np.arange(80, dtype=float).reshape(40, 2)
    x, mask = train.design(times, values, h)
    assert not mask[:12].any() and mask[12:].all()
    assert len(x) == 40 - h
    assert x[12, 1, 0] == values[12, 1] and x[12, 1, 5] == values[0, 1]
    assert x[12, 1, 6] == values[9:12, 1].mean()
    assert list(x[12, 1, -4:]) == [1, h, 5, 1]
    values[13:] = 999
    np.testing.assert_equal(train.design(times, values, h)[0][12], x[12])


def test_prior_only_for_warmup():
    times = [datetime(2019, 1, 1, tzinfo=PACIFIC) + i * STEP for i in range(24)]
    earlier = np.ones((20, 2))
    earlier[-1, 0] = np.nan
    x, mask = train.design(times, np.zeros((24, 2)), 3, earlier)
    assert not mask[:12, 0].any() and mask[12:, 0].all() and mask[:, 1].all()
    assert x[0, 1, 0] == 0 and x[0, 1, 6] == 1


def test_fixed_search_and_external_storage():
    models = dict(train.candidates())
    assert list(models) == ["rf12", "rf18", "gb31", "gb63"]
    assert all(m.random_state == 42 for m in models.values())
    assert not models["gb31"].early_stopping
    with pytest.raises(ValueError):
        train.paths(train.ROOT)


def test_tuning_never_requests_test(monkeypatch, tmp_path):
    def fake_window(path, split):
        calls.append(split)
        if split == "validation":
            raise RuntimeError("stop before fitting")
        return [], np.zeros((20, 11))

    calls = []
    monkeypatch.setattr(train, "window", fake_window)
    monkeypatch.setattr(train, "OUTPUT", tmp_path)
    with pytest.raises(RuntimeError, match="before fitting"):
        train.run(tmp_path)
    assert calls == ["train", "validation"]
