"""TT-020 exploratory re-pilot: six-node SUMO benchmark pilot.

NOT the frozen benchmark. Purpose: prove SUMO runs headless on a team machine,
closures are enforced, outputs parse, and check whether outcomes vary with
demand/closure. Network geometry and parameters are provisional (PROJECT_CONTEXT §5).

Usage:  python pilot.py --out <dir> [--demands 300 800 1400] [--seeds 1 2]
Requires: pip install eclipse-sumo==1.29.0  (binaries resolved from the `sumo` package).
"""

from __future__ import annotations

import argparse
import csv
import math
import os
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

NODES = {  # id: (x, y) metres
    "S": (0, 0),
    "A": (500, 0),
    "B": (1000, 0),
    "T": (1500, 0),
    "C": (500, -300),
    "D": (1000, -300),
}
MAIN_SPEED, DETOUR_SPEED = 13.89, 8.33  # 50 km/h, 30 km/h
EDGES = [  # id, from, to, speed
    ("SA", "S", "A", MAIN_SPEED),
    ("AB", "A", "B", MAIN_SPEED),
    ("BT", "B", "T", MAIN_SPEED),
    ("AC", "A", "C", DETOUR_SPEED),
    ("CD", "C", "D", DETOUR_SPEED),
    ("DB", "D", "B", DETOUR_SPEED),
]
DEMAND_PERIOD_S, END_S = 900, 1800
NETWORK_VERSION = "six-node-v1"
CONFIG_VERSION = "pilot-v1"


def sumo_bin(name: str) -> str:
    try:
        import sumo  # eclipse-sumo wheel
    except ImportError:
        sumo = None
    if sumo is not None:
        cand = Path(sumo.SUMO_HOME) / "bin" / (name + (".exe" if os.name == "nt" else ""))
        if cand.exists():
            return str(cand)
    found = shutil.which(name)
    if not found:
        sys.exit(f"{name} not found; pip install eclipse-sumo")
    return found


def build_networks(work: Path) -> dict[int, Path]:
    nod = work / "six.nod.xml"
    edg = work / "six.edg.xml"
    nod.write_text(
        "<nodes>\n"
        + "".join(f'  <node id="{n}" x="{x}" y="{y}" type="priority"/>\n' for n, (x, y) in NODES.items())
        + "</nodes>\n"
    )
    edg.write_text(
        "<edges>\n"
        + "".join(f'  <edge id="{e}" from="{a}" to="{b}" numLanes="1" speed="{s}"/>\n' for e, a, b, s in EDGES)
        + "</edges>\n"
    )
    nets = {}
    for closure in (0, 1):
        net = work / f"six_closure{closure}.net.xml"
        cmd = [sumo_bin("netconvert"), "-n", str(nod), "-e", str(edg), "-o", str(net), "--no-turnarounds", "true"]
        if closure:
            cmd += ["--remove-edges.explicit", "AB"]  # closed edge does not exist for routing
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        nets[closure] = net
    return nets


def trip_metrics(trips: list[ET.Element], loaded: int) -> dict:
    """Aggregate arrivals only. Loaded includes vehicles waiting to enter."""
    arrived = [t for t in trips if float(t.attrib["arrival"]) >= 0]
    n = len(arrived)
    if loaded < len(trips):
        raise ValueError("More trip records than loaded vehicles")
    duration = [float(t.attrib["duration"]) for t in arrived]
    if any(not math.isfinite(d) or d <= 0 for d in duration):
        raise ValueError("Non-positive duration for an arrival")
    wait = [float(t.attrib["departDelay"]) for t in arrived]
    loss = [float(t.attrib["timeLoss"]) for t in arrived]
    lengths = [float(t.attrib["routeLength"]) for t in arrived]

    if any(not math.isfinite(x) or x < 0 for x in wait + loss + lengths):
        raise ValueError("Invalid trip measurement")

    def mean(values):
        return math.fsum(values) / n if n else None

    return {
        "arrived": n,
        "unfinished": loaded - n,
        "completion_rate": n / loaded if loaded else None,
        "mean_speed_kmh": mean(3.6 * length / d for length, d in zip(lengths, duration)),
        "mean_entry_wait_s": mean(wait),
        "mean_time_loss_s": mean(loss),
        "mean_total_delay_s": mean(w + t for w, t in zip(wait, loss)),
        "mean_journey_time_s": mean(w + d for w, d in zip(wait, duration)),
        # Six-node geometry only: direct path ~1500 m, detour ~2100 m.
        "trips_via_detour": sum(length > 1600 for length in lengths),
    }


