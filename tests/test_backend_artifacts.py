"""The artifact reader returns only files that match their contract, and says what is wrong with the others."""

import json

import pytest

from backend.app.services.artifacts import ArtifactStore
from backend.app.services.contracts import CONTRACTS_DIR, contract_problems
from backend.app.settings import REPO_ROOT


def example(name):
    return json.loads((CONTRACTS_DIR / "fixtures" / f"{name}.json").read_text(encoding="utf-8"))


@pytest.fixture
def store(tmp_path):
    (tmp_path / "manifests").mkdir()
    (tmp_path / "artifacts" / "surrogate").mkdir(parents=True)
    return ArtifactStore(tmp_path / "manifests", tmp_path / "artifacts")


def test_valid_files_are_returned_unchanged(store, tmp_path):
    (tmp_path / "manifests" / "example.json").write_text(json.dumps(example("DatasetManifest")), encoding="utf-8")
    result = tmp_path / "artifacts" / "surrogate" / "evaluation_v1.json"
    result.write_text(json.dumps(example("EvaluationArtifact")), encoding="utf-8")
    (tmp_path / "artifacts" / "surrogate" / "manifest.json").write_text("{}", encoding="utf-8")  # not an evaluation
    assert store.dataset_manifests() == [example("DatasetManifest")]
    assert store.evaluations() == [example("EvaluationArtifact")]


def test_missing_folders_mean_no_results_yet(tmp_path):
    store = ArtifactStore(tmp_path / "none", tmp_path / "none")
    assert store.dataset_manifests() == store.evaluations() == []


def without_label(document):
    return json.dumps({key: value for key, value in document.items() if key != "label"})


def with_nan(document):
    document["metrics"][0]["value"] = float("nan")
    return json.dumps(document)


@pytest.mark.parametrize("damage", [without_label, with_nan, lambda document: json.dumps(document)[:-5]])
def test_a_bad_file_is_logged_and_does_not_hide_the_good_one(store, tmp_path, caplog, damage):
    folder = tmp_path / "artifacts" / "surrogate"
    (folder / "evaluation_bad.json").write_text(damage(example("EvaluationArtifact")), encoding="utf-8")
    (folder / "evaluation_good.json").write_text(json.dumps(example("EvaluationArtifact")), encoding="utf-8")
    assert store.evaluations() == [example("EvaluationArtifact")]
    assert "evaluation_bad.json" in caplog.text


def test_contract_problems_name_the_wrong_field():
    document = example("EvaluationArtifact")
    document["metrics"][0]["value"] = "low"
    problems = contract_problems("EvaluationArtifact", document)
    assert len(problems) == 1
    assert problems[0].startswith("metrics.0.value: ")


def test_every_committed_manifest_and_evaluation_is_readable(caplog):
    store = ArtifactStore(REPO_ROOT / "data" / "manifests", REPO_ROOT / "artifacts")
    manifests = store.dataset_manifests()
    store.evaluations()
    assert caplog.text == ""
    assert len(manifests) == len(list((REPO_ROOT / "data" / "manifests").glob("*.json"))) > 0
