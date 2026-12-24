"""Select a reproducible, bounded Porto taxi subset from UCI's train.csv.zip."""

import argparse
import csv
import hashlib
import io
import json
import os
from datetime import UTC, date, datetime, time
from pathlib import Path
from zipfile import ZipFile

REQUIRED_COLUMNS = {"TRIP_ID", "TIMESTAMP", "MISSING_DATA", "POLYLINE"}
REPO_ROOT = Path(__file__).resolve().parents[2]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return f"sha256:{digest.hexdigest()}"


def select_subset(source_zip: Path, output_csv: Path, start_utc: datetime, end_utc: datetime) -> dict[str, int]:
    """Write trips in [start_utc, end_utc) with complete GPS streams."""
    if start_utc.tzinfo is None or end_utc.tzinfo is None or start_utc >= end_utc:
        raise ValueError("start/end must be timezone-aware and ordered")
    if output_csv.exists():
        raise FileExistsError(output_csv)

    counts = {"source_rows": 0, "window_rows": 0, "missing_data_rows": 0, "subset_rows": 0}
    csv.field_size_limit(10_000_000)
    temporary = output_csv.with_name(output_csv.name + ".part")
    if temporary.exists():
        raise FileExistsError(temporary)

    try:
        with ZipFile(source_zip) as archive:
            csv_names = [name for name in archive.namelist() if name.lower().endswith(".csv")]
            if len(csv_names) != 1:
                raise ValueError("source ZIP must contain exactly one CSV")
            with archive.open(csv_names[0]) as raw, temporary.open("w", newline="", encoding="utf-8") as output:
                reader = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline=""))
                if reader.fieldnames is None or not REQUIRED_COLUMNS.issubset(reader.fieldnames):
                    raise ValueError(f"source CSV must contain {sorted(REQUIRED_COLUMNS)}")
                writer = csv.DictWriter(output, fieldnames=reader.fieldnames)
                writer.writeheader()
                for row in reader:
                    counts["source_rows"] += 1
                    try:
                        timestamp = datetime.fromtimestamp(int(row["TIMESTAMP"]), tz=UTC)
                    except (TypeError, ValueError, OverflowError) as error:
                        raise ValueError(f"invalid TIMESTAMP at source row {counts['source_rows']}") from error
                    if not start_utc <= timestamp < end_utc:
                        continue
                    counts["window_rows"] += 1
                    missing = row["MISSING_DATA"].strip().lower()
                    if missing == "true":
                        counts["missing_data_rows"] += 1
                        continue
                    if missing != "false":
                        raise ValueError(f"invalid MISSING_DATA at source row {counts['source_rows']}")
                    writer.writerow(row)
                    counts["subset_rows"] += 1
        temporary.replace(output_csv)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="UCI train.csv.zip")
    parser.add_argument("--output", type=Path, required=True, help="subset CSV outside the repository")
    parser.add_argument("--start", required=True, help="inclusive UTC date, YYYY-MM-DD")
    parser.add_argument("--end", required=True, help="exclusive UTC date, YYYY-MM-DD")
    args = parser.parse_args()

    data_dir = os.environ.get("TT_DATA_DIR")
    if not data_dir:
        parser.error("TT_DATA_DIR must name a directory outside the repository")
    root = Path(data_dir).resolve()
    if root.is_relative_to(REPO_ROOT):
        parser.error("TT_DATA_DIR must be outside the repository")
    source = args.source.resolve()
    output = args.output.resolve()
    if not source.is_relative_to(root) or not output.is_relative_to(root):
        parser.error("source and output must be inside TT_DATA_DIR")
    try:
        start = datetime.combine(date.fromisoformat(args.start), time.min, tzinfo=UTC)
        end = datetime.combine(date.fromisoformat(args.end), time.min, tzinfo=UTC)
        counts = select_subset(source, output, start, end)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps({**counts, "source_checksum": sha256_file(source), "subset_checksum": sha256_file(output)}))


if __name__ == "__main__":
    main()
