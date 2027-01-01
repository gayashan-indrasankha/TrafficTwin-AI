"""TT-043 entry point. Keep run outputs and observations outside Git."""

import argparse
import hashlib
import json
from pathlib import Path

from backend.app.services.contracts import contract_problems
from simulation.calibration.observations import complete_bins, coverage, window
from simulation.calibration.search import (
    BASE,
    LANE_MISMATCHES,
    MAPPING,
    SEEDS,
    SHARES,
    SPATIAL,
    VERSION,
    averages,
    grid,
    synthetic_recovery,
    write_json,
)
from simulation.calibration.selection import compare, select
from simulation.osm.corridor import BUNDLE, network_path


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def pre_fit_diagnostics(records):
    eligible = [record for record in records if record["status"] == "eligible"]
    return {
        "label": "simulated",
        "trials": len(records),
        "eligible": len(eligible),
        "failures": [record["config"] for record in records if record["status"] != "eligible"],
        "runs": [
            {
                "config": record["config"],
                "deficit_404453": record["result"]["requested"] - record["counts"]["404453"],
                "deficit_404453_pct": 100 * (1 - record["counts"]["404453"] / record["result"]["requested"]),
                "mean_entry_wait_s": record["result"]["mean_entry_wait_s"],
                "unfinished": record["result"]["unfinished"],
                "bypass_arrivals": record["result"]["trips_via_detour"],
                "last_step_queues": record["last_step_queues"],
            }
            for record in eligible
        ],
    }


def fit(output, source):
    freeze = output / "fit-freeze.json"
    if freeze.exists():
        raise FileExistsError("Fit is already frozen")
    grid_path = output / "grid.json"
    records = read_json(grid_path)
    diagnostics = pre_fit_diagnostics(records)
    write_json(output / "pre-fit-diagnostics.json", diagnostics)
    print(f"Grid eligibility: {diagnostics['eligible']}/{diagnostics['trials']}", flush=True)
    bins, flagged = complete_bins(source, "fit")
    primary, audit = coverage(bins, "fit")
    audit["sustained_zero_slots"] = sum(flagged.get(key, 0) for key in primary)
    write_json(output / "fit-coverage.json", audit)
    if not audit["eligible"]:
        raise ValueError("Fit coverage gate failed")
    predictions = averages(records)
    winner, scores, finalists = select(primary, predictions)
    write_json(output / "fit-scores.json", {"candidate_scores": scores, "finalists": finalists})
    with freeze.open("x", encoding="utf-8") as handle:
        json.dump({
            "schedule": VERSION,
            "network_sha256": BUNDLE["network_sha256"],
            "grid_sha256": digest(grid_path),
            "observation_export_sha256": digest(source),
            "mapping": MAPPING,
            "spatial_holdout": SPATIAL,
            "lane_mismatches": LANE_MISMATCHES,
            "seeds": SEEDS,
            "fit_window": window("fit"),
            "holdout_window": window("holdout"),
            "fit_coverage": audit,
            "selection": winner,
        }, handle, indent=2, allow_nan=False)
        handle.write("\n")
    print("Frozen fit:", winner, flush=True)


def evaluate(output, source):
    freeze_path = output / "fit-freeze.json"
    grid_path = output / "grid.json"
    freeze = read_json(freeze_path)
    if (freeze["grid_sha256"] != digest(grid_path) or freeze["observation_export_sha256"] != digest(source)
            or freeze["mapping"] != MAPPING or freeze["network_sha256"] != BUNDLE["network_sha256"]
            or freeze["schedule"] != VERSION or freeze["holdout_window"] != window("holdout")):
        raise ValueError("Inputs differ from the frozen fit")
    predictions = averages(read_json(grid_path))
    multipliers = {int(hour): value for hour, value in freeze["selection"]["multipliers"].items()}
    share = freeze["selection"]["share"]
    baseline = dict.fromkeys(multipliers, 1.0)
    with (output / "holdout.started").open("x", encoding="utf-8") as marker:
        marker.write(digest(freeze_path) + "\n")
    bins, sustained = complete_bins(source, "holdout")
    primary, audit = coverage(bins, "holdout")
    audit["sustained_zero_slots"] = sum(sustained.get(key, 0) for key in primary)
    write_json(output / "holdout-coverage.json", audit)
    if not audit["eligible"]:
        raise ValueError("Holdout coverage gate failed")

    def score(rows):
        return {
            "n": len(rows),
            "metrics": {
                "uncalibrated": compare(rows, predictions, baseline, 0.0),
                "calibrated": compare(rows, predictions, multipliers, share),
            },
        }

    matched = {key: value for key, value in primary.items() if key[2] not in LANE_MISMATCHES}
    spatial = {key: value for key, value in bins.items() if key[0] in audit["retained"] and key[2] == SPATIAL}
    groups = {
        "temporal": score(primary),
        "spatial": score(spatial) if audit["spatial_eligible"] else None,
        "without_lane_mismatches": score(matched),
        "by_hour_pacific": {
            str(hour): score({key: value for key, value in primary.items() if key[1] == hour}) for hour in multipliers
        },
    }
    result = {
        "schema_version": "1.0",
        "label": "simulated",
        "data_label": "observed",
        "network_id": "sr87-n",
        "mapping": [{"sensor_id": sensor, "edge_id": edge} for sensor, edge in MAPPING.items()],
        "params": {
            "base_vph": BASE,
            "bypass_fraction": share,
            **{f"multiplier_{hour:02d}_pacific": value for hour, value in multipliers.items()},
        },
        "fit_window": freeze["fit_window"],
        "holdout_window": freeze["holdout_window"],
        "metrics": groups["temporal"]["metrics"],
    }
    problems = contract_problems("CalibrationResult", result)
    if problems:
        raise ValueError(f"Invalid CalibrationResult: {problems}")
    write_json(output / "holdout-analysis.json", {
        "label": "simulated", "data_label": "observed", "fit_freeze_sha256": digest(freeze_path), **groups,
    })
    write_json(output / "calibration-result.json", result)
    print(json.dumps(groups, indent=2), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("synthetic", "grid", "fit", "holdout"))
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--observations", type=Path, help="External TT-040 LargeST Parquet export")
    args = parser.parse_args()
    data = args.data.resolve()
    output = args.output.resolve()
    root = Path(__file__).resolve().parents[2]
    if data.is_relative_to(root) or output.is_relative_to(root):
        parser.error("Use external input and output directories")
    network_path(data)
    if args.stage in ("fit", "holdout"):
        source = args.observations.resolve() if args.observations else data / "sensors/largest-ca-2019-v1.parquet"
        if source.is_relative_to(root):
            parser.error("Use an external observation file")
        (fit if args.stage == "fit" else evaluate)(output, source)
        return
    records = grid(data, output / "runs", (0.0,) if args.stage == "synthetic" else SHARES)
    if args.stage == "synthetic":
        report = synthetic_recovery(records)
        write_json(output / "synthetic_recovery.json", report)
        print("Synthetic recovery:", report, flush=True)
    else:
        write_json(output / "grid.json", records)


if __name__ == "__main__":
    main()
