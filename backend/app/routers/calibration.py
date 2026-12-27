"""SUMO calibration results. Owner: Hesara (TT-044)."""

from fastapi import APIRouter

from backend.app.errors import not_built_yet

router = APIRouter(tags=["calibration"])


@router.get("/calibrations/{calibration_id}")
def get_calibration(calibration_id: str) -> None:
    raise not_built_yet("TT-044")
