"""Synthetic direct-model fits and training-only boundary tests."""

import json
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor

from ingestion.sensors.grid import STEP
from ingestion.sensors.run import ROOT, SCHEMA
from ingestion.sensors.sources import SPEED, SR87
from ml.forecast_speed import train
from ml.forecast_speed.features import FEATURE_NAMES


def example(count=80):
    times = [SPEED.start + i * STEP for i in range(count)]
    speeds = np.column_stack([np.arange(count) + 1, np.arange(count) + 101]).astype(float)
    return times, speeds


def fit(times, speeds, end=None):
    return train.fit_direct(
        times,
        speeds,
        start=times[0],
        end=end or times[-1] + STEP,
        scheme="70-10-20",
        label="synthetic",
        stations=("a", "b"),
    )


def test_six_independent_scalar_models_and_reproducible_predictions():
    times, speeds = example()
    models, metadata = fit(times, speeds)
    repeated, _ = fit(times, speeds)
    assert len({id(m) for family in models.values() for m in family.values()}) == 6
    assert metadata["seed"] == 42 and metadata["feature_names"] == list(FEATURE_NAMES)
    assert metadata["label"] == "synthetic" and metadata["scheme"] == "70-10-20"
    assert metadata["supported_sensors"] == ["a", "b"]
    for h in (3, 6, 12):
        assert isinstance(models[h]["rf"], RandomForestRegressor)
        assert models[h]["rf"].max_samples == 0.2 and models[h]["rf"].n_jobs == 1
        assert isinstance(models[h]["gbm"], HistGradientBoostingRegressor)
        assert models[h]["gbm"].get_params()["early_stopping"] is False
        assert metadata["horizons"][str(h)]["fit_pairs"] == (80 - 12 - h) * 2
        for family, model in models[h].items():
            assert model.n_features_in_ == len(FEATURE_NAMES)
            assert model.get_params()["random_state"] == 42
            probe = np.ones((2, len(FEATURE_NAMES)))
            prediction = model.predict(probe)
            assert prediction.shape == (2,) and np.isfinite(prediction).all()
            np.testing.assert_allclose(prediction, repeated[h][family].predict(probe), rtol=0, atol=0)


def test_estimator_receives_only_ordered_origin_features_and_exact_horizon_truth(monkeypatch):
    captures = []

    class Recorder:
        def fit(self, X, y):
            captures.append((X.copy(), y.copy()))

        def get_params(self):
            return {}

    monkeypatch.setattr(train, "estimators", lambda: {"rf": Recorder(), "gbm": Recorder()})
    times, speeds = example()
    fit(times, speeds)
    assert len(captures) == 6
    for i, h in enumerate((3, 6, 12)):
        X, y = captures[2 * i]
        # Origin index 12, first station; excludes target/horizon/ID metadata.
        np.testing.assert_allclose(X[0, :9], [13, 12, 11, 10, 7, 1, 11, 9.5, 6.5])
        assert X.shape == ((80 - 12 - h) * 2, 13)
        np.testing.assert_array_equal(y[:2], [13 + h, 113 + h])
        np.testing.assert_array_equal(captures[2 * i + 1][0], X)
        np.testing.assert_array_equal(captures[2 * i + 1][1], y)


def test_future_partition_poisoning_does_not_change_training_fit():
    times, speeds = example()
    end = times[60]
    models, metadata = fit(times, speeds, end=end)
    speeds[60:] = 1_000_000
    changed, changed_metadata = fit(times, speeds, end=end)
    assert metadata == changed_metadata
    for h in (3, 6, 12):
        assert metadata["horizons"][str(h)]["fit_pairs"] == (60 - 12 - h) * 2
        for family in ("rf", "gbm"):
            probe = np.ones((3, 13))
            np.testing.assert_array_equal(models[h][family].predict(probe), changed[h][family].predict(probe))


def test_missing_target_and_history_are_excluded_not_imputed(monkeypatch):
    class FiniteOnly:
        def fit(self, X, y):
            assert np.isfinite(X).all() and np.isfinite(y).all()

        def get_params(self):
            return {}

    monkeypatch.setattr(train, "estimators", lambda: {"rf": FiniteOnly(), "gbm": FiniteOnly()})
    times, speeds = example()
    speeds[30, 0] = np.nan
    _, metadata = fit(times, speeds)
    for h in (3, 6, 12):
        counts = metadata["horizons"][str(h)]
        assert counts["per_sensor"]["a"] == 80 - 12 - h - 14
        assert counts["per_sensor"]["b"] == 80 - 12 - h
        assert counts["fit_pairs"] + counts["excluded"] == counts["origins"]


def test_missing_sensor_or_short_training_window_fails(monkeypatch):
    monkeypatch.setattr(train, "estimators", lambda: pytest.fail("Invalid inputs must fail before any fit"))
    times, speeds = example()
    speeds[:, 0] = np.nan
    with pytest.raises(ValueError, match="every sensor"):
        fit(times, speeds)
    times, speeds = example(20)
    with pytest.raises(ValueError, match="every sensor"):
        fit(times, speeds)


def test_runner_reads_only_selected_train_file(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    manifest_dir = repo / "data/manifests"
    manifest_dir.mkdir(parents=True)
    base = tmp_path / "external"
    start, end = SPEED.start, SPEED.start + 80 * STEP
    (manifest_dir / "pems-bay-corridor.json").write_text(
        json.dumps(
            {
                "dataset_id": "synthetic-training",
                "source_url": "https://example.com/synthetic",
                "licence": "CC0-1.0",
                "splits": {"70-10-20.train": f"{start.isoformat()}/{end.isoformat()}"},
            }
        )
    )
    folder = base / "forecast_speed/splits/70-10-20"
    folder.mkdir(parents=True)
    rows = [SPEED.observation(s, start + i * STEP, 10 + i, "valid", "synthetic") for i in range(80) for s in SR87]
    path = folder / "train.parquet"
    pq.write_table(pa.Table.from_pylist(rows, schema=SCHEMA), path)
    for held_out in ("validation", "test"):
        (folder / f"{held_out}.parquet").write_bytes(b"Forbidden held-out data")
    reader, opened = pq.read_table, []

    def guarded(source, *args, **kwargs):
        assert Path(source) == path
        opened.append(source)
        return reader(source, *args, **kwargs)

    monkeypatch.setattr(pq, "read_table", guarded)
    monkeypatch.setattr(train, "ROOT", repo)
    models, metadata = train.run(base, "70-10-20", label="synthetic")
    assert len(opened) == 1 and len(models) == 3
    assert metadata["source_file_checksum"] == train.checksum(path)
    assert metadata["dataset_id"] == "synthetic-training"
    assert metadata["training_end_utc_exclusive"] == end.strftime("%Y-%m-%dT%H:%M:%SZ")
    assert not (base / "forecast_speed/models").exists()


def test_scheme_and_external_path_guards():
    with pytest.raises(ValueError, match="scheme"):
        train.run(ROOT, "random")
    with pytest.raises(ValueError, match="external"):
        train.run(ROOT, "70-10-20")
