"""Synthetic dry run of all horizons, common masks and the one-use guard."""

import json
from datetime import datetime

import numpy as np
import pytest

from ingestion.sensors.grid import STEP
from ingestion.sensors.sources import PACIFIC, SR87
from ml.forecast_flow import final


class Repeat:
    def predict(self, x):
        return x[:, 0]


def test_paired_days_and_model_integrity(tmp_path):
    times = [datetime(2019, 1, 1, tzinfo=PACIFIC) + i * STEP for i in range(3000)]
    delta = np.full((3000, 2), -3.0)
    assert final.interval(times, delta, np.ones_like(delta, dtype=bool)) == [-3.0, -3.0]
    (tmp_path / "flow_15.pkl").write_bytes(b"wrong file")
    with pytest.raises(ValueError, match="frozen selection"):
        final.verified_models(tmp_path, {"15": {"sha256": "unknown"}})


def test_single_replay(monkeypatch, tmp_path):
    folder = tmp_path / "models"
    folder.mkdir()
    monkeypatch.setattr(final, "OUTPUT", tmp_path)
    monkeypatch.setattr(final, "paths", lambda base: (None, folder))
    (tmp_path / "freeze.json").write_text(json.dumps({"commit": "demo", "files": {}}))
    spec = {
        "sklearn": final.sklearn.__version__,
        "stations": list(SR87),
        "horizons": {k: {"baseline": "persistence"} for k in ["15", "30", "60"]},
    }
    (tmp_path / "selection.json").write_text(json.dumps(spec))
    monkeypatch.setattr(final, "verified_models", lambda *args: {k: Repeat() for k in spec["horizons"]})
    calls = []

    def fake_window(path, split):
        calls.append(split)
        start = datetime(2019, 1, 1, tzinfo=PACIFIC)
        values = np.full((288, len(SR87)), 10.0)
        if split == "validation":
            values[-1, 0] = np.nan
        if split == "test":
            values[:12, 1] = 0
        return [start + i * STEP for i in range(288)], values

    monkeypatch.setattr(final, "window", fake_window)
    final.run(tmp_path)
    audit = json.loads((tmp_path / "test_analysis.json").read_text())["horizons_min"]
    assert audit["15"]["stations"][SR87[0]]["excluded"]["history"] == 12
    assert audit["15"]["stations"][SR87[1]]["removed"] == 9
    assert audit["15"]["mae_difference_ci"] == [0, 0]
    assert audit["15"]["all"]["historical_mean"]["mae"] == pytest.approx(90 / (285 * 11 - 12))
    with pytest.raises(FileExistsError):
        final.run(tmp_path)
    assert calls == ["train", "validation", "test"]
