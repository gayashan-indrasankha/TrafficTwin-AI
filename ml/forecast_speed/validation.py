"""TT-032: validation-only baseline scoring through the shared evaluator."""

import argparse
import hashlib
import json
import os
import platform
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path

import numpy as np

from ingestion.sensors.grid import STEP
from ingestion.sensors.run import ROOT
from ingestion.sensors.sources import SR87
from ml.common.evaluation import evaluate_regression, write_evaluation_artifact
from ml.forecast_speed.baselines import BASELINE_VERSION, PREDICTION_COLUMNS, WEEK_STEPS, build_baselines
from ml.forecast_speed.eda import read_training
from ml.forecast_speed.features import FEATURE_NAMES, FEATURE_VERSION, HORIZONS_STEPS, build_horizons
from ml.forecast_speed.splits import SCHEMES

CONFIG = {
    "feature_version": FEATURE_VERSION,
    "feature_names": list(FEATURE_NAMES),
    "baseline_version": BASELINE_VERSION,
    "horizons_steps": list(HORIZONS_STEPS),
    "week_steps_utc": WEEK_STEPS,
    "mask": "validation target + finite truth + complete origin features + both baselines finite",
    "selection": "none; persistence reference, seasonal comparator; no tuning or ranking",
    "seed": "not applicable; deterministic, no sampling",
}


def checksum(path):
    with Path(path).open("rb") as file:
        return "sha256:" + hashlib.file_digest(file, "sha256").hexdigest()


def score_validation(times, speeds, *, start, end, scheme, label, stations=SR87):
    """Score both baselines on one explicit common mask, per horizon/sensor.

    This is rolling-origin replay: earlier validation observations may enter
    later-origin histories. No observation after an origin enters its features
    or baseline prediction. Membership uses target time, including origins just
    before validation starts. Caller must provide the selected scheme only.
    """
    samples = build_horizons(times, speeds, start=start, end=end, stations=stations, scheme=scheme, label=label)
    predictions = build_baselines(times, speeds, stations=stations, scheme=scheme, label=label)
    metrics, baseline_metrics, limitations, rows, coverage = [], [], [], [], {}
    for horizon in HORIZONS_STEPS:
        table, predicted = samples[horizon], predictions[horizon]
        actual = table["target_speed_kmh"].to_numpy()
        in_partition = table["target_in_partition"].to_numpy()
        feature_ok = table["feature_eligible"].to_numpy()
        persistence, seasonal = (predicted[name].to_numpy() for name in PREDICTION_COLUMNS)
        target_ok = np.isfinite(actual)
        baseline_ok = np.isfinite(persistence) & np.isfinite(seasonal)
        mask = in_partition & target_ok & feature_ok & baseline_ok
        locations = np.array(table["location_id"].to_pylist())
        origins = np.array(table["origin_utc"].to_pylist())
        targets = np.array(table["target_utc"].to_pylist())
        counts = {}
        for station in stations:
            group = locations == station
            candidate = group & in_partition
            selected = group & mask
            if not selected.any():
                raise ValueError(f"No common validation pairs for sensor {station}, horizon {horizon}")
            keys = "".join(f"{station}|{o}|{t}\n" for o, t in zip(origins[selected], targets[selected], strict=True))
            counts[station] = {
                "candidates": int(candidate.sum()),
                "target_missing": int((candidate & ~target_ok).sum()),
                "feature_ineligible_with_valid_target": int((candidate & target_ok & ~feature_ok).sum()),
                "baseline_missing_with_valid_target_and_features": int(
                    (candidate & target_ok & feature_ok & ~baseline_ok).sum()
                ),
                "scored": int(selected.sum()),
                "scored_keys_checksum": "sha256:" + hashlib.sha256(keys.encode()).hexdigest(),
                "first_target_utc": str(targets[selected][0]),
                "last_target_utc": str(targets[selected][-1]),
            }
        coverage[str(horizon)] = {"horizon_min": horizon * 5, "stations": counts}
        result = evaluate_regression(
            actual[mask],
            {"persistence": persistence[mask], "seasonal_week_utc": seasonal[mask]},
            model_id="persistence",
            target="speed_kmh",
            unit="km/h",
            groups=[f"sensor:{station}" for station in locations[mask]],
            horizon_min=horizon * 5,
        )
        metrics.extend(result["metrics"])
        baseline_metrics.extend(result["baselines"][0]["metrics"])
        limitations.extend(result["limitations"])
        for model, records in (
            ("persistence", result["metrics"]),
            ("seasonal_week_utc", result["baselines"][0]["metrics"]),
        ):
            for station in (None, *stations):
                values = {
                    m["metric"]: m["value"]
                    for m in records
                    if m.get("group") == (None if station is None else f"sensor:{station}")
                }
                rows.append(
                    {
                        "horizon_min": horizon * 5,
                        "sensor": station or "overall",
                        "baseline": model,
                        "n": sum(c["scored"] for c in counts.values())
                        if station is None
                        else counts[station]["scored"],
                        "MAE_kmh": values["MAE"],
                        "RMSE_kmh": values["RMSE"],
                        "R2": values.get("R2"),
                    }
                )
    return (
        {
            "metrics": metrics,
            "baselines": [{"model_id": "seasonal_week_utc", "metrics": baseline_metrics}],
            "limitations": limitations,
        },
        coverage,
        rows,
    )


