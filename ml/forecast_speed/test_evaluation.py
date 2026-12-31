"""TT-033 follow-up: prepare frozen-model scoring with fixed diagnostic groups.

No fit, tuning or model selection. Per-pair predictions remain outside Git.
The CLI requires the committed pre-test freeze and never overwrites a run.
"""

import argparse
import hashlib
import json
import platform
import subprocess
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

from ingestion.sensors.grid import STEP
from ingestion.sensors.run import ROOT
from ingestion.sensors.sources import PACIFIC, SR87
from ml.common.evaluation import regression_metrics, write_evaluation_artifact
from ml.forecast_speed.baselines import PREDICTION_COLUMNS, WEEK_STEPS, build_baselines
from ml.forecast_speed.eda import read_training
from ml.forecast_speed.features import FEATURE_NAMES, HORIZONS_STEPS, build_horizons
from ml.forecast_speed.package import load_model, matches_frozen_text, text_checksum, verify_frozen_text
from ml.forecast_speed.splits import SCHEMES
from ml.forecast_speed.validation import checksum

CONFIG = {
    "confirmed_date": "2026-12-31",
    "peak": "target time, America/Los_Angeles, Mon-Fri [06:00,10:00); weekday holidays included",
    "near_missing": "same sensor missing in [target-120min,target+120min], inclusive; retrospective only",
    "near_missing_radius_steps": 24,
    "source_edges": "diagnostic context clipped to available recorded observations",
    "mask": "test target, finite truth, complete origin features, both baselines finite; unchanged for every model",
    "sensor_sensitivity": "primary all 11; secondary removes only 404452 scoring targets from the same pairs",
    "flat_speeds": "retain; no additional analysis or exclusions",
    "selection": "frozen TT-033 RF and GBM per horizon, primary identity retained; no refit or test selection",
}
LIMITATIONS = [
    "One SR-87 corridor and one recorded period; no claim of live or other-road generalisation.",
    "Reported speeds are forecast_replay; missing values remain missing and all methods share a fixed cohort.",
    "Weekday holidays count as weekdays; Memorial Day 2017-05-29 occurs in the 70-10-20 test period.",
    "Peak means target-time weekday [06:00,10:00) Pacific low speeds, not measured traffic volume. The corridor rule misses sensor-specific evening slowdown at 404453.",
    "Near-missing groups use same-sensor missingness within two hours either side of target retrospectively. This flag never enters features or scoring eligibility; small groups do not support strong conclusions.",
    "Positive flat runs retained. Sensor 404452 has unusually repetitive training data; cause unconfirmed. Its secondary exclusion is scoring-only; models were trained with it.",
    "Rolling-origin replay allows earlier observed partition readings as history. Target membership is half-open; origins may precede the test start.",
    "The seasonal baseline is an exact 2016-step UTC offset from target time, not a DST-corrected Pacific calendar lookup.",
    "Both split schemes overlap across roles; frozen independent validation selections are unchanged after test access.",
]


def _json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def peak_flags(target_times):
    local = [t.astimezone(PACIFIC) for t in target_times]
    return np.array([t.weekday() < 5 and 6 <= t.hour < 10 for t in local], dtype=bool)


def near_missing_flags(speeds):
    """One flag per target/sensor, including both +/-24-step endpoints."""
    missing = ~np.isfinite(speeds)
    cumulative = np.vstack([np.zeros((1, missing.shape[1]), dtype=int), np.cumsum(missing, axis=0)])
    index = np.arange(len(speeds))
    left = np.maximum(0, index - CONFIG["near_missing_radius_steps"])
    right = np.minimum(len(speeds), index + CONFIG["near_missing_radius_steps"] + 1)
    return cumulative[right] - cumulative[left] > 0


