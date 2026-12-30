"""Training-only weekly repetition audit and frozen validation sensitivity.

No fitting, model loading, raw validation/test reads or model selection.
"""

import json
import math
import os
from datetime import UTC, datetime
from itertools import pairwise
from pathlib import Path

import numpy as np

from ingestion.sensors.grid import STEP
from ingestion.sensors.run import ROOT
from ingestion.sensors.sources import SR87, pems_bay
from ml.forecast_speed.baselines import WEEK_STEPS
from ml.forecast_speed.eda import read_training
from ml.forecast_speed.validation import checksum

EXCLUDED_SENSOR = "404452"


def weekly_repetition(times, values, *, stations=SR87, week_steps=WEEK_STEPS):
    """Count exact equality of finite same-sensor UTC-week pairs, not near matches."""
    values = np.asarray(values, dtype=float)
    if values.ndim != 2 or values.shape != (len(times), len(stations)) or week_steps < 1 or len(times) <= week_steps:
        raise ValueError("Expected a time-by-sensor grid longer than the weekly lag")
    if any(not isinstance(t, datetime) or t.tzinfo is None for t in times):
        raise ValueError("Expected aware five-minute training timestamps")
    times = [t.astimezone(UTC) for t in times]
    if any(b - a != STEP for a, b in pairwise(times)):
        raise ValueError("Expected consecutive five-minute training timestamps")
    if np.isinf(values).any() or (values <= 0).any():
        raise ValueError("Expected positive prepared speeds or missing values")
    result = {}
    for i, station in enumerate(stations):
        current, previous = values[week_steps:, i], values[:-week_steps, i]
        finite = np.isfinite(current) & np.isfinite(previous)
        equal = finite & (current == previous)
        unequal = np.flatnonzero(finite & ~equal)
        last = int(unequal[-1]) if len(unequal) else None
        result[station] = {
            "candidate_pairs": len(current),
            "finite_pairs": int(finite.sum()),
            "missing_pairs": int((~finite).sum()),
            "exact_pairs": int(equal.sum()),
            "exact_fraction": float(equal.sum() / finite.sum()) if finite.any() else None,
            "last_unequal_target_utc": times[week_steps + last].strftime("%Y-%m-%dT%H:%M:%SZ")
            if last is not None
            else None,
            "finite_exact_pairs_after_last_unequal": int(finite[last + 1 :].sum())
            if last is not None
            else int(equal.sum()),
        }
    return result


def aggregate_without_sensor(report, excluded=EXCLUDED_SENSOR):
    """Combine frozen per-sensor sufficient statistics using pair weights.

    MAE = sum(n*MAE)/sum(n); RMSE = sqrt(sum(n*RMSE**2)/sum(n)).
    R2 cannot be recovered from these group metrics and is deliberately omitted.
    """
    rows = []
    for horizon in report["coverage"].values():
        minutes = horizon["horizon_min"]
        stations = horizon["stations"]
        if excluded not in stations or len(stations) < 2:
            raise ValueError("Excluded sensor must belong to a nonempty multi-sensor cohort")
        models = {r["model_id"] for r in report["rows"] if r["horizon_min"] == minutes}
        for model in sorted(models):
            groups = [
                r
                for r in report["rows"]
                if r["horizon_min"] == minutes and r["model_id"] == model and r["sensor"] != "overall"
            ]
            if len(groups) != len(stations) or {r["sensor"] for r in groups} != set(stations):
                raise ValueError("Incomplete or duplicate per-sensor validation rows")
            if any(r["n"] != stations[r["sensor"]]["scored"] or r["n"] <= 0 for r in groups):
                raise ValueError("Validation model and baseline cohorts must match")
            groups = [r for r in groups if r["sensor"] != excluded]
            n = sum(r["n"] for r in groups)
            mae = math.fsum(r["n"] * r["MAE_kmh"] for r in groups) / n
            mse = math.fsum(r["n"] * r["RMSE_kmh"] ** 2 for r in groups) / n
            rows.append(
                {
                    "horizon_min": minutes,
                    "model_id": model,
                    "sensors": len(groups),
                    "n": n,
                    "MAE_kmh": mae,
                    "RMSE_kmh": math.sqrt(mse),
                }
            )
    return rows


