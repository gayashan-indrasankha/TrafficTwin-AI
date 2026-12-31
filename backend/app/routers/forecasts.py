"""Speed and flow forecasts. Owners: Yasith (speed, TT-035) and Hesara (flow, TT-044)."""

from fastapi import APIRouter

from backend.app.dependencies import SettingsDep
from backend.app.errors import ApiError, not_built_yet
from backend.app.services.contracts import contract_problems
from backend.app.services.speed_forecasts import forecast_speed, speed_forecast_options

router = APIRouter(tags=["forecasts"])


@router.get("/forecasts/options")
def forecast_options(settings: SettingsDep) -> dict:
    return speed_forecast_options(settings)


@router.post("/forecasts")
def create_forecast(settings: SettingsDep, body: dict) -> dict:
    if contract_problems("ForecastRequest", body):
        raise ApiError(400, "invalid_input", "Request must match ForecastRequest.")
    if body["metric"] == "flow":
        raise not_built_yet("TT-044")
    return forecast_speed(body, settings)