def score_test(times, speeds, models, *, start, end, scheme, label, stations=SR87):
    """Predict once per frozen estimator and score all methods on common pairs."""
    tables = build_horizons(times, speeds, start=start, end=end, scheme=scheme, label=label, stations=stations)
    baselines = build_baselines(times, speeds, scheme=scheme, label=label, stations=stations)
    near = near_missing_flags(speeds)
    rows, coverage, predictions = [], {}, {}
    for h in HORIZONS_STEPS:
        table = tables[h]
        actual = table["target_speed_kmh"].to_numpy()
        candidate = table["target_in_partition"].to_numpy()
        feature_ok = table["feature_eligible"].to_numpy()
        actual_ok = np.isfinite(actual)
        p, s = (baselines[h][name].to_numpy() for name in PREDICTION_COLUMNS)
        baseline_ok = np.isfinite(p) & np.isfinite(s)
        keep = candidate & actual_ok & feature_ok & baseline_ok
        if not keep.any():
            raise ValueError(f"No common test pairs at {h} steps")
        stations_array = table["location_id"].to_numpy()
        origin = table["origin_utc"].to_numpy()
        target = table["target_utc"].to_numpy()
        counts = {}
        for station in stations:
            group = stations_array == station
            chosen = keep & group
            if not chosen.any():
                raise ValueError(f"No common test pairs for {station} at {h} steps")
            keys = "".join(f"{station}|{o}|{t}\n" for o, t in zip(origin[chosen], target[chosen], strict=True))
            counts[station] = {
                "candidates": int((candidate & group).sum()),
                "target_missing": int((candidate & group & ~actual_ok).sum()),
                "feature_ineligible_with_valid_target": int((candidate & group & actual_ok & ~feature_ok).sum()),
                "baseline_missing_with_valid_target_and_features": int(
                    (candidate & group & actual_ok & feature_ok & ~baseline_ok).sum()
                ),
                "scored": int(chosen.sum()),
                "scored_keys_checksum": "sha256:" + hashlib.sha256(keys.encode()).hexdigest(),
                "first_target_utc": str(target[chosen][0]),
                "last_target_utc": str(target[chosen][-1]),
            }
        coverage[str(h)] = {"horizon_min": h * 5, "stations": counts}
        X = np.column_stack([table[name].to_numpy()[keep] for name in FEATURE_NAMES])
        predicted = {"persistence": p[keep], "seasonal_week_utc": s[keep]}
        for family in ("rf", "gbm"):
            predicted[family] = np.asarray(models[h][family].predict(X), dtype=float)
            if predicted[family].shape != (int(keep.sum()),) or not np.isfinite(predicted[family]).all():
                raise ValueError("Invalid model predictions; no model-specific exclusions permitted")
        targets = [t + h * STEP for t in times]
        peak = np.repeat(peak_flags(targets), len(stations))[keep]
        near_target = near[np.minimum(np.arange(len(times)) + h, len(times) - 1)].ravel()[keep]
        locations = stations_array[keep]
        groups = {
            "overall": np.ones(len(locations), dtype=bool),
            **{f"sensor:{station}": locations == station for station in stations},
            "peak": peak,
            "off_peak": ~peak,
            "near_missing": near_target,
            "not_near_missing": ~near_target,
            "without_404452": locations != "404452",
        }
        truth = actual[keep]
        for name, estimate in predicted.items():
            for group, selected in groups.items():
                n = int(selected.sum())
                scores = (
                    regression_metrics(truth[selected], estimate[selected])
                    if n
                    else {"MAE": None, "RMSE": None, "R2": None}
                )
                rows.append(
                    {
                        "horizon_min": h * 5,
                        "model": name,
                        "group": group,
                        "n": n,
                        "MAE_kmh": scores["MAE"],
                        "RMSE_kmh": scores["RMSE"],
                        "R2": scores["R2"],
                    }
                )
        columns = {
            "label": ["synthetic" if label == "synthetic" else "forecast_replay"] * len(truth),
            "scheme": [scheme] * len(truth),
            "origin_utc": origin[keep],
            "target_utc": target[keep],
            "location_id": locations,
            "actual_speed_kmh": truth,
            "peak_target": peak,
            "near_missing_target": near_target,
        }
        columns.update({name + "_speed_kmh": values for name, values in predicted.items()})
        predictions[h] = pa.table(columns)
    return rows, coverage, predictions


