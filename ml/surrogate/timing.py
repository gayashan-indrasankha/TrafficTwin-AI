"""RQ1 validation-only timing. Run serially, on the same host as model inference."""

import argparse
import hashlib
import json
import pickle
import platform
from pathlib import Path
from statistics import median
from time import perf_counter

import numpy as np
import sklearn

from ml.surrogate.design import FEATURES, ROOT, TARGETS
from ml.surrogate.train import model_inputs
from simulation.benchmark import v1, v2


def selected(version, data):
    # Selection files belong to the reviewed repository. Never use a pickle's own sidecar for trust.
    info = json.loads((ROOT / f"artifacts/surrogate/selection_{version}.json").read_bytes())
    env = info["environment"]
    if sklearn.__version__ != env["scikit-learn"] or np.__version__ != env["numpy"]:
        raise ValueError("Use the original training libraries")
    models = {}
    for key in TARGETS:
        meta = info["targets"][key]
        binary = (data / "tt024-validation" / version / meta["binary"]).read_bytes()
        if "sha256:" + hashlib.sha256(binary).hexdigest() != meta["checksum"]:
            raise ValueError("Unexpected model checksum")
        models[key] = pickle.loads(binary)
    return info, models


def measure(version, data, folder):
    start = perf_counter()
    info, models = selected(version, data)
    load_s = perf_counter() - start
    jobs = (
        [(None, split, spec) for split, spec in v1.scenarios(json.loads(v1.PLAN.read_bytes()))]
        if version == "v1"
        else list(v2.jobs(v2.design()))
    )
    records = []
    output = folder / f"{version}.jsonl"
    with output.open("x") as log:
        for job in jobs:
            _, split, spec = job
            if split != "val":
                continue
            start = perf_counter()
            result = (
                v1.run_scenario(spec, output_root=folder / "runs") if version == "v1" else v2.run(job, folder / "runs")
            )
            total = perf_counter() - start
            if result["run_status"] != "completed" or not result["sumo_version"].endswith("1.29.0"):
                raise ValueError("Invalid validation simulation")
            features = spec.get("factors", spec) | {"ab_closed": int(bool(spec["closed_edges"]))}
            x = np.array([[features[f] for f in FEATURES[version]]], dtype=float)
            durations = []
            for _ in range(35):
                start = perf_counter()
                for key, model in models.items():
                    model.predict(model_inputs(info["targets"][key]["model_id"], x))
                durations.append(perf_counter() - start)
            record = {
                "inputs": x.tolist()[0],
                "seed": spec["seed"],
                "run": result["run_id"],
                "sumo_s": result["runtime_s"],
                "total_s": total,
                "warm_s": durations[5:],
            }
            print(json.dumps(record), file=log, flush=True)
            records.append(record)
    simulation = median(r["sumo_s"] for r in records)
    inference = median(t for r in records for t in r["warm_s"])
    return {
        "count": len(records),
        "load_s": load_s,
        "sumo_s": simulation,
        "warm_s": inference,
        "speedup": simulation / inference,
        "runner_overhead_s": median(r["total_s"] - r["sumo_s"] for r in records),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("data", type=Path)
    args = parser.parse_args()
    folder = args.data / "tt025-timing"
    folder.mkdir(exist_ok=False)
    report = {"host": platform.platform(), "sumo": "1.29.0"}
    for version in FEATURES:
        report[version] = measure(version, args.data, folder)
        (folder / "timing.json").write_text(json.dumps(report, indent=2) + "\n")
