"""TT-023. Freeze a paired design, then generate SUMO outcomes outside Git."""

import csv
import hashlib
import json
import platform
import random
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path

from backend.app.settings import REPO_ROOT, Settings
from simulation import runner, six_node
from simulation.benchmark import truck_pilot

COUNTS = {"train": 60, "val": 20, "v2_in_range": 20, "v2_high_demand": 20}
PROTOCOL = "7a92834cc1acb5e1f1fe15c209076037ab0d8561"
SEEDS = list(range(1, 6))
NETWORK = "six-node-v2"
CONFIG = "benchmark-v2"


def checksum(path):
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def partition(i):
    if i >= 100:
        return "v2_high_demand"
    return {4: "v2_in_range", 2: "val"}.get(i % 5, "train")


def design():
    if sys.version_info[:2] != (3, 11):
        raise RuntimeError("Reproduce the design with Python 3.11")
    rng = random.Random(17)
    columns = [rng.sample(range(120), 120) for _ in range(3)]
    points = []
    for pid, (i, j, k) in enumerate(zip(*columns)):
        points.append(
            {
                "point_id": pid,
                "split": partition(i),
                "demand_stratum": i,
                "factors": {
                    "demand_vph": 305 + 10 * i,
                    "detour_speed_kmh": 20 + (j + 0.5) / 4,
                    "heavy_vehicle_share": (k + 0.5) / 120 * 0.2,
                },
            }
        )
    return points


def jobs(points):
    if (
        Counter(p["split"] for p in points) != COUNTS
        or len({p["point_id"] for p in points}) != 120
        or points != design()
    ):
        raise ValueError("Design differs from frozen protocol")
    for p in points:
        for seed in SEEDS:
            for closed in (False, True):
                yield (
                    p["point_id"],
                    p["split"],
                    {
                        "schema_version": "1.0",
                        "label": "synthetic",
                        "network_id": "six-node",
                        "network_version": NETWORK,
                        "sim_end_s": 1800,
                        "route_policy": "shortest",
                        "factors": p["factors"],
                        "seed": seed,
                        "closed_edges": ["AB"] if closed else [],
                    },
                )


def run(job, root):
    pid, split, spec = job
    result = runner._run_prepared(
        spec, output_root=root, prepare=partial(truck_pilot.prepare, variable_speed=True), is_detour=six_node.is_detour
    )
    if result["scenario"] != spec or result["sumo_version"].split()[-1] != "1.29.0":
        raise ValueError("Scenario or SUMO version mismatch")
    row = truck_pilot.audit(result, root / result["run_id"])
    if row["running"] + row["waiting"] != result["unfinished"]:
        raise ValueError("Unreconciled trips")
    return dict(
        point_id=pid, split=split, network_version=NETWORK, config_version=CONFIG, sim_end_s=spec["sim_end_s"], **row
    ) | {k: v for k, v in result.items() if k != "scenario"}


def generate(out: Path):
    out = out.resolve()
    if out.is_relative_to(REPO_ROOT):
        raise ValueError("Use an external data directory")
    points = design()
    batch = list(jobs(points))
    out.mkdir(parents=True, exist_ok=False)
    plan = {
        "protocol_commit": PROTOCOL,
        "python": platform.python_version(),
        "sumo": "1.29.0",
        "config_version": CONFIG,
        "network_version": NETWORK,
        "seeds": SEEDS,
        "ab_closed": [False, True],
        "route_policy": "shortest",
        "sim_end_s": 1800,
        "inflow_s": 900,
        "design_seed": 17,
        "network_sha256": checksum(Path(six_node.__file__)),
        "vehicle_config_sha256": checksum(Path(truck_pilot.__file__)),
        "generator_sha256": checksum(Path(__file__)),
        "points": points,
    }
    (out / "split.json").write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    with (out / "runs.csv").open("x", newline="", encoding="utf-8") as f, ThreadPoolExecutor(max_workers=2) as pool:
        for i, row in enumerate(pool.map(partial(run, root=out / "runs"), batch), 1):
            if i == 1:
                writer = csv.DictWriter(f, fieldnames=list(row))
                writer.writeheader()
            writer.writerow(row)
            if i % 100 == 0:
                f.flush()
                print(i, flush=True)


if __name__ == "__main__":
    root = Settings().data_dir
    if root is None:
        raise SystemExit("Set TT_DATA_DIR first")
    generate(root / "six-node-benchmark-v2")
