"""Evaluation results and dataset manifests. Owner: Yasith (TT-036 and TT-092). ArtifactsDep reads both."""

from fastapi import APIRouter

from backend.app.errors import not_built_yet

router = APIRouter(tags=["evaluation"])


@router.get("/evaluations")
def list_evaluations() -> None:
    raise not_built_yet("TT-036")


@router.get("/datasets")
def list_datasets() -> None:
    raise not_built_yet("TT-092")
