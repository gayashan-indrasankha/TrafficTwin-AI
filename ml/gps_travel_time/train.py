"""Train TT-063 travel-time candidates on Porto train trips and select on validation."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import pickle
import platform
import tempfile
from datetime import UTC
from pathlib import Path

import numpy as np
import sklearn
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LinearRegression

from ml.common.evaluation import per_group_metrics, regression_metrics, write_evaluation_artifact
from ml.gps_travel_time.baselines import (
    Trip,
    _cell_centre,
    _length_bucket,
    _time_bucket,
    analyse,
    load_trips,
    split_trips,
    start_distance_km,
)

FEATURE_NAMES = (
    "origin_lon_deg",
    "origin_lat_deg",
    "destination_lon_deg",
    "destination_lat_deg",
    "start_distance_km",
    "departure_hour_sin",
    "departure_hour_cos",
    "departure_weekday_sin",
    "departure_weekday_cos",
)
SEED = 42
MODEL_FORMAT = "trusted-local-pickle-v1"


def _check_model_path(model_path: Path) -> None:
    data_dir = os.environ.get("TT_DATA_DIR")
    if not data_dir:
        raise ValueError("TT_DATA_DIR must point to an external data directory")
    root = Path(data_dir).resolve()
    repository = Path(__file__).resolve().parents[2]
    if root == repository or repository in root.parents:
        raise ValueError("TT_DATA_DIR must be outside the repository")
    if model_path.resolve().parent != (root / "porto" / "models").resolve():
        raise ValueError("Model pickle must be saved under TT_DATA_DIR/porto/models")


def feature_row(trip: Trip) -> list[float]:
    """Derive numeric features from the three request inputs only."""
    if trip.origin_cell is None or trip.destination_cell is None:
        raise ValueError("Origin and destination cells must be supplied before prediction")
    if trip.start.tzinfo != UTC:
        raise ValueError("Departure must be UTC")
    origin_lon, origin_lat = _cell_centre(trip.origin_cell)
    destination_lon, destination_lat = _cell_centre(trip.destination_cell)
    hour = trip.start.hour + trip.start.minute / 60 + trip.start.second / 3600
    hour_angle = 2 * math.pi * hour / 24
    weekday_angle = 2 * math.pi * trip.start.weekday() / 7
    return [
        origin_lon,
        origin_lat,
        destination_lon,
        destination_lat,
        start_distance_km(trip.origin_cell, trip.destination_cell),
        math.sin(hour_angle),
        math.cos(hour_angle),
        math.sin(weekday_angle),
        math.cos(weekday_angle),
    ]


def candidate_specs() -> list[tuple[str, object, str]]:
    """Frozen order, hyperparameters and target treatment from RQ6_PROTOCOL v2."""
    return [
        ("linear_raw", LinearRegression(), "raw"),
        ("linear_log", LinearRegression(), "log1p"),
        (
            "hgb_log_100_15",
            HistGradientBoostingRegressor(
                max_iter=100, max_leaf_nodes=15, learning_rate=0.05, random_state=SEED, early_stopping=False
            ),
            "log1p",
        ),
        (
            "hgb_log_200_31",
            HistGradientBoostingRegressor(
                max_iter=200, max_leaf_nodes=31, learning_rate=0.05, random_state=SEED, early_stopping=False
            ),
            "log1p",
        ),
    ]


def duration_predictions(estimator: object, target_transform: str, matrix: np.ndarray) -> np.ndarray:
    predicted = np.asarray(estimator.predict(matrix), dtype=np.float64)
    if target_transform == "log1p":
        predicted = np.expm1(predicted)
    if not np.all(np.isfinite(predicted)):
        raise ValueError("Model returned nonfinite travel-time predictions")
    return np.maximum(predicted, 0)


def rank_trial(scores: dict[str, float | None], order: int) -> tuple[float, float, int]:
    """Overall MAE selects; RMSE and frozen candidate order break exact ties."""
    return (float(scores["MAE"]), float(scores["RMSE"]), order)


def _metric_records(actual: list[float], predicted: list[float], validation: list[Trip]) -> list[dict]:
    length_groups = [f"length:{_length_bucket(trip.distance_km)}" for trip in validation]
    time_groups = [f"departure_utc:{_time_bucket(trip.hour)}" for trip in validation]
    groups = [(None, regression_metrics(actual, predicted))]
    groups.extend(per_group_metrics(actual, predicted, length_groups).items())
    groups.extend(per_group_metrics(actual, predicted, time_groups).items())
    records = []
    for group, scores in groups:
        for metric, value in scores.items():
            if value is None:
                continue
            record = {
                "target": "travel_time_s",
                "metric": metric,
                "value": value,
                "unit": "1" if metric == "R2" else "s",
            }
            if group is not None:
                record["group"] = group
            records.append(record)
    return records


def _baseline_records(artifact: dict) -> list[dict]:
    return [{"model_id": artifact["model_id"], "metrics": artifact["metrics"]}, *artifact["baselines"]]


def _write_pickle(path: Path, payload: dict) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
            temporary = Path(handle.name)
            pickle.dump(payload, handle, protocol=pickle.HIGHEST_PROTOCOL)
        digest = hashlib.sha256(temporary.read_bytes()).hexdigest()
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return f"sha256:{digest}"


def train(
    features_path: Path,
    model_path: Path,
    manifest_path: Path,
    trials_path: Path,
    evaluation_path: Path,
    *,
    source_manifest_path: Path = Path("data/manifests/porto_clean_features_v2.json"),
    baseline_artifact_path: Path = Path("artifacts/gps_travel_time/evaluation_tt062_validation.json"),
) -> dict:
    _check_model_path(model_path)
    trips, checksum, duplicate_rows = load_trips(features_path)
    source_manifest = json.loads(source_manifest_path.read_text(encoding="utf-8"))
    if checksum != source_manifest["checksum"]:
        raise ValueError("Input checksum does not match the TT-016 source manifest")
    splits, _ = split_trips(trips)
    training, validation = splits["train"], splits["validation"]
    baseline_report = analyse(trips, checksum, duplicate_rows)
    if baseline_report["split_counts"] != {name: len(rows) for name, rows in splits.items()}:
        raise ValueError("Baseline and model split membership differ")
    x_train = np.asarray([feature_row(trip) for trip in training], dtype=np.float64)
    x_validation = np.asarray([feature_row(trip) for trip in validation], dtype=np.float64)
    y_train = np.asarray([trip.duration_s for trip in training], dtype=np.float64)
    y_validation = np.asarray([trip.duration_s for trip in validation], dtype=np.float64)
    trials = []
    best = None
    best_rank = None
    for order, (candidate_id, estimator, target_transform) in enumerate(candidate_specs()):
        target = np.log1p(y_train) if target_transform == "log1p" else y_train
        estimator.fit(x_train, target)
        predicted = duration_predictions(estimator, target_transform, x_validation)
        scores = regression_metrics(y_validation.tolist(), predicted.tolist())
        trial = {
            "candidate_id": candidate_id,
            "target_transform": target_transform,
            "validation": scores,
            "parameters": estimator.get_params(),
        }
        trials.append(trial)
        print(f"{candidate_id}: MAE_s={scores['MAE']:.3f} RMSE_s={scores['RMSE']:.3f}", flush=True)
        rank = rank_trial(scores, order)
        if best_rank is None or rank < best_rank:
            best = (candidate_id, estimator, target_transform, predicted)
            best_rank = rank
    assert best is not None
    candidate_id, estimator, target_transform, selected_predictions = best
    model_id = f"porto_travel_time_{candidate_id}"
    model_checksum = _write_pickle(
        model_path,
        {
            "model_id": model_id,
            "estimator": estimator,
            "target_transform": target_transform,
            "feature_names": FEATURE_NAMES,
        },
    )
    model_version = f"tt063-v1-{model_checksum.removeprefix('sha256:')[:12]}"
    # The model file is trusted local output. Re-read it only to check serialization.
    if f"sha256:{hashlib.sha256(model_path.read_bytes()).hexdigest()}" != model_checksum:
        raise ValueError("Persisted model checksum changed before round-trip verification")
    with model_path.open("rb") as handle:
        restored = pickle.load(handle)
    roundtrip = duration_predictions(restored["estimator"], restored["target_transform"], x_validation[:10])
    if not np.allclose(roundtrip, selected_predictions[:10], rtol=0, atol=1e-9):
        raise ValueError("Persisted model does not reproduce validation predictions")
    feature_schema = [
        {
            "name": name,
            "type": "finite_float64",
            "unit": "deg" if name.endswith("_deg") else "km" if name.endswith("_km") else "1",
        }
        for name in FEATURE_NAMES
    ]
    manifest = {
        "schema_version": "1.0",
        "label": "ml_estimate",
        "model_id": model_id,
        "model_version": model_version,
        "format": MODEL_FORMAT,
        "file_relative_to_TT_DATA_DIR": f"porto/models/{model_path.name}",
        "checksum": model_checksum,
        "source_dataset_id": baseline_report["dataset_id"],
        "source_checksum": checksum,
        "source_licence": source_manifest["licence"],
        "model_software_licence": "BSD-3-Clause (scikit-learn 1.9.1)",
        "split_manifest": "data/manifests/porto_rq6_split.json",
        "fitted_on": "train only",
        "training_rows": len(training),
        "selection": "lowest overall validation MAE_s; RMSE_s then frozen candidate order for ties",
        "selected_candidate": candidate_id,
        "target_transform": target_transform,
        "feature_schema_version": "1.0",
        "feature_schema": feature_schema,
        "feature_derivation": "0.01-degree Porto cell centres; Haversine straight-line distance; UTC hour and weekday encoded as sine/cosine by ml/gps_travel_time/train.py:feature_row",
        "request_fields": ["origin_cell", "destination_cell", "departure_utc"],
        "supported_workspace": "porto",
        "supported_cell_prefix": "porto-g01",
        "supported_training_bounds": {
            name: {"min": float(x_train[:, index].min()), "max": float(x_train[:, index].max())}
            for index, name in enumerate(FEATURE_NAMES[:4])
        },
        "library_versions": {
            "scikit_learn": sklearn.__version__,
            "numpy": np.__version__,
            "python": platform.python_version(),
        },
        "hardware": platform.processor() or platform.machine(),
        "seed": SEED,
        "test_scored": False,
        "limitations": [
            "Only Porto taxi trips from the bounded 2013 subset are supported.",
            "Destination is a user-supplied cell at prediction time; training labels use completed trip endpoints.",
            "Taxi identity and road-network distance are unavailable; long trips and GPS errors may remain.",
            "Pickle is loaded only from a trusted local file after checksum verification; never accept uploaded model binaries.",
        ],
    }
    actual = y_validation.tolist()
    predicted = selected_predictions.tolist()
    baseline_artifact = json.loads(baseline_artifact_path.read_text(encoding="utf-8"))
    if (
        baseline_artifact["dataset_id"] != baseline_report["dataset_id"]
        or baseline_artifact["environment"]["input_checksum"] != checksum
    ):
        raise ValueError("Baseline artifact does not match this model validation dataset")
    evaluation = {
        "schema_version": "1.0",
        "label": "ml_estimate",
        "experiment": "RQ6",
        "dataset_id": baseline_report["dataset_id"],
        "split": "validation",
        "model_id": model_id,
        "baselines": _baseline_records(baseline_artifact),
        "metrics": _metric_records(actual, predicted, validation),
        "environment": {
            "workspace": "porto",
            "python_version": platform.python_version(),
            "scikit_learn_version": sklearn.__version__,
            "numpy_version": np.__version__,
            "seed": str(SEED),
            "feature_manifest": str(manifest_path).replace("\\", "/"),
            "split_manifest": "data/manifests/porto_rq6_split.json",
            "source_checksum": checksum,
            "model_checksum": model_checksum,
            "hardware": platform.processor() or platform.machine(),
        },
        "limitations": [
            "Candidate selected on overall validation MAE; these scores are not independent final test estimates.",
            "All candidates and baselines use the same complete validation trips; test remains unscored.",
            "Realised trip length appears only in retrospective metric groups, not model inputs.",
            "The distance-range baselines were added after review of the two original RQ6 baseline results.",
        ],
    }
    trials_report = {
        "schema_version": "1.0",
        "label": "ml_estimate",
        "experiment": "RQ6",
        "source_checksum": checksum,
        "train_rows": len(training),
        "validation_rows": len(validation),
        "test_scored": False,
        "selection_metric": "overall validation MAE_s",
        "selected_candidate": candidate_id,
        "trials": trials,
        "baseline_overall": {
            name: result["overall"] for name, result in baseline_report["validation_baselines"].items()
        },
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    trials_path.parent.mkdir(parents=True, exist_ok=True)
    trials_path.write_text(json.dumps(trials_report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    write_evaluation_artifact(evaluation_path, evaluation)
    print(f"selected={candidate_id} model_version={model_version}")
    print(f"model_checksum={model_checksum}")
    print(f"manifest={manifest_path} trials={trials_path} evaluation={evaluation_path}")
    return trials_report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--features", required=True, type=Path, help="TT-016 feature CSV outside the repo")
    parser.add_argument("--model", required=True, type=Path, help="Model pickle path under TT_DATA_DIR")
    parser.add_argument("--manifest", type=Path, default=Path("artifacts/gps_travel_time/tt063_model_manifest.json"))
    parser.add_argument("--trials", type=Path, default=Path("artifacts/gps_travel_time/tt063_trials.json"))
    parser.add_argument(
        "--evaluation", type=Path, default=Path("artifacts/gps_travel_time/evaluation_tt063_validation.json")
    )
    args = parser.parse_args()
    train(args.features, args.model, args.manifest, args.trials, args.evaluation)


if __name__ == "__main__":
    main()
