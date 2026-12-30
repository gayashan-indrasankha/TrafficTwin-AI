"""TT-033 step 2: fixed-search validation selection; no model persistence."""

import argparse
import json
import os
import platform
from datetime import datetime
from importlib.metadata import version
from pathlib import Path

import numpy as np
from sklearn.base import clone

from ingestion.sensors.run import ROOT
from ingestion.sensors.sources import SR87
from ml.common.evaluation import evaluate_regression
from ml.forecast_speed.baselines import PREDICTION_COLUMNS, WEEK_STEPS, build_baselines
from ml.forecast_speed.eda import read_training
from ml.forecast_speed.features import FEATURE_NAMES, HORIZONS_STEPS, build_horizons
from ml.forecast_speed.splits import SCHEMES
from ml.forecast_speed.train import SEED, estimators, training_tables
from ml.forecast_speed.validation import checksum, score_validation

SEARCH = (
    {"id": "rf_d8", "family": "rf", "params": {"max_depth": 8}},
    {"id": "rf_d12", "family": "rf", "params": {"max_depth": 12}},
    {"id": "gbm_l15", "family": "gbm", "params": {"max_leaf_nodes": 15}},
    {"id": "gbm_l31", "family": "gbm", "params": {"max_leaf_nodes": 31}},
)
SELECTION_RULE = "minimum validation MAE, then RMSE, then recorded search order; independently per scheme/horizon"


def search_space():
    base = estimators()
    return {
        "seed": SEED,
        "selection_rule": SELECTION_RULE,
        "feature_names": list(FEATURE_NAMES),
        "trials": [
            {**spec, "full_params": clone(base[spec["family"]]).set_params(**spec["params"]).get_params()}
            for spec in SEARCH
        ],
        "refit": "training only; no train+validation refit",
    }


def select_trial(trials, family=None):
    candidates = [t for t in trials if family is None or t["family"] == family]
    if not candidates:
        raise ValueError("No trials for requested family")
    return min(candidates, key=lambda t: (t["MAE_kmh"], t["RMSE_kmh"], t["order"]))["id"]


