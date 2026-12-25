"""Porto GPS aggregates and travel-time estimates. Owner: Pasindu (TT-065)."""

from fastapi import APIRouter

from backend.app.errors import not_built_yet

router = APIRouter(tags=["gps"])


@router.get("/gps/aggregates")
def list_gps_aggregates() -> None:
    raise not_built_yet("TT-065")


@router.post("/gps/predictions")
def predict_travel_time() -> None:
    raise not_built_yet("TT-065")
