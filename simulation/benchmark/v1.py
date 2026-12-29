"""TT-022. Generate paired SUMO runs without training or scoring any models."""

import csv
import hashlib
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from backend.app.services.contracts import contract_problems
from backend.app.settings import Settings
from simulation.runner import run_scenario

PLAN = Path(__file__).with_name("v1_split.json")
COUNTS = {"train": 160, "val": 40, "test": 40}


def scenarios(plan):
    levels = plan["demand_vph"]
    if (
        plan["protocol_commit"] != "7a92834cc1acb5e1f1fe15c209076037ab0d8561"
        or plan["config_version"] != "pilot-v1"
        or plan["network_version"] != "six-node-v1"
        or plan["sim_end_s"] != 1800
        or plan["sumo_version"] != "1.29.0"
        or plan["seeds"] != list(range(1, 11))
        or sorted(d for group in levels.values() for d in group) != list(range(300, 1401, 100))
        or levels.get("val") != [500, 1000]
        or levels.get("test") != [600, 1100]
        or set(levels) != set(COUNTS)
    ):
        raise ValueError("Split differs from approved RQ1 v1 protocol")
    for split, demands in levels.items():
        for demand in demands:
            for seed in plan["seeds"]:
                for closed in (False, True):
                    yield split, {
                        "schema_version": "1.0",
                        "label": "synthetic",
                        "network_id": "six-node",
                        "network_version": plan["network_version"],
                        "route_policy": "shortest",
                        "sim_end_s": plan["sim_end_s"],
                        "seed": seed,
                        "demand_vph": demand,
                        "closed_edges": ["AB"] if closed else [],
                    }


def generate(out: Path):
    plan_bytes = PLAN.read_bytes()
    plan = json.loads(plan_bytes)
    jobs = list(scenarios(plan))
    out.mkdir(parents=True, exist_ok=False)
    (out / PLAN.name).write_bytes(plan_bytes)

    def run(job):
        split, spec = job
        result = run_scenario(spec, output_root=out / "runs")
        if result["scenario"] != spec or result["sumo_version"].split()[-1] != plan["sumo_version"]:
            raise ValueError(f"Unexpected scenario or SUMO version in {result['run_id']}")
        fields = {k: v for k, v in result.items() if k != "scenario"}
        return {
            "split": split,
            "config_version": plan["config_version"],
            "demand_vph": spec["demand_vph"],
            "ab_closed": int(bool(spec["closed_edges"])),
            "seed": spec["seed"],
            "network_version": spec["network_version"],
            "sim_end_s": spec["sim_end_s"],
            "scenario": json.dumps(spec, sort_keys=True),
            **fields,
        }

    csv_path = out / "runs.csv"
    counts, statuses = Counter(), Counter()
    with csv_path.open("x", newline="", encoding="utf-8") as f, ThreadPoolExecutor(max_workers=2) as pool:
        for i, row in enumerate(pool.map(run, jobs), 1):
            if i == 1:
                writer = csv.DictWriter(f, fieldnames=list(row))
                writer.writeheader()
            writer.writerow(row)
            counts[row["split"]] += 1
            statuses[row["run_status"]] += 1
            if i % 20 == 0:
                print(f"{i}/{len(jobs)}", flush=True)
    print(counts, statuses)
    if counts != COUNTS or statuses.keys() - {"completed", "partial"}:
        raise ValueError("Investigate run logs before publishing")
    manifest = {
        "schema_version": "1.0",
        "label": "simulated",
        "dataset_id": "six-node-benchmark-v1",
        "source_url": "https://github.com/gayashan-indrasankha/TrafficTwin-AI/commit/" + plan["protocol_commit"],
        "licence": "Apache-2.0 (project-generated simulation)",
        "geography": "six-node synthetic network",
        "time_zone": "simulation seconds",
        "period": None,
        "interval_s": None,
        "checksum": "sha256:" + hashlib.sha256(csv_path.read_bytes()).hexdigest(),
        "splits": {s: f"{counts[s]} runs at {ds} veh/h" for s, ds in plan["demand_vph"].items()},
        "limitations": [
            "24 scenarios with 10 paired seeds each. Test demands measure interpolation only.",
            "Trip means include arrivals only. Run IDs and runtime vary between executions.",
            "Six-node simulation only. Not calibrated for real roads.",
        ],
    }
    if errors := contract_problems("DatasetManifest", manifest):
        raise ValueError(errors)
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    root = Settings().data_dir
    if root is None:
        raise SystemExit("Set TT_DATA_DIR first")
    generate(root / "six-node-benchmark-v1")