def run_one(net: Path, work: Path, demand: int, closure: int, seed: int, end_s: int = END_S) -> dict:
    tag = f"d{demand}_c{closure}_s{seed}"
    rou = work / f"{tag}.rou.xml"
    rate = demand / 3600.0
    rou.write_text(
        '<routes>\n  <vType id="car" vClass="passenger"/>\n'
        f'  <flow id="f" type="car" begin="0" end="{DEMAND_PERIOD_S}" period="exp({rate:.6f})" '
        'from="SA" to="BT" departLane="best" departSpeed="max"/>\n</routes>\n'
    )
    trip = work / f"{tag}.tripinfo.xml"
    summ = work / f"{tag}.summary.xml"
    stats = work / f"{tag}.stats.xml"
    cmd = [
        sumo_bin("sumo"),
        "-n",
        str(net),
        "-r",
        str(rou),
        "--begin",
        "0",
        "--end",
        str(end_s),
        "--step-length",
        "1",
        "--seed",
        str(seed),
        "--tripinfo-output",
        str(trip),
        "--tripinfo-output.write-unfinished",
        "true",
        "--summary-output",
        str(summ),
        "--statistic-output",
        str(stats),
        "--duration-log.statistics",
        "true",
        "--no-step-log",
        "true",
        "--time-to-teleport",
        "300",
    ]
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, check=False, capture_output=True, text=True)
    runtime = time.perf_counter() - t0
    (work / f"{tag}.log").write_text(proc.stdout + proc.stderr)
    row = {
        "label": "simulated",
        "network_version": NETWORK_VERSION,
        "config_version": CONFIG_VERSION,
        "sim_end_s": end_s,
        "demand_vph": demand,
        "closure": closure,
        "seed": seed,
        "runtime_s": round(runtime, 3),
        "returncode": proc.returncode,
    }
    if proc.returncode != 0:
        row["run_status"] = "failed"
        row["error"] = proc.stderr[-300:]
        return row
    trips = ET.parse(trip).getroot().findall("tripinfo")
    s = ET.parse(stats).getroot()
    veh = s.find("vehicles")
    tele = s.find("teleports")
    loaded = int(veh.attrib["loaded"])
    row.update(trip_metrics(trips, loaded))
    row.update(
        {
            "loaded": loaded,
            "departed": int(veh.attrib["inserted"]),
            "running_at_end": int(veh.attrib["running"]),
            "waiting_at_end": int(veh.attrib["waiting"]),
            "teleport_count": int(tele.attrib["total"]),
            "run_status": "partial" if row["unfinished"] else "completed",
        }
    )
    if (
        loaded != row["departed"] + row["waiting_at_end"]
        or row["departed"] != row["arrived"] + row["running_at_end"]
        or row["teleport_count"]
        or (closure and row["trips_via_detour"] != row["arrived"])
    ):
        row.update(run_status="failed", error="Inspect counts, teleports and detours")
    return row


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--demands", type=int, nargs="+", default=[300, 800, 1400])
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2])
    ap.add_argument("--end-s", type=int, default=END_S)
    a = ap.parse_args()
    if a.end_s < DEMAND_PERIOD_S:
        ap.error("Simulation must cover the demand period")
    if min(a.demands) <= 0 or min(a.seeds) < 0:
        ap.error("Use positive demands and nonnegative seeds")
    if len(set(a.demands)) != len(a.demands) or len(set(a.seeds)) != len(a.seeds):
        ap.error("Duplicate demand or seed")
    work = Path(a.out)
    if work.exists() and any(work.iterdir()):
        ap.error("Choose an empty output directory")
    work.mkdir(parents=True, exist_ok=True)
    version = subprocess.check_output([sumo_bin("sumo"), "--version"], text=True).splitlines()[0]
    nets = build_networks(work)
    rows = [run_one(nets[c], work, d, c, s, a.end_s) for d in a.demands for c in (0, 1) for s in a.seeds]
    for row in rows:
        row["sumo_version"] = version
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with open(work / "pilot_results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r)
    if any(r["run_status"] == "failed" for r in rows):
        raise SystemExit("SUMO failed, see run logs")


if __name__ == "__main__":
    main()
