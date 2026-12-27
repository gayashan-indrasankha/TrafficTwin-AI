"""TT-030 step 1: extract and audit PEMS-BAY speeds; no splitting or imputation."""

import argparse
import hashlib
import json
import os
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from ingestion.sensors.run import ROOT, export
from ingestion.sensors.sources import SPEED, SR87, pems_bay


def prepare(rows, output, *, source=SPEED, stations=SR87, label="observed"):
    """Reuse TT-040 extraction/grid rules, then mask zero speeds in a copy.

    The synthetic-test source may shorten the release window. All other source
    metadata must remain PEMS-BAY speed. Counts describe aligned station slots,
    not horizon-specific training examples, which are prepared in later tasks.
    """
    if source != replace(SPEED, start=source.start, end=source.end):
        raise ValueError("Expected PEMS-BAY speed metadata")
    if source.start >= source.end or (source.end - source.start).total_seconds() % 300:
        raise ValueError("Expected a nonempty five-minute window")
    if not stations or len(set(stations)) != len(stations):
        raise ValueError("Expected distinct station IDs")
    output = Path(output)
    with TemporaryDirectory(dir=output.parent) as tmp:
        original = Path(tmp) / "source.parquet"
        # export selects no additional data and preserves TT-040 zero/suspect
        # semantics in this temporary copy, leaving any existing export alone.
        report = export(rows, source, stations, original, label=label)
        table = pq.read_table(original)
        zeros = pc.fill_null(pc.equal(table["value"], 0), False)
        table = table.set_column(
            table.schema.get_field_index("value"),
            "value",
            pc.if_else(zeros, pa.scalar(None, type=pa.float64()), table["value"]),
        )
        table = table.set_column(
            table.schema.get_field_index("quality_flag"),
            "quality_flag",
            pc.if_else(zeros, "missing", table["quality_flag"]),
        )
        for counts in report["stations"].values():
            source_missing, zero_count = counts["missing"], counts.pop("suspect")
            counts.update(
                source_missing=source_missing,
                zero_as_missing=zero_count,
                missing=source_missing + zero_count,
                missing_fraction=(source_missing + zero_count) / counts["expected"],
                completeness=counts["valid"] / counts["expected"],
            )
        report["preparation"] = "tt030-step1-zero-speed-as-missing"
        report["source_manifest"] = "data/manifests/pems-bay.json"
        report["splits"] = "not created (TT-030 step 2)"
        prepared = Path(tmp) / "prepared.parquet"
        pq.write_table(table, prepared)
        prepared.replace(output)
    return report


def run(data_dir):
    """Verify the raw source and save separate step-1 files outside Git."""
    base = Path(data_dir).resolve()
    source_path = (base / "PEMS-BAY.csv").resolve()
    destination = (base / "forecast_speed").resolve()
    if base.is_relative_to(ROOT) or not source_path.is_relative_to(base) or not destination.is_relative_to(base):
        raise ValueError("Use an external TT_DATA_DIR with local inputs and outputs")
    manifest = json.loads((ROOT / "data/manifests/pems-bay.json").read_text(encoding="utf-8"))
    with source_path.open("rb") as file:
        checksum = "sha256:" + hashlib.file_digest(file, "sha256").hexdigest()
    if checksum != manifest["checksum"] or manifest["dataset_id"] != SPEED.version:
        raise ValueError("Source does not match PEMS-BAY manifest")
    destination.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=destination) as tmp:
        output = Path(tmp) / "pems-bay-corridor-step1.parquet"
        report = prepare(pems_bay(source_path), output)
        report["source_checksum"] = checksum
        summary = output.with_suffix(".missingness.json")
        summary.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        output.replace(destination / output.name)
        summary.replace(destination / summary.name)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    if not os.environ.get("TT_DATA_DIR"):
        parser.error("Set TT_DATA_DIR to the external data directory (the CLI does not load .env)")
    print(json.dumps(run(os.environ["TT_DATA_DIR"]), indent=2, allow_nan=False))
