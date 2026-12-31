"""Project the ADR-006 LargeST mainline sites onto the SR-87 northbound route."""

import csv
import itertools
import json
import math
from pathlib import Path

from backend.app.settings import Settings
from simulation.osm.corridor import NETWORK, ROUTES

IDS = ["401129", "401957", "404451", "400178", "401567", "404452", "401597", "400418", "400654", "400664", "404453"]
MAPPING = Path(__file__).with_name("stations.json")


def project(edge, lon, lat):
    # Small local tangent plane in metres. Use the fraction along the polyline on each lane.
    points = [
        ((x - lon) * 111320 * math.cos(math.radians(lat)), (y - lat) * 111320)
        for x, y in edge["geometry"]["coordinates"]
    ]
    length = 0
    nearest = (math.inf, 0)
    for (x, y), (a, b) in itertools.pairwise(points):
        dx, dy = a - x, b - y
        d = math.hypot(dx, dy)
        if d == 0:
            continue
        f = min(1, max(0, -(x * dx + y * dy) / (d * d)))
        nearest = min(nearest, (math.hypot(x + dx * f, y + dy * f), length + d * f))
        length += d
    return nearest[0], nearest[1] / length


def stations(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        sites = {
            r["ID"]: r
            for r in csv.DictReader(f)
            if r["Fwy"] == "SR87-N" and r["Direction"] == "N" and r["Type"] == "Mainline"
        }
    edges = {e["id"]: e for e in NETWORK["edges"]}
    result = []
    last = -1
    for sensor in IDS:
        site = sites[sensor]
        (distance, fraction), index = min(
            (project(edges[k], float(site["Lng"]), float(site["Lat"])), i) for i, k in enumerate(ROUTES["open"])
        )
        if distance > 50 or index + fraction <= last:
            raise ValueError(f"Review SR-87 match for {sensor}")
        last = index + fraction
        result.append(
            {
                "sensor_id": sensor,
                "edge_id": ROUTES["open"][index],
                "fraction": round(fraction, 6),
                "offset_m": round(distance, 2),
                "reported_lanes": int(site["Lanes"]),
                "map_lanes": edges[ROUTES["open"][index]]["lanes"],
            }
        )
    return result


if __name__ == "__main__":
    print(json.dumps(stations(Settings().data_dir / "ca_meta.csv"), indent=2))
