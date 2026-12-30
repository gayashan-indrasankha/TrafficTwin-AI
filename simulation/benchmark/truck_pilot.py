"""TT-023 preflight only. No Latin hypercube sampling or model evaluation."""

import csv
import xml.etree.ElementTree as ET
from itertools import product
from statistics import fmean

from backend.app.settings import Settings
from simulation import runner, six_node


def scenarios():
    for demand, closed, seed, share in product((800, 1400), (False, True), range(1, 6), (0.0, 0.2)):
        yield {
            "schema_version": "1.0",
            "label": "synthetic",
            "network_id": "six-node",
            "network_version": "six-node-truck-pilot",
            "sim_end_s": 1800,
            "seed": seed,
            "route_policy": "shortest",
            "closed_edges": ["AB"] if closed else [],
            "factors": {
                "demand_vph": demand,
                "detour_speed_kmh": six_node.SPEEDS["AC"] * 3.6,
                "heavy_vehicle_share": share,
            },
        }


def prepare(spec, work, *, variable_speed=False):
    factors = spec["factors"]
    share = factors["heavy_vehicle_share"]
    requested = six_node.prepare(
        {"demand_vph": factors["demand_vph"], "closed_edges": spec["closed_edges"]},
        work,
        runner.sumo_binary("netconvert"),
        detour_kmh=factors["detour_speed_kmh"] if variable_speed else None,
    )
    path = work / "routes.rou.xml"
    routes = ET.parse(path)
    root = routes.getroot()
    truck = ET.Element(
        "vType",
        id="truck",
        vClass="truck",
        length="12",
        minGap="2.5",
        accel="1.0",
        decel="4.0",
        maxSpeed="13.89",
        speedFactor="0.9",
        speedDev="0",
    )
    root.insert(1, truck)
    root.insert(2, ET.Element("vTypeDistribution", id="mix", vTypes="car truck", probabilities=f"{1 - share} {share}"))
    root.find("flow").set("type", "mix")
    routes.write(path, encoding="utf-8")
    return requested


def audit(result, work):
    spec = result["scenario"]
    vehicles = ET.parse(work / "stats.xml").find("vehicles")
    trips = ET.parse(work / "tripinfo.xml").findall("tripinfo")
    row = dict(
        spec["factors"],
        seed=spec["seed"],
        ab_closed=int(bool(spec["closed_edges"])),
        waiting=int(vehicles.get("waiting")),
        running=int(vehicles.get("running")),
    )
    for field in (
        "run_id",
        "sumo_version",
        "run_status",
        "loaded",
        "departed",
        "arrived",
        "completion_rate",
        "mean_entry_wait_s",
        "mean_speed_kmh",
        "trips_via_detour",
    ):
        row[field] = result[field]
    for kind in ("car", "truck"):
        group = [t for t in trips if t.attrib["vType"] == kind]
        speeds = [
            3.6 * float(t.attrib["routeLength"]) / float(t.attrib["duration"])
            for t in group
            if float(t.attrib["arrival"]) >= 0
        ]
        row[kind + "_departed"] = len(group)
        row[kind + "_arrived"] = len(speeds)
        row[kind + "_speed_kmh"] = fmean(speeds) if speeds else None
    if (
        row["car_departed"] + row["truck_departed"] != row["departed"]
        or row["car_arrived"] + row["truck_arrived"] != row["arrived"]
        or row["run_status"] == "failed"
    ):
        raise ValueError(f"Inspect {work} before proceeding")
    return row


def pilot(out):
    out.mkdir(parents=True, exist_ok=False)
    with (out / "pilot.csv").open("x", newline="", encoding="utf-8") as stream:
        for i, spec in enumerate(scenarios()):
            result = runner._run_prepared(spec, output_root=out, prepare=prepare, is_detour=six_node.is_detour)
            row = audit(result, out / result["run_id"])
            if i == 0:
                writer = csv.DictWriter(stream, fieldnames=list(row))
                writer.writeheader()
            writer.writerow(row)
            stream.flush()
    print(out / "pilot.csv")


if __name__ == "__main__":
    root = Settings().data_dir
    if root is None:
        raise SystemExit("Set TT_DATA_DIR outside the repository.")
    pilot(root / "tt023-truck-pilot")
