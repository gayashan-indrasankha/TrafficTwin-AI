"""Synthetic once-only test scoring; no real validation/test observations."""

import json
from datetime import UTC, datetime

import numpy as np
import pyarrow.parquet as pq
import pytest

from backend.app.services.contracts import contract_problems
from ingestion.sensors.grid import STEP
from ingestion.sensors.sources import PACIFIC, SR87
from ml.forecast_speed import test_evaluation as evaluation
from ml.forecast_speed.features import FEATURE_NAMES, HORIZONS_STEPS


class LagPredictor:
    def __init__(self, offset):
        self.offset = offset
        self.inputs = []

    def predict(self, X):
        self.inputs.append(X.copy())
        assert X.shape[1] == len(FEATURE_NAMES)
        return X[:, 0] + self.offset

    def fit(self, *args):
        pytest.fail("Test evaluation must never fit a model")


def example(stations=("a", "404452")):
    times = [datetime(2017, 1, 2, 8, tzinfo=UTC) + i * STEP for i in range(2080)]
    values = np.broadcast_to(np.arange(len(times))[:, None] + 10, (len(times), len(stations))).astype(float).copy()
    models = {h: {"rf": LagPredictor(1), "gbm": LagPredictor(-1)} for h in HORIZONS_STEPS}
    return times, values, models, times[2030], times[-1] + STEP


def score(times, values, models, start, end, stations=("a", "404452")):
    return evaluation.score_test(
        times, values, models, start=start, end=end, scheme="70-15-15", label="synthetic", stations=stations
    )


@pytest.mark.parametrize(
    "stamp,expected",
    [
        ("2017-05-29T05:55", False),
        ("2017-05-29T06:00", True),
        ("2017-05-29T09:55", True),
        ("2017-05-29T10:00", False),
        ("2017-06-03T08:00", False),
        ("2017-06-04T08:00", False),
        ("2017-01-02T06:00", True),
    ],
)
def test_peak_uses_pacific_target_time_weekdays_including_holidays_and_dst(stamp, expected):
    local = datetime.fromisoformat(stamp).replace(tzinfo=PACIFIC)
    assert evaluation.peak_flags([local.astimezone(UTC)]).tolist() == [expected]


def test_near_missing_includes_both_two_hour_endpoints_same_sensor_only():
    values = np.ones((70, 2))
    values[30, 0] = np.nan
    flags = evaluation.near_missing_flags(values)
    assert not flags[5, 0]  # 125 minutes before the missing reading
    assert flags[6, 0] and flags[30, 0] and flags[54, 0]
    assert not flags[55, 0]
    assert not flags[:, 1].any()
    # Source-boundary clipping never invents a gap outside the recorded range.
    assert not flags[0].any() and not flags[-1].any()


def test_hand_computed_metrics_shared_rows_and_scoring_only_sensor_sensitivity():
    args = example()
    rows, coverage, predictions = score(*args)
    for h in HORIZONS_STEPS:
        expected = {"rf": h - 1, "gbm": h + 1, "persistence": h, "seasonal_week_utc": 2016}
        for method, error in expected.items():
            row = next(
                r for r in rows if r["horizon_min"] == h * 5 and r["model"] == method and r["group"] == "overall"
            )
            assert row["n"] == 100
            assert row["MAE_kmh"] == pytest.approx(error)
            assert row["RMSE_kmh"] == pytest.approx(error)
            assert row["R2"] == pytest.approx(1 - error**2 / ((50**2 - 1) / 12))
            secondary = next(
                r for r in rows if r["horizon_min"] == h * 5 and r["model"] == method and r["group"] == "without_404452"
            )
            assert secondary["n"] == 50
            assert secondary["MAE_kmh"] == pytest.approx(error)
        assert sum(c["scored"] for c in coverage[str(h)]["stations"].values()) == 100
        table = predictions[h]
        assert table.num_rows == 100
        targets = table["target_utc"].to_pylist()
        assert targets[0] == args[3].strftime("%Y-%m-%dT%H:%M:%SZ")
        assert targets[-1] == (args[4] - STEP).strftime("%Y-%m-%dT%H:%M:%SZ")
        assert table["origin_utc"][0].as_py() < targets[0]
        assert len(args[2][h]["rf"].inputs) == len(args[2][h]["gbm"].inputs) == 1


