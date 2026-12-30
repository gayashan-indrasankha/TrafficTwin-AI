"""Audit TT-023's paired SUMO outputs and export the derived benchmark and seed noise."""

import csv
import json
import math
from collections import Counter, defaultdict
from statistics import variance

from backend.app.services.contracts import contract_problems
from backend.app.settings import Settings
from simulation.benchmark import v2

TARGETS = ("mean_speed_kmh", "mean_total_delay_s", "mean_journey_time_s", "completion_rate")


def noise(rows, target):
    """RQ1 section 9.1. Weight each eligible scenario variance by its seed count."""
    groups = defaultdict(list)
    for row in rows:
        group = groups[row["point_id"], row["ab_closed"]]
        value = row[target]
        if row["run_status"] in ("completed", "partial") and value is not None and math.isfinite(value):
            group.append(value)
    eligible = [g for g in groups.values() if len(g) >= 2]
    n = sum(map(len, eligible))
    return {
        "noise": math.sqrt(sum(len(g) * variance(g) for g in eligible) / n) if n else None,
        "groups": len(eligible),
        "rows": n,
        "excluded_groups": len(groups) - len(eligible),
        "excluded_rows": len(rows) - n,
    }


def audit(root):
    plan = json.loads((root / "split.json").read_bytes())
    if plan["protocol_commit"] != v2.PROTOCOL or plan["seeds"] != v2.SEEDS or plan["ab_closed"] != [False, True]:
        raise ValueError("Split metadata mismatch")
    seen = set()
    rows = []
    with (root / "runs.csv").open(newline="", encoding="utf-8") as f:
        for row, (pid, split, spec) in zip(csv.DictReader(f), v2.jobs(plan["points"]), strict=True):
            rid = row["run_id"]
            if rid in seen or not rid.startswith("sumo-") or "/" in rid or "\\" in rid:
                raise ValueError("Duplicate or invalid run ID")
            seen.add(rid)
            work = root / "runs" / rid
            result = json.loads((work / "result.json").read_bytes())
            if result["scenario"] != spec or result["run_id"] != rid or contract_problems("SimulationResult", result):
                raise ValueError(f"Unexpected result {rid}")
            expected = {
                "point_id": pid,
                "split": split,
                "network_version": v2.NETWORK,
                "config_version": v2.CONFIG,
                "sim_end_s": spec["sim_end_s"],
                **v2.truck_pilot.audit(result, work),
                **{k: v for k, v in result.items() if k != "scenario"},
            }
            if row != {k: "" if v is None else str(v) for k, v in expected.items()}:
                raise ValueError(f"CSV mismatch {rid}")
            if expected["ab_closed"] and expected["arrived"] != expected["trips_via_detour"]:
                raise ValueError(f"Missing detour {rid}")
            if expected["ab_closed"] and expected["loaded"] != rows[-1]["loaded"]:
                raise ValueError(f"Unpaired inflow {rid}")
            rows.append(expected)
    return rows


def plot(rows, path):
    from matplotlib.figure import Figure

    fig = Figure(figsize=(10, 6), layout="constrained")
    axes = fig.subplots(2, 2, sharex=True)
    fig.suptitle("Six-node v2   /   Simulated training scenarios", fontsize=16)
    for ax, key, label in zip(
        axes.flat, TARGETS, ["Mean speed (km/h)", "Total delay (s)", "Journey time (s)", "Completion (fraction)"]
    ):
        for closed, color, name in [(0, "#00796b", "AB open"), (1, "#b14421", "AB closed")]:
            subset = [r for r in rows if r["split"] == "train" and r["ab_closed"] == closed and r[key] is not None]
            ax.scatter(
                [r["demand_vph"] for r in subset],
                [r[key] for r in subset],
                s=15,
                alpha=0.55,
                color=color,
                label=name,
                marker="x" if closed else "o",
            )
        ax.set_title(label, loc="left")
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=0.15)
    axes[0, 0].legend()
    fig.supxlabel("Demand (vehicles/hour)")
    fig.savefig(path, dpi=140)


def report(root):
    rows = audit(root)
    stats = {}
    for split in v2.COUNTS:
        subset = [r for r in rows if r["split"] == split]
        stats[split] = {}
        for state, closed in [("all", None), ("open", 0), ("closed", 1)]:
            selected = [r for r in subset if closed is None or r["ab_closed"] == closed]
            stats[split][state] = {key: noise(selected, key) for key in TARGETS}
    dataset = root / "benchmark_v2.csv"
    with dataset.open("w", newline="", encoding="utf-8") as f:
        # Publish run-level summaries only. Keep class diagnostics and raw files external.
        fields = [
            "label",
            "point_id",
            "split",
            "demand_vph",
            "detour_speed_kmh",
            "heavy_vehicle_share",
            "ab_closed",
            "seed",
            "run_status",
            *TARGETS,
            "requested",
            "loaded",
            "departed",
            "arrived",
            "unfinished",
            "teleport_count",
            "trips_via_detour",
            "truck_departed",
            "truck_arrived",
            "mean_entry_wait_s",
            "mean_time_loss_s",
            "runtime_s",
            "run_id",
        ]
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    manifest = {
        "schema_version": "1.0",
        "label": "simulated",
        "dataset_id": "six-node-benchmark-v2",
        "source_url": "https://github.com/gayashan-indrasankha/TrafficTwin-AI/commit/" + v2.PROTOCOL,
        "licence": "Apache-2.0 (project-generated simulation)",
        "geography": "six-node synthetic network",
        "time_zone": "simulation seconds",
        "period": None,
        "interval_s": None,
        "checksum": v2.checksum(dataset),
        "splits": {k: f"{v} points, {10 * v} runs" for k, v in v2.COUNTS.items()},
        "limitations": [
            "Arrival-only trip means. Report completion alongside them.",
            "In-range and high-demand tests are separate. Detour speed and truck share correlate within each.",
            "Run IDs and runtimes vary. Synthetic network only, not calibrated to real roads.",
        ],
    }
    if errors := contract_problems("DatasetManifest", manifest):
        raise ValueError(errors)
    summary = {
        "label": "simulated",
        "statuses": Counter(r["run_status"] for r in rows),
        "teleports": sum(r["teleport_count"] for r in rows),
        "noise_by_split": stats,
        "split_checksum": v2.checksum(root / "split.json"),
        "runs_checksum": v2.checksum(root / "runs.csv"),
    }
    for name, data in [("manifest", manifest), ("noise", summary)]:
        (root / f"{name}.json").write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    plot(rows, root / "training.png")
    print(summary["statuses"], summary["teleports"])
    for split, groups in stats.items():
        print(split, [metrics["noise"] for metrics in groups["all"].values()])


if __name__ == "__main__":
    base = Settings().data_dir
    if base is None:
        raise SystemExit("Set TT_DATA_DIR first")
    report(base / "six-node-benchmark-v2")