def verify_execution_freeze(commit, root):
    """Require the exact committed protocol/runner before real test access."""
    resolved = subprocess.check_output(
        ["git", "rev-parse", "--verify", commit + "^{commit}"], cwd=root, text=True
    ).strip()
    for name in ("docs/research/ML_PROTOCOL.md", "ml/forecast_speed/test_evaluation.py", "ml/common/evaluation.py"):
        frozen = subprocess.check_output(["git", "show", f"{resolved}:{name}"], cwd=root)
        if frozen.replace(b"\r\n", b"\n") != (root / name).read_bytes().replace(b"\r\n", b"\n"):
            raise ValueError("Execution differs from the committed pre-test freeze")
    return resolved


def preflight(base, scheme, root, *, label, freeze_commit):
    """Check all frozen provenance and load weights without reading test data."""
    freeze = verify_execution_freeze(freeze_commit, root) if label == "observed" else "synthetic-fixture"
    dataset_path = root / "data/manifests/pems-bay-corridor.json"
    dataset = json.loads(dataset_path.read_text(encoding="utf-8"))
    folder = root / "artifacts/forecast_speed" / scheme / "tt033"
    manifest_path, selection_path = folder / "model_manifest.json", folder / "trials_validation.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    selection = json.loads(selection_path.read_text(encoding="utf-8"))
    if (
        manifest["scheme"] != scheme
        or selection["scheme"] != scheme
        or manifest["dataset_id"] != dataset["dataset_id"]
        or selection["dataset_id"] != dataset["dataset_id"]
        or manifest["label"] != ("synthetic" if label == "synthetic" else "forecast_replay")
        or selection["label"] != manifest["label"]
        or selection["split"] != f"{scheme}.validation"
        or manifest["seed"] != 42
    ):
        raise ValueError("Incompatible frozen model provenance")
    verify_frozen_text(selection, dataset_path)
    for path, digest in (
        (selection_path, manifest["selection_checksum"]),
        (folder / "search_space.json", manifest["search_checksum"]),
        (dataset_path, manifest["dataset_manifest_checksum"]),
    ):
        if not matches_frozen_text(path, digest):
            raise ValueError("Frozen metadata checksum mismatch")
    train = base / "forecast_speed/splits" / scheme / "train.parquet"
    validation = base / "forecast_speed/splits" / scheme / "validation.parquet"
    if any(not path.resolve().is_relative_to(base) for path in (train, validation)):
        raise ValueError("Observation paths must stay inside TT_DATA_DIR")
    if (
        checksum(train) != manifest["training_checksum"]
        or manifest["training_checksum"] != selection["environment"]["train_checksum"]
    ):
        raise ValueError("Frozen training source mismatch")
    if checksum(validation) != selection["environment"]["validation_checksum"]:
        raise ValueError("Frozen validation-history source mismatch")
    models = {}
    if len(manifest["models"]) != 6:
        raise ValueError("Expected six frozen direct estimators")
    for h in HORIZONS_STEPS:
        frozen = selection["horizons"][str(h)]
        models[h] = {}
        for family in ("rf", "gbm"):
            entries = [e for e in manifest["models"] if e["family"] == family and e["horizon_min"] == h * 5]
            if len(entries) != 1:
                raise ValueError("Incomplete model family/horizon")
            entry = entries[0]
            trial = next(t for t in frozen["trials"] if t["id"] == frozen["selected_by_family"][family])
            if entry["selected_trial"] != trial["id"] or entry["params"] != trial["params"]:
                raise ValueError("Frozen trial/model mismatch")
            if (
                entry["selected_trial"] == frozen["selected_overall"]
                and manifest["primary_models"][str(h * 5)] != entry["model_id"]
            ):
                raise ValueError("Primary selection mismatch")
            models[h][family] = load_model(base, manifest, entry["model_id"])
    return (
        dataset,
        manifest,
        models,
        {
            "freeze_commit": freeze,
            "model_manifest_checksum": text_checksum(manifest_path),
            "selection_checksum": text_checksum(selection_path),
            "dataset_manifest_checksum": text_checksum(dataset_path),
            "protocol_checksum": text_checksum(root / "docs/research/ML_PROTOCOL.md"),
            "runner_checksum": text_checksum(__file__),
            "model_checksums": {e["model_id"]: e["checksum"] for e in manifest["models"]},
            "python": platform.python_version(),
            "packages": {name: version(name) for name in ("numpy", "scikit-learn", "pyarrow")},
        },
    )


