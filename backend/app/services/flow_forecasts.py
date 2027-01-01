"""Replay the frozen TT-042 flow models from available history only."""

import hashlib
import json
import pickle
from datetime import datetime

import numpy as np
import sklearn

from backend.app.errors import ApiError
from backend.app.services.contracts import contract_problems
from backend.app.services.sensor_observations import grid_time, observations, utc_stamp
from ingestion.sensors.grid import STEP
from ingestion.sensors.sources import FLOW, PACIFIC, SR87
from ml.forecast_speed.features import LOOKBACK_STEPS, history_features

HORIZONS = (15, 30, 60)


def replay_window(settings):
    try:
        manifest = json.loads((settings.manifests_dir / "largest.json").read_text(encoding="utf-8"))
        start, end = map(datetime.fromisoformat, manifest["splits"]["test"].split("/"))
        if manifest["dataset_id"] != FLOW.version or not FLOW.start <= start < end <= FLOW.end:
            raise ValueError("Wrong replay window")
        return manifest, start, end
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise ApiError(503, "flow_data_unavailable", "LargeST flow replay metadata is unavailable.") from exc


def flow_options(settings):
    manifest, start, end = replay_window(settings)
    return {
        "source_id": FLOW.name,
        "workspace": "bay-area",
        "label": "forecast_replay",
        "test_start_utc": utc_stamp(start),
        "test_end_utc_exclusive": utc_stamp(end),
        "interval_s": 300,
        "sensors": [{"location_id": station} for station in SR87],
        "source_url": manifest["source_url"],
        "licence": manifest["licence"],
        "dataset_id": manifest["dataset_id"],
    }


def origin_features(history, station_index, target):
    """TT-042 feature order, with the same Pacific target calendar and no target reading."""
    arrays, eligible = history_features(history)
    if not eligible[-1]:
        raise ApiError(422, "history_unavailable", "This origin needs a complete hour of flow readings.")
    local = target.astimezone(PACIFIC)
    return np.array(
        [[*(array[-1] for array in arrays), station_index, local.hour * 12 + local.minute // 5,
          local.weekday(), local.weekday() >= 5]],
        dtype=np.float32,
    )


def predict(settings, history, station_index, origin):
    try:
        artifact = settings.artifacts_dir / "forecast_flow"
        freeze = json.loads((artifact / "freeze.json").read_text(encoding="utf-8"))
        raw = (artifact / "selection.json").read_text(encoding="utf-8")
        if hashlib.sha256(raw.encode()).hexdigest() != freeze["files"]["artifacts/forecast_flow/selection.json"]:
            raise ValueError("Selection changed after freeze")
        selection = json.loads(raw)
        if selection["sklearn"] != sklearn.__version__ or selection["stations"] != list(SR87):
            raise ValueError("Incompatible frozen models")
        values = []
        for horizon in HORIZONS:
            inputs = origin_features(history, station_index, origin + horizon // 5 * STEP)
            path = (settings.data_dir / "forecast_flow" / "tt042" / f"flow_{horizon}.pkl").resolve()
            if not path.is_relative_to(settings.data_dir):
                raise ValueError("Model must stay in the data directory")
            payload = path.read_bytes()
            if hashlib.sha256(payload).hexdigest() != selection["horizons"][str(horizon)]["sha256"]:
                raise ValueError("Model failed checksum verification")
            model = pickle.loads(payload)
            values.append(float(model.predict(inputs)[0]))
        if any(not np.isfinite(value) or value < 0 for value in values):
            raise ValueError("Invalid flow prediction")
        return values
    except (OSError, ValueError, KeyError, TypeError, pickle.UnpicklingError, EOFError, AttributeError) as exc:
        raise ApiError(503, "flow_data_unavailable", "Frozen flow models are unavailable or incompatible.") from exc


def forecast_flow(body, settings):
    origin = grid_time(body["origin_utc"])
    station = body["location_id"]
    if body["source_id"] != FLOW.name or station not in SR87:
        raise ApiError(422, "unsupported_domain", "Choose a supported LargeST sensor.")
    manifest, start, end = replay_window(settings)
    if not start <= origin < end:
        raise ApiError(422, "unsupported_domain", "Choose an origin inside the LargeST replay period.")
    rows = observations(settings, FLOW, station, origin - LOOKBACK_STEPS * STEP, origin + STEP)
    history = np.asarray([row["value"] for row in rows], dtype=float)
    result = {
        **body,
        "model_id": "rq5-direct-v1",
        "model_version": "tt042-frozen-v1",
        "unit": FLOW.unit,
        "period": manifest["period"],
        "values": predict(settings, history, SR87.index(station), origin),
        "history": [{"timestamp_utc": row["timestamp_utc"], "value": row["value"]} for row in rows],
    }
    if contract_problems("ForecastResult", result):
        raise ApiError(503, "flow_data_unavailable", "The flow forecast result could not be verified.")
    return result