def test_diagnostic_flags_do_not_change_predictions_or_primary_eligibility(monkeypatch):
    times, values, models, start, end = example()
    values[2035, 0] = np.nan
    values[16, 1] = np.nan  # A seasonal reference; never a new model-specific mask.
    rows, coverage, predictions = score(times, values, models, start, end)
    monkeypatch.setattr(evaluation, "near_missing_flags", lambda array: np.zeros_like(array, dtype=bool))
    monkeypatch.setattr(evaluation, "peak_flags", lambda stamps: np.ones(len(stamps), dtype=bool))
    rows2, coverage2, predictions2 = score(times, values, models, start, end)
    assert coverage == coverage2
    assert [r for r in rows if r["group"] == "overall"] == [r for r in rows2 if r["group"] == "overall"]
    for h in HORIZONS_STEPS:
        assert (
            predictions[h]
            .drop(["peak_target", "near_missing_target"])
            .equals(predictions2[h].drop(["peak_target", "near_missing_target"]))
        )
        for counts in coverage[str(h)]["stations"].values():
            assert counts["candidates"] == sum(
                counts[k]
                for k in (
                    "target_missing",
                    "feature_ineligible_with_valid_target",
                    "baseline_missing_with_valid_target_and_features",
                    "scored",
                )
            )
        assert len({r["n"] for r in rows if r["group"] == "overall" and r["horizon_min"] == h * 5}) == 1


def test_future_missingness_labels_targets_but_never_enters_origin_features():
    times, values, models, start, end = example()
    values[2050, 0] = np.nan
    _, _, predictions = score(times, values, models, start, end)
    table = predictions[3].to_pylist()
    first = next(row for row in table if row["location_id"] == "a")
    assert first["near_missing_target"]
    assert first["target_utc"] < times[2050].strftime("%Y-%m-%dT%H:%M:%SZ")
    assert first["rf_speed_kmh"] == values[2027, 0] + 1


def test_baseline_wins_and_constant_truth_are_not_hidden():
    times, values, models, start, end = example()
    values[:] = 50
    models = {h: {"rf": LagPredictor(100), "gbm": LagPredictor(-1)} for h in HORIZONS_STEPS}
    rows, _, _ = score(times, values, models, start, end)
    overall = [r for r in rows if r["group"] == "overall"]
    assert all(r["R2"] is None for r in overall)
    assert all(r["MAE_kmh"] == 0 for r in overall if r["model"] in ("persistence", "seasonal_week_utc"))
    assert all(r["MAE_kmh"] == 100 for r in overall if r["model"] == "rf")


def test_invalid_prediction_fails_without_dropping_pairs():
    args = example()
    args[2][3]["rf"].offset = np.nan
    with pytest.raises(ValueError, match="Invalid model predictions"):
        score(*args)


@pytest.fixture(params=["70-15-15", "70-10-20"])
def bundle(tmp_path, monkeypatch, request):
    root, base = tmp_path / "repo", tmp_path / "external"
    root.mkdir()
    scheme = request.param
    times, values, models, start, end = example(SR87)
    window = lambda a, b: a.isoformat() + "/" + b.isoformat()
    dataset = {
        "dataset_id": "synthetic-test-only",
        "source_url": "https://example.com/synthetic",
        "licence": "CC0-1.0",
        "splits": {f"{scheme}.validation": window(times[0], start), f"{scheme}.test": window(start, end)},
    }
    entries = [
        {"family": f, "horizon_min": h * 5, "model_id": f"synthetic-{f}-{h}"}
        for h in HORIZONS_STEPS
        for f in ("rf", "gbm")
    ]
    manifest = {"models": entries, "primary_models": {str(h * 5): f"synthetic-rf-{h}" for h in HORIZONS_STEPS}}
    monkeypatch.setattr(
        evaluation, "preflight", lambda *a, **kw: (dataset, manifest, models, {"freeze_commit": "synthetic-fixture"})
    )
    calls = []

    def read(path, a, b, *, label):
        assert scheme in path.parts
        assert path.name in {"validation.parquet", "test.parquet"}
        assert label == "synthetic"
        calls.append(path.name)
        keep = np.array([a <= t < b for t in times])
        return [t for t, chosen in zip(times, keep, strict=True) if chosen], values[keep]

    monkeypatch.setattr(evaluation, "read_training", read)
    folder = base / "forecast_speed/splits" / scheme
    folder.mkdir(parents=True)
    for name in ("validation", "test"):
        (folder / f"{name}.parquet").write_bytes(b"synthetic file bytes; reader is instrumented")
    return base, root, scheme, calls


