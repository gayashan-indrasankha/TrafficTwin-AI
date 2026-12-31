"""RQ1 §9.1 training inputs and training-only baseline state."""

import csv
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
FEATURES = {
    "v1": ["demand_vph", "ab_closed"],
    "v2": ["demand_vph", "detour_speed_kmh", "heavy_vehicle_share", "ab_closed"],
}
TARGETS = {"mean_speed_kmh": "km/h", "mean_total_delay_s": "s", "mean_journey_time_s": "s"}


def digest(path):
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def load(version, data, repo):
    path = (
        data / "six-node-benchmark-v1/runs.csv"
        if version == "v1"
        else repo / "simulation/benchmark/results/benchmark_v2.csv"
    )
    manifest = json.loads((repo / f"data/manifests/six_node_benchmark_{version}.json").read_bytes())
    fingerprint = digest(path)
    if version == "v2":
        fingerprint = "sha256:" + hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    if fingerprint != manifest["checksum"] or manifest["dataset_id"] != "six-node-benchmark-" + version:
        raise ValueError("Dataset identity or checksum mismatch")
    with path.open(newline="", encoding="utf-8") as f:
        rows = development_rows(version, csv.DictReader(f))
    return rows, fingerprint


def development_rows(version, records):
    """Check complete paired coverage using inputs only. Never convert holdout targets."""
    seeds = 10 if version == "v1" else 5
    expected = (
        {"train": 8, "val": 2, "test": 2}
        if version == "v1"
        else {"train": 60, "val": 20, "v2_in_range": 20, "v2_high_demand": 20}
    )
    split_points = defaultdict(set)
    seen = set()
    out = {"train": [], "val": []}
    for row in records:
        split = row["split"]
        x = tuple(float(row[k]) for k in FEATURES[version])
        seed = int(row["seed"])
        key = (x, seed)
        if (
            key in seen
            or not 1 <= seed <= seeds
            or x[-1] not in (0, 1)
            or not all(map(math.isfinite, x))
            or row["label"] != "simulated"
        ):
            raise ValueError("Duplicate or invalid scenario")
        seen.add(key)
        split_points[split].add(x[:-1])
        if split in out:
            out[split].append((x, row))
    if (
        {k: len(v) for k, v in split_points.items()} != expected
        or len(set.union(*split_points.values())) != sum(expected.values())
        or len(seen) != sum(expected.values()) * 2 * seeds
    ):
        raise ValueError("Incomplete or overlapping scenario splits")
    return out


def eligible(rows, target):
    pairs = []
    for x, row in rows:
        if row["run_status"] not in ("completed", "partial") or not row[target]:
            continue
        value = float(row[target])
        if math.isfinite(value):
            pairs.append((x, value))
    if not pairs:
        raise ValueError(f"No eligible {target} rows")
    x, y = zip(*pairs)
    return np.array(x), np.array(y)


def fit_baselines(x, y):
    points = defaultdict(list)
    for key, value in zip(x, y, strict=True):
        points[tuple(key)].append(value)
    ordered = sorted(points)
    distinct = np.unique(x[:, :-1], axis=0)
    return {
        "mean": float(np.mean(y)),
        "closure": [float(np.mean(y[x[:, -1] == flag])) for flag in (0, 1)],
        "points": [list(k) for k in ordered],
        "outcomes": [float(np.mean(points[k])) for k in ordered],
        "center": distinct.mean(axis=0).tolist(),
        "scale": distinct.std(axis=0).tolist(),
    }


def predict_baselines(state, x):
    points = np.asarray(state["points"])
    values = np.asarray(state["outcomes"])
    center = np.asarray(state["center"])
    scale = np.asarray(state["scale"])
    active = scale > 0
    result = {
        "global_mean": np.full(len(x), state["mean"]),
        "closure_mean": np.asarray(state["closure"])[x[:, -1].astype(int)],
        "piecewise": [],
    }
    if x.shape[1] == 4:
        result["nearest"] = []
    for row in x:
        mask = points[:, -1] == row[-1]
        if not mask.any():
            raise ValueError("Missing training closure")
        xp = points[mask, :-1]
        yp = values[mask]
        result["piecewise"].append(np.interp(row[0], xp[:, 0], yp))
        if "nearest" in result:
            # Sorted demand order resolves ties. Constant dimensions contribute nothing.
            a = (xp[:, active] - center[active]) / scale[active]
            b = (row[:-1][active] - center[active]) / scale[active]
            result["nearest"].append(yp[np.argmin(np.sum((a - b) ** 2, axis=1))])
    return result
