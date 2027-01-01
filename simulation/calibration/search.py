"""TT-043 candidate simulation, caching and calibration metrics."""

import json
import math
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from xml.etree import ElementTree as ET

from simulation.calibration.hour import STATIONS, simulate_hour

BASE = 3000
MULTIPLIERS = (0.5, 0.75, 1.0, 1.25, 1.5)
SHARES = (0.0, 0.025, 0.05)
SEEDS = (17, 18, 19)
MAPPING = {site["sensor_id"]: site["edge_id"] for site in STATIONS}
VERSION = "sr87-n-v1-whole-second-schedule-v1"
SPATIAL = "400654"
LANE_MISMATCHES = ("400178", "404452")


def write_json(path, value):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def metrics(pairs):
    rows = list(pairs)
    if not rows:
        raise ValueError("No matched station-hours")
    errors = [predicted - observed for observed, predicted in rows]
    return {
        "count_mae": sum(abs(error) for error in errors) / len(rows),
        "count_rmse": math.sqrt(sum(error**2 for error in errors) / len(rows)),
        "geh": sum(math.sqrt(2 * (m - c)**2 / (m + c)) if m + c else 0.0 for c, m in rows) / len(rows),
    }


def last_step_queues(path):
    last = None
    for _, element in ET.iterparse(path):
        if element.tag == "data":
            last = (element.attrib["timestep"], [
                (lane.attrib["id"], float(lane.attrib["queueing_length"]))
                for lane in element.iter("lane")
            ])
            element.clear()
    if last is None:
        return None
    timestamp, lanes = last
    top = sorted(lanes, key=lambda lane: lane[1], reverse=True)[:5]
    return {"step": float(timestamp), "top_lane_queue_lengths_m": dict(top)}


def run_seed(data, output, multiplier, share, seed):
    folder = output / f"base{BASE}-m{multiplier:g}-b{share:g}-s{seed}"
    folder.mkdir(exist_ok=True)
    cache = folder / "record.json"
    config = {"schedule": VERSION, "base_vph": BASE, "multiplier": multiplier, "bypass_fraction": share, "seed": seed}
    if cache.exists():
        record = json.loads(cache.read_text(encoding="utf-8"))
        if record["config"] != config:
            raise ValueError("Cache configuration mismatch")
        return record
    record = {"config": config, "label": "simulated"}
    try:
        hour = simulate_hour(data=data, output_root=folder, base_vph=BASE,
                             multiplier=multiplier, route_split=share, seed=seed)
        result = hour["result"]
        if result["teleport_count"] or result["loaded"] != result["requested"] or set(hour["counts"]) != set(MAPPING):
            raise ValueError("Run failed eligibility checks")
        work = folder / result["run_id"]
        record.update(status="eligible", counts=hour["counts"], result=result,
                      last_step_queues=last_step_queues(work / "queues.xml"))
    except (OSError, ValueError, KeyError, ET.ParseError, RuntimeError) as exc:
        record.update(status="failed", reason=str(exc))
    write_json(cache, record)
    print(f"Multiplier {multiplier:g} bypass {share:g} seed {seed}: {record['status']}", flush=True)
    return record


def grid(data, output, shares, workers=4):
    output.mkdir(parents=True, exist_ok=True)
    keys = list(product(MULTIPLIERS, shares, SEEDS))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        records = list(pool.map(lambda key: run_seed(data, output, *key), keys))
    return records


def averages(records):
    result = {}
    for multiplier, share in product(MULTIPLIERS, SHARES):
        matching = [r for r in records if (r["config"]["multiplier"], r["config"]["bypass_fraction"]) == (multiplier, share)]
        if {r["config"]["seed"] for r in matching} != set(SEEDS) or len(matching) != len(SEEDS):
            continue
        if any(r["status"] != "eligible" for r in matching):
            continue
        result[multiplier, share] = {
            sensor: sum(r["counts"][sensor] for r in matching) / len(SEEDS) for sensor in MAPPING
        }
    return result


def synthetic_recovery(records):
    predictions = averages(records)
    truth = predictions[1.25, 0.0]
    scores = {
        str(multiplier): metrics((truth[sensor], predictions[multiplier, 0.0][sensor]) for sensor in MAPPING)
        for multiplier in MULTIPLIERS if (multiplier, 0.0) in predictions
    }
    winner = min(scores, key=lambda value: scores[value]["count_mae"])
    if float(winner) != 1.25:
        raise ValueError("Synthetic multiplier was not recovered")
    return {"label": "synthetic", "reference_multiplier": 1.25, "recovered_multiplier": float(winner), "scores": scores}
