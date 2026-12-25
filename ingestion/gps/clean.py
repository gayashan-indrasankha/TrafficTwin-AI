"""Clean Porto taxi trips and produce start-known features and safe hourly aggregates."""

import argparse
import csv
import hashlib
import itertools
import json
import math
import os
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path

SAMPLE_INTERVAL_S = 15
MAX_SEGMENT_SPEED_KMH = 160.0
JUMP_DISTANCE_KM = 1.0
MIN_TRIP_DISTANCE_KM = 0.01
CELL_SIZE_DEGREES = 0.01
PUBLIC_MIN_TRIPS = 5
EARTH_RADIUS_KM = 6371.0088
REQUIRED_COLUMNS = {"TRIP_ID", "CALL_TYPE", "ORIGIN_STAND", "TIMESTAMP", "MISSING_DATA", "POLYLINE"}
REPO_ROOT = Path(__file__).resolve().parents[2]
FEATURE_COLUMNS = [
    "label",
    "workspace",
    "trip_id",
    "start_utc",
    "origin_cell",
    "destination_cell",
    "hour_utc",
    "weekday_utc",
    "call_type",
    "taxi_stand_id",
    "duration_s",
    "distance_km",
    "mean_speed_kmh",
]


class TripRejected(ValueError):
    """A source trip fails a documented quality rule."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def parse_polyline(value: str) -> list[tuple[float, float]]:
    try:
        raw = json.loads(value)
    except (TypeError, ValueError) as error:
        raise TripRejected("invalid_polyline") from error
    if not isinstance(raw, list):
        raise TripRejected("invalid_polyline")
    if len(raw) < 2:
        raise TripRejected("too_few_points")
    points = []
    for pair in raw:
        if not isinstance(pair, list) or len(pair) != 2:
            raise TripRejected("invalid_coordinate")
        lon, lat = pair
        if (
            type(lon) not in (int, float)
            or type(lat) not in (int, float)
            or not math.isfinite(lon)
            or not math.isfinite(lat)
            or not (-180 <= lon <= 180 and -90 <= lat <= 90)
        ):
            raise TripRejected("invalid_coordinate")
        points.append((float(lon), float(lat)))
    return points


def haversine_km(first: tuple[float, float], second: tuple[float, float]) -> float:
    lon1, lat1 = map(math.radians, first)
    lon2, lat2 = map(math.radians, second)
    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1
    a = math.sin(delta_lat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lon / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(min(1.0, a)))


def cell_id(lon: float, lat: float) -> str:
    return f"porto-g01-{math.floor(lon / CELL_SIZE_DEGREES)}-{math.floor(lat / CELL_SIZE_DEGREES)}"


def clean_trip(row: dict[str, str]) -> dict[str, str | int | float]:
    missing = (row.get("MISSING_DATA") or "").strip().lower()
    if missing == "true":
        raise TripRejected("missing_data")
    if missing != "false":
        raise TripRejected("invalid_missing_flag")
    try:
        start = datetime.fromtimestamp(int(row["TIMESTAMP"]), tz=UTC)
    except (KeyError, TypeError, ValueError, OverflowError) as error:
        raise TripRejected("invalid_timestamp") from error
    call_type = (row.get("CALL_TYPE") or "").strip()
    if call_type not in {"A", "B", "C"}:
        raise TripRejected("invalid_call_type")
    points = parse_polyline(row.get("POLYLINE", ""))
    distance_km = 0.0
    for first, second in itertools.pairwise(points):
        segment_km = haversine_km(first, second)
        if segment_km > JUMP_DISTANCE_KM:
            raise TripRejected("gps_jump")
        if segment_km * 3600 / SAMPLE_INTERVAL_S > MAX_SEGMENT_SPEED_KMH:
            raise TripRejected("impossible_speed")
        distance_km += segment_km
    if distance_km < MIN_TRIP_DISTANCE_KM:
        raise TripRejected("near_zero_distance")
    duration_s = (len(points) - 1) * SAMPLE_INTERVAL_S
    lon, lat = points[0]
    return {
        "label": "observed",
        "workspace": "porto",
        "trip_id": row["TRIP_ID"],
        "start_utc": start.isoformat().replace("+00:00", "Z"),
        "origin_cell": cell_id(lon, lat),
        "destination_cell": cell_id(*points[-1]),
        "hour_utc": start.hour,
        "weekday_utc": start.weekday(),
        "call_type": call_type,
        "taxi_stand_id": (row.get("ORIGIN_STAND") or "").strip(),
        "duration_s": duration_s,
        "distance_km": round(distance_km, 6),
        "mean_speed_kmh": round(distance_km * 3600 / duration_s, 6),
    }


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return f"sha256:{digest.hexdigest()}"


def clean_file(source_csv: Path, features_csv: Path, aggregates_jsonl: Path, min_trips: int = PUBLIC_MIN_TRIPS) -> dict:
    """Stream one source CSV; write derived files atomically or leave neither output."""
    if min_trips < 1:
        raise ValueError("min_trips must be positive")
    if features_csv == aggregates_jsonl or source_csv in {features_csv, aggregates_jsonl}:
        raise ValueError("source and output paths must differ")
    for path in (features_csv, aggregates_jsonl):
        if path.exists() or path.with_name(path.name + ".part").exists():
            raise FileExistsError(path)
    feature_part = features_csv.with_name(features_csv.name + ".part")
    aggregate_part = aggregates_jsonl.with_name(aggregates_jsonl.name + ".part")
    reasons: Counter[str] = Counter()
    source_rows = 0
    kept_rows = 0
    groups: dict[tuple[str, str], tuple[float, int]] = defaultdict(lambda: (0.0, 0))
    csv.field_size_limit(10_000_000)
    features_created = False
    try:
        with source_csv.open(newline="", encoding="utf-8-sig") as source, feature_part.open(
            "w", newline="", encoding="utf-8"
        ) as feature_file:
            reader = csv.DictReader(source)
            if reader.fieldnames is None or not REQUIRED_COLUMNS.issubset(reader.fieldnames):
                raise ValueError(f"source CSV must contain {sorted(REQUIRED_COLUMNS)}")
            writer = csv.DictWriter(feature_file, fieldnames=FEATURE_COLUMNS, lineterminator="\n")
            writer.writeheader()
            for row in reader:
                source_rows += 1
                try:
                    clean = clean_trip(row)
                except TripRejected as error:
                    reasons[error.reason] += 1
                    continue
                writer.writerow(clean)
                kept_rows += 1
                start = datetime.fromisoformat(str(clean["start_utc"]))
                bucket = start.replace(minute=0, second=0, microsecond=0).isoformat().replace("+00:00", "Z")
                key = (str(clean["origin_cell"]), bucket)
                speed_sum, count = groups[key]
                groups[key] = (speed_sum + float(clean["mean_speed_kmh"]), count + 1)

        published_trips = 0
        published_groups = 0
        suppressed_groups = 0
        with aggregate_part.open("w", encoding="utf-8", newline="") as aggregate_file:
            for (cell_id, bucket), (speed_sum, count) in sorted(groups.items()):
                if count < min_trips:
                    suppressed_groups += 1
                    continue
                aggregate = {
                    "schema_version": "1.0",
                    "label": "observed",
                    "workspace": "porto",
                    "cell_id": cell_id,
                    "timestamp_utc": bucket,
                    "interval_s": 3600,
                    "mean_speed_kmh": round(speed_sum / count, 6),
                    "count": count,
                }
                aggregate_file.write(json.dumps(aggregate, separators=(",", ":")) + "\n")
                published_trips += count
                published_groups += 1
        feature_part.replace(features_csv)
        features_created = True
        aggregate_part.replace(aggregates_jsonl)
    except Exception:
        feature_part.unlink(missing_ok=True)
        aggregate_part.unlink(missing_ok=True)
        if features_created:
            features_csv.unlink(missing_ok=True)
        raise
    return {
        "source_rows": source_rows,
        "kept_rows": kept_rows,
        "removed_by_reason": dict(sorted(reasons.items())),
        "aggregate_groups_published": published_groups,
        "aggregate_trips_published": published_trips,
        "aggregate_groups_suppressed": suppressed_groups,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--features", type=Path, required=True)
    parser.add_argument("--aggregates", type=Path, required=True)
    args = parser.parse_args()
    data_dir = os.environ.get("TT_DATA_DIR")
    if not data_dir:
        parser.error("TT_DATA_DIR must name a directory outside the repository")
    root = Path(data_dir).resolve()
    if root.is_relative_to(REPO_ROOT):
        parser.error("TT_DATA_DIR must be outside the repository")
    paths = [path.resolve() for path in (args.source, args.features, args.aggregates)]
    if any(not path.is_relative_to(root) for path in paths):
        parser.error("source and outputs must be inside TT_DATA_DIR")
    if len(set(paths)) != len(paths):
        parser.error("source and output paths must differ")
    try:
        result = clean_file(*paths)
    except (ValueError, FileExistsError) as error:
        parser.error(str(error))
    print(
        json.dumps(
            {
                **result,
                "source_checksum": sha256_file(paths[0]),
                "features_checksum": sha256_file(paths[1]),
                "aggregates_checksum": sha256_file(paths[2]),
            }
        )
    )


if __name__ == "__main__":
    main()
