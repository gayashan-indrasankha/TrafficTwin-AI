"""TT-041 validation replay. No test partition or fitted forecasting model."""

import json
import os
import platform
from datetime import datetime
from importlib.metadata import version
from pathlib import Path

import numpy as np

from ingestion.sensors.sources import FLOW, SR87
from ml.common.evaluation import evaluate_regression, write_evaluation_artifact
from ml.forecast_flow.eda import ROOT, long_zero_mask, read_grid
from ml.forecast_speed.features import HORIZONS_STEPS, LOOKBACK_STEPS, history_features

METHODS = ("persistence", "historical_mean", "weekday_weekend_mean")


def historical_means(times, train):
    """Look up training means at each validation target's Pacific clock slot."""
    slots = np.array([t.hour * 12 + t.minute // 5 for t in times])
    weekend = np.array([t.weekday() >= 5 for t in times])
    results = []
    for key in (slots, slots + 288 * weekend):
        sums = np.zeros((576, train.shape[1]))
        counts = np.zeros_like(sums)
        np.add.at(sums, key[: len(train)], np.nan_to_num(train, nan=0))
        np.add.at(counts, key[: len(train)], np.isfinite(train))
        means = np.divide(sums, counts, out=np.full_like(sums, np.nan), where=counts > 0)
        results.append(means[key[len(train) :]])
    return results


def samples(times, train, validation, *, prior=None):
    """Align on origin rows. Count each exclusion once in the order below."""
    if len(train) < LOOKBACK_STEPS or len(validation) <= max(HORIZONS_STEPS):
        raise ValueError("Insufficient history or validation period")
    means = historical_means(times, train)
    # Test replay uses the end of validation for lags, never for fitting means.
    history = np.vstack([(train if prior is None else prior)[-LOOKBACK_STEPS:], validation])
    features, complete = history_features(history)
    origins = features[0][LOOKBACK_STEPS:]
    flagged = np.column_stack([long_zero_mask(column) for column in validation.T])
    for h in HORIZONS_STEPS:
        truth = validation[h:]
        predictions = dict(zip(METHODS, [origins[:-h], *(mean[h:] for mean in means)], strict=True))
        keep = np.ones_like(truth, dtype=bool)
        excluded = {"outside": np.full(train.shape[1], h)}
        for reason, valid in (
            ("target", np.isfinite(truth)),
            ("origin", np.isfinite(origins[:-h])),
            ("history", complete[LOOKBACK_STEPS:-h]),
            ("mean", np.isfinite(means[0][h:]) & np.isfinite(means[1][h:])),
        ):
            excluded[reason] = (keep & ~valid).sum(axis=0)
            keep &= valid
        yield h * 5, truth, predictions, keep, flagged[h:], excluded


def score(times, train, validation, stations=SR87):
    views = {"all": [], "without_long_zeros": []}
    audit = {}
    groups = np.array([f"sensor:{s}" for s in stations])
    for minutes, truth, predictions, keep, flagged, excluded in samples(times, train, validation):
        reduced = keep & ~flagged
        counts = {
            **excluded,
            "eligible": keep.sum(axis=0),
            "removed": (keep & flagged).sum(axis=0),
            "retained": reduced.sum(axis=0),
        }
        coverage = {s: {key: int(values[i]) for key, values in counts.items()} for i, s in enumerate(stations)}
        audit[str(minutes)] = {"stations": coverage}
        for view, mask in (("all", keep), ("without_long_zeros", reduced)):
            if not mask.any():
                if view == "all":
                    raise ValueError(f"No eligible validation targets at {minutes} minutes")
                audit[str(minutes)][view] = {"n": 0, "scores": None}
                continue
            result = evaluate_regression(
                truth[mask].tolist(),
                {name: p[mask].tolist() for name, p in predictions.items()},
                model_id=METHODS[0],
                target="flow",
                unit=FLOW.unit,
                groups=np.broadcast_to(groups, mask.shape)[mask].tolist(),
                horizon_min=minutes,
            )
            records = {METHODS[0]: result["metrics"], **{b["model_id"]: b["metrics"] for b in result["baselines"]}}
            overall = {
                name: {m["metric"]: m["value"] for m in rows if "group" not in m} for name, rows in records.items()
            }
            if view == "all":
                audit[str(minutes)]["selected"] = min(
                    METHODS, key=lambda name: (overall[name]["MAE"], overall[name]["RMSE"])
                )
            audit[str(minutes)][view] = {"n": int(mask.sum()), "scores": overall}
            views[view].append(result)
    return views, audit


def run(data_dir, output):
    manifest = json.loads((ROOT / "data/manifests/largest.json").read_text())
    start, boundary = map(datetime.fromisoformat, manifest["splits"]["train"].split("/"))
    val_start, end = map(datetime.fromisoformat, manifest["splits"]["validation"].split("/"))
    if (
        manifest["dataset_id"] != FLOW.version
        or start != FLOW.start
        or boundary != val_start
        or boundary != datetime.fromisoformat("2019-09-01T07:00:00Z")
        or end != datetime.fromisoformat("2019-11-01T07:00:00Z")
    ):
        raise ValueError("Unexpected RQ5 dataset or partition bounds")
    base = Path(data_dir).resolve()
    path = (base / "sensors" / f"{FLOW.version}.parquet").resolve()
    if base.is_relative_to(ROOT) or not path.is_relative_to(base):
        raise ValueError("Use an external TT_DATA_DIR with local inputs")
    train_times, train = read_grid(path, start, boundary)
    val_times, val = read_grid(path, val_start, end)
    views, audit = score(train_times + val_times, train, val)
    output.mkdir(parents=True, exist_ok=True)
    for view, results in views.items():
        if not results:
            continue
        artifact = {
            "schema_version": "1.0",
            "label": "forecast_replay",
            "experiment": "RQ5",
            "dataset_id": FLOW.version,
            "split": "validation",
            "model_id": METHODS[0],
            "metrics": [m for result in results for m in result["metrics"]],
            "baselines": [
                {
                    "model_id": name,
                    "metrics": [
                        m for r in results for b in r["baselines"] if b["model_id"] == name for m in b["metrics"]
                    ],
                }
                for name in METHODS[1:]
            ],
            "environment": {
                "workspace": "bay-area",
                "protocol": "docs/research/ML_PROTOCOL.md §9.2 v2",
                "manifest": "data/manifests/largest.json",
                "config": f"TT-041 v1 / {view}",
                "seed": "deterministic, no sampling",
                "hardware": platform.machine() + " CPU",
                "python": platform.python_version(),
                "numpy": version("numpy"),
                "pyarrow": version("pyarrow"),
            },
            "limitations": [
                "Validation only. Persistence is the reference field. See coverage.json for counts and selection.",
                "Pacific timezone assumed. Suspect zeros can reflect real traffic or sensor faults.",
                "All eligible targets."
                if view == "all"
                else "Excludes targets in runs of at least 12 zeros. Sensitivity only.",
                "Groups with no eligible targets are unavailable and omitted.",
                *(item for r in results for item in r["limitations"]),
            ],
        }
        write_evaluation_artifact(output / f"evaluation_validation_{view}.json", artifact)
    report = {"label": "forecast_replay", "split": "validation", "unit": FLOW.unit, "horizons_min": audit}
    (output / "coverage.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf8")
    return audit


if __name__ == "__main__":
    results = run(os.environ["TT_DATA_DIR"], ROOT / "artifacts/forecast_flow")
    for minutes, row in results.items():
        print("forecast_replay", minutes, row["selected"], row["all"]["n"], row["without_long_zeros"]["n"])
