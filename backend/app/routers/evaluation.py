"""Evaluation results and dataset manifests. Owner: Yasith (TT-036 and TT-092). ArtifactsDep reads both."""

from typing import Any

from fastapi import APIRouter

from backend.app.dependencies import ArtifactsDep
from backend.app.errors import not_built_yet

router = APIRouter(tags=["evaluation"])


@router.get("/evaluations")
def list_evaluations(artifacts: ArtifactsDep) -> list[dict[str, Any]]:
    """Read saved, contract-valid results; never train or evaluate models here."""
    return artifacts.evaluations()


@router.get("/datasets")
def list_datasets() -> None:
    raise not_built_yet("TT-092")
