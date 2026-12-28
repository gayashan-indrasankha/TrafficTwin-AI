"""Run the frozen RQ5 evaluation once, with no fitting or selection."""

import hashlib
import json
import os
import pickle
import platform

import numpy as np
import sklearn

from ingestion.sensors.sources import FLOW, SR87
from ml.common.evaluation import evaluate_regression, write_evaluation_artifact
from ml.forecast_flow.train import OUTPUT, ROOT, SEED, design, digest, paths, window
from ml.forecast_flow.validation import METHODS, samples

MODEL = "rq5-direct-v1"


def interval(times, delta, mask):
    """Paired difference in MAE, resampling contiguous weeks of local dates."""
    _, day = np.unique([t.date() for t in times], return_inverse=True)
    sums = np.bincount(day, weights=np.where(mask, delta, 0).sum(axis=1))
    counts = np.bincount(day, weights=mask.sum(axis=1))
    n = len(counts)
    starts = np.random.default_rng(SEED).integers(n, size=(2000, (n + 6) // 7))
    idx = ((starts[:, :, None] + np.arange(7)) % n).reshape(2000, -1)[:, :n]
    values = sums[idx].sum(axis=1) / counts[idx].sum(axis=1)
    return np.percentile(values, [2.5, 97.5]).tolist()


def summary(actual, pred, mask):
    if not mask.any():
        return {"n": 0}
    e = (pred - actual)[mask]
    return {
        "n": len(e),
        "mae": float(np.abs(e).mean()),
        "rmse": float(np.sqrt(np.mean(e**2))),
        "bias": float(e.mean()),
        "p95_abs": float(np.percentile(abs(e), 95)),
    }


def analyse(times, truth, predictions, keep, flagged, excluded, baseline, stations):
    pred = predictions[MODEL]
    delta = abs(pred - truth) - abs(predictions[baseline] - truth)
    weekend = np.broadcast_to(np.array([t.weekday() >= 5 for t in times])[:, None], keep.shape)
    groups = {"weekday": ~weekend, "weekend": weekend, "zero": truth == 0, "positive": truth > 0}
    report = {
        "reference": baseline,
        "mae_difference_ci": interval(times, delta, keep),
        "groups": {g: summary(truth, pred, keep & m) for g, m in groups.items()},
        "stations": {},
    }
    for i, s in enumerate(stations):
        report["stations"][s] = {
            "excluded": {k: int(v[i]) for k, v in excluded.items()},
            "removed": int((keep[:, i] & flagged[:, i]).sum()),
        }
    for view, mask in (("all", keep), ("without_long_zeros", keep & ~flagged)):
        report[view] = {k: summary(truth, p, mask) for k, p in predictions.items()}
        for i, s in enumerate(stations):
            report["stations"][s][view] = {k: summary(truth[:, i], p[:, i], mask[:, i]) for k, p in predictions.items()}
    return report


def evaluate(train_times, train, prior, times, test, models, selection, stations=SR87):
    metrics = []
    baselines = {name: [] for name in METHODS}
    limitations = []
    audit = {}
    groups = np.array([f"sensor:{s}" for s in stations])
    for minutes, truth, preds, keep, flagged, excluded in samples(train_times + times, train, test, prior=prior):
        key = str(minutes)
        h = minutes // 5
        x, valid = design(times, test, h, prior)
        if (keep & ~valid).any() or not keep.any():
            raise ValueError("Invalid evaluation mask")
        pred = np.full_like(truth, np.nan, dtype=float)
        pred[keep] = models[key].predict(x[keep])
        preds[MODEL] = pred
        if not np.isfinite(pred[keep]).all():
            raise ValueError("Prediction failure")
        audit[key] = analyse(times[h:], truth, preds, keep, flagged, excluded, selection[key]["baseline"], stations)
        result = evaluate_regression(
            truth[keep].tolist(),
            {k: v[keep].tolist() for k, v in preds.items()},
            model_id=MODEL,
            target="flow",
            unit=FLOW.unit,
            groups=np.broadcast_to(groups, keep.shape)[keep].tolist(),
            horizon_min=minutes,
        )
        metrics.extend(result["metrics"])
        for b in result["baselines"]:
            baselines[b["model_id"]].extend(b["metrics"])
        limitations.extend(result["limitations"])
    return audit, {
        "metrics": metrics,
        "baselines": [{"model_id": k, "metrics": v} for k, v in baselines.items()],
        "limitations": limitations,
    }


def verified_models(directory, selection):
    models = {}
    for key in ("15", "30", "60"):
        path = directory / f"flow_{key}.pkl"
        if digest(path) != selection[key]["sha256"]:
            raise ValueError("Model does not match frozen selection")
        # Only deserialize our own local files after checking the committed hashes.
        models[key] = pickle.loads(path.read_bytes())
    return models


def run(base):
    source, directory = paths(base)
    freeze = json.loads((OUTPUT / "freeze.json").read_text())
    for name, sha in freeze["files"].items():
        if hashlib.sha256((ROOT / name).read_text(encoding="utf8").encode()).hexdigest() != sha:
            raise ValueError(f"Changed after freeze: {name}")
    spec = json.loads((OUTPUT / "selection.json").read_text())
    if spec["sklearn"] != sklearn.__version__ or spec["stations"] != list(SR87):
        raise ValueError("Unexpected model environment")
    dest = OUTPUT / "evaluation_test.json"
    if dest.exists() or (OUTPUT / "test_analysis.json").exists():
        raise FileExistsError("Test already evaluated")
    models = verified_models(directory, spec["horizons"])
    train_times, train = window(source, "train")
    _, prior = window(source, "validation")
    with (directory / "test.started").open("x") as marker:
        marker.write(freeze["commit"])
    times, test = window(source, "test")
    audit, result = evaluate(train_times, train, prior, times, test, models, spec["horizons"])
    report = {"label": "forecast_replay", "unit": FLOW.unit, "split": "test", "horizons_min": audit}
    (OUTPUT / "test_analysis.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf8")
    result["limitations"].extend(
        [
            "Single corridor and year. Pacific clock assumed. Thanksgiving and Christmas are outside validation.",
            "Suspect zeros retained. Coverage, exclusions and sensitivity are in test_analysis.json.",
        ]
    )
    artifact = {
        "schema_version": "1.0",
        "experiment": "RQ5",
        "dataset_id": FLOW.version,
        "label": "forecast_replay",
        "split": "test",
        "model_id": MODEL,
        **result,
        "environment": {
            "workspace": "bay-area",
            "protocol": "ML_PROTOCOL §9.2 and docs/research/RQ5_TRAINING.md",
            "config": "artifacts/forecast_flow/selection.json",
            "manifest": "data/manifests/largest.json",
            "freeze": freeze["commit"],
            "seed": str(SEED),
            "hardware": platform.machine() + " CPU",
            "numpy": np.__version__,
            "python": platform.python_version(),
            "sklearn": sklearn.__version__,
        },
    }
    write_evaluation_artifact(dest, artifact)
    for key, row in audit.items():
        print(key, row["all"][MODEL], row["reference"], row["all"][row["reference"]]["mae"], row["mae_difference_ci"])


if __name__ == "__main__":
    run(os.environ["TT_DATA_DIR"])
