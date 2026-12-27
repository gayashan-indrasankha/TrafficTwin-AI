"""Frozen six-node-v1 / pilot-v1 adapter for the TT-021 runner."""

import subprocess
from pathlib import Path
from xml.etree import ElementTree as ET

NODES = {"S": (0, 0), "A": (500, 0), "B": (1000, 0), "T": (1500, 0), "C": (500, -300), "D": (1000, -300)}
SPEEDS = {"SA": 13.89, "AB": 13.89, "BT": 13.89, "AC": 8.33, "CD": 8.33, "DB": 8.33}


def validate(spec: dict) -> None:
    if spec["network_id"] != "six-node" or spec["network_version"] != "six-node-v1":
        raise ValueError("Expected six-node / six-node-v1")
    if spec["closed_edges"] not in ([], ["AB"]) or spec["route_policy"] != "shortest":
        raise ValueError("Only shortest routing with AB open or closed is supported")
    if "demand_vph" not in spec or not 300 <= spec["demand_vph"] <= 1400:
        raise ValueError("Expected v1 demand in [300, 1400] veh/h")
    if spec["sim_end_s"] < 900:
        raise ValueError("The simulation must cover the 900 s demand period")


def prepare(spec: dict, work: Path, netconvert: str) -> int:
    nodes = ET.Element("nodes")
    for node, (x, y) in NODES.items():
        ET.SubElement(nodes, "node", id=node, x=str(x), y=str(y), type="priority")
    ET.ElementTree(nodes).write(work / "nodes.xml")
    edges = ET.Element("edges")
    for edge, speed in SPEEDS.items():
        ET.SubElement(edges, "edge", {"id": edge, "from": edge[0], "to": edge[1], "numLanes": "1", "speed": str(speed)})
    ET.ElementTree(edges).write(work / "edges.xml")
    cmd = [netconvert, "-n", "nodes.xml", "-e", "edges.xml", "-o", "network.net.xml", "--no-turnarounds", "true"]
    if spec["closed_edges"]:
        cmd.extend(["--remove-edges.explicit", "AB"])
    with (work / "netconvert.log").open("w") as log:
        subprocess.run(cmd, cwd=work, check=True, timeout=30, stdout=log, stderr=subprocess.STDOUT)
    demand = spec["demand_vph"]
    (work / "routes.rou.xml").write_text(
        '<routes><vType id="car" vClass="passenger"/>'
        f'<flow id="f" type="car" begin="0" end="900" period="exp({demand / 3600:.6f})" '
        'from="SA" to="BT" departLane="best" departSpeed="max"/></routes>'
    )
    # Nominal expected vehicles rounded to the nearest integer. The Poisson draw is loaded.
    return round(demand * 900 / 3600)


def is_detour(trip: ET.Element) -> bool:
    return float(trip.attrib["routeLength"]) > 1600
