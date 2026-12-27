"""Reads dataset manifests and evaluation results from disk. The API never trains models or changes these files."""

import json
import logging
from collections.abc import Iterable
from pathlib import Path
from typing import Any, NoReturn

from backend.app.services.contracts import contract_problems

logger = logging.getLogger(__name__)


def _reject_constant(value: str) -> NoReturn:
    raise ValueError(f"{value} is not valid JSON")


class ArtifactStore:
    """Files are read on every call, so a new result appears without restarting the server.

    - Dataset manifests: data/manifests/*.json
    - Evaluation results: artifacts/<module>/evaluation*.json
    """

    def __init__(self, manifests_dir: Path, artifacts_dir: Path) -> None:
        self._manifests_dir = manifests_dir
        self._artifacts_dir = artifacts_dir

    def dataset_manifests(self) -> list[dict[str, Any]]:
        return self._read_valid("DatasetManifest", self._manifests_dir.glob("*.json"))

    def evaluations(self) -> list[dict[str, Any]]:
        return self._read_valid("EvaluationArtifact", self._artifacts_dir.glob("**/evaluation*.json"))

    def _read_valid(self, contract: str, paths: Iterable[Path]) -> list[dict[str, Any]]:
        """Leave out a file that breaks its contract and log why, so one bad file cannot stop the whole page."""
        documents = []
        for path in sorted(paths):
            try:
                # Python accepts NaN and Infinity in JSON, but browsers do not.
                document = json.loads(path.read_text(encoding="utf-8"), parse_constant=_reject_constant)
            except (OSError, ValueError) as error:
                logger.error("Cannot read %s: %s", path, error)
                continue
            if problems := contract_problems(contract, document):
                logger.error("%s does not match %s: %s", path, contract, "; ".join(problems))
                continue
            documents.append(document)
        return documents
