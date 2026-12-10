"""Stage 01 feasibility spike: six-node SUMO benchmark pilot.

NOT the frozen benchmark. Purpose: prove SUMO runs headless on a team machine,
closures are enforced, outputs parse, and check whether outcomes vary with
demand/closure. Network geometry and parameters are provisional (PROJECT_CONTEXT §5).

Usage:  python pilot.py --out <dir> [--demands 300 800 1400] [--seeds 1 2]
Requires: pip install eclipse-sumo  (binaries resolved from the `sumo` package).
"""
from __future__ import annotations

import argparse
import csv
import os
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

NODES = {  # id: (x, y) metres
    "S": (0, 0), "A": (500, 0), "B": (1000, 0), "T": (1500, 0),
    "C": (500, -300), "D": (1000, -300),
}
MAIN_SPEED, DETOUR_SPEED = 13.89, 8.33  # 50 km/h, 30 km/h
EDGES = [  # id, from, to, speed
    ("SA", "S", "A", MAIN_SPEED), ("AB", "A", "B", MAIN_SPEED), ("BT", "B", "T", MAIN_SPEED),
    ("AC", "A", "C", DETOUR_SPEED), ("CD", "C", "D", DETOUR_SPEED), ("DB", "D", "B", DETOUR_SPEED),
]
DEMAND_PERIOD_S, END_S = 900, 1800


def sumo_bin(name: str) -> str:
    try:
        import sumo  # eclipse-sumo wheel
        cand = Path(sumo.SUMO_HOME) / "bin" / (name + (".exe" if os.name == "nt" else ""))
        if cand.exists():
            return str(cand)
    except Exception:
        pass
    found = shutil.which(name)
    if not found:
        sys.exit(f"{name} not found; pip install eclipse-sumo")
    return found


def build_networks(work: Path) -> dict[int, Path]:
    nod = work / "six.nod.xml"
    edg = work / "six.edg.xml"
    nod.write_text("<nodes>\n" + "".join(
        f'  <node id="{n}" x="{x}" y="{y}" type="priority"/>\n' for n, (x, y) in NODES.items()
    ) + "</nodes>\n")
    edg.write_text("<edges>\n" + "".join(
        f'  <edge id="{e}" from="{a}" to="{b}" numLanes="1" speed="{s}"/>\n' for e, a, b, s in EDGES
    ) + "</edges>\n")
    nets = {}
    for closure in (0, 1):
        net = work / f"six_closure{closure}.net.xml"
        cmd = [sumo_bin("netconvert"), "-n", str(nod), "-e", str(edg), "-o", str(net),
               "--no-turnarounds", "true"]
        if closure:
            cmd += ["--remove-edges.explicit", "AB"]  # closed edge does not exist for routing
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        nets[closure] = net
    return nets


def run_one(net: Path, work: Path, demand: int, closure: int, seed: int) -> dict:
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
    cmd = [sumo_bin("sumo"), "-n", str(net), "-r", str(rou), "--begin", "0", "--end", str(END_S),
           "--step-length", "1", "--seed", str(seed), "--tripinfo-output", str(trip),
           "--summary-output", str(summ), "--statistic-output", str(stats),
           "--duration-log.statistics", "true", "--no-step-log", "true", "--time-to-teleport", "300"]
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, capture_output=True, text=True)
    runtime = time.perf_counter() - t0
    row = {"demand_vph": demand, "closure": closure, "seed": seed, "runtime_s": round(runtime, 3),
           "returncode": proc.returncode}
    if proc.returncode != 0:
        row["error"] = proc.stderr[-300:]
        return row
    trips = ET.parse(trip).getroot().findall("tripinfo")
    s = ET.parse(stats).getroot()
    veh = s.find("vehicles")
    tele = s.find("teleports")
    n = len(trips)
    dur = [float(t.get("duration")) for t in trips]
    tl = [float(t.get("timeLoss")) for t in trips]
    rl = [float(t.get("routeLength")) for t in trips]
    used_detour = sum(1 for t in trips if float(t.get("routeLength")) > 1600)
    row.update({
        "loaded": int(veh.get("loaded")), "inserted": int(veh.get("inserted")),
        "running_at_end": int(veh.get("running")), "waiting_at_end": int(veh.get("waiting")),
        "arrived": n, "teleports": int(tele.get("total")),
        "completion_rate": round(n / int(veh.get("loaded")), 4) if int(veh.get("loaded")) else None,
        # trip-weighted mean of per-trip speeds (completed trips only)
        "mean_speed_kmh": round(3.6 * sum(l / d for l, d in zip(rl, dur)) / n, 2) if n else None,
        "mean_time_loss_s": round(sum(tl) / n, 2) if n else None,
        "mean_journey_time_s": round(sum(dur) / n, 2) if n else None,
        "trips_via_detour": used_detour,
    })
    return row


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--demands", type=int, nargs="+", default=[300, 800, 1400])
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2])
    a = ap.parse_args()
    work = Path(a.out)
    work.mkdir(parents=True, exist_ok=True)
    nets = build_networks(work)
    rows = [run_one(nets[c], work, d, c, s) for d in a.demands for c in (0, 1) for s in a.seeds]
    keys = sorted({k for r in rows for k in r}, key=lambda k: list(rows[0]).index(k) if k in rows[0] else 99)
    with open(work / "pilot_results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
