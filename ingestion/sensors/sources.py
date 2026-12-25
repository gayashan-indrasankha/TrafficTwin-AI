"""Read selected columns, interpreting naive source timestamps as Pacific time."""

import csv
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import h5py

PACIFIC = ZoneInfo("America/Los_Angeles")
SR87 = ("401129", "401957", "404451", "400178", "401567", "404452", "401597", "400418", "400654", "400664", "404453")


@dataclass(frozen=True)
class Source:
    name: str
    version: str
    metric: str
    unit: str
    start: datetime
    end: datetime

    def observation(self, station, timestamp, value, flag, label):
        return {
            "schema_version": "1.0",
            "label": label,
            "source_id": self.name,
            "location_id": station,
            "workspace": "bay-area",
            "timestamp_utc": timestamp.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "interval_s": 300,
            "metric": self.metric,
            "value": value,
            "unit": self.unit,
            "quality_flag": flag,
            "dataset_version": self.version,
        }


FLOW = Source(
    "largest",
    "largest-ca-2019-v1",
    "flow",
    "vehicles/interval",
    datetime(2019, 1, 1, 8, tzinfo=UTC),
    datetime(2020, 1, 1, 8, tzinfo=UTC),
)
SPEED = Source(
    "pems-bay",
    "pems-bay-2017-v5",
    "speed",
    "km/h",
    datetime(2017, 1, 1, 8, tzinfo=UTC),
    datetime(2017, 7, 1, 7, tzinfo=UTC),
)


def utc_time(local):
    if local.tzinfo is not None:
        return local.astimezone(UTC)
    first = local.replace(tzinfo=PACIFIC)
    if first.utcoffset() != first.replace(fold=1).utcoffset():
        # A skipped or repeated wall time cannot identify one UTC interval.
        return None
    return first.astimezone(UTC)


def columns(header, stations):
    if not stations or len(set(stations)) != len(stations):
        raise ValueError("Expected distinct station IDs")
    for station in stations:
        if header.count(station) != 1:
            raise ValueError(f"Expected exactly one column for {station}")
    return [header.index(s) for s in stations]


def largest(path, stations=SR87):
    with h5py.File(path, "r") as file:
        group = file["t"]
        header = group["axis0"].asstr()[:].tolist()
        times, values = group["axis1"], group["block0_values"]
        if header != group["block0_items"].asstr()[:].tolist() or values.shape != (len(times), len(header)):
            raise ValueError("Inconsistent LargeST column indexes or dimensions")
        indices = columns(header, stations)
        order = sorted(indices)
        positions = [order.index(i) for i in indices]
        # The SR-87 columns are contiguous in v1. Prefer a simple HDF5 slice.
        selection = slice(order[0], order[-1] + 1) if order[-1] - order[0] + 1 == len(order) else order
        for offset in range(0, len(times), 4096):
            block = slice(offset, offset + 4096)
            for ns, row in zip(times[block], values[block, selection], strict=True):
                if int(ns) % 1_000_000_000:
                    raise ValueError("Unexpected subsecond timestamp")
                local = datetime(1970, 1, 1) + timedelta(seconds=int(ns) // 1_000_000_000)
                yield utc_time(local), tuple(float(row[i]) for i in positions)


def pems_bay(path, stations=SR87):
    with open(path, newline="", encoding="utf-8-sig") as file:
        rows = csv.reader(file)
        header = next(rows, [])
        indices = columns(header[1:], stations)
        for row in rows:
            if len(row) != len(header):
                raise ValueError(f"Malformed CSV row {rows.line_num}")
            local = datetime.fromisoformat(row[0])
            yield utc_time(local), tuple(float(row[i + 1].strip() or "nan") * 1.609344 for i in indices)
