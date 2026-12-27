"""Parse a completed SUMO invocation, including traffic still in the network."""

import math
import xml.etree.ElementTree as ET
from collections.abc import Callable
from pathlib import Path


def read_metrics(work: Path, is_detour: Callable[[ET.Element], bool]) -> dict:
    """Use the network adapter's detour rule, never a global path-length cutoff."""
    stats = ET.parse(work / "stats.xml").getroot()
    vehicles = stats.find("vehicles")
    teleports = stats.find("teleports")
    if vehicles is None or teleports is None:
        raise ValueError("Incomplete SUMO statistics")
    loaded, departed, running, waiting = (int(vehicles.attrib[k]) for k in ("loaded", "inserted", "running", "waiting"))
    jumps = int(teleports.attrib["total"])
    if min(loaded, departed, running, waiting, jumps) < 0 or loaded != departed + waiting:
        raise ValueError("Inconsistent SUMO counters")

    seen = set()
    arrived = detours = 0
    speed = wait = loss = duration = 0.0
    for trip in ET.parse(work / "tripinfo.xml").getroot().findall("tripinfo"):
        vehicle = trip.attrib["id"]
        if vehicle in seen:
            raise ValueError("Duplicate trip record")
        seen.add(vehicle)
        arrival = float(trip.attrib["arrival"])
        if arrival == -1:
            continue
        if not math.isfinite(arrival) or arrival < 0:
            raise ValueError("Invalid arrival")
        seconds, length, delay, time_loss = (
            float(trip.attrib[k]) for k in ("duration", "routeLength", "departDelay", "timeLoss")
        )
        if seconds <= 0 or not all(math.isfinite(x) and x >= 0 for x in (seconds, length, delay, time_loss)):
            raise ValueError("Invalid trip measurement")
        speed += 3.6 * length / seconds
        wait += delay
        loss += time_loss
        duration += seconds
        detours += bool(is_detour(trip))
        arrived += 1

    if arrived + running != departed or len(seen) > loaded:
        raise ValueError("Trip arrivals disagree with SUMO counters")
    unfinished = loaded - arrived
    return {
        "loaded": loaded,
        "departed": departed,
        "arrived": arrived,
        "unfinished": unfinished,
        "teleport_count": jumps,
        "trips_via_detour": detours,
        "completion_rate": arrived / loaded if loaded else None,
        "mean_speed_kmh": speed / arrived if arrived else None,
        "mean_entry_wait_s": wait / arrived if arrived else None,
        "mean_time_loss_s": loss / arrived if arrived else None,
        "mean_total_delay_s": (wait + loss) / arrived if arrived else None,
        "mean_journey_time_s": (wait + duration) / arrived if arrived else None,
        "run_status": "failed" if jumps else "partial" if unfinished else "completed",
    }
