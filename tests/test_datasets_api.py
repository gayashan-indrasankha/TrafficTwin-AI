"""Dataset list/detail use saved contract-valid manifests, not raw datasets."""

import json
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

from backend.app.main import create_app
from backend.app.services.contracts import CONTRACTS_DIR, contract_problems
from backend.app.settings import REPO_ROOT


def synthetic_manifest(dataset_id="synthetic-data"):
    document = json.loads((CONTRACTS_DIR / "fixtures/DatasetManifest.json").read_text(encoding="utf-8"))
    document["dataset_id"] = dataset_id
    return document


def save(path, document):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document), encoding="utf-8")


def test_missing_folder_returns_empty_list_and_detail_404(client):
    assert client.get("/api/v1/datasets").json() == []
    response = client.get("/api/v1/datasets/unknown")
    assert response.status_code == 404
    assert response.json() == {
        "error": {
            "code": "dataset_not_found",
            "message": "No valid manifest was found for this dataset.",
            "details": {},
        }
    }


def test_list_preserves_all_manifest_fields_and_detail_uses_id_not_filename(client, settings):
    first = synthetic_manifest("synthetic-bay")
    second = synthetic_manifest("synthetic-six-node")
    second["geography"] = "Synthetic six-node workspace"
    second["period"] = second["interval_s"] = None
    save(settings.manifests_dir / "a.json", first)
    save(settings.manifests_dir / "b.json", second)
    save(settings.artifacts_dir / "unrelated.json", synthetic_manifest("not-a-manifest-here"))
    response = client.get("/api/v1/datasets")
    assert response.status_code == 200
    assert response.json() == [first, second]
    for document in response.json():
        assert document["label"] == "synthetic"
        assert contract_problems("DatasetManifest", document) == []
        detail = client.get(f"/api/v1/datasets/{document['dataset_id']}")
        assert detail.status_code == 200 and detail.json() == document
    assert client.get("/api/v1/datasets/a").status_code == 404


def test_added_updated_and_removed_manifest_is_seen_without_restart(client, settings):
    path = settings.manifests_dir / "example.json"
    document = synthetic_manifest()
    save(path, document)
    assert client.get("/api/v1/datasets/synthetic-data").json() == document
    document["limitations"].append("Updated synthetic fixture")
    save(path, document)
    assert client.get("/api/v1/datasets").json() == [document]
    assert client.get("/api/v1/datasets/synthetic-data").json() == document
    path.unlink()
    assert client.get("/api/v1/datasets").json() == []
    assert client.get("/api/v1/datasets/synthetic-data").status_code == 404


@pytest.mark.parametrize(
    "bad", ["{", "[]", '{"checksum":NaN}', '{"checksum":Infinity}', '{"dataset_id":"bad"}', b"\xff"]
)
def test_invalid_manifests_are_logged_without_hiding_valid_ones(client, settings, caplog, bad):
    document = synthetic_manifest()
    save(settings.manifests_dir / "good.json", document)
    path = settings.manifests_dir / "bad.json"
    path.write_bytes(bad if isinstance(bad, bytes) else bad.encode())
    response = client.get("/api/v1/datasets")
    assert response.status_code == 200 and response.json() == [document]
    assert client.get("/api/v1/datasets/synthetic-data").json() == document
    assert client.get("/api/v1/datasets/bad").status_code == 404
    assert "bad.json" in caplog.text
    assert str(settings.manifests_dir) not in response.text


def test_ids_are_literal_values_not_file_paths(client, settings):
    document = synthetic_manifest("synthetic/folder data")
    save(settings.manifests_dir / "example.json", document)
    response = client.get("/api/v1/datasets/" + quote(document["dataset_id"], safe=""))
    assert response.status_code == 200 and response.json() == document
    # Even a valid manifest outside the configured folder cannot be selected by path.
    save(settings.manifests_dir.parent / "outside.json", synthetic_manifest("outside"))
    response = client.get("/api/v1/datasets/..%2Foutside.json")
    assert response.status_code == 404
    assert "outside.json" not in response.text


def test_duplicate_ids_are_listed_but_detail_refuses_ambiguous_metadata(client, settings):
    first, second = synthetic_manifest(), synthetic_manifest()
    second["checksum"] = "different-synthetic-version"
    save(settings.manifests_dir / "a.json", first)
    save(settings.manifests_dir / "b.json", second)
    assert client.get("/api/v1/datasets").json() == [first, second]
    response = client.get("/api/v1/datasets/synthetic-data")
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "dataset_manifest_conflict"
    assert str(settings.manifests_dir) not in response.text


def test_all_committed_manifests_are_listed_and_retrievable_without_raw_data(settings, caplog):
    settings.manifests_dir = REPO_ROOT / "data/manifests"
    assert settings.data_dir is None
    expected = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(settings.manifests_dir.glob("*.json"))]
    assert expected and all(contract_problems("DatasetManifest", row) == [] for row in expected)
    assert len({row["dataset_id"] for row in expected}) == len(expected)
    with TestClient(create_app(settings)) as api:
        response = api.get("/api/v1/datasets")
        assert response.status_code == 200 and response.json() == expected
        for document in expected:
            detail = api.get("/api/v1/datasets/" + quote(document["dataset_id"], safe=""))
            assert detail.status_code == 200 and detail.json() == document
    assert caplog.text == ""


def test_only_approved_synthetic_fixture_is_served_with_its_label(client, settings):
    document = json.loads((REPO_ROOT / "data/manifests/pems_bay_corridor_synthetic.json").read_text(encoding="utf-8"))
    save(settings.manifests_dir / "synthetic.json", document)
    response = client.get(f"/api/v1/datasets/{document['dataset_id']}/sample")
    assert response.status_code == 200
    assert response.headers["x-data-label"] == "synthetic"
    assert response.headers["content-type"].startswith("text/csv")
    assert response.content == (REPO_ROOT / "data/fixtures/pems_bay_corridor_synthetic.csv").read_bytes()


@pytest.mark.parametrize(
    "dataset_id,label", [("synthetic-data", "synthetic"), ("pems-bay-corridor-synthetic-v1", "observed")]
)
def test_sample_allowlist_and_label_guard_before_reading_files(client, settings, monkeypatch, dataset_id, label):
    from pathlib import Path

    document = synthetic_manifest(dataset_id)
    document["label"] = label
    save(settings.manifests_dir / "example.json", document)

    def forbidden_read(*args, **kwargs):
        raise AssertionError("Unapproved sample file access")

    monkeypatch.setattr(Path, "read_bytes", forbidden_read)
    response = client.get(f"/api/v1/datasets/{dataset_id}/sample")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "dataset_sample_unavailable"


def test_mismatched_fixture_checksum_is_refused(client, settings):
    document = synthetic_manifest("pems-bay-corridor-synthetic-v1")
    save(settings.manifests_dir / "example.json", document)
    response = client.get("/api/v1/datasets/pems-bay-corridor-synthetic-v1/sample")
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "dataset_sample_invalid"