def tune(
    train_times,
    train_speeds,
    val_times,
    val_speeds,
    *,
    train_start,
    start,
    end,
    scheme,
    label,
    reference_coverage,
    stations=SR87,
    progress=False,
):
    """Fit on train only; select on one unchanged validation mask per horizon."""
    fit_tables = training_tables(
        train_times,
        train_speeds,
        start=train_start,
        end=start,
        scheme=scheme,
        label=label,
        stations=stations,
    )
    # Earlier validation observations are legal history at later origins.
    times = train_times[-WEEK_STEPS:] + val_times
    values = np.concatenate([train_speeds[-WEEK_STEPS:], val_speeds])
    _, coverage, baseline_rows = score_validation(
        times,
        values,
        start=start,
        end=end,
        scheme=scheme,
        label=label,
        stations=stations,
    )
    if coverage != reference_coverage:
        raise ValueError("Validation coverage differs from TT-032; do not select on changed pairs")
    samples = build_horizons(times, values, start=start, end=end, scheme=scheme, label=label, stations=stations)
    baselines = build_baselines(times, values, scheme=scheme, label=label, stations=stations)
    rows = [{**{k: v for k, v in row.items() if k != "baseline"}, "model_id": row["baseline"]} for row in baseline_rows]
    selected_models, horizons = {}, {}
    base = estimators()
    for h in HORIZONS_STEPS:
        fit_table, table = fit_tables[h], samples[h]
        fit_mask = fit_table["sample_eligible"].to_numpy()
        X = np.column_stack([fit_table[name].to_numpy()[fit_mask] for name in FEATURE_NAMES])
        y = fit_table["target_speed_kmh"].to_numpy()[fit_mask]
        persistence, seasonal = (baselines[h][name].to_numpy() for name in PREDICTION_COLUMNS)
        mask = table["sample_eligible"].to_numpy() & np.isfinite(persistence) & np.isfinite(seasonal)
        if int(mask.sum()) != sum(c["scored"] for c in coverage[str(h)]["stations"].values()):
            raise ValueError("Common validation mask mismatch")
        Z = np.column_stack([table[name].to_numpy()[mask] for name in FEATURE_NAMES])
        actual = table["target_speed_kmh"].to_numpy()[mask]
        groups = [f"sensor:{s}" for s in table["location_id"].to_numpy()[mask]]
        trials, fitted, evaluations = [], {}, {}
        for order, spec in enumerate(SEARCH):
            model = clone(base[spec["family"]]).set_params(**spec["params"])
            model.fit(X, y)
            predicted = model.predict(Z)
            result = evaluate_regression(
                actual,
                {spec["id"]: predicted, "persistence": persistence[mask], "seasonal_week_utc": seasonal[mask]},
                model_id=spec["id"],
                target="speed_kmh",
                unit="km/h",
                groups=groups,
                horizon_min=h * 5,
            )
            overall = {m["metric"]: m["value"] for m in result["metrics"] if "group" not in m}
            trials.append(
                {
                    "id": spec["id"],
                    "family": spec["family"],
                    "order": order,
                    "params": model.get_params(),
                    "train_pairs": len(y),
                    "validation_pairs": len(actual),
                    "MAE_kmh": overall["MAE"],
                    "RMSE_kmh": overall["RMSE"],
                    "R2": overall.get("R2"),
                }
            )
            fitted[spec["id"]], evaluations[spec["id"]] = model, result
            if progress:
                print(
                    json.dumps(
                        {
                            "label": "synthetic" if label == "synthetic" else "forecast_replay",
                            "scheme": scheme,
                            "horizon_min": h * 5,
                            **trials[-1],
                        },
                        allow_nan=False,
                    ),
                    flush=True,
                )
        selected = {family: select_trial(trials, family) for family in ("rf", "gbm")}
        selected_models[h] = {family: fitted[name] for family, name in selected.items()}
        horizons[str(h)] = {"trials": trials, "selected_by_family": selected, "selected_overall": select_trial(trials)}
        for name in selected.values():
            records = evaluations[name]["metrics"]
            for station in (None, *stations):
                group = None if station is None else f"sensor:{station}"
                scores = {m["metric"]: m["value"] for m in records if m.get("group") == group}
                counts = coverage[str(h)]["stations"]
                rows.append(
                    {
                        "horizon_min": h * 5,
                        "sensor": station or "overall",
                        "model_id": name,
                        "n": sum(c["scored"] for c in counts.values())
                        if station is None
                        else counts[station]["scored"],
                        "MAE_kmh": scores["MAE"],
                        "RMSE_kmh": scores["RMSE"],
                        "R2": scores.get("R2"),
                    }
                )
    return selected_models, {"coverage": coverage, "horizons": horizons, "rows": rows}