def test_run_reads_selected_history_and_test_once_saves_predictions_and_valid_artifacts(bundle):
    base, root, scheme, calls = bundle
    result = evaluation.run(base, scheme, root=root, freeze_commit="synthetic", label="synthetic")
    assert calls == ["validation.parquet", "test.parquet"]
    run_dir = base / "forecast_speed/test_evaluation" / scheme
    assert json.loads((run_dir / "run.json").read_text())["status"] == "completed"
    for h in HORIZONS_STEPS:
        path = run_dir / f"predictions_{h * 5}min.parquet"
        assert pq.read_table(path).num_rows == result["predictions"][str(h * 5)]["n"]
        assert evaluation.checksum(path) == result["predictions"][str(h * 5)]["checksum"]
    output = root / "artifacts/forecast_speed" / scheme / "tt034"
    artifacts = list(output.glob("evaluation*.json"))
    assert len(artifacts) == 6
    for path in artifacts:
        artifact = json.loads(path.read_text())
        assert artifact["label"] == "synthetic"
        assert artifact["split"] == f"{scheme}.test"
        assert len(artifact["baselines"]) == 2
        assert not contract_problems("EvaluationArtifact", artifact)
    with pytest.raises(ValueError, match="refusing re-evaluation"):
        evaluation.run(base, scheme, root=root, freeze_commit="synthetic", label="synthetic")
    assert calls == ["validation.parquet", "test.parquet"]


def test_failed_run_keeps_reservation_and_refuses_retry(bundle, monkeypatch):
    base, root, scheme, _ = bundle

    def fail(*args, **kwargs):
        raise OSError("synthetic read failure")

    monkeypatch.setattr(evaluation, "read_training", fail)
    with pytest.raises(OSError, match="synthetic read failure"):
        evaluation.run(base, scheme, root=root, freeze_commit="synthetic", label="synthetic")
    ledger = json.loads((base / "forecast_speed/test_evaluation" / scheme / "run.json").read_text())
    assert ledger["status"] == "failed"
    with pytest.raises(ValueError, match="refusing re-evaluation"):
        evaluation.run(base, scheme, root=root, freeze_commit="synthetic", label="synthetic")


def test_preflight_failure_does_not_open_or_reserve_test(bundle, monkeypatch):
    base, root, scheme, calls = bundle

    def fail(*args, **kwargs):
        raise ValueError("frozen provenance mismatch")

    monkeypatch.setattr(evaluation, "preflight", fail)
    with pytest.raises(ValueError, match="frozen provenance mismatch"):
        evaluation.run(base, scheme, root=root, freeze_commit="synthetic", label="synthetic")
    assert calls == []
    assert not (base / "forecast_speed/test_evaluation" / scheme).exists()


def test_execution_freeze_rejects_uncommitted_protocol_change(tmp_path, monkeypatch):
    content = {}
    for name in ("docs/research/ML_PROTOCOL.md", "ml/forecast_speed/test_evaluation.py", "ml/common/evaluation.py"):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"frozen\r\n")
        content[name] = b"frozen\n"

    def git(args, **kwargs):
        return "a" * 40 if args[1] == "rev-parse" else content[args[-1].split(":", 1)[1]]

    monkeypatch.setattr(evaluation.subprocess, "check_output", git)
    assert evaluation.verify_execution_freeze("freeze", tmp_path) == "a" * 40
    (tmp_path / "docs/research/ML_PROTOCOL.md").write_text("changed\n")
    with pytest.raises(ValueError, match="differs"):
        evaluation.verify_execution_freeze("freeze", tmp_path)


