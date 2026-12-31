"""TT-035: replay frozen speed models with origin-time features only."""

import json
from datetime import UTC, datetime

import numpy as np

from backend.app.errors import ApiError
from backend.app.services.contracts import contract_problems
from backend.app.settings import REPO_ROOT
from ingestion.sensors.grid import STEP
from ingestion.sensors.sources import SPEED
from ml.forecast_speed.eda import read_training
from ml.forecast_speed.features import FEATURE_NAMES, LOOKBACK_STEPS, build_features
from ml.forecast_speed.package import load_model
from ml.forecast_speed.validation import checksum


def speed_forecast_options(settings):
    """Expose configured replay bounds and static map metadata, never predictions."""
    scheme = settings.speed_forecast_scheme
    try:
        dataset = json.loads((settings.manifests_dir / "pems-bay-corridor.json").read_text(encoding="utf-8"))
        model = json.loads(
            (settings.artifacts_dir / "forecast_speed" / scheme / "tt033/model_manifest.json").read_text(
                encoding="utf-8"
            )
        )
        stations = json.loads((REPO_ROOT / "data/fixtures/pems_bay_corridor_stations.json").read_text(encoding="utf-8"))
        if model["scheme"] != scheme or model["dataset_id"] != dataset["dataset_id"]:
            raise ValueError("Incompatible model metadata")
        start, end = map(datetime.fromisoformat, dataset["splits"][f"{scheme}.test"].split("/"))
        if any(t.tzinfo != UTC or t.second or t.microsecond or t.minute % 5 for t in (start, end)) or end <= start:
            raise ValueError("Invalid test window")
        sensors = [s for s in stations["stations"] if s["location_id"] in model["supported_sensors"]]
        if {s["location_id"] for s in sensors} != set(model["supported_sensors"]):
            raise ValueError("Missing station coordinates")
        return {
            "source_id": SPEED.name,
            "workspace": "bay-area",
            "label": "forecast_replay",
            "scheme": scheme,
            "test_start_utc": start.isoformat().replace("+00:00", "Z"),
            "test_end_utc_exclusive": end.isoformat().replace("+00:00", "Z"),
            "interval_s": 300,
            "sensors": sensors,
            "source_url": dataset["source_url"],
            "licence": dataset["licence"],
            "dataset_id": dataset["dataset_id"],
        }
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise ApiError(503, "speed_data_unavailable", "Speed replay options are unavailable.") from exc


def forecast_speed(body, settings):
    """Return three independently selected direct predictions; never fit or score."""
    if body["source_id"] != SPEED.name:
        raise ApiError(422, "unsupported_domain", "Choose the PEMS-BAY speed source.")
    origin = datetime.fromisoformat(body["origin_utc"])
    if origin.second or origin.microsecond or origin.minute % 5:
        raise ApiError(400, "invalid_origin", "Choose an origin on the five-minute UTC grid.")
    if settings.data_dir is None:
        raise ApiError(503, "speed_data_unavailable", "Speed replay data and models are unavailable.")
    scheme = settings.speed_forecast_scheme
    try:
        manifest = json.loads(
            (settings.artifacts_dir / "forecast_speed" / scheme / "tt033/model_manifest.json").read_text(
                encoding="utf-8"
            )
        )
        dataset = json.loads((settings.manifests_dir / "pems-bay-corridor.json").read_text(encoding="utf-8"))
        if manifest["scheme"] != scheme or manifest["dataset_id"] != dataset["dataset_id"]:
            raise ValueError("Incompatible dataset or scheme")
        window = dataset["splits"][f"{scheme}.test"]
        start, end = map(datetime.fromisoformat, window.split("/"))
        if any(t.tzinfo != UTC or t.second or t.microsecond or t.minute % 5 for t in (start, end)) or end <= start:
            raise ValueError("Invalid test window")
        if not start <= origin < end:
            raise ApiError(
                422,
                "unsupported_domain",
                "Forecast origin must be inside the selected split's test period (end exclusive).",
                {"split": f"{scheme}.test", "test_window_utc": window},
            )
        sensor = body["location_id"]
        if sensor not in manifest["supported_sensors"]:
            raise ApiError(422, "unsupported_domain", "Choose a sensor supported by the speed models.")
        path = (settings.data_dir / "forecast_speed/pems-bay-corridor-step1.parquet").resolve()
        if not path.is_relative_to(settings.data_dir) or checksum(path) != dataset["checksum"]:
            raise ValueError("Prepared data failed integrity verification")
        # read_training is the shared Observation/grid validator; its window is
        # supplied explicitly here and includes no observations after the origin.
        times, speeds = read_training(path, origin - LOOKBACK_STEPS * STEP, origin + STEP)
        features = build_features(times, speeds, scheme=scheme, label="observed")
        index = (len(times) - 1) * len(manifest["supported_sensors"]) + manifest["supported_sensors"].index(sensor)
        if not features["feature_eligible"][index].as_py():
            raise ApiError(
                422, "history_unavailable", "Complete past speed readings are required; missing values stay missing."
            )
        X = np.array([[features[name][index].as_py() for name in FEATURE_NAMES]])
        values, ids = [], []
        for horizon in (15, 30, 60):
            model_id = manifest["primary_models"][str(horizon)]
            entry = next(item for item in manifest["models"] if item["model_id"] == model_id)
            if entry["horizon_min"] != horizon:
                raise ValueError("Model horizon mismatch")
            model = load_model(settings.data_dir, manifest, model_id, sensor=sensor)
            value = float(model.predict(X)[0])
            if not np.isfinite(value) or value < 0:
                raise ValueError("Invalid model prediction")
            values.append(value)
            ids.append(model_id)
    except ApiError:
        raise
    except (OSError, ValueError, KeyError, TypeError, StopIteration) as exc:
        raise ApiError(503, "speed_data_unavailable", "Speed replay data or models failed verification.") from exc
    history = speeds[:, manifest["supported_sensors"].index(sensor)]
    result = {
        **body,
        "model_id": "+".join(ids),
        "model_version": manifest["model_version"],
        "unit": "km/h",
        "period": dataset["period"],
        "values": values,
        "history": [
            {
                "timestamp_utc": time.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "value": float(value) if np.isfinite(value) else None,
            }
            for time, value in zip(times, history, strict=True)
        ],
    }
    if contract_problems("ForecastResult", result):
        raise ApiError(503, "speed_data_unavailable", "Speed replay result failed contract verification.")
    return result
