"""Export one verified release per run to TT_DATA_DIR/sensors/."""

import argparse
import hashlib
import json
import os
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import pyarrow as pa
import pyarrow.parquet as pq

from .grid import align
from .sources import FLOW, SPEED, SR87, largest, pems_bay

ROOT = Path(__file__).resolve().parents[2]
RELEASES = {
    "largest": (FLOW, "ca_his_raw_2019.h5", largest),
    "pems-bay": (SPEED, "PEMS-BAY.csv", pems_bay),
}
SCHEMA = pa.schema(
    [
        (name, {"interval_s": pa.int32(), "value": pa.float64()}.get(name, pa.string()))
        for name in (
            "schema_version",
            "label",
            "source_id",
            "location_id",
            "workspace",
            "timestamp_utc",
            "interval_s",
            "metric",
            "value",
            "unit",
            "quality_flag",
            "dataset_version",
        )
    ]
)


def export(rows, source, stations, output, *, label):
    if label not in {"observed", "synthetic"}:
        raise ValueError("Expected observed or synthetic data")
    counts = {s: Counter() for s in stations}
    audit = Counter()
    batch = []
    with pq.ParquetWriter(output, SCHEMA) as writer:
        for timestamp, values in align(rows, source, stations, audit):
            for station, value in zip(stations, values, strict=True):
                # Preserve zero, but distinguish it from an unambiguous positive reading.
                flag = "missing" if value is None else "suspect" if value == 0 else "valid"
                counts[station][flag] += 1
                batch.append(source.observation(station, timestamp, value, flag, label))
            if len(batch) >= 32768:
                writer.write_table(pa.Table.from_pylist(batch, schema=SCHEMA))
                batch.clear()
        if batch:
            writer.write_table(pa.Table.from_pylist(batch, schema=SCHEMA))

    report = {
        "label": label,
        "dataset_id": source.version,
        "unit": source.unit,
        "interval_s": 300,
        "time_zone": "America/Los_Angeles",
        "start_utc": source.start.isoformat().replace("+00:00", "Z"),
        "end_utc": source.end.isoformat().replace("+00:00", "Z"),
        "unresolved_wall_times": audit["unresolved_wall_times"],
        "identical_duplicates": audit["identical_duplicates"],
        "stations": {},
    }
    for station, flags in counts.items():
        total = flags.total()
        report["stations"][station] = {
            "expected": total,
            "valid": flags["valid"],
            "suspect": flags["suspect"],
            "missing": flags["missing"],
            "completeness": (total - flags["missing"]) / total,
        }
    return report


def run(name, data_dir):
    source, filename, reader = RELEASES[name]
    base = data_dir.resolve()
    output = (base / "sensors").resolve()
    path = (base / filename).resolve()
    if base.is_relative_to(ROOT) or not output.is_relative_to(base) or not path.is_relative_to(base):
        raise ValueError("Use an external TT_DATA_DIR with local inputs and outputs")
    manifest = json.loads((ROOT / "data" / "manifests" / f"{name}.json").read_text(encoding="utf-8"))
    with path.open("rb") as file:
        checksum = "sha256:" + hashlib.file_digest(file, "sha256").hexdigest()
    if manifest["checksum"] != checksum or manifest["dataset_id"] != source.version:
        raise ValueError(f"Source does not match {name} manifest")
    output.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=output) as tmp:
        table = Path(tmp) / f"{source.version}.parquet"
        summary = table.with_suffix(".completeness.json")
        report = export(reader(path), source, SR87, table, label="observed")
        summary.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        table.replace(output / table.name)
        summary.replace(output / summary.name)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=RELEASES)
    args = parser.parse_args()
    if not os.environ.get("TT_DATA_DIR"):
        parser.error("Set TT_DATA_DIR to the external data directory")
    print(json.dumps(run(args.source, Path(os.environ["TT_DATA_DIR"])), indent=2))