@pytest.fixture
def frozen_metadata(tmp_path, monkeypatch):
    root, base = tmp_path / "repo", tmp_path / "external"
    dataset_path = root / "data/manifests/pems-bay-corridor.json"
    dataset_path.parent.mkdir(parents=True)
    dataset_path.write_text(json.dumps({"dataset_id": "synthetic-provenance"}))
    folder = root / "artifacts/forecast_speed/70-15-15/tt033"
    folder.mkdir(parents=True)
    train = base / "forecast_speed/splits/70-15-15/train.parquet"
    train.parent.mkdir(parents=True)
    train.write_bytes(b"synthetic train checksum fixture")
    validation = train.with_name("validation.parquet")
    validation.write_bytes(b"synthetic validation checksum fixture")
    selection = {
        "label": "synthetic",
        "dataset_id": "synthetic-provenance",
        "scheme": "70-15-15",
        "split": "70-15-15.validation",
        "horizons": {},
        "environment": {
            "code_checksums": {},
            "manifest_checksum": evaluation.text_checksum(dataset_path),
            "train_checksum": evaluation.checksum(train),
            "validation_checksum": evaluation.checksum(validation),
        },
    }
    manifest = {
        "scheme": "70-15-15",
        "dataset_id": "synthetic-provenance",
        "label": "synthetic",
        "seed": 42,
        "training_checksum": evaluation.checksum(train),
        "dataset_manifest_checksum": evaluation.text_checksum(dataset_path),
        "models": [],
        "primary_models": {},
    }
    for h in HORIZONS_STEPS:
        trials = [{"id": family, "params": {"synthetic": family}} for family in ("rf", "gbm")]
        selection["horizons"][str(h)] = {
            "selected_by_family": {"rf": "rf", "gbm": "gbm"},
            "selected_overall": "rf",
            "trials": trials,
        }
        for trial in trials:
            family = trial["id"]
            manifest["models"].append(
                {
                    "family": family,
                    "horizon_min": h * 5,
                    "model_id": f"synthetic-{family}-{h}",
                    "selected_trial": family,
                    "params": trial["params"].copy(),
                    "checksum": "synthetic-checksum",
                }
            )
        manifest["primary_models"][str(h * 5)] = f"synthetic-rf-{h}"
    selection_path = folder / "trials_validation.json"
    selection_path.write_text(json.dumps(selection))
    (folder / "search_space.json").write_text('{"synthetic":true}')
    manifest["selection_checksum"] = evaluation.text_checksum(selection_path)
    manifest["search_checksum"] = evaluation.text_checksum(folder / "search_space.json")
    manifest_path = folder / "model_manifest.json"
    manifest_path.write_text(json.dumps(manifest))
    (root / "docs/research").mkdir(parents=True)
    (root / "docs/research/ML_PROTOCOL.md").write_text("synthetic frozen protocol")
    loaded = []

    def load(base, manifest, model_id):
        loaded.append(model_id)
        return LagPredictor(1)

    monkeypatch.setattr(evaluation, "load_model", load)
    monkeypatch.setattr(
        evaluation, "read_training", lambda *a, **kw: pytest.fail("Preflight must not parse observations")
    )
    return base, root, manifest_path, loaded


def test_native_preflight_checks_frozen_metadata_without_opening_test(frozen_metadata):
    base, root, _, loaded = frozen_metadata
    dataset, manifest, models, provenance = evaluation.preflight(
        base, "70-15-15", root, label="synthetic", freeze_commit="synthetic"
    )
    assert dataset["dataset_id"] == manifest["dataset_id"]
    assert len(loaded) == 6
    assert set(models) == set(HORIZONS_STEPS)
    assert provenance["freeze_commit"] == "synthetic-fixture"


def test_observed_source_uses_forecast_replay_package_label(frozen_metadata, monkeypatch):
    base, root, path, _ = frozen_metadata
    manifest = json.loads(path.read_text())
    manifest["label"] = "forecast_replay"
    selection_path = path.with_name("trials_validation.json")
    selection = json.loads(selection_path.read_text())
    selection["label"] = "forecast_replay"
    selection_path.write_text(json.dumps(selection))
    manifest["selection_checksum"] = evaluation.text_checksum(selection_path)
    path.write_text(json.dumps(manifest))
    monkeypatch.setattr(evaluation, "verify_execution_freeze", lambda *args: "a" * 40)
    _, _, models, provenance = evaluation.preflight(base, "70-15-15", root, label="observed", freeze_commit="freeze")
    assert len(models) == 3
    assert provenance["freeze_commit"] == "a" * 40


@pytest.mark.parametrize(
    "change", ["dataset", "scheme", "selection_checksum", "params", "primary", "incomplete_models", "training_checksum"]
)
def test_native_preflight_rejects_provenance_drift(frozen_metadata, change):
    base, root, path, _ = frozen_metadata
    manifest = json.loads(path.read_text())
    if change == "dataset":
        manifest["dataset_id"] = "different"
    elif change == "scheme":
        manifest["scheme"] = "70-10-20"
    elif change == "selection_checksum":
        manifest["selection_checksum"] = "sha256:wrong"
    elif change == "params":
        manifest["models"][0]["params"] = {"synthetic": "changed"}
    elif change == "primary":
        manifest["primary_models"]["15"] = "wrong"
    elif change == "incomplete_models":
        manifest["models"].pop()
    elif change == "training_checksum":
        manifest["training_checksum"] = "sha256:wrong"
    path.write_text(json.dumps(manifest))
    with pytest.raises(ValueError):
        evaluation.preflight(base, "70-15-15", root, label="synthetic", freeze_commit="synthetic")
