"""Offline SR-87 importer. Keep the source XML and converted network in TT_DATA_DIR."""

import hashlib
import json
import subprocess
from collections import defaultdict
from heapq import heappop, heappush
from xml.etree import ElementTree as ET

from backend.app.services.contracts import contract_problems
from backend.app.settings import Settings
from simulation.runner import sumo_binary

START = "1320823687"
END = "28433570"
CLOSURES = ["849818316", "24167676", "24167679", "28379297", "30959011", "28433667", "28433666#1"]
OPTIONS = [
    "--osm-files",
    "roads.osm.xml",
    "--keep-edges.by-vclass",
    "passenger",
    "--no-turnarounds",
    "--junctions.join",
    "--tls.join",
    "--tls.guess-signals",
    "--output.street-names",
    "--plain-output-prefix",
    "geo",
    "--proj.plain-geo",
    "--output-file",
    "network.net.xml",
]


def shortest(graph, costs, start, end, blocked=None):
    queue = [(0, start, [])]
    seen = set()
    while queue:
        distance, current, path = heappop(queue)
        if current in seen or current == blocked:
            continue
        seen.add(current)
        if current == end:
            return path + [current]
        for nxt in sorted(graph.get(current, ())):
            if nxt not in seen:
                heappush(queue, (distance + costs[nxt], nxt, path + [current]))
    raise ValueError(f"No passenger route with closure {blocked}")


def allowed(lane):
    allow = lane.get("allow", "all").split()
    deny = lane.get("disallow", "").split()
    return bool({"all", "passenger"}.intersection(allow)) and not {"all", "passenger"}.intersection(deny)


def network_hash(path):
    # netconvert puts a timestamp in its leading comment.
    content = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(content[content.index(b"<net ") :]).hexdigest()


def extract(folder):
    net = ET.parse(folder / "network.net.xml")
    plain = {e.get("id"): e for e in ET.parse(folder / "geo.edg.xml").iter("edge")}
    nodes = {n.get("id"): [float(n.get(k)) for k in ("x", "y")] for n in ET.parse(folder / "geo.nod.xml").iter("node")}
    lanes = {e.get("id"): e.findall("lane") for e in net.iter("edge") if e.get("id") in plain}
    costs = {k: float(v[0].get("length")) / float(v[0].get("speed")) for k, v in lanes.items()}
    graph = defaultdict(set)
    for c in net.iter("connection"):
        a, b = c.get("from"), c.get("to")
        if (
            a in lanes
            and b in lanes
            and allowed(lanes[a][int(c.get("fromLane"))])
            and allowed(lanes[b][int(c.get("toLane"))])
        ):
            graph[a].add(b)
    direct = shortest(graph, costs, START, END)
    if not set(CLOSURES) <= set(direct):
        raise ValueError("Check mainline IDs against the new extract")
    routes = {"open": direct, **{k: shortest(graph, costs, START, END, k) for k in CLOSURES}}
    edges = []
    for k in sorted(set().union(*routes.values())):
        e = plain[k]
        coords = [list(map(float, xy.split(",")[:2])) for xy in e.get("shape", "").split()] or [
            nodes[e.get("from")],
            nodes[e.get("to")],
        ]
        edges.append(
            {
                "id": k,
                "geometry": {"type": "LineString", "coordinates": coords},
                "length_m": float(lanes[k][0].get("length")),
                "lanes": len(lanes[k]),
                "speed_kmh": round(float(lanes[k][0].get("speed")) * 3.6, 3),
            }
        )
    spec = {
        "schema_version": "1.0",
        "label": "observed",
        "network_id": "sr87-n",
        "version": "sr87-n-v1",
        "kind": "osm",
        "workspace": "bay-area",
        "edges": edges,
        "eligible_closures": CLOSURES,
        "attribution": "© OpenStreetMap contributors, ODbL 1.0, https://www.openstreetmap.org/copyright",
    }
    if errors := contract_problems("NetworkSpec", spec):
        raise ValueError(errors)
    return {"network": spec, "routes": routes, "network_sha256": network_hash(folder / "network.net.xml")}


def build(folder):
    with (folder / "build.log").open("w") as log:
        subprocess.run(
            [sumo_binary("netconvert"), *OPTIONS],
            cwd=folder,
            stdout=log,
            stderr=subprocess.STDOUT,
            timeout=120,
            check=True,
        )
    bundle = extract(folder)
    (folder / "corridor.json").write_text(json.dumps(bundle, indent=2) + "\n", encoding="utf-8")
    print(len(bundle["network"]["edges"]), "mapped edges")
    for key, route in bundle["routes"].items():
        print(key, len(route), round(sum(e["length_m"] for e in bundle["network"]["edges"] if e["id"] in route)))


if __name__ == "__main__":
    root = Settings().data_dir
    if root is None:
        raise SystemExit("Set TT_DATA_DIR")
    build(root / "sr87")
