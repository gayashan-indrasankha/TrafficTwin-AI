"""GET /health: is the API running, and which versions does it use? Owner: Gayashan."""

import platform
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from backend.app.version import API_VERSION

router = APIRouter(tags=["health"])


class Health(BaseModel):
    status: Literal["ok"] = "ok"
    api_version: str = API_VERSION
    python_version: str = platform.python_version()


@router.get("/health")
def get_health() -> Health:
    return Health()
