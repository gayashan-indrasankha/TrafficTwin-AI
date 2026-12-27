"""Porto aggregate speeds and frozen travel-time predictions (TT-065)."""

import hashlib
import json
import pickle
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
from fastapi import APIRouter, Query
from pydantic import BaseModel, ConfigDict

from backend.app.dependencies import SettingsDep
from backend.app.errors import ApiError
from ml.gps_travel_time.baselines import Trip, _cell_centre, start_distance_km
from ml.gps_travel_time.train import FEATURE_NAMES, duration_predictions, feature_row

router = APIRouter(tags=["gps"])
ROOT = Path(__file__).resolve().parents[3]
MODEL_MANIFEST = ROOT / "artifacts/gps_travel_time/tt063_model_manifest.json"
SUPPORT_MANIFEST = ROOT / "artifacts/gps_travel_time/tt065_supported_cells.json"
AGGREGATES_MANIFEST = ROOT / "data/manifests/porto_hourly_aggregates.json"
AGGREGATES_FILE = "porto/porto_2013_07_08_aggregates.jsonl"


class PredictionInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    origin_cell: str
    destination_cell: str
    departure_utc: datetime


def _supported() -> set[str]:
    return set(json.loads(SUPPORT_MANIFEST.read_text(encoding="utf-8"))["supported_cells"])


def _hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return f"sha256:{digest.hexdigest()}"


@router.get("/gps/aggregates")
def list_gps_aggregates(settings: SettingsDep, hour_utc: str = Query(...)) -> dict:
    try:
        hour = datetime.fromisoformat(hour_utc)
    except ValueError as exc:
        raise ApiError(400, "invalid_hour", "Enter a UTC hour in ISO 8601 format.") from exc
    if not hour_utc.endswith("Z") or hour.tzinfo != UTC or hour.minute or hour.second or hour.microsecond:
        raise ApiError(400, "invalid_hour", "Enter a UTC hour in ISO 8601 format.")
    if settings.data_dir is None:
        raise ApiError(503, "gps_data_unavailable", "Porto GPS data is unavailable.")
    path = settings.data_dir / AGGREGATES_FILE
    if not path.is_file():
        raise ApiError(503, "gps_data_unavailable", "Porto GPS data is unavailable.")
    manifest = json.loads(AGGREGATES_MANIFEST.read_text(encoding="utf-8"))
    if _hash(path) != manifest["checksum"]:
        raise ApiError(503, "gps_data_unavailable", "Porto GPS data failed integrity verification.")
    cells = _supported()
    rows = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            item = json.loads(line)
            if datetime.fromisoformat(item["timestamp_utc"]) == hour and item["cell_id"] in cells:
                rows.append(item)
    return {"label": "observed", "workspace": "porto", "hour_utc": hour_utc, "aggregates": rows}


@router.post("/gps/predictions")
def predict_travel_time(request: PredictionInput, settings: SettingsDep) -> dict:
    if request.departure_utc.tzinfo is None or request.departure_utc.utcoffset().total_seconds() != 0:
        raise ApiError(400, "invalid_departure", "Departure must be a UTC timestamp.")
    if not datetime(2013, 7, 1, tzinfo=UTC) <= request.departure_utc < datetime(2013, 9, 1, tzinfo=UTC):
        raise ApiError(422, "unsupported_domain", "Departure is outside the supported Porto period.")
    if request.origin_cell not in _supported() or request.destination_cell not in _supported():
        raise ApiError(422, "unsupported_domain", "Choose origin and destination cells supported by Porto training data.")
    try:
        _cell_centre(request.origin_cell)
        _cell_centre(request.destination_cell)
    except ValueError as exc:
        raise ApiError(400, "invalid_cell", "Enter valid Porto grid cells.") from exc
    if settings.data_dir is None:
        raise ApiError(503, "gps_model_unavailable", "Porto travel-time model is unavailable.")
    manifest = json.loads(MODEL_MANIFEST.read_text(encoding="utf-8"))
    model = settings.data_dir / manifest["file_relative_to_TT_DATA_DIR"]
    if not model.is_file() or _hash(model) != manifest["checksum"]:
        raise ApiError(503, "gps_model_unavailable", "Porto travel-time model failed integrity verification.")
    with model.open("rb") as handle:
        payload = pickle.load(handle)  # Trusted, checksum-verified local TT-063 artifact only.
    if payload["model_id"] != manifest["model_id"] or tuple(payload["feature_names"]) != FEATURE_NAMES:
        raise ApiError(503, "gps_model_unavailable", "Porto travel-time model is incompatible.")
    departure = request.departure_utc.astimezone(UTC)
    trip = Trip("request", departure, departure.hour, 1, 0, start_distance_km(request.origin_cell, request.destination_cell), request.origin_cell, request.destination_cell)
    estimate = float(duration_predictions(payload["estimator"], payload["target_transform"], np.asarray([feature_row(trip)], dtype=np.float64))[0])
    return {
        "schema_version": "1.0", "label": "ml_estimate", "workspace": "porto",
        "model_id": manifest["model_id"], "model_version": manifest["model_version"],
        "inputs": {"origin_cell": request.origin_cell, "destination_cell": request.destination_cell, "departure_utc": departure.isoformat().replace("+00:00", "Z")},
        "travel_time_s": estimate, "in_supported_domain": True,
    }