def export_results(output, report):
    """Export aggregates only; may be reused later without reopening observations."""
    rows = report["rows"]
    for entry in report["models"]:
        horizon, family = entry["horizon_min"], entry["family"]
        metrics = {}
        for method in (family, "persistence", "seasonal_week_utc"):
            records = []
            for row in rows:
                if row["model"] != method or row["horizon_min"] != horizon:
                    continue
                for key, metric, unit in (
                    ("MAE_kmh", "MAE", "km/h"),
                    ("RMSE_kmh", "RMSE", "km/h"),
                    ("R2", "R2", "1"),
                    ("n", "N", "pairs"),
                ):
                    if row[key] is None:
                        continue
                    record = {
                        "target": "speed_kmh",
                        "metric": metric,
                        "unit": unit,
                        "value": row[key],
                        "horizon_min": horizon,
                    }
                    if row["group"] != "overall":
                        record["group"] = row["group"]
                    records.append(record)
            metrics[method] = records
        artifact = {
            "schema_version": "1.0",
            "label": report["label"],
            "experiment": "RQ2",
            "dataset_id": report["dataset_id"],
            "split": f"{report['scheme']}.test",
            "model_id": entry["model_id"],
            "metrics": metrics[family],
            "baselines": [
                {"model_id": name, "metrics": metrics[name]} for name in ("persistence", "seasonal_week_utc")
            ],
            "environment": {
                "workspace": "bay-area",
                "scheme": report["scheme"],
                "provenance": json.dumps(report["provenance"], sort_keys=True),
                "config": json.dumps(CONFIG, sort_keys=True),
                "counts": "test_results.json",
                "primary_selected": str(entry["model_id"] == report["primary_models"][str(horizon)]),
                "external_prediction_checksums": json.dumps(report["predictions"], sort_keys=True),
            },
            "limitations": LIMITATIONS
            + [
                "Undefined R2 (constant/singleton truth) and empty-group errors are omitted; N is always reported. See test_results.json for nulls and exclusion counts."
            ],
        }
        write_evaluation_artifact(output / f"evaluation_{family}_{horizon}min_test.json", artifact)
    _json(output / "test_results.json", report)
    lines = [
        f"# RQ2 test — {report['scheme']}",
        "",
        f"Label: `{report['label']}`. MAE/RMSE in km/h; R2 dimensionless. Fixed models and identical pairs.",
        "",
    ]
    for group, title in (
        ("overall", "Primary: all eleven sensors"),
        ("without_404452", "Fixed sensitivity: scoring without sensor 404452"),
    ):
        lines += [
            f"## {title}",
            "",
            "| Horizon (min) | Method | N pairs | MAE (km/h) | RMSE (km/h) | R2 |",
            "|---|---|---:|---:|---:|---:|",
        ]
        for row in rows:
            if row["group"] == group:
                values = ["undefined" if row[k] is None else f"{row[k]:.6f}" for k in ("MAE_kmh", "RMSE_kmh", "R2")]
                lines.append(f"| {row['horizon_min']} | {row['model']} | {row['n']} | " + " | ".join(values) + " |")
        lines.append("")
    lines += [
        "All per-sensor, peak/off-peak and near/not-near metrics and pair counts are in `test_results.json`.",
        "No test-based ranking, retuning or new cohort exclusions. Baseline wins are retained.",
        "",
    ]
    (output / "test_results.md").write_text("\n".join(lines), encoding="utf-8")


