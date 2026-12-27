"""Align one dataset at a time. Refuse conflicting duplicate measurements."""

from datetime import timedelta
from math import isfinite

STEP = timedelta(minutes=5)


def align(rows, source, stations, counts):
    by_time = {}
    for timestamp, values in rows:
        if timestamp is None:
            counts["unresolved_wall_times"] += 1
            continue
        if not source.start <= timestamp < source.end or (timestamp - source.start) % STEP:
            raise ValueError(f"Outside the five-minute grid: {timestamp}")
        if len(values) != len(stations):
            raise ValueError("Station count mismatch")
        clean = tuple(v if isfinite(v) and v >= 0 else None for v in values)
        if timestamp in by_time:
            if clean != by_time[timestamp]:
                raise ValueError(f"Conflicting duplicate at {timestamp}")
            counts["identical_duplicates"] += 1
            continue
        by_time[timestamp] = clean

    gap = (None,) * len(stations)
    timestamp = source.start
    while timestamp < source.end:
        yield timestamp, by_time.get(timestamp, gap)
        timestamp += STEP
