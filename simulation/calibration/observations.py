"""Read and gate the fixed LargeST weeks from the RQ4 protocol."""

from collections import defaultdict
from datetime import UTC, date, datetime, time, timedelta

import pyarrow.parquet as pq

from ingestion.sensors.grid import STEP
from ingestion.sensors.sources import FLOW, PACIFIC
from ml.forecast_flow.eda import run_bounds
from simulation.calibration.search import MAPPING, SPATIAL

HOURS = (7, 8, 16, 17)
FIT_STATIONS = tuple(sensor for sensor in MAPPING if sensor != SPATIAL)
WEEKS = {"fit": (date(2019, 6, 3), 4), "holdout": (date(2019, 6, 10), 2)}


def stamp(dt):
    return dt.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def first_hour(day, hour=0):
    return datetime.combine(day, time(hour), tzinfo=PACIFIC)


def window(stage):
    day, _ = WEEKS[stage]
    return {"start_utc": stamp(first_hour(day)), "end_utc": stamp(first_hour(day + timedelta(days=5)))}


def complete_bins(path, stage):
    start, _ = WEEKS[stage]
    bounds = window(stage)
    with path.open("rb") as file:
        rows = pq.read_table(file, filters=[
            ("timestamp_utc", ">=", bounds["start_utc"]),
            ("timestamp_utc", "<", bounds["end_utc"]),
        ]).to_pylist()
    stations = defaultdict(dict)
    for row in rows:
        sensor, utc = row["location_id"], row["timestamp_utc"]
        value, flag = row["value"], row["quality_flag"]
        if sensor not in MAPPING or utc in stations[sensor]:
            raise ValueError("Unexpected station or duplicate observation")
        expected_flag = "missing" if value is None else "suspect" if value == 0 else "valid"
        if flag != expected_flag or (value is not None and (not value >= 0 or not value < float("inf"))):
            raise ValueError("Invalid observed count")
        time_utc = datetime.fromisoformat(utc)
        if time_utc.minute % 5 or time_utc.second or utc != stamp(time_utc):
            raise ValueError("Off-grid timestamp")
        if row != FLOW.observation(sensor, time_utc, value, flag, "observed"):
            raise ValueError("Unexpected LargeST source")
        stations[sensor][utc] = value
    bins = {}
    sustained = {}
    week_start = first_hour(start).astimezone(UTC)
    for sensor in MAPPING:
        slots = [stations[sensor].get(stamp(week_start + i * STEP)) for i in range(5 * 24 * 12)]
        zero_starts, zero_ends = run_bounds([value == 0 for value in slots])
        flagged = {
            i for a, b in zip(zero_starts, zero_ends, strict=True) if b - a >= 12 for i in range(a, b)
        }
        for offset in range(5):
            day = start + timedelta(days=offset)
            for hour in HOURS:
                index = offset * 288 + hour * 12
                readings = slots[index:index + 12]
                if all(value is not None for value in readings):
                    key = (day.isoformat(), hour, sensor)
                    bins[key] = sum(readings)
                    if count := sum(i in flagged for i in range(index, index + 12)):
                        sustained[key] = count
    return bins, sustained


def coverage(bins, stage):
    start, minimum_days = WEEKS[stage]
    all_days = [(start + timedelta(days=i)).isoformat() for i in range(5)]
    day_counts = {day: sum((day, hour, sensor) in bins for sensor in FIT_STATIONS for hour in HOURS) for day in all_days}
    retained = [day for day, count in day_counts.items() if count >= 38]
    audited_stations = (*FIT_STATIONS, SPATIAL) if stage == "holdout" else FIT_STATIONS
    station_counts = {
        sensor: sum((day, hour, sensor) in bins for day in retained for hour in HOURS)
        for sensor in audited_stations
    }
    expected = len(retained) * len(HOURS)
    primary = {key: count for key, count in bins.items() if key[0] in retained and key[2] in FIT_STATIONS}
    eligible = (
        len(retained) >= minimum_days
        and all(station_counts[sensor] * 10 >= expected * 9 for sensor in FIT_STATIONS)
        and {key[1] for key in primary} == set(HOURS)
    )
    audit = {
        "eligible": eligible, "days": day_counts, "bins_per_day": 40,
        "retained": retained, "stations": station_counts, "bins_per_station": expected,
        "primary_complete_bins": len(primary),
        "excluded_primary_bins": [
            [day, hour, sensor] for day in all_days for hour in HOURS for sensor in FIT_STATIONS
            if (day, hour, sensor) not in primary
        ],
    }
    if stage == "holdout":
        audit["spatial_eligible"] = bool(expected and station_counts[SPATIAL] * 10 >= expected * 9)
    return primary, audit
