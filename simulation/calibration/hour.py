"""TT-028. An isolated hour of simulated mainline counts for TT-043."""

import json
import math
from pathlib import Path
from xml.etree import ElementTree as ET

from simulation import runner
from simulation.calibration.mapping import MAPPING
from simulation.osm import corridor

STATIONS = json.loads(MAPPING.read_bytes())
BYPASS = "28379297"


def parameters(base_vph, multiplier, route_split, seed):
    for value, low, high in [(base_vph, 1, 6000), (multiplier, 0.1, 2), (route_split, 0, 1)]:
        if type(value) not in (int, float) or not math.isfinite(value) or not low <= value <= high:
            raise ValueError("Unsupported hourly demand or bypass fraction")
    if type(seed) is not int or not 0 <= seed <= 2147483647 or not 1 <= round(base_vph * multiplier) <= 6000:
        raise ValueError("Unsupported seed or scaled vehicle count")
    return {
        "schema_version": "1.0",
        "label": "synthetic",
        "network_id": "sr87-n",
        "network_version": corridor.NETWORK["version"],
        "closed_edges": [],
        "route_policy": "fixed-split",
        "seed": seed,
        "sim_end_s": 3600,
        "factors": {"base_vph": base_vph, "multiplier": multiplier, "route_split": route_split},
    }


def loops(work):
    net = ET.parse(work / "network.net.xml")
    edges = {edge.get("id"): edge for edge in net.iter("edge")}
    detectors = ET.Element("additional")
    for site in STATIONS:
        lanes = edges[site["edge_id"]].findall("lane")
        if len(lanes) != site["map_lanes"]:
            raise ValueError("Recheck lane mapping")
        for i, lane in enumerate(lanes):
            ET.SubElement(
                detectors,
                "inductionLoop",
                id=f"{site['sensor_id']}_{i}",
                lane=lane.get("id"),
                pos=str(float(lane.get("length")) * site["fraction"]),
                period="3600",
                file="counts.xml",
            )
    ET.ElementTree(detectors).write(work / "loops.add.xml")


def prepare(spec, work, source):
    corridor.copy_network(source, work, None)
    loops(work)
    f = spec["factors"]
    total = round(f["base_vph"] * f["multiplier"])
    bypass = round(total * f["route_split"])
    routes = ET.Element("routes")
    for key in ("open", BYPASS):
        ET.SubElement(routes, "route", id=key, edges=" ".join(corridor.ROUTES[key]))
    # A fractional flow can schedule its last departure after SUMO's last
    # step (3599). Floor exact offsets, then merge both routes by time.
    departures = []
    for name, key, count in [("through", "open", total - bypass), ("bypass", BYPASS, bypass)]:
        for i in range(count):
            departures.append((i * 3600 // count, name, key, i))
    for depart, name, key, i in sorted(departures, key=lambda item: item[0]):
        ET.SubElement(
            routes,
            "vehicle",
            id=f"{name}.{i}",
            route=key,
            depart=str(depart),
            departSpeed="max",
            departLane="best",
        )
    ET.ElementTree(routes).write(work / "routes.rou.xml")
    return total


def read_counts(path):
    expected = {f"{s['sensor_id']}_{i}": s["sensor_id"] for s in STATIONS for i in range(s["map_lanes"])}
    totals = {s["sensor_id"]: 0 for s in STATIONS}
    for interval in ET.parse(path).iter("interval"):
        sensor = expected.pop(interval.get("id"), None)
        count = int(interval.attrib["nVehContrib"])
        if sensor is None or count < 0 or float(interval.attrib["begin"]) != 0 or float(interval.attrib["end"]) != 3600:
            raise ValueError("Duplicate, unexpected or invalid detector interval")
        totals[sensor] += count
    if expected:
        raise ValueError("Missing detector intervals")
    return totals


def simulate_hour(*, data: Path, output_root: Path, base_vph: float, multiplier: float, route_split: float, seed: int):
    """One local hour. route_split is the fraction assigned to the bypass, in [0,1]."""
    spec = parameters(base_vph, multiplier, route_split, seed)
    source = corridor.network_path(data)
    result = runner._run_prepared(
        spec,
        output_root=output_root,
        prepare=lambda s, w: prepare(s, w, source),
        detectors=True,
        is_detour=lambda t: t.attrib["id"].startswith("bypass."),
    )
    work = output_root / result["run_id"]
    if result["run_status"] == "failed" or result["loaded"] != result["requested"]:
        raise runner.RunFailed(work, "Inspect teleports or demand mismatch before fitting")
    record = {"label": "simulated", "interval_s": 3600, "counts": read_counts(work / "counts.xml"), "result": result}
    (work / "hour.json").write_text(json.dumps(record, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return record
