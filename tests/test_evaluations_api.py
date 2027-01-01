"""Saved evaluation discovery through the API; no model inference or raw data."""

import json

import pytest
from fastapi.testclient import TestClient

from backend.app.main import create_app
from backend.app.services.contracts import CONTRACTS_DIR, contract_problems
from backend.app.settings import REPO_ROOT


def synthetic_artifact(experiment="RQ2"):
    document = json.loads((CONTRACTS_DIR / "fixtures/EvaluationArtifact.json").read_text(encoding="utf-8"))
    document["experiment"] = experiment
    document["dataset_id"] = f"synthetic-{experiment}"
    document["model_id"] = f"synthetic-{experiment}-model"
    document["metrics"].append(
        {
            "target": "flow",
            "metric": "MAE",
            "value": 2,
            "unit": "vehicles/interval",
            "group": "sensor:example",
            "horizon_min": 30,
        }
    )
    return document


def save(path, document):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document), encoding="utf-8")


def test_empty_evaluations_do_not_fabricate_results(client):
    response = client.get("/api/v1/evaluations")
    assert response.status_code == 200
    assert response.json() == []


def test_all_experiments_nested_splits_and_groups_are_returned_unchanged(client, settings):
    documents = [synthetic_artifact(rq) for rq in ("RQ1", "RQ2", "RQ3", "RQ5", "RQ6")]
    for document in documents:
        save(settings.artifacts_dir / document["experiment"] / "split/run/evaluation_test.json", document)
    # The same model can have another split: neither record may be collapsed.
    other = synthetic_artifact()
    other["split"] = "test-other-scheme"
    save(settings.artifacts_dir / "RQ2/split/run/evaluation_other.json", other)
    save(settings.artifacts_dir / "selection.json", synthetic_artifact())
    save(settings.manifests_dir / "evaluation_outside.json", synthetic_artifact())
    response = client.get("/api/v1/evaluations")
    assert response.status_code == 200
    assert response.json() == [documents[0], other, *documents[1:]]
    assert all(contract_problems("EvaluationArtifact", row) == [] for row in response.json())
    assert all(row["label"] == "synthetic" for row in response.json())


def test_each_request_reads_new_and_updated_results(client, settings):
    path = settings.artifacts_dir / "flow/evaluation_test.json"
    assert client.get("/api/v1/evaluations").json() == []
    document = synthetic_artifact("RQ5")
    save(path, document)
    assert client.get("/api/v1/evaluations").json() == [document]
    document["limitations"].append("Updated synthetic fixture")
    save(path, document)
    assert client.get("/api/v1/evaluations").json() == [document]


@pytest.mark.parametrize("bad", ["{", "[]", '{"metrics": NaN}', '{"metrics": Infinity}', '{"label": "live"}', b"\xff"])
def test_invalid_file_is_logged_without_hiding_valid_results(client, settings, caplog, bad):
    folder = settings.artifacts_dir / "nested"
    document = synthetic_artifact()
    save(folder / "evaluation_good.json", document)
    (folder / "evaluation_bad.json").write_bytes(bad if isinstance(bad, bytes) else bad.encode())
    response = client.get("/api/v1/evaluations")
    assert response.status_code == 200
    assert response.json() == [document]
    assert "evaluation_bad.json" in caplog.text
    assert str(folder) not in response.text


def test_committed_synthetic_fixture_is_contract_valid_and_served_unchanged(client, settings):
    document = json.loads((REPO_ROOT / "data/fixtures/evaluation_tt036.json").read_text(encoding="utf-8"))
    assert document["label"] == "synthetic"
    assert contract_problems("EvaluationArtifact", document) == []
    save(settings.artifacts_dir / "synthetic/nested/evaluation_fixture.json", document)
    assert client.get("/api/v1/evaluations").json() == [document]


def test_every_existing_artifact_is_served_unchanged_without_model_access(settings, caplog):
    settings.artifacts_dir = REPO_ROOT / "artifacts"
    # Settings from the shared fixture has no raw-data directory; only saved JSON is needed.
    assert settings.data_dir is None
    paths = sorted(settings.artifacts_dir.rglob("evaluation*.json"))
    expected = [json.loads(path.read_text(encoding="utf-8")) for path in paths]
    assert expected and all(contract_problems("EvaluationArtifact", row) == [] for row in expected)
    with TestClient(create_app(settings)) as api:
        response = api.get("/api/v1/evaluations")
    assert response.status_code == 200
    assert response.json() == expected
    assert {row["experiment"] for row in expected} == {"RQ1", "RQ2", "RQ3", "RQ5", "RQ6"}
    assert caplog.text == ""