def run(data_dir):
    base = Path(data_dir).resolve()
    if base.is_relative_to(ROOT):
        raise ValueError("Use external TT_DATA_DIR")
    manifest = json.loads((ROOT / "data/manifests/pems-bay-corridor.json").read_text(encoding="utf-8"))
    paths = [(base / "forecast_speed/splits" / s / "train.parquet").resolve() for s in ("70-10-20", "70-15-15")]
    if any(not p.is_relative_to(base) for p in paths) or checksum(paths[0]) != checksum(paths[1]):
        raise ValueError("Expected identical external training files for both schemes")
    windows = [manifest["splits"][s + ".train"] for s in ("70-10-20", "70-15-15")]
    if windows[0] != windows[1]:
        raise ValueError("Expected the common training window")
    start, end = map(datetime.fromisoformat, windows[0].split("/"))
    times, values = read_training(paths[0], start, end)
    training = {
        "label": "observed",
        "dataset_id": manifest["dataset_id"],
        "source_url": manifest["source_url"],
        "licence": manifest["licence"],
        "window": windows[0],
        "source_checksum": checksum(paths[0]),
        "week_steps_utc": WEEK_STEPS,
        "stations": weekly_repetition(times, values),
    }
    raw_path = (base / "PEMS-BAY.csv").resolve()
    if raw_path.is_relative_to(base) and raw_path.exists():
        raw_manifest = json.loads((ROOT / "data/manifests/pems-bay.json").read_text(encoding="utf-8"))
        if checksum(raw_path) != raw_manifest["checksum"]:
            raise ValueError("Raw source checksum differs from its manifest")
        count = 0
        for timestamp, row in pems_bay(raw_path):
            if timestamp is None or timestamp < start:
                continue
            if timestamp >= end:
                raise ValueError("Raw training grid ended before all prepared training rows matched")
            raw = np.asarray(row)
            raw[raw == 0] = np.nan
            if timestamp != times[count]:
                raise ValueError("Raw/prepared training timestamps differ")
            np.testing.assert_allclose(raw, values[count], rtol=0, atol=0, equal_nan=True)
            count += 1
            if count == len(times):
                break  # Never consume validation or test rows.
        if count != len(times):
            raise ValueError("Incomplete raw training source")
        training["raw_source_verification"] = {
            "checksum": checksum(raw_path),
            "matched_training_slots_per_sensor": count,
        }
    else:
        training["raw_source_verification"] = "not run: raw CSV unavailable"
    validation = {"label": "forecast_replay", "excluded_sensor": EXCLUDED_SENSOR, "schemes": {}}
    for scheme in ("70-10-20", "70-15-15"):
        path = ROOT / "artifacts/forecast_speed" / scheme / "tt033/trials_validation.json"
        frozen = json.loads(path.read_text(encoding="utf-8"))
        if frozen["environment"]["train_checksum"] != training["source_checksum"]:
            raise ValueError("Training input differs from frozen trial source")
        validation["schemes"][scheme] = {
            "frozen_selection_checksum": checksum(path),
            "rows": aggregate_without_sensor(frozen),
        }
    report = {
        "training": training,
        "validation_sensitivity": validation,
        "limitations": [
            "Cause of repeated values TO CONFIRM; no sensor-fault diagnosis.",
            "Post-selection validation sensitivity; frozen models include sensor 404452 during training.",
            "No model/parameter reselection, retraining or test evaluation. Aggregate R2 omitted.",
        ],
    }
    destination = ROOT / "artifacts/forecast_speed/tt033_sensor_sensitivity.json"
    destination.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    lines = [
        "# TT-033 validation sensitivity: exclude scoring targets from sensor 404452\n",
        "Label: `forecast_replay`. Frozen models/predictions; no retraining or reselection. The primary all-sensor tables remain unchanged.\n",
        "Pair-weighted MAE/RMSE in km/h; R2 is not aggregated from per-sensor R2. Models were trained with all 11 sensors; this is a scoring sensitivity, not a clean-data retraining experiment.\n",
        "| Scheme | Horizon (min) | Model/baseline | Sensors | Pairs | MAE (km/h) | RMSE (km/h) |",
        "|---|---:|---|---:|---:|---:|---:|",
    ]
    for scheme, data in validation["schemes"].items():
        for row in data["rows"]:
            lines.append(
                f"| {scheme} | {row['horizon_min']} | {row['model_id']} | {row['sensors']} | {row['n']} | {row['MAE_kmh']:.6f} | {row['RMSE_kmh']:.6f} |"
            )
    (destination.parent / "tt033_validation_without_404452.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    if not os.environ.get("TT_DATA_DIR"):
        raise SystemExit("Set external TT_DATA_DIR (the CLI does not load .env)")
    result = run(os.environ["TT_DATA_DIR"])
    print(json.dumps(result, indent=2, allow_nan=False))
