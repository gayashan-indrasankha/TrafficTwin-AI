"""Recorded sensor observations. Owner: Hesara (TT-044)."""

from fastapi import APIRouter

from backend.app.dependencies import SettingsDep
from backend.app.errors import ApiError
from backend.app.services.sensor_observations import SOURCES, grid_time, observations, utc_stamp
from ingestion.sensors.sources import SR87

router = APIRouter(tags=["sensors"])


@router.get("/observations")
def list_observations(
    settings: SettingsDep, workspace: str, location_id: str, metric: str, start_utc: str, end_utc: str
) -> dict:
    if workspace != "bay-area" or metric not in SOURCES:
        raise ApiError(422, "unsupported_domain", "Choose Bay Area speed or flow observations.")
    return {
        "observations": observations(settings, SOURCES[metric], location_id, grid_time(start_utc), grid_time(end_utc)),
    }


@router.get("/observations/options")
def observation_options() -> dict:
    return {
        "workspace": "bay-area",
        "stations": SR87,
        "sources": [
            {
                "metric": source.metric,
                "unit": source.unit,
                "source_id": source.name,
                "dataset_version": source.version,
                "start_utc": utc_stamp(source.start),
                "end_utc": utc_stamp(source.end),
            }
            for source in SOURCES.values()
        ],
    }
