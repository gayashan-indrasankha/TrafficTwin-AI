"""TT-030 step 2: fixed chronological partitions of the step-1 UTC grid."""

import argparse
import hashlib
import json
import math
import os
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

import pyarrow.compute as pc
import pyarrow.parquet as pq

from ingestion.sensors.grid import STEP
from ingestion.sensors.run import ROOT, SCHEMA
from ingestion.sensors.sources import SPEED, SR87

SCHEMES = {"70-15-15": (0.70, 0.15), "70-10-20": (0.70, 0.20)}
PARTITIONS = ("train", "validation", "test")


def split_table(table, scheme, *, source=SPEED, stations=SR87):
    """Return Observation-shaped partitions and a boundary/count audit.

    Ratios operate on the complete timestamp grid, never nonmissing values or
    flattened station rows. Python round determines train/test counts; validation
    gets the remainder. All intervals are UTC, start-inclusive/end-exclusive.
    """
    if scheme not in SCHEMES:
        raise ValueError("Unknown chronological split scheme")
    if source != replace(SPEED, start=source.start, end=source.end):
        raise ValueError("Expected PEMS-BAY speed metadata")
    if not stations or len(stations) != len(set(stations)):
        raise ValueError("Expected distinct station IDs")
    if source.end <= source.start or (source.end - source.start) % STEP:
        raise ValueError("Expected a nonempty five-minute window")
    if not table.schema.equals(SCHEMA):
        raise ValueError("Expected the step-1 Observation schema")
    count = (source.end - source.start) // STEP
    expected = [(source.start + i * STEP).strftime("%Y-%m-%dT%H:%M:%SZ") for i in range(count)]
    metadata = {
        "schema_version": "1.0",
        "source_id": SPEED.name,
        "dataset_version": SPEED.version,
        "workspace": "bay-area",
        "metric": "speed",
        "unit": "km/h",
        "interval_s": 300,
    }
    for field, value in metadata.items():
        if table[field].unique().to_pylist() != [value]:
            raise ValueError(f"Unexpected {field}")
    labels = table["label"].unique().to_pylist()
    if len(labels) != 1 or labels[0] not in {"observed", "synthetic"}:
        raise ValueError("Expected one observed or synthetic label")
    if table.num_rows != count * len(stations) or set(table["location_id"].unique().to_pylist()) != set(stations):
        raise ValueError("Incomplete or unexpected station grid")
    table = table.sort_by([("timestamp_utc", "ascending"), ("location_id", "ascending")])
    for station in stations:
        stamps = table.filter(pc.equal(table["location_id"], station))["timestamp_utc"].to_pylist()
        if stamps != expected:
            raise ValueError("Duplicate, missing or off-grid station timestamps")
    for value, flag in zip(table["value"].to_pylist(), table["quality_flag"].to_pylist(), strict=True):
        if (value is None and flag != "missing") or (
            value is not None and (not math.isfinite(value) or value <= 0 or flag != "valid")
        ):
            raise ValueError("Expected step-1 zero-masked speeds and consistent quality flags")

    train_ratio, test_ratio = SCHEMES[scheme]
    train_count, test_count = round(count * train_ratio), round(count * test_ratio)
    validation_count = count - train_count - test_count
    if min(train_count, validation_count, test_count) < 1:
        raise ValueError("Not enough timestamps for three nonempty partitions")
    partitions = {}
    report = {"label": labels[0], "scheme": scheme, "interval_s": 300, "partitions": {}}
    offset = 0
    for name, slots in zip(PARTITIONS, (train_count, validation_count, test_count), strict=True):
        part = table.slice(offset * len(stations), slots * len(stations))
        partitions[name] = part
        report["partitions"][name] = {
            "start_utc": (source.start + offset * STEP).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "end_utc": (source.start + (offset + slots) * STEP).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "timestamps_per_sensor": slots,
            "rows": part.num_rows,
            "missing": part["value"].null_count,
        }
        offset += slots
    return partitions, report


def run(data_dir):
    """Write six external Parquet partitions and their split audit; no manifest."""
    base = Path(data_dir).resolve()
    folder = (base / "forecast_speed").resolve()
    input_path = (folder / "pems-bay-corridor-step1.parquet").resolve()
    output = (folder / "splits").resolve()
    if base.is_relative_to(ROOT) or any(not path.is_relative_to(base) for path in (folder, input_path, output)):
        raise ValueError("Use an external TT_DATA_DIR with local inputs and outputs")
    table = pq.read_table(input_path)
    results = {scheme: split_table(table, scheme) for scheme in SCHEMES}
    with input_path.open("rb") as file:
        checksum = "sha256:" + hashlib.file_digest(file, "sha256").hexdigest()
    report = {
        "label": table["label"][0].as_py(),
        "dataset_id": SPEED.version,
        "workspace": "bay-area",
        "input": input_path.name,
        "input_checksum": checksum,
        "rounding": "Python round(N * train_ratio), round(N * test_ratio); validation is the remainder",
        "boundary_rule": "UTC start inclusive, end exclusive; assign future examples by target timestamp",
        "schemes": {scheme: audit for scheme, (_, audit) in results.items()},
    }
    with TemporaryDirectory(dir=folder) as tmp:
        stage = Path(tmp)
        for scheme, (parts, _) in results.items():
            (stage / scheme).mkdir()
            for name, part in parts.items():
                pq.write_table(part, stage / scheme / f"{name}.parquet")
        summary = stage / "pems-bay-corridor-splits.json"
        summary.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        for scheme in SCHEMES:
            (output / scheme).mkdir(parents=True, exist_ok=True)
            for name in PARTITIONS:
                (stage / scheme / f"{name}.parquet").replace(output / scheme / f"{name}.parquet")
        summary.replace(folder / summary.name)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    if not os.environ.get("TT_DATA_DIR"):
        parser.error("Set TT_DATA_DIR to the external data directory (the CLI does not load .env)")
    print(json.dumps(run(os.environ["TT_DATA_DIR"]), indent=2, allow_nan=False))
