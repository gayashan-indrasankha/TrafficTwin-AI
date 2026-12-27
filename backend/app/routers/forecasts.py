"""Speed and flow forecasts. Owners: Yasith (speed, TT-035) and Hesara (flow, TT-044)."""

from fastapi import APIRouter

from backend.app.errors import not_built_yet

router = APIRouter(tags=["forecasts"])


@router.post("/forecasts")
def create_forecast() -> None:
    raise not_built_yet("TT-035 and TT-044")
