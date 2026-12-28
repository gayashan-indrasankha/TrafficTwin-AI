"""TT-042 direct forecasting. This entry point reads train and validation only."""

import hashlib
import json
import os
import pickle
import platform
from datetime import datetime
from pathlib import Path

import numpy as np
import sklearn
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor

from ingestion.sensors.sources import FLOW, SR87
from ml.common.evaluation import regression_metrics
from ml.forecast_flow.eda import ROOT, read_grid
from ml.forecast_flow.validation import samples
from ml.forecast_speed.features import HORIZONS_STEPS, LOOKBACK_STEPS, history_features

OUTPUT = ROOT / "artifacts/forecast_flow"
SEED = 42


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def paths(base):
    base = Path(base).resolve()
    source = (base / "sensors" / f"{FLOW.version}.parquet").resolve()
    models = (base / "forecast_flow/tt042").resolve()
    if base.is_relative_to(ROOT) or any(not p.is_relative_to(base) for p in (source, models)):
        raise ValueError("Expected external TT_DATA_DIR")
    return source, models


def window(path, split):
    spec = json.loads((ROOT / "data/manifests/largest.json").read_text())
    start, end = map(datetime.fromisoformat, spec["splits"][split].split("/"))
    expected = {
        "train": (FLOW.start, datetime.fromisoformat("2019-09-01T07:00:00Z")),
        "validation": (datetime.fromisoformat("2019-09-01T07:00:00Z"), datetime.fromisoformat("2019-11-01T07:00:00Z")),
        "test": (datetime.fromisoformat("2019-11-01T07:00:00Z"), FLOW.end),
    }
    if (start, end) != expected[split] or spec["dataset_id"] != FLOW.version:
        raise ValueError("Unexpected RQ5 partition")
    return read_grid(path, start, end)


def design(times, values, h, prior=None):
    """Rows are origins and columns are stations. Only the calendar looks ahead."""
    prefix = 0 if prior is None else LOOKBACK_STEPS
    data = values if prior is None else np.vstack([prior[-prefix:], values])
    arrays, complete = history_features(data)
    valid = complete[prefix:-h] & np.isfinite(values[h:])
    clock = times[h:]
    calendar = [
        np.array([t.hour * 12 + t.minute // 5 for t in clock]),
        np.array([t.weekday() for t in clock]),
        np.array([t.weekday() >= 5 for t in clock]),
    ]
    parts = [a[prefix:-h] for a in arrays]
    parts.append(np.broadcast_to(np.arange(values.shape[1]), valid.shape))
    parts.extend(np.broadcast_to(c[:, None], valid.shape) for c in calendar)
    return np.stack(parts, axis=-1).astype(np.float32), valid


def candidates():
    for depth in (12, 18):
        yield (
            f"rf{depth}",
            RandomForestRegressor(
                n_estimators=24,
                max_samples=0.18,
                min_samples_leaf=10,
                max_depth=depth,
                max_features=0.8,
                random_state=SEED,
                n_jobs=4,
            ),
        )
    for leaves in (31, 63):
        yield (
            f"gb{leaves}",
            HistGradientBoostingRegressor(
                max_iter=120,
                learning_rate=0.1,
                l2_regularization=1,
                min_samples_leaf=30,
                max_leaf_nodes=leaves,
                early_stopping=False,
                random_state=SEED,
            ),
        )


def run(base):
    source, models = paths(base)
    if (OUTPUT / "freeze.json").exists():
        raise ValueError("Selection already frozen")
    train_times, train = window(source, "train")
    val_times, val = window(source, "validation")
    reference = json.loads((OUTPUT / "coverage.json").read_text())["horizons_min"]
    models.mkdir(parents=True, exist_ok=True)
    report = {
        "label": "forecast_replay",
        "split": "validation",
        "dataset": FLOW.version,
        "stations": list(SR87),
        "python": platform.python_version(),
        "sklearn": sklearn.__version__,
        "numpy": np.__version__,
        "seed": SEED,
        "horizons": {},
    }
    for minutes, truth, _, keep, _, _ in samples(train_times + val_times, train, val):
        h = minutes // 5
        x, fit = design(train_times, train, h)
        z, available = design(val_times, val, h, train)
        ref = reference[str(minutes)]
        if not np.array_equal(available, keep) or keep.sum() != ref["all"]["n"]:
            raise ValueError("Validation coverage differs from TT-041")
        X, y, Z = x[fit], train[h:][fit], z[keep]
        trials = {}
        best = None
        dest = models / f"flow_{minutes}.pkl"
        for name, model in candidates():
            model.fit(X, y)
            scores = regression_metrics(truth[keep].tolist(), model.predict(Z).tolist())
            print(minutes, name, scores, flush=True)
            trials[name] = scores
            key = (scores["MAE"], scores["RMSE"])
            if best is None or key < best:
                best, winner = key, name
                dest.write_bytes(pickle.dumps(model, protocol=5))
        report["horizons"][str(minutes)] = {
            "selected": winner,
            "trials": trials,
            "sha256": digest(dest),
            "baseline": ref["selected"],
            "train_n": len(y),
            "validation_n": len(Z),
        }
    if len(report["horizons"]) != len(HORIZONS_STEPS):
        raise ValueError("Incomplete selection")
    (OUTPUT / "selection.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf8")


if __name__ == "__main__":
    run(os.environ["TT_DATA_DIR"])
