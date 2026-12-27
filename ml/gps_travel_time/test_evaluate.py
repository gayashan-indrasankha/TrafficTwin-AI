"""TT-064 one-time evaluation of the frozen Porto travel-time model."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pickle
import platform
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from statistics import mean, median

import numpy as np
import sklearn

from ml.common.evaluation import write_evaluation_artifact
from ml.gps_travel_time.baselines import Trip, _length_bucket, load_trips, split_trips
from ml.gps_travel_time.train import FEATURE_NAMES, _metric_records, duration_predictions, feature_row


def baseline_predictions(training: list[Trip], test: list[Trip]) -> dict[str, list[float]]:
    """Fit the four frozen TT-062 rules on train targets only."""
    by_hour: dict[int, list[float]] = defaultdict(list)
    by_range: dict[str, list[float]] = defaultdict(list)
    speeds = []
    for trip in training:
        by_hour[trip.hour].append(trip.duration_s)
        by_range[_length_bucket(trip.start_distance_km)].append(trip.duration_s)
        if trip.start_distance_km > 0:
            speeds.append(trip.start_distance_km / (trip.duration_s / 3600))
    if not speeds:
        raise ValueError("No positive training start distances")
    global_mean = mean(trip.duration_s for trip in training)
    global_median = median(trip.duration_s for trip in training)
    hour_means = {hour: mean(values) for hour, values in by_hour.items()}
    range_means = {key: mean(values) for key, values in by_range.items()}
    range_medians = {key: median(values) for key, values in by_range.items()}
    median_speed = median(speeds)
    return {
        "mean_by_hour_baseline": [hour_means.get(trip.hour, global_mean) for trip in test],
        "cell_distance_over_median_speed_baseline": [
            trip.start_distance_km / median_speed * 3600 for trip in test
        ],
        "mean_by_start_distance_range_baseline": [
            range_means.get(_length_bucket(trip.start_distance_km), global_mean) for trip in test
        ],
        "median_by_start_distance_range_baseline": [
            range_medians.get(_length_bucket(trip.start_distance_km), global_median) for trip in test
        ],
    }


def checksum(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return f"sha256:{digest.hexdigest()}"


def evaluate(
    features: Path,
    model: Path,
    manifest_path: Path,
    source_manifest_path: Path,
    artifact_path: Path,
    run_path: Path,
    *,
    expected_counts: tuple[int, int, int] = (176175, 31742, 31621),
    expected_duplicates: int = 2,
    expected_crossing: int = 75,
) -> dict:
    """Score the selected model once; existing run marker forbids another score."""
    if artifact_path.exists() or run_path.exists():
        raise FileExistsError("TT-064 test already started or completed; never rescore the test split")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    source = json.loads(source_manifest_path.read_text(encoding="utf-8"))
    if manifest["source_checksum"] != source["checksum"]:
        raise ValueError("Model and source manifests disagree")
    trips, source_checksum, duplicates = load_trips(features)
    if source_checksum != source["checksum"]:
        raise ValueError("Feature CSV checksum differs from the frozen manifest")
    splits, crossing = split_trips(trips)
    training, validation, test = (splits[name] for name in ("train", "validation", "test"))
    if (
        (len(training), len(validation), len(test)) != expected_counts
        or duplicates != expected_duplicates
        or crossing != expected_crossing
    ):
        raise ValueError("Frozen split counts differ from the TT-062 manifest")
    if manifest["training_rows"] != len(training):
        raise ValueError("Model training row count differs from this split")
    root = os.environ.get("TT_DATA_DIR")
    if not root or model.resolve() != (Path(root) / manifest["file_relative_to_TT_DATA_DIR"]).resolve():
        raise ValueError("Model must be the frozen file under TT_DATA_DIR")
    if checksum(model) != manifest["checksum"]:
        raise ValueError("Frozen model checksum mismatch")
    if [item["name"] for item in manifest["feature_schema"]] != list(FEATURE_NAMES):
        raise ValueError("Frozen feature schema mismatch")
    # Only the trusted, locally generated model file is unpickled after its hash check.
    with model.open("rb") as handle:
        payload = pickle.load(handle)
    if (
        payload["model_id"] != manifest["model_id"]
        or payload["target_transform"] != manifest["target_transform"]
        or tuple(payload["feature_names"]) != FEATURE_NAMES
    ):
        raise ValueError("Frozen model payload mismatch")
    baselines = baseline_predictions(training, test)
    matrix = np.asarray([feature_row(trip) for trip in test], dtype=np.float64)
    if not np.all(np.isfinite(matrix)):
        raise ValueError("Nonfinite test features")
    run = {
        "schema_version": "1.0",
        "label": "ml_estimate",
        "experiment": "RQ6",
        "split": "test",
        "started_utc": datetime.now(UTC).isoformat(),
        "dataset_id": manifest["source_dataset_id"],
        "source_checksum": source_checksum,
        "model_id": manifest["model_id"],
        "model_version": manifest["model_version"],
        "model_checksum": manifest["checksum"],
        "test_rows": len(test),
        "status": "started; test scoring must not be repeated",
    }
    run_path.parent.mkdir(parents=True, exist_ok=True)
    with run_path.open("x", encoding="utf-8") as handle:
        json.dump(run, handle, indent=2)
        handle.write("\n")
    predicted = duration_predictions(payload["estimator"], payload["target_transform"], matrix).tolist()
    actual = [trip.duration_s for trip in test]
    groups = {"model": _metric_records(actual, predicted, test)}
    groups.update({name: _metric_records(actual, values, test) for name, values in baselines.items()})
    artifact = {
        "schema_version": "1.0",
        "label": "ml_estimate",
        "experiment": "RQ6",
        "dataset_id": manifest["source_dataset_id"],
        "split": "test",
        "model_id": manifest["model_id"],
        "baselines": [{"model_id": name, "metrics": groups[name]} for name in baselines],
        "metrics": groups["model"],
        "environment": {
            "workspace": "porto",
            "python_version": platform.python_version(),
            "scikit_learn_version": sklearn.__version__,
            "numpy_version": np.__version__,
            "seed": str(manifest["seed"]),
            "model_version": manifest["model_version"],
            "model_checksum": manifest["checksum"],
            "source_checksum": source_checksum,
            "test_rows": str(len(test)),
            "run_marker": str(run_path).replace("\\", "/"),
            "split_manifest": manifest["split_manifest"],
        },
        "limitations": [
            "One-time held-out test evaluation of the train-only, validation-selected frozen model.",
            "Porto taxi subset from July-August 2013 only; not a live or cross-city estimate.",
            "Destination must be supplied before prediction; historical destination uses trip endpoint.",
            "Realised GPS path distance is used only for retrospective test grouping, never prediction.",
            "Duration inferred from 15-second GPS sampling; taxi identity and road-network conditions unavailable.",
            "R2 omitted for singleton or constant-target groups; negative R2 retained.",
        ],
    }
    write_evaluation_artifact(artifact_path, artifact)
    run["status"] = "completed; test scoring must not be repeated"
    run["artifact"] = str(artifact_path).replace("\\", "/")
    run_path.write_text(json.dumps(run, indent=2) + "\n", encoding="utf-8")
    return artifact


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--features", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, default=Path("artifacts/gps_travel_time/tt063_model_manifest.json"))
    parser.add_argument("--source-manifest", type=Path, default=Path("data/manifests/porto_clean_features_v2.json"))
    parser.add_argument("--artifact", type=Path, default=Path("artifacts/gps_travel_time/evaluation_tt064_test.json"))
    parser.add_argument("--run-marker", type=Path, default=Path("artifacts/gps_travel_time/tt064_test_run.json"))
    args = parser.parse_args()
    artifact = evaluate(args.features, args.model, args.manifest, args.source_manifest, args.artifact, args.run_marker)
    print(f"test_rows={artifact['environment']['test_rows']} model_id={artifact['model_id']}")
    print(f"artifact={args.artifact} run_marker={args.run_marker}")


if __name__ == "__main__":
    main()
