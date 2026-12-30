"""Synthetic validation-only selection, fixed-cohort and read-guard tests."""

import json
from copy import deepcopy
from pathlib import Path
from typing import ClassVar

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from sklearn.base import BaseEstimator

from ingestion.sensors.grid import STEP
from ingestion.sensors.run import ROOT, SCHEMA
from ingestion.sensors.sources import SPEED, SR87
from ml.forecast_speed import tune
from ml.forecast_speed.validation import checksum, score_validation


class Recorder(BaseEstimator):
    fits: ClassVar[list] = []

    def __init__(self, max_depth=12, max_leaf_nodes=31):
        self.max_depth = max_depth
        self.max_leaf_nodes = max_leaf_nodes

    def fit(self, X, y):
        type(self).fits.append((X.copy(), y.copy()))
        self.value_ = y.mean()
        return self

    def predict(self, X):
        return np.full(len(X), self.value_)


def example(stations=("a", "b")):
    times = [SPEED.start + i * STEP for i in range(2068)]
    values = np.broadcast_to(np.arange(2068)[:, None] + 1, (2068, len(stations))).astype(float).copy()
    boundary = times[2028]
    end = times[-1] + STEP
    _, coverage, _ = score_validation(
        times, values, start=boundary, end=end, scheme="70-10-20", label="synthetic", stations=stations
    )
    return times, values, boundary, end, coverage


def test_declared_space_has_two_candidates_per_family_and_no_internal_validation():
    space = tune.search_space()
    assert [t["id"] for t in space["trials"]] == ["rf_d8", "rf_d12", "gbm_l15", "gbm_l31"]
    assert space["seed"] == 42
    for trial in space["trials"]:
        assert trial["full_params"]["random_state"] == 42
        if trial["family"] == "gbm":
            assert trial["full_params"]["early_stopping"] is False
        else:
            assert trial["full_params"]["n_jobs"] == 1


def test_selection_is_mae_then_rmse_then_protocol_order():
    trials = [
        {"id": "a", "family": "rf", "MAE_kmh": 2, "RMSE_kmh": 3, "order": 0},
        {"id": "b", "family": "rf", "MAE_kmh": 1, "RMSE_kmh": 4, "order": 1},
        {"id": "c", "family": "gbm", "MAE_kmh": 1, "RMSE_kmh": 2, "order": 2},
        {"id": "d", "family": "gbm", "MAE_kmh": 1, "RMSE_kmh": 2, "order": 3},
    ]
    assert tune.select_trial(trials, "rf") == "b"
    assert tune.select_trial(list(reversed(trials))) == "c"
    with pytest.raises(ValueError):
        tune.select_trial(trials, "unknown")


def test_all_trials_fit_train_only_and_score_identical_validation_pairs(monkeypatch):
    times, values, start, end, coverage = example()
    Recorder.fits = []
    monkeypatch.setattr(tune, "estimators", lambda: {"rf": Recorder(), "gbm": Recorder()})
    models, report = tune.tune(
        times[:2028],
        values[:2028],
        times[2028:],
        values[2028:],
        train_start=times[0],
        start=start,
        end=end,
        scheme="70-10-20",
        label="synthetic",
        reference_coverage=coverage,
        stations=("a", "b"),
    )
    assert len(Recorder.fits) == 12 and report["coverage"] == coverage
    for index, h in enumerate((3, 6, 12)):
        for X, y in Recorder.fits[index * 4 : index * 4 + 4]:
            assert X.shape == ((2028 - 12 - h) * 2, 13)
            assert y.max() == 2028 and y.min() == 13 + h
            np.testing.assert_array_equal(X[0, :6], [13, 12, 11, 10, 7, 1])
        assert len({t["validation_pairs"] for t in report["horizons"][str(h)]["trials"]}) == 1
        assert report["horizons"][str(h)]["selected_by_family"] == {"rf": "rf_d8", "gbm": "gbm_l15"}
        assert len(models[h]) == 2
    assert len(report["rows"]) == 3 * 4 * 3
    # The intentionally weak recorded models lose to persistence; results stay present.
    model_row = next(r for r in report["rows"] if r["model_id"] == "rf_d8")
    baseline = next(
        r
        for r in report["rows"]
        if r["model_id"] == "persistence"
        and r["horizon_min"] == model_row["horizon_min"]
        and r["sensor"] == model_row["sensor"]
    )
    assert model_row["MAE_kmh"] > baseline["MAE_kmh"]


