"""TT-062 Porto EDA and validation baselines; no trip-level output is written."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import platform
import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from statistics import mean, median

from ml.common.evaluation import regression_metrics, write_evaluation_artifact

TRAIN_END = datetime(2013, 8, 14, tzinfo=UTC)
VALIDATION_END = datetime(2013, 8, 23, tzinfo=UTC)
DATA_END = datetime(2013, 9, 1, tzinfo=UTC)
DATA_START = datetime(2013, 7, 1, tzinfo=UTC)
CELL_RE = re.compile(r"^porto-g01-(-?\d+)-(-?\d+)$")
EARTH_RADIUS_KM = 6371.0088


@dataclass(frozen=True)
class Trip:
    trip_id: str
    start: datetime
    hour: int
    duration_s: float
    distance_km: float  # Realised distance: diagnostic and evaluation grouping only.
    start_distance_km: float  # Cell-centre straight-line distance, known at request time.
    origin_cell: str | None = None
    destination_cell: str | None = None


def _cell_centre(cell: str) -> tuple[float, float]:
    match = CELL_RE.fullmatch(cell)
    if match is None:
        raise ValueError(f"Invalid Porto cell: {cell!r}")
    lon = (int(match.group(1)) + 0.5) / 100
    lat = (int(match.group(2)) + 0.5) / 100
    if not (-180 <= lon <= 180 and -90 <= lat <= 90):
        raise ValueError(f"Invalid Porto cell coordinates: {cell!r}")
    return lon, lat


def start_distance_km(origin_cell: str, destination_cell: str) -> float:
    """Approximate requested OD distance from cell centres, never the realised path."""
    lon1, lat1 = _cell_centre(origin_cell)
    lon2, lat2 = _cell_centre(destination_cell)
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi, dlambda = phi2 - phi1, math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(min(1, a)))


def load_trips(path: Path) -> tuple[list[Trip], str, int]:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        required = {
            "label",
            "workspace",
            "trip_id",
            "start_utc",
            "origin_cell",
            "destination_cell",
            "hour_utc",
            "duration_s",
            "distance_km",
        }
        if not required.issubset(reader.fieldnames or []):
            raise ValueError(f"Missing required feature columns: {sorted(required - set(reader.fieldnames or []))}")
        trips = []
        seen = set()
        duplicate_ids = set()
        for number, row in enumerate(reader, 2):
            try:
                trip_id = row["trip_id"]
                if not trip_id:
                    raise ValueError("empty trip_id")
                if trip_id in seen:
                    duplicate_ids.add(trip_id)
                seen.add(trip_id)
                if row["label"] != "observed" or row["workspace"] != "porto":
                    raise ValueError("unexpected label or workspace")
                if not row["start_utc"].endswith("Z"):
                    raise ValueError("start_utc must use Z")
                start = datetime.fromisoformat(row["start_utc"])
                if start.tzinfo != UTC or not DATA_START <= start < DATA_END:
                    raise ValueError("start_utc outside bounded UTC subset")
                hour = int(row["hour_utc"])
                if hour != start.hour:
                    raise ValueError("hour_utc disagrees with start_utc")
                duration_s, distance_km = float(row["duration_s"]), float(row["distance_km"])
                if (
                    not math.isfinite(duration_s)
                    or duration_s <= 0
                    or not math.isfinite(distance_km)
                    or distance_km < 0
                ):
                    raise ValueError("invalid duration or realised distance")
                trips.append(
                    Trip(
                        trip_id,
                        start,
                        hour,
                        duration_s,
                        distance_km,
                        start_distance_km(row["origin_cell"], row["destination_cell"]),
                        row["origin_cell"],
                        row["destination_cell"],
                    )
                )
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError(f"Invalid feature row {number}: {exc}") from exc
    if not trips:
        raise ValueError("No trips in feature file")
    clean_trips = [trip for trip in trips if trip.trip_id not in duplicate_ids]
    return clean_trips, f"sha256:{digest.hexdigest()}", len(trips) - len(clean_trips)


def split_trips(trips: list[Trip]) -> tuple[dict[str, list[Trip]], int]:
    """Assign full trips by start time; exclude only boundary-crossing outcomes."""
    splits: dict[str, list[Trip]] = {"train": [], "validation": [], "test": []}
    crossing = 0
    for trip in trips:
        if trip.start < TRAIN_END:
            split, end = "train", TRAIN_END
        elif trip.start < VALIDATION_END:
            split, end = "validation", VALIDATION_END
        else:
            split, end = "test", DATA_END
        if trip.start + timedelta(seconds=trip.duration_s) > end:
            crossing += 1
        else:
            splits[split].append(trip)
    if not all(splits.values()):
        raise ValueError("Every split needs at least one complete trip")
    return splits, crossing


def _quantiles(values: list[float]) -> dict[str, float]:
    ordered = sorted(values)

    def q(frac: float) -> float:
        index = (len(ordered) - 1) * frac
        lower = math.floor(index)
        return ordered[lower] + (ordered[min(lower + 1, len(ordered) - 1)] - ordered[lower]) * (index - lower)

    return {"p50": q(0.5), "p90": q(0.9), "p99": q(0.99), "max": ordered[-1]}


def _time_bucket(hour: int) -> str:
    return ("00-05", "06-11", "12-17", "18-23")[hour // 6]


def _length_bucket(distance_km: float) -> str:
    if distance_km < 2:
        return "<2 km"
    if distance_km < 5:
        return "2-<5 km"
    return ">=5 km"


def _group_scores(trips: list[Trip], predictions: list[float], key) -> dict[str, dict]:
    groups: dict[str, list[int]] = defaultdict(list)
    for index, trip in enumerate(trips):
        groups[key(trip)].append(index)
    return {
        name: {
            "count": len(indices),
            **regression_metrics([trips[i].duration_s for i in indices], [predictions[i] for i in indices]),
        }
        for name, indices in sorted(groups.items())
    }


def analyse(trips: list[Trip], checksum: str, duplicate_rows: int = 0) -> dict:
    splits, crossing = split_trips(trips)
    train, validation = splits["train"], splits["validation"]
    by_hour: dict[int, list[float]] = defaultdict(list)
    by_start_distance_range: dict[str, list[float]] = defaultdict(list)
    for trip in train:
        by_hour[trip.hour].append(trip.duration_s)
        by_start_distance_range[_length_bucket(trip.start_distance_km)].append(trip.duration_s)
    global_mean = mean(trip.duration_s for trip in train)
    global_median = median(trip.duration_s for trip in train)
    hour_means = {hour: mean(values) for hour, values in by_hour.items()}
    range_means = {distance_range: mean(values) for distance_range, values in by_start_distance_range.items()}
    range_medians = {distance_range: median(values) for distance_range, values in by_start_distance_range.items()}
    speeds = [trip.start_distance_km / (trip.duration_s / 3600) for trip in train if trip.start_distance_km > 0]
    if not speeds:
        raise ValueError("No positive train trip-start distances for median-speed baseline")
    median_speed = median(speeds)
    predictions = {
        "mean_by_hour": [hour_means.get(trip.hour, global_mean) for trip in validation],
        "cell_distance_over_median_speed": [trip.start_distance_km / median_speed * 3600 for trip in validation],
        "mean_by_start_distance_range": [
            range_means.get(_length_bucket(trip.start_distance_km), global_mean) for trip in validation
        ],
        "median_by_start_distance_range": [
            range_medians.get(_length_bucket(trip.start_distance_km), global_median) for trip in validation
        ],
    }
    outcomes = {}
    for name, predicted in predictions.items():
        actual = [trip.duration_s for trip in validation]
        outcomes[name] = {
            "overall": regression_metrics(actual, predicted),
            "by_realised_length": _group_scores(validation, predicted, lambda trip: _length_bucket(trip.distance_km)),
            "by_departure_utc": _group_scores(validation, predicted, lambda trip: _time_bucket(trip.hour)),
        }
    time_of_day = {}
    for bucket in ("00-05", "06-11", "12-17", "18-23"):
        durations = [trip.duration_s for trip in train if _time_bucket(trip.hour) == bucket]
        time_of_day[bucket] = (
            {"count": len(durations), "median_duration_s": median(durations)}
            if durations
            else {"count": 0, "median_duration_s": None}
        )
    return {
        "label": "observed",
        "workspace": "porto",
        "dataset_id": "porto-taxi-clean-features-2013-07-08-v2",
        "input_checksum": checksum,
        "split_boundaries_utc": {
            "train_end": TRAIN_END.isoformat(),
            "validation_end": VALIDATION_END.isoformat(),
            "test_end": DATA_END.isoformat(),
        },
        "split_counts": {name: len(rows) for name, rows in splits.items()},
        "excluded_crossing_boundary": crossing,
        "excluded_duplicate_id_rows": duplicate_rows,
        "input_count": len(trips) + duplicate_rows,
        "eda": {
            "scope": "train only",
            "duration_s": _quantiles([trip.duration_s for trip in train]),
            "realised_distance_km": _quantiles([trip.distance_km for trip in train]),
            "time_of_day_utc": time_of_day,
            "duration_over_3600_s_count": sum(trip.duration_s > 3600 for trip in train),
            "realised_distance_over_30_km_count": sum(trip.distance_km > 30 for trip in train),
            "same_origin_destination_cell_count": sum(trip.start_distance_km == 0 for trip in train),
        },
        "baseline_fit": {
            "mean_by_hour_train_count": {str(hour): len(by_hour[hour]) for hour in range(24)},
            "global_train_mean_duration_s": global_mean,
            "global_train_median_duration_s": global_median,
            "median_cell_distance_speed_kmh": median_speed,
            "positive_cell_distance_train_count": len(speeds),
            "validation_unseen_hour_count": sum(trip.hour not in by_hour for trip in validation),
            "start_distance_range_train_count": {
                distance_range: len(values) for distance_range, values in by_start_distance_range.items()
            },
            "start_distance_range_train_mean_duration_s": range_means,
            "start_distance_range_train_median_duration_s": range_medians,
            "validation_unseen_start_distance_range_count": sum(
                _length_bucket(trip.start_distance_km) not in range_means for trip in validation
            ),
            "validation_same_cell_count": sum(trip.start_distance_km == 0 for trip in validation),
        },
        "validation_baselines": outcomes,
        "test_scored": False,
    }


def evaluation_artifact(report: dict) -> dict:
    """Use the shared contract for the fixed validation baselines."""

    def records(scores: dict) -> list[dict]:
        result = []
        for metric in ("MAE", "RMSE", "R2"):
            value = scores["overall"][metric]
            if value is not None:
                result.append(
                    {
                        "target": "travel_time_s",
                        "metric": metric,
                        "value": value,
                        "unit": "1" if metric == "R2" else "s",
                    }
                )
        for dimension, groups in (
            ("length", scores["by_realised_length"]),
            ("departure_utc", scores["by_departure_utc"]),
        ):
            for group, values in groups.items():
                for metric in ("MAE", "RMSE", "R2"):
                    if values[metric] is not None:
                        result.append(
                            {
                                "target": "travel_time_s",
                                "metric": metric,
                                "value": values[metric],
                                "unit": "1" if metric == "R2" else "s",
                                "group": f"{dimension}:{group}",
                            }
                        )
        return result

    results = report["validation_baselines"]
    return {
        "schema_version": "1.0",
        "label": "ml_estimate",
        "experiment": "RQ6",
        "dataset_id": report["dataset_id"],
        "split": "validation",
        "model_id": "mean_by_hour_baseline",
        "baselines": [
            {
                "model_id": "cell_distance_over_median_speed_baseline",
                "metrics": records(results["cell_distance_over_median_speed"]),
            },
            {
                "model_id": "mean_by_start_distance_range_baseline",
                "metrics": records(results["mean_by_start_distance_range"]),
            },
            {
                "model_id": "median_by_start_distance_range_baseline",
                "metrics": records(results["median_by_start_distance_range"]),
            },
        ],
        "metrics": records(results["mean_by_hour"]),
        "environment": {
            "workspace": "porto",
            "python_version": platform.python_version(),
            "platform": platform.platform(),
            "input_checksum": report["input_checksum"],
            "split_manifest": "data/manifests/porto_rq6_split.json",
            "protocol": "docs/research/RQ6_PROTOCOL.md v1 draft",
            "seed": "not applicable: deterministic split and fixed baselines",
        },
        "limitations": [
            "Baseline-only validation; the primary model_id is the mean-by-hour baseline, not a trained ML model.",
            "The test partition remains unscored; same-cell start-distance predictions equal zero.",
            "Realised GPS path distance is used only for retrospective length grouping, never as a predictor.",
            "R2 is omitted where a group's reference durations are constant or singleton.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--features", required=True, type=Path, help="TT-016 v2 feature CSV outside the repo")
    parser.add_argument("--output", required=True, type=Path, help="Aggregate JSON report path")
    parser.add_argument(
        "--artifact",
        type=Path,
        default=Path("artifacts/gps_travel_time/evaluation_tt062_validation.json"),
        help="Contract-valid evaluation JSON path",
    )
    args = parser.parse_args()
    trips, checksum, duplicate_rows = load_trips(args.features)
    report = analyse(trips, checksum, duplicate_rows)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    write_evaluation_artifact(args.artifact, evaluation_artifact(report))
    print(
        f"input={report['input_count']} train={report['split_counts']['train']} validation={report['split_counts']['validation']} test={report['split_counts']['test']} crossing={report['excluded_crossing_boundary']} duplicate_rows={duplicate_rows}"
    )
    for name, result in report["validation_baselines"].items():
        print(f"{name}: MAE_s={result['overall']['MAE']:.3f} RMSE_s={result['overall']['RMSE']:.3f}")
    print(f"report={args.output}")
    print(f"artifact={args.artifact}")


if __name__ == "__main__":
    main()
