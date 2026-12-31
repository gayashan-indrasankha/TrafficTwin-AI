"""Frozen RQ1 analysis. Only the explicitly requested final run scores holdouts."""

import argparse
import csv
import hashlib
import io
import json
import platform
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from ml.common.evaluation import evaluate_regression, regression_metrics, write_evaluation_artifact
from ml.surrogate.design import FEATURES, ROOT, TARGETS, development_rows, predict_baselines
from ml.surrogate.timing import selected
from ml.surrogate.train import model_inputs

OUT = ROOT / "artifacts/surrogate"
LOCK = OUT / "rq1_freeze.json"
SPLITS = {"v1": {"test": 40}, "v2": {"v2_in_range": 200, "v2_high_demand": 200}}
GROUPS = ("ab:open", "ab:closed")


def inputs(data, version):
    info, models = selected(version, data)
    path = (
        data / "six-node-benchmark-v1/runs.csv"
        if version == "v1"
        else ROOT / "simulation/benchmark/results/benchmark_v2.csv"
    )
    raw = path.read_bytes()
    if version == "v2":
        raw = raw.replace(b"\r\n", b"\n")
    manifest = json.loads((ROOT / f"data/manifests/six_node_benchmark_{version}.json").read_bytes())
    if not (
        "sha256:" + hashlib.sha256(raw).hexdigest() == manifest["checksum"] == info["environment"]["dataset_checksum"]
    ):
        raise ValueError("Dataset mismatch")
    rows = list(csv.DictReader(io.StringIO(raw.decode())))
    development_rows(version, rows)
    return info, models, rows


def interval(keys, gains):
    """Resample entire input points and weight each included row equally."""
    groups = defaultdict(list)
    for point, value in zip(keys, gains, strict=True):
        groups[point].append(value)
    sums = np.array([sum(g) for g in groups.values()])
    counts = np.array([len(g) for g in groups.values()])
    idx = np.random.default_rng(17).integers(len(groups), size=(1000, len(groups)))
    draws = sums[idx].sum(axis=1) / counts[idx].sum(axis=1)
    return np.percentile(draws, [2.5, 97.5]).tolist()


def noise(keys, actual, predicted):
    groups = defaultdict(list)
    for i, key in enumerate(keys):
        groups[key].append(i)
    valid = [ids for ids in groups.values() if len(ids) > 1]
    rows = [i for ids in valid for i in ids]
    result = {"excluded_groups": len(groups) - len(valid), "excluded_rows": len(actual) - len(rows), "rows": len(rows)}
    if rows:
        ref = float(np.sqrt(sum(len(ids) * np.var(actual[ids], ddof=1) for ids in valid) / len(rows)))
        rmse = float(np.sqrt(np.mean((predicted[rows] - actual[rows]) ** 2)))
        result.update(seed_noise=ref, matched_rmse=rmse)
        if ref > 0:
            result["rmse_over_noise"] = rmse / ref
    return result


def changes(keys, seeds, actual, predicted):
    pairs = defaultdict(dict)
    for key, seed, y, p in zip(keys, seeds, actual, predicted, strict=True):
        pairs[key[:-1], seed][int(key[-1])] = np.array([y, p])
    diff = [pair[1] - pair[0] for pair in pairs.values() if len(pair) == 2]
    summary = {"matched_pairs": len(diff), "unmatched_rows": len(actual) - 2 * len(diff)}
    if diff:
        truth, estimate = np.array(diff).T
        summary.update(
            simulated_mean=float(truth.mean()),
            predicted_mean=float(estimate.mean()),
            metrics=regression_metrics(truth, estimate),
        )
    return summary


