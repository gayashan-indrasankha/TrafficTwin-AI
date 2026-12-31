"""SR-87 N. Synthetic OD demand on the observed road geometry only."""

import json
from pathlib import Path
from xml.etree import ElementTree as ET

from simulation import runner
from simulation.osm.build import network_hash

BUNDLE = json.loads(Path(__file__).with_name("corridor.json").read_bytes())
NETWORK = BUNDLE["network"]
ROUTES = BUNDLE["routes"]


class NoRoute(ValueError):
    """A selected corridor route is disconnected."""


def validate(spec):
    closed = spec["closed_edges"]
    if (
        spec["network_id"] != NETWORK["network_id"]
        or spec["network_version"] != NETWORK["version"]
        or spec["route_policy"] != "fastest"
        or spec["sim_end_s"] not in (1800, 3600)
        or len(closed) > 1
        or (closed and closed[0] not in NETWORK["eligible_closures"])
        or not 100 <= spec.get("demand_vph", 0) <= 1200
        or not 0 <= spec["seed"] <= 2147483647
    ):
        raise ValueError("Unsupported SR-87 scenario")

    route = ROUTES.get(closed[0] if closed else "open")
    if not route or set(closed).intersection(route):
        raise NoRoute("No eligible route")


def network_path(data):
    if data is None:
        raise FileNotFoundError("Set TT_DATA_DIR")
    folder = data / "sr87"
    path = folder / "network.net.xml"
    if not path.is_file() or network_hash(path) != BUNDLE["network_sha256"]:
        raise FileNotFoundError("Build the matching SR-87 network")
    return path


def copy_network(source, work, closed):
    net = ET.parse(source)
    if closed:
        edge = net.find(f"edge[@id='{closed}']")
        if edge is None:
            raise ValueError("Closure is absent from network")
        for lane in edge.findall("lane"):
            lane.attrib.pop("allow", None)
            lane.set("disallow", "all")
    net.write(work / "network.net.xml", encoding="utf-8")


def prepare(spec, work, source):
    closed = next(iter(spec["closed_edges"]), None)
    route = ROUTES[closed or "open"]
    if not route or closed in route:
        raise ValueError("No valid route for this closure")
    copy_network(source, work, closed)
    routes = ET.Element("routes")
    ET.SubElement(routes, "route", id="od", edges=" ".join(route))
    count = round(spec["demand_vph"] / 4)
    ET.SubElement(
        routes,
        "flow",
        id="bypass" if closed else "direct",
        begin="0",
        end="900",
        number=str(count),
        route="od",
        departLane="best",
        departSpeed="max",
    )
    ET.ElementTree(routes).write(work / "routes.rou.xml")
    return count


def run(spec, *, output_root, data):
    validate(spec)
    source = network_path(data)
    return runner._run_prepared(
        spec,
        output_root=output_root,
        prepare=lambda s, w: prepare(s, w, source),
        is_detour=lambda t: t.attrib["id"].startswith("bypass."),
    )
