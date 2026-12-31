"""TT-024 validation only. Save original training fits, never refit selected models."""

import argparse
import json
import pickle
import platform
from pathlib import Path

import numpy as np
import sklearn
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression

from ml.common import evaluation
from ml.surrogate.design import FEATURES, ROOT, TARGETS, digest, eligible, fit_baselines, load, predict_baselines


def model_inputs(name, x):
    if name == "linear":
        return np.column_stack((x, x[:, 0] * x[:, -1]))
    return x


def candidates():
    yield "linear", LinearRegression()
    for trees in (100, 300):
        for leaf in (1, 5):
            yield (
                f"rf_{trees}_{leaf}",
                RandomForestRegressor(n_estimators=trees, min_samples_leaf=leaf, random_state=17),
            )


def save(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def train(version, rows, source, out):
    reports = out / "reports"
    reports.mkdir(parents=True, exist_ok=False)
    env = {
        "workspace": "six-node",
        "protocol": "7a92834 section 9.1",
        "seed": "17",
        "python": platform.python_version(),
        "hardware": platform.machine() + " " + platform.system(),
        "numpy": np.__version__,
        "scikit-learn": sklearn.__version__,
        "dataset_checksum": source,
        "network": "six-node-" + version,
        "config": "pilot-v1" if version == "v1" else "benchmark-v2",
        "split_plan": "simulation/benchmark/" + ("v1_split.json" if version == "v1" else "results/split.json"),
    }
    dataset = "six-node-benchmark-" + version
    summary = {
        "label": "simulated",
        "dataset_id": dataset,
        "environment": env,
        "features": FEATURES[version],
        "targets": {},
    }
    _, completion = eligible(rows["train"], "completion_rate")
    if not np.all(completion == 1):
        raise ValueError("Revisit completion policy before tuning")
    summary["completion_rate"] = {"training_constant": 1.0, "eligible": len(completion), "fit": False}
    for target, unit in TARGETS.items():
        x, y = eligible(rows["train"], target)
        xv, yv = eligible(rows["val"], target)
        groups = ["ab:closed" if flag else "ab:open" for flag in xv[:, -1]]
        state = fit_baselines(x, y)
        base = predict_baselines(state, xv)
        scores = {name: evaluation.regression_metrics(yv, p) for name, p in base.items()}
        best_base = min(base, key=lambda n: scores[n]["MAE"])
        models = {}
        coverage = {
            split: {
                str(flag): {
                    "total": sum(k[-1] == flag for k, _ in rows[split]),
                    "eligible": int(sum(xx[:, -1] == flag)),
                }
                for flag in (0, 1)
            }
            for split, xx in [("train", x), ("val", xv)]
        }
        for name, model in candidates():
            model.fit(model_inputs(name, x), y)
            pred = model.predict(model_inputs(name, xv))
            models[name] = model
            scores[name] = evaluation.regression_metrics(yv, pred)
            records = evaluation.evaluate_regression(
                yv, {name: pred, **base}, model_id=name, target=target, unit=unit, groups=groups
            )
            records["limitations"].extend(
                [
                    "Simulated six-node validation only. No test scoring.",
                    "Eligibility counts by closure: " + json.dumps(coverage, sort_keys=True),
                ]
            )
            artifact = {
                "schema_version": "1.0",
                "experiment": "RQ1",
                "model_id": name,
                "dataset_id": dataset,
                "label": "simulated",
                "split": "val",
                "environment": env,
                **records,
            }
            evaluation.write_evaluation_artifact(reports / f"evaluation_{version}_val_{target}_{name}.json", artifact)
        best = min(models, key=lambda n: scores[n]["MAE"])
        path = out / f"{version}_{target}.pkl"
        path.write_bytes(pickle.dumps(models[best], protocol=5))
        summary["targets"][target] = {
            "unit": unit,
            "coverage": coverage,
            "trials": scores,
            "model_id": best,
            "baseline_id": best_base,
            "baseline_state": state,
            "baseline_minus_model_mae": scores[best_base]["MAE"] - scores[best]["MAE"],
            "binary": path.name,
            "checksum": digest(path),
            "input_order": FEATURES[version] + (["demand_x_closure"] if best == "linear" else []),
            "training_bounds": dict(zip(FEATURES[version], zip(x.min(axis=0), x.max(axis=0)), strict=True)),
        }
        print(version, target, best, best_base, summary["targets"][target]["baseline_minus_model_mae"])
    save(reports / f"selection_{version}.json", summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--v2-repo", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.resolve().is_relative_to(ROOT):
        parser.error("Keep model files outside the repo")
    inputs = {v: load(v, args.data, repo) for v, repo in [("v1", ROOT), ("v2", args.v2_repo)]}
    args.output.mkdir(parents=True, exist_ok=False)
    for v, (rows, checksum) in inputs.items():
        train(v, rows, checksum, args.output / v)