def analyse(version, split, rows, info, models, output):
    """Evaluate the fixed development choices on a single partition."""
    summary = {"status": dict(Counter(r["run_status"] for r in rows)), "targets": {}}
    samples = {}
    for row in rows:
        if int(row["teleport_count"]) or int(row["loaded"]) != int(row["arrived"]) + int(row["unfinished"]):
            raise ValueError("Review run accounting")
    for flag, group in enumerate(GROUPS):
        subset = [r for r in rows if int(r["ab_closed"]) == flag]
        rates = [
            float(r["completion_rate"])
            for r in subset
            if r["completion_rate"] and r["run_status"] in ("completed", "partial")
        ]
        summary[group] = {
            "runs": len(subset),
            "completion_n": len(rates),
            "mean_completion": float(np.mean(rates)) if rates else None,
        }
    for target, unit in TARGETS.items():
        meta = info["targets"][target]
        model = meta["model_id"]
        baseline = meta["baseline_id"]
        mask = [
            r
            for r in rows
            if r["run_status"] in ("completed", "partial") and r[target] and np.isfinite(float(r[target]))
        ]
        keys = [tuple(float(r[f]) for f in FEATURES[version]) for r in mask]
        x = np.asarray(keys)
        y = np.array([float(r[target]) for r in mask])
        groups = [GROUPS[int(k[-1])] for k in keys]
        preds = predict_baselines(meta["baseline_state"], x)
        prediction = models[target].predict(model_inputs(model, x))
        preds[model] = prediction
        scores = evaluate_regression(y, preds, model_id=model, target=target, unit=unit, groups=groups)
        detail = {
            "model": model,
            "baseline": baseline,
            "change": changes(keys, [r["seed"] for r in mask], y, prediction),
        }
        for group in ["overall", *GROUPS]:
            idx = [i for i, g in enumerate(groups) if group == "overall" or group == g]
            sub = [keys[i] for i in idx]
            count = len(rows) if group == "overall" else summary[group]["runs"]
            record = {"eligible": len(idx), "excluded": count - len(idx)}
            detail[group] = record
            if not idx:
                continue
            base = np.asarray(preds[baseline])[idx]
            gain = np.abs(base - y[idx]) - np.abs(prediction[idx] - y[idx])
            low, high = interval([k[:-1] for k in sub], gain)
            record.update(noise(sub, y[idx], prediction[idx]))
            record.update(
                gain=float(gain.mean()),
                ci=[low, high],
                scores=regression_metrics(y[idx], prediction[idx]),
                baseline_mae=float(np.abs(base - y[idx]).mean()),
            )
            extras = {"baseline_minus_model_mae": record["gain"], "gain_low95": low, "gain_high95": high}
            for name in ["seed_noise", "matched_rmse", "rmse_over_noise"]:
                if name in record:
                    extras[name] = record[name]
            for name, value in extras.items():
                metric = {
                    "target": target,
                    "metric": name,
                    "value": value,
                    "unit": "1" if name == "rmse_over_noise" else unit,
                }
                if group != "overall":
                    metric["group"] = group
                scores["metrics"].append(metric)
        summary["targets"][target] = detail
        scores["limitations"].extend(
            [
                "Simulated six-node arrivals only. Completion and coverage in rq1_summary.json. No OSM use.",
                f"Frozen baseline {baseline}. Gain is baseline MAE minus model MAE. Paired 95% intervals use 1000 whole-point draws.",
                "Only two held-out demand levels. Intervals have limited precision."
                if version == "v1"
                else "Correlated truck share and detour speed. High demand is extrapolation.",
                ", ".join(
                    f"{g} eligible {detail[g]['eligible']}/{summary[g]['runs']}, mean completion {summary[g]['mean_completion']}"
                    for g in GROUPS
                ),
            ]
        )
        artifact = {
            "schema_version": "1.0",
            "experiment": "RQ1",
            "dataset_id": info["dataset_id"],
            "label": "simulated",
            "split": split,
            "model_id": model,
            "environment": info["environment"]
            | {
                "host": platform.platform(),
                "selection": f"selection_{version}.json",
                "freeze": "rq1_freeze.json",
                "sumo": "1.29.0",
            },
            **scores,
        }
        write_evaluation_artifact(output / f"evaluation_{version}_{split}_{target}_{model}.json", artifact)
        samples[target] = {
            "demand": x[:, 0].tolist(),
            "closed": x[:, -1].tolist(),
            "actual": y.tolist(),
            "prediction": prediction.tolist(),
        }
    return summary, samples


def fingerprint():
    paths = [
        "ml/common/evaluation.py",
        "contracts/EvaluationArtifact.schema.json",
        "simulation/benchmark/v1_split.json",
        "simulation/benchmark/results/split.json",
        "docs/research/ML_PROTOCOL.md",
    ]
    paths.extend("ml/surrogate/" + name + ".py" for name in ("design", "train", "holdout", "timing"))
    paths.extend(f"artifacts/surrogate/selection_{v}.json" for v in FEATURES)
    return {p: hashlib.sha256((ROOT / p).read_bytes().replace(b"\r\n", b"\n")).hexdigest() for p in paths}


def write_new(path, value):
    with path.open("x") as f:
        json.dump(value, f, indent=2, allow_nan=False)
        f.write("\n")


def reserve(folder, freeze):
    # The external marker also protects a fresh checkout on the same data root.
    folder.mkdir(exist_ok=False)
    write_new(folder / "started.json", {"started": datetime.now(UTC).isoformat(), "freeze": freeze})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["rehearse", "freeze", "score-once"])
    parser.add_argument("data", type=Path)
    args = parser.parse_args()
    data = args.data.resolve()
    if data.is_relative_to(ROOT):
        raise ValueError("Use external data storage")
    versions = {v: inputs(data, v) for v in FEATURES}
    if args.action == "rehearse":
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as tmp:
            for v, (info, models, records) in versions.items():
                val = [r for r in records if r["split"] == "val"]
                summary, _ = analyse(v, "val", val, info, models, Path(tmp))
                for key, t in summary["targets"].items():
                    meta = info["targets"][key]
                    for metric, actual in t["overall"]["scores"].items():
                        if not np.isclose(actual, meta["trials"][meta["model_id"]][metric], atol=1e-10, rtol=0):
                            raise ValueError(f"Validation mismatch for {v} {key} {metric}")
                    if not np.isclose(t["overall"]["gain"], meta["baseline_minus_model_mae"], atol=1e-10, rtol=0):
                        raise ValueError("Baseline mismatch")
                print(v, len(val), "validation rows verified")
        return
    stamp = fingerprint()
    if args.action == "freeze":
        write_new(LOCK, stamp)
        return
    if stamp != json.loads(LOCK.read_bytes()) or (OUT / "rq1_summary.json").exists():
        raise PermissionError("Already scored or inputs changed")
    folder = data / "tt025-final"
    reserve(folder, stamp)
    write_new(OUT / "rq1_test_run.json", json.loads((folder / "started.json").read_bytes()))
    result = {}
    for v, (info, models, records) in versions.items():
        for split, size in SPLITS[v].items():
            subset = [r for r in records if r["split"] == split]
            if len(subset) != size:
                raise ValueError("Unexpected split size")
            summary, samples = analyse(v, split, subset, info, models, OUT)
            write_new(folder / f"{split}.json", samples)
            result[split] = summary
    write_new(OUT / "rq1_summary.json", result)
    write_new(folder / "finished.json", {"finished": datetime.now(UTC).isoformat(), "summary": result})


if __name__ == "__main__":
    main()