def run(data_dir, scheme, *, output_dir=None, label="observed", progress=False):
    if scheme not in SCHEMES:
        raise ValueError("Unknown scheme")
    base = Path(data_dir).resolve()
    paths = [(base / "forecast_speed/splits" / scheme / f"{p}.parquet").resolve() for p in ("train", "validation")]
    if base.is_relative_to(ROOT) or any(not p.is_relative_to(base) for p in paths):
        raise ValueError("Use an external TT_DATA_DIR")
    output = Path(output_dir) if output_dir is not None else ROOT / "artifacts/forecast_speed" / scheme / "tt033"
    if (output / "trials_validation.json").exists():
        raise ValueError("Validation selection already recorded; refusing to overwrite")
    manifest_path = ROOT / "data/manifests/pems-bay-corridor.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    train_start, boundary = map(datetime.fromisoformat, manifest["splits"][f"{scheme}.train"].split("/"))
    start, end = map(datetime.fromisoformat, manifest["splits"][f"{scheme}.validation"].split("/"))
    if boundary != start or train_start >= start or end <= start:
        raise ValueError("Expected adjacent nonempty train/validation partitions")
    reference = json.loads(
        (ROOT / "artifacts/forecast_speed" / scheme / "coverage_validation.json").read_text(encoding="utf-8")
    )
    for partition, path in zip(("train", "validation"), paths, strict=True):
        if checksum(path) != reference["environment"][f"{partition}_file_checksum"]:
            raise ValueError("Source checksum differs from TT-032")
    train_times, train_speeds = read_training(paths[0], train_start, start, label=label)
    val_times, val_speeds = read_training(paths[1], start, end, label=label)
    space = search_space()
    output.mkdir(parents=True, exist_ok=True)
    (output / "search_space.json").write_text(json.dumps(space, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    models, report = tune(
        train_times,
        train_speeds,
        val_times,
        val_speeds,
        train_start=train_start,
        start=start,
        end=end,
        scheme=scheme,
        label=label,
        reference_coverage=reference["coverage"],
        progress=progress,
    )
    report.update(
        {
            "label": "synthetic" if label == "synthetic" else "forecast_replay",
            "scheme": scheme,
            "split": f"{scheme}.validation",
            "dataset_id": manifest["dataset_id"],
            "source_url": manifest["source_url"],
            "licence": manifest["licence"],
            "search_space": space,
            "environment": {
                "python": platform.python_version(),
                "platform": platform.platform(),
                "packages": {name: version(name) for name in ("numpy", "scikit-learn", "pyarrow")},
                "train_checksum": checksum(paths[0]),
                "validation_checksum": checksum(paths[1]),
                "manifest_checksum": checksum(manifest_path),
                "baseline_reference_checksum": checksum(
                    ROOT / "artifacts/forecast_speed" / scheme / "coverage_validation.json"
                ),
                "code_checksums": {
                    name: checksum(Path(__file__).with_name(name))
                    for name in ("train.py", "tune.py", "features.py", "baselines.py")
                },
            },
            "limitations": [
                "Validation selection only; no test partition read or evaluated.",
                "Both schemes use independently fitted models; never transfer choices across scheme roles.",
                "No train+validation refit; missing pairs are not imputed. Coverage matches TT-032.",
                "All trials retained, including baseline wins. Scores are validation selection estimates, not unbiased test estimates.",
                "No model binaries, feature-schema packages or model manifests saved; packaging remains step 3.",
            ],
        }
    )
    (output / "trials_validation.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    lines = [
        f"# TT-033 validation selection — {scheme}\n",
        f"Label: `{report['label']}`. MAE/RMSE: km/h; R2 dimensionless. Same TT-032 mask for every model/baseline. No test evaluation.\n",
        "| Horizon (min) | Sensor | Model/baseline | Pairs | MAE | RMSE | R2 |",
        "|---|---|---|---:|---:|---:|---:|",
    ]
    for row in report["rows"]:
        r2 = "undefined" if row["R2"] is None else f"{row['R2']:.6f}"
        lines.append(
            f"| {row['horizon_min']} | {row['sensor']} | {row['model_id']} | {row['n']} | {row['MAE_kmh']:.6f} | {row['RMSE_kmh']:.6f} | {r2} |"
        )
    (output / "validation_models.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return models, report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scheme", choices=SCHEMES)
    args = parser.parse_args()
    if not os.environ.get("TT_DATA_DIR"):
        parser.error("Set external TT_DATA_DIR (the CLI does not load .env)")
    _, report = run(os.environ["TT_DATA_DIR"], args.scheme, progress=True)
    print(
        json.dumps(
            {
                "label": report["label"],
                "scheme": report["scheme"],
                "selected": {h: v["selected_by_family"] for h, v in report["horizons"].items()},
            },
            indent=2,
        )
    )