def run(data_dir, scheme, *, output_dir=None, label="observed"):
    """Read selected train history and validation only; write aggregate metadata."""
    if scheme not in SCHEMES:
        raise ValueError("Unknown scheme")
    base = Path(data_dir).resolve()
    folder = (base / "forecast_speed/splits" / scheme).resolve()
    paths = [(folder / f"{partition}.parquet").resolve() for partition in ("train", "validation")]
    if base.is_relative_to(ROOT) or any(not path.is_relative_to(base) for path in paths):
        raise ValueError("Use an external TT_DATA_DIR with inputs inside it")
    manifest_path = ROOT / "data/manifests/pems-bay-corridor.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    train_start, train_end = map(datetime.fromisoformat, manifest["splits"][f"{scheme}.train"].split("/"))
    start, end = map(datetime.fromisoformat, manifest["splits"][f"{scheme}.validation"].split("/"))
    if train_end != start or train_start >= train_end or end <= start:
        raise ValueError("Expected adjacent, nonempty training and validation windows")
    history_start = max(train_start, start - WEEK_STEPS * STEP)
    train_times, train_speeds = read_training(paths[0], history_start, start, label=label)
    val_times, val_speeds = read_training(paths[1], start, end, label=label)
    scores, coverage, rows = score_validation(
        train_times + val_times,
        np.concatenate([train_speeds, val_speeds]),
        start=start,
        end=end,
        scheme=scheme,
        label=label,
    )
    output = Path(output_dir) if output_dir is not None else ROOT / "artifacts/forecast_speed" / scheme
    result_label = "synthetic" if label == "synthetic" else "forecast_replay"
    environment = {
        "workspace": "bay-area",
        "scheme": scheme,
        "config": json.dumps(CONFIG, sort_keys=True),
        "protocol": "docs/research/ML_PROTOCOL.md",
        "protocol_checksum": checksum(ROOT / "docs/research/ML_PROTOCOL.md"),
        "split_manifest": "data/manifests/pems-bay-corridor.json",
        "split_manifest_checksum": checksum(manifest_path),
        "train_file_checksum": checksum(paths[0]),
        "validation_file_checksum": checksum(paths[1]),
        "history_start_utc": history_start.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "target_start_utc": start.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "target_end_utc_exclusive": end.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "hardware": platform.processor() or platform.machine(),
        "packages": json.dumps({name: version(name) for name in ("numpy", "pyarrow", "jsonschema")}, sort_keys=True),
        "code_checksums": json.dumps(
            {
                name: checksum(Path(__file__).with_name(name))
                for name in ("features.py", "baselines.py", "validation.py")
            },
            sort_keys=True,
        ),
        "coverage_report": "coverage_validation.json",
    }
    scores["limitations"].extend(
        [
            "Validation replay only; no trained candidate model, test evaluation, tuning or ranking. Persistence is the reference model for contract compatibility.",
            "Common mask requires valid truth, complete model features and both predictions. Missing speeds/history are not imputed; disjoint exclusions and scored-key checksums are in coverage_validation.json.",
            "Rolling-origin replay uses earlier validation observations as available history; this is not a fixed-origin multi-day forecast.",
            "Weekly seasonal offsets are exactly 2016 UTC steps; local clock shifts are not corrected. Peak/off-peak error analysis remains for TT-034.",
            "Schemes overlap across roles: results must not influence feature/model selection for the other scheme. Both baseline/feature configurations were fixed before scoring.",
        ]
    )
    artifact = {
        "schema_version": "1.0",
        "label": result_label,
        "experiment": "RQ2",
        "dataset_id": manifest["dataset_id"],
        "split": f"{scheme}.validation",
        "model_id": "persistence",
        "environment": environment,
        **scores,
    }
    write_evaluation_artifact(output / "evaluation_baselines_validation.json", artifact)
    report = {
        "label": result_label,
        "scheme": scheme,
        "source_url": manifest["source_url"],
        "licence": manifest["licence"],
        "environment": environment,
        "config": CONFIG,
        "coverage": coverage,
        "rows": rows,
    }
    (output / "coverage_validation.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    lines = [
        f"# RQ2 baseline validation — {scheme}\n",
        f"Label: `{result_label}`. MAE/RMSE in km/h; R2 is dimensionless. Counts use the same mask for both baselines.\n",
        f"Targets: [{environment['target_start_utc']}, {environment['target_end_utc_exclusive']}). Earlier observed history is permitted.\n",
        "No model selection or test evaluation. See `coverage_validation.json` for exclusions, checksums and provenance, and `evaluation_baselines_validation.json` for contract metrics.\n",
        "| Horizon (min) | Sensor | Baseline | Scored pairs | MAE (km/h) | RMSE (km/h) | R2 |",
        "|---|---|---|---:|---:|---:|---:|",
    ]
    for row in rows:
        r2 = "undefined" if row["R2"] is None else f"{row['R2']:.6f}"
        lines.append(
            f"| {row['horizon_min']} | {row['sensor']} | {row['baseline']} | {row['n']} | {row['MAE_kmh']:.6f} | {row['RMSE_kmh']:.6f} | {r2} |"
        )
    (output / "validation.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scheme", choices=SCHEMES)
    args = parser.parse_args()
    if not os.environ.get("TT_DATA_DIR"):
        parser.error("Set TT_DATA_DIR to the external data directory (the CLI does not load .env)")
    report = run(os.environ["TT_DATA_DIR"], args.scheme)
    print(
        json.dumps(
            {
                "label": report["label"],
                "scheme": report["scheme"],
                "overall": [r for r in report["rows"] if r["sensor"] == "overall"],
            },
            indent=2,
        )
    )