def run(data_dir, scheme, *, freeze_commit, root=ROOT, label="observed"):
    if scheme not in SCHEMES or label not in {"observed", "synthetic"}:
        raise ValueError("Unknown scheme or label")
    base, root = Path(data_dir).resolve(), Path(root).resolve()
    folder = (base / "forecast_speed/splits" / scheme).resolve()
    run_dir = (base / "forecast_speed/test_evaluation" / scheme).resolve()
    output = root / "artifacts/forecast_speed" / scheme / "tt034"
    if base.is_relative_to(ROOT) or any(not p.is_relative_to(base) for p in (folder, run_dir)):
        raise ValueError("Use external TT_DATA_DIR with contained inputs/outputs")
    if run_dir.exists() or output.exists():
        raise ValueError("Test run already reserved or recorded; refusing re-evaluation/overwrite")
    dataset, manifest, models, provenance = preflight(base, scheme, root, label=label, freeze_commit=freeze_commit)
    start, end = map(datetime.fromisoformat, dataset["splits"][f"{scheme}.test"].split("/"))
    val_start, val_end = map(datetime.fromisoformat, dataset["splits"][f"{scheme}.validation"].split("/"))
    history_start = start - WEEK_STEPS * STEP
    if val_end != start or val_start > history_start or end <= start:
        raise ValueError("Expected adjacent validation history and a nonempty test window")
    run_dir.parent.mkdir(parents=True, exist_ok=True)
    run_dir.mkdir()  # Atomic reservation: failed runs also remain reserved.
    ledger = {
        "label": "synthetic" if label == "synthetic" else "forecast_replay",
        "scheme": scheme,
        "status": "started",
        "started_utc": datetime.now(UTC).isoformat(),
        "config": CONFIG,
        "provenance": provenance,
    }
    _json(run_dir / "run.json", ledger)
    try:
        output.mkdir(parents=True)
        # Parse only this scheme's needed validation history and its test once.
        history_path, test_path = folder / "validation.parquet", folder / "test.parquet"
        if any(not p.resolve().is_relative_to(base) for p in (history_path, test_path)):
            raise ValueError("Observation paths must stay inside TT_DATA_DIR")
        history_times, history = read_training(history_path, history_start, start, label=label)
        test_times, test = read_training(test_path, start, end, label=label)
        provenance.update(
            {"validation_file_checksum": checksum(history_path), "test_file_checksum": checksum(test_path)}
        )
        rows, coverage, predictions = score_test(
            history_times + test_times,
            np.concatenate([history, test]),
            models,
            start=start,
            end=end,
            scheme=scheme,
            label=label,
        )
        saved = {}
        for h, table in predictions.items():
            path = run_dir / f"predictions_{h * 5}min.parquet"
            pq.write_table(table, path)
            saved[str(h * 5)] = {
                "relative_path": path.relative_to(base).as_posix(),
                "checksum": checksum(path),
                "n": table.num_rows,
            }
        report = {
            "label": ledger["label"],
            "scheme": scheme,
            "dataset_id": dataset["dataset_id"],
            "source_url": dataset["source_url"],
            "licence": dataset["licence"],
            "config": CONFIG,
            "test_window": dataset["splits"][f"{scheme}.test"],
            "history_start_utc": history_start.isoformat(),
            "provenance": provenance,
            "models": manifest["models"],
            "primary_models": manifest["primary_models"],
            "predictions": saved,
            "coverage": coverage,
            "rows": rows,
        }
        # Preserve a full external aggregate copy even if repository publishing fails.
        _json(run_dir / "test_results.json", report)
        export_results(output, report)
        ledger.update(status="completed", completed_utc=datetime.now(UTC).isoformat(), predictions=saved)
        _json(run_dir / "run.json", ledger)
        return report
    except BaseException as exc:
        ledger.update(status="failed", error_type=type(exc).__name__)
        _json(run_dir / "run.json", ledger)
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scheme", choices=SCHEMES)
    parser.add_argument("--freeze-commit", required=True)
    args = parser.parse_args()
    from backend.app.settings import Settings

    data_dir = Settings().data_dir
    if data_dir is None:
        parser.error("Configure external TT_DATA_DIR in the environment or .env")
    result = run(data_dir, args.scheme, freeze_commit=args.freeze_commit)
    print(
        json.dumps(
            {
                "label": result["label"],
                "scheme": args.scheme,
                "status": "completed",
                "freeze_commit": result["provenance"]["freeze_commit"],
                "coverage": result["coverage"],
            },
            allow_nan=False,
        )
    )