def test_changed_cohort_fails_before_any_model_fit(monkeypatch):
    times, values, start, end, coverage = example()
    changed = deepcopy(coverage)
    changed["3"]["stations"]["a"]["scored_keys_checksum"] = "changed"
    monkeypatch.setattr(tune, "estimators", lambda: pytest.fail("Must reject cohort before fitting"))
    with pytest.raises(ValueError, match="coverage differs"):
        tune.tune(
            times[:2028],
            values[:2028],
            times[2028:],
            values[2028:],
            train_start=times[0],
            start=start,
            end=end,
            scheme="70-10-20",
            label="synthetic",
            reference_coverage=changed,
            stations=("a", "b"),
        )


@pytest.mark.parametrize("scheme", ["70-10-20", "70-15-15"])
def test_runner_uses_own_train_validation_writes_search_before_fit_and_no_models(tmp_path, monkeypatch, scheme):
    times, values, start, end, _ = example(SR87)
    _, coverage, _ = score_validation(times, values, start=start, end=end, scheme=scheme, label="synthetic")
    repo = tmp_path / "repo"
    manifest_dir = repo / "data/manifests"
    manifest_dir.mkdir(parents=True)
    base = tmp_path / "external"
    folder = base / "forecast_speed/splits" / scheme
    folder.mkdir(parents=True)
    manifest = {
        "dataset_id": "synthetic-speed",
        "source_url": "https://example.com/synthetic",
        "licence": "CC0-1.0",
        "splits": {
            f"{scheme}.train": f"{times[0].isoformat()}/{start.isoformat()}",
            f"{scheme}.validation": f"{start.isoformat()}/{end.isoformat()}",
        },
    }
    (manifest_dir / "pems-bay-corridor.json").write_text(json.dumps(manifest))
    for name, first, last in (("train", 0, 2028), ("validation", 2028, 2068)):
        rows = [
            SPEED.observation(s, times[i], float(values[i, j]), "valid", "synthetic")
            for i in range(first, last)
            for j, s in enumerate(SR87)
        ]
        pq.write_table(pa.Table.from_pylist(rows, schema=SCHEMA), folder / f"{name}.parquet")
    (folder / "test.parquet").write_bytes(b"Forbidden test data")
    reference_dir = repo / "artifacts/forecast_speed" / scheme
    reference_dir.mkdir(parents=True)
    (reference_dir / "coverage_validation.json").write_text(
        json.dumps(
            {
                "coverage": coverage,
                "environment": {
                    f"{name}_file_checksum": checksum(folder / f"{name}.parquet") for name in ("train", "validation")
                },
            }
        )
    )
    reader, opened = pq.read_table, []

    def guarded(path, *args, **kwargs):
        assert Path(path) in (folder / "train.parquet", folder / "validation.parquet")
        opened.append(Path(path))
        return reader(path, *args, **kwargs)

    output = tmp_path / "output" / scheme
    monkeypatch.setattr(pq, "read_table", guarded)
    monkeypatch.setattr(tune, "ROOT", repo)
    monkeypatch.setattr(tune, "estimators", lambda: {"rf": Recorder(), "gbm": Recorder()})
    original_fit = Recorder.fit

    def checked_fit(self, X, y):
        assert (output / "search_space.json").is_file()
        assert y.max() <= 2028
        return original_fit(self, X, y)

    monkeypatch.setattr(Recorder, "fit", checked_fit)
    _, report = tune.run(base, scheme, output_dir=output, label="synthetic")
    assert opened == [folder / "train.parquet", folder / "validation.parquet"]
    assert report["label"] == "synthetic" and report["split"] == f"{scheme}.validation"
    assert len(report["rows"]) == 144
    assert {p.name for p in output.iterdir()} == {"search_space.json", "trials_validation.json", "validation_models.md"}
    assert json.loads((output / "trials_validation.json").read_text())["coverage"] == coverage
    with pytest.raises(ValueError, match="already recorded"):
        tune.run(base, scheme, output_dir=output, label="synthetic")


def test_runner_path_and_scheme_guards():
    with pytest.raises(ValueError, match="scheme"):
        tune.run(ROOT, "unknown")
    with pytest.raises(ValueError, match="external"):
        tune.run(ROOT, "70-10-20")
