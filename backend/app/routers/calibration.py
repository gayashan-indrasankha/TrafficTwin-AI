"""SUMO calibration results. Owner: Hesara (TT-044)."""

from fastapi import APIRouter

from backend.app.dependencies import SettingsDep
from backend.app.services.calibration_results import calibration_evidence, calibration_result

router = APIRouter(tags=["calibration"])


@router.get("/calibrations/{calibration_id}")
def get_calibration(calibration_id: str, settings: SettingsDep) -> dict:
    return calibration_result(settings, calibration_id)


@router.get("/calibrations/{calibration_id}/evidence")
def get_calibration_evidence(calibration_id: str, settings: SettingsDep) -> dict:
    return calibration_evidence(settings, calibration_id)
