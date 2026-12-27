"""Vehicle counting on approved clips. Owner: Gayashan (TT-054)."""

from fastapi import APIRouter

from backend.app.errors import not_built_yet

router = APIRouter(tags=["video"])


@router.post("/video/analyses")
def start_video_analysis() -> None:
    raise not_built_yet("TT-054")


@router.get("/video/analyses")
def list_video_analyses() -> None:
    raise not_built_yet("TT-054")
