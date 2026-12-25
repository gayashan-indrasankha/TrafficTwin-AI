"""Recorded sensor observations. Owner: Hesara (TT-044)."""

from fastapi import APIRouter

from backend.app.errors import not_built_yet

router = APIRouter(tags=["sensors"])


@router.get("/observations")
def list_observations() -> None:
    raise not_built_yet("TT-044")
