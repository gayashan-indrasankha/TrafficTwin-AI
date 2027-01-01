"""Evaluation results and dataset manifests. Owner: Yasith (TT-036 and TT-092). ArtifactsDep reads both."""

import hashlib
from typing import Any

from fastapi import APIRouter
from fastapi.responses import Response

from backend.app.dependencies import ArtifactsDep
from backend.app.errors import ApiError
from backend.app.settings import REPO_ROOT

router = APIRouter(tags=["evaluation"])


@router.get("/evaluations")
def list_evaluations(artifacts: ArtifactsDep) -> list[dict[str, Any]]:
    """Read saved, contract-valid results; never train or evaluate models here."""
    return artifacts.evaluations()


@router.get("/datasets")
def list_datasets(artifacts: ArtifactsDep) -> list[dict[str, Any]]:
    """Return saved manifests without reading raw datasets."""
    return artifacts.dataset_manifests()


@router.get("/datasets/{dataset_id}/sample", response_class=Response)
def get_dataset_sample(dataset_id: str, artifacts: ArtifactsDep) -> Response:
    """Only the existing licensed synthetic fixture; never arbitrary dataset files."""
    manifest = get_dataset(dataset_id, artifacts)
    if dataset_id != "pems-bay-corridor-synthetic-v1" or manifest["label"] != "synthetic":
        raise ApiError(404, "dataset_sample_unavailable", "No permitted sample is available for this dataset.")
    path = REPO_ROOT / "data/fixtures/pems_bay_corridor_synthetic.csv"
    try:
        data = path.read_bytes()
    except OSError:
        raise ApiError(404, "dataset_sample_unavailable", "The permitted fixture is unavailable.") from None
    if len(data) > 64_000 or "sha256:" + hashlib.sha256(data).hexdigest() != manifest["checksum"]:
        raise ApiError(500, "dataset_sample_invalid", "The permitted fixture does not match its manifest.")
    return Response(data, media_type="text/csv", headers={"X-Data-Label": "synthetic"})


@router.get("/datasets/{dataset_id:path}")
def get_dataset(dataset_id: str, artifacts: ArtifactsDep) -> dict[str, Any]:
    """Resolve an ID from validated manifests, never from a user-supplied file path."""
    matches = [manifest for manifest in artifacts.dataset_manifests() if manifest["dataset_id"] == dataset_id]
    if not matches:
        raise ApiError(404, "dataset_not_found", "No valid manifest was found for this dataset.")
    if len(matches) > 1:
        raise ApiError(500, "dataset_manifest_conflict", "More than one manifest uses this dataset ID.")
    return matches[0]
