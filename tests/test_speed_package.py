"""Synthetic model packaging and frozen metric export; no experimental claims."""

import errno
import hashlib
import json
import shutil
from copy import deepcopy
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from jsonschema import Draft202012Validator

from ingestion.sensors.grid import STEP
from ingestion.sensors.run import ROOT, SCHEMA
from ingestion.sensors.sources import SPEED, SR87
from ml.common.evaluation import SCHEMA_PATH
from ml.forecast_speed import package
from ml.forecast_speed.features import FEATURE_NAMES
from ml.forecast_speed.tune import search_space
from ml.forecast_speed.validation import checksum


@pytest.fixture(scope="module")
def saved(tmp_path_factory):
    parent = tmp_path_factory.mktemp("speed-package")
    repo, base = parent / "repo", parent / "external"
    output = repo / "artifacts/forecast_speed/70-10-20/tt033"
    output.mkdir(parents=True)
    (repo / "data/manifests").mkdir(parents=True)
    folder = base / "forecast_speed/splits/70-10-20"
    folder.mkdir(parents=True)
    start, end = SPEED.start, SPEED.start + 80 * STEP
    source_manifest = {
        "dataset_id": "synthetic-package",
        "source_url": "https://example.com/synthetic",
        "licence": "CC0-1.0",
        "splits": {
            "70-10-20.train": f"{start.isoformat()}/{end.isoformat()}",
            "70-10-20.validation": f"{end.isoformat()}/{(end + 20 * STEP).isoformat()}",
        },
    }
    manifest_path = repo / "data/manifests/pems-bay-corridor.json"
    manifest_path.write_text(json.dumps(source_manifest))
    rows = [
        SPEED.observation(s, start + i * STEP, float(i + 10), "valid", "synthetic") for i in range(80) for s in SR87
    ]
    train_path = folder / "train.parquet"
    pq.write_table(pa.Table.from_pylist(rows, schema=SCHEMA), train_path)
    for name in ("validation", "test"):
        (folder / f"{name}.parquet").write_bytes(b"Must not be opened")
    space = search_space()
    # Fictional, labelled synthetic validation records exercise export/lineage.
    selection = {
        "label": "synthetic",
        "scheme": "70-10-20",
        "split": "70-10-20.validation",
        **{k: source_manifest[k] for k in ("dataset_id", "source_url", "licence")},
        "search_space": space,
        "horizons": {},
        "rows": [],
        "environment": {
            "packages": {name: version(name) for name in ("numpy", "scikit-learn", "pyarrow")},
            "train_checksum": checksum(train_path),
            "manifest_checksum": checksum(manifest_path),
            "code_checksums": {
                name: checksum(Path(package.__file__).with_name(name))
                for name in ("train.py", "tune.py", "features.py", "baselines.py")
            },
        },
    }
    for h in (3, 6, 12):
        trial_rows = []
        for order, spec in enumerate(space["trials"]):
            trial_rows.append(
                {
                    "id": spec["id"],
                    "family": spec["family"],
                    "order": order,
                    "params": spec["full_params"],
                    "train_pairs": (80 - 12 - h) * 11,
                    "MAE_kmh": (2, 1, 3, 1.5)[order],
                    "RMSE_kmh": (3, 2, 4, 2.5)[order],
                }
            )
        selection["horizons"][str(h)] = {
            "trials": trial_rows,
            "selected_by_family": {"rf": "rf_d12", "gbm": "gbm_l31"},
            "selected_overall": "rf_d12",
        }
        for name in ("rf_d12", "gbm_l31", "persistence", "seasonal_week_utc"):
            for station in ("overall", *SR87):
                selection["rows"].append(
                    {
                        "model_id": name,
                        "horizon_min": h * 5,
                        "sensor": station,
                        "MAE_kmh": 1.0,
                        "RMSE_kmh": 2.0,
                        "R2": 0.5,
                        "n": 3,
                    }
                )
    (output / "search_space.json").write_text(json.dumps(space))
    selection_path = output / "trials_validation.json"
    selection_path.write_text(json.dumps(selection))
    original_hash = checksum(selection_path)
    reader, opened = pq.read_table, []

    def guarded(path, *args, **kwargs):
        assert Path(path) == train_path
        opened.append(Path(path))
        return reader(path, *args, **kwargs)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(package, "ROOT", repo)
        patch.setattr(pq, "read_table", guarded)
        manifest = package.run(base, "70-10-20", label="synthetic")
        patch.setattr(pq, "read_table", reader)
        yield base, output, manifest, selection, opened, original_hash


def test_six_models_are_saved_externally_with_schema_and_supported_sensors(saved):
    base, output, manifest, _, opened, original_hash = saved
    assert len(opened) == 1 and opened[0].name == "train.parquet"
    assert checksum(output / "trials_validation.json") == original_hash
    assert manifest["feature_schema"]["names"] == list(FEATURE_NAMES)
    assert manifest["supported_sensors"] == list(SR87)
    assert manifest["seed"] == 42 and manifest["label"] == "synthetic"
    assert len(manifest["models"]) == 6 and set(manifest["primary_models"]) == {"15", "30", "60"}
    assert not list(output.glob("*.pkl"))
    for entry in manifest["models"]:
        path = base / entry["relative_path"]
        assert path.is_file() and checksum(path) == entry["checksum"]
        assert entry["roundtrip_verified"] and entry["probe_rows"] == 32
        assert entry["training_pairs"] == sum(entry["training_pairs_per_sensor"].values())
        model = package.load_model(base, manifest, entry["model_id"], sensor=SR87[0])
        probe = np.ones((3, len(FEATURE_NAMES)))
        assert np.isfinite(model.predict(probe)).all()


def test_exported_evaluation_artifacts_validate_and_retain_frozen_values(saved):
    _, output, manifest, selection, _, _ = saved
    schema = json.loads(SCHEMA_PATH.read_text())
    files = list(output.glob("evaluation_*_validation.json"))
    assert len(files) == 6
    for path in files:
        data = json.loads(path.read_text())
        Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER).validate(data)
        assert data["label"] == "synthetic"
        assert len(data["metrics"]) == 36 and len(data["baselines"]) == 2
        assert {m["value"] for m in data["metrics"] if m["metric"] == "MAE"} == {1.0}
        assert data["environment"]["model_manifest_checksum"] == checksum(output / "model_manifest.json")
    altered = deepcopy(selection)
    target = manifest["models"][0]
    row = next(
        r
        for r in altered["rows"]
        if r["model_id"] == target["selected_trial"] and r["horizon_min"] == target["horizon_min"]
    )
    row["R2"] = None
    assert len(package.evaluation_from_rows(altered, target, "synthetic-checksum")["metrics"]) == 35


@pytest.mark.parametrize("fault", ["feature_order", "sensor", "versions", "path", "checksum", "unknown"])
def test_loader_rejects_incompatible_metadata_before_unpickling(saved, monkeypatch, fault):
    base, _, manifest, _, _, _ = saved
    bad = deepcopy(manifest)
    model_id = bad["models"][0]["model_id"]
    kwargs = {}
    if fault == "feature_order":
        kwargs["feature_names"] = tuple(reversed(FEATURE_NAMES))
    elif fault == "sensor":
        kwargs["sensor"] = "not-supported"
    elif fault == "versions":
        bad["packages"]["scikit-learn"] = "incompatible"
    elif fault == "path":
        bad["models"][0]["relative_path"] = "../../outside.pkl"
    elif fault == "checksum":
        bad["models"][0]["checksum"] = "wrong"
    else:
        model_id = "unknown"
    monkeypatch.setattr(package.pickle, "loads", lambda _: pytest.fail("Must reject before unpickling"))
    with pytest.raises(ValueError):
        package.load_model(base, bad, model_id, **kwargs)


def test_package_cannot_silently_overwrite_saved_models(saved):
    base, _, _, _, _, _ = saved
    with pytest.raises(ValueError, match="already exists"):
        package.run(base, "70-10-20", label="synthetic")


def test_unknown_scheme_is_rejected():
    with pytest.raises(ValueError, match="scheme"):
        package.run("unused", "unknown")


@pytest.mark.parametrize("fault", ["source", "parameters"])
def test_frozen_source_or_parameter_drift_prevents_model_fits(saved, tmp_path, monkeypatch, fault):
    original_base, original_output, _, original_selection, _, _ = saved
    base, output = tmp_path / "external", tmp_path / "metadata"
    source = base / "forecast_speed/splits/70-10-20/train.parquet"
    source.parent.mkdir(parents=True)
    shutil.copyfile(original_base / "forecast_speed/splits/70-10-20/train.parquet", source)
    output.mkdir()
    shutil.copyfile(original_output / "search_space.json", output / "search_space.json")
    # Match JSON-loaded records: trial parameters and declared search entries
    # must be independent objects, even when this fixture reused dictionaries.
    selection = json.loads(json.dumps(original_selection))
    if fault == "source":
        selection["environment"]["train_checksum"] = "changed"
    else:
        selected = next(t for t in selection["horizons"]["3"]["trials"] if t["id"] == "rf_d12")
        selected["params"]["max_depth"] = 99
    (output / "trials_validation.json").write_text(json.dumps(selection))
    monkeypatch.setattr(package, "estimators", lambda: pytest.fail("Drift must be rejected before fitting"))
    with pytest.raises(ValueError, match="differs|differ"):
        package.run(base, "70-10-20", output_dir=output, selection_dir=output, label="synthetic")
    assert not (output / "model_manifest.json").exists()


@pytest.mark.parametrize("scheme", ["70-10-20", "70-15-15"])
@pytest.mark.parametrize("ending", [b"\n", b"\r\n"])
def test_committed_frozen_provenance_accepts_uniform_checkouts_and_rejects_edits(tmp_path, scheme, ending):
    # Read the actual committed selection records and the unchanged training
    # sources, not hashes generated by this test. Simulate both checkout styles.
    selection = json.loads((ROOT / "artifacts/forecast_speed" / scheme / "tt033/trials_validation.json").read_text())
    code = tmp_path / "code"
    code.mkdir()
    for name in selection["environment"]["code_checksums"]:
        payload = (ROOT / "ml/forecast_speed" / name).read_bytes().replace(b"\r\n", b"\n")
        (code / name).write_bytes(payload.replace(b"\n", ending))
        assert package.text_checksum(code / name) == "sha256:" + hashlib.sha256(payload).hexdigest()
    manifest = tmp_path / "dataset.json"
    payload = (ROOT / "data/manifests/pems-bay-corridor.json").read_bytes().replace(b"\r\n", b"\n")
    manifest.write_bytes(payload.replace(b"\n", ending))
    package.verify_frozen_text(selection, manifest, code_dir=code)
    original = (code / "train.py").read_bytes()
    (code / "train.py").write_bytes(original + b"\nSEED = 999\n")
    with pytest.raises(ValueError, match="Training code differs"):
        package.verify_frozen_text(selection, manifest, code_dir=code)
    (code / "train.py").write_bytes(original)
    changed = json.loads(manifest.read_text())
    changed["licence"] = "changed"
    manifest.write_bytes(json.dumps(changed).encode())
    with pytest.raises(ValueError, match="Dataset manifest differs"):
        package.verify_frozen_text(selection, manifest, code_dir=code)


def test_rebuild_to_new_locations_ignores_existing_package_and_preserves_frozen_records(saved, tmp_path, monkeypatch):
    base, frozen_dir, old_manifest, _, _, original_hash = saved
    output = tmp_path / "rebuilt-metadata"
    replace = Path.replace

    def same_volume_only(source, destination):
        # Emulate separate data/output devices. The old data-staged metadata
        # publish raises EXDEV here; same-device binary and metadata moves work.
        if source.resolve().is_relative_to(base.resolve()) != Path(destination).resolve().is_relative_to(
            base.resolve()
        ):
            raise OSError(errno.EXDEV, "simulated cross-device rename")
        return replace(source, destination)

    monkeypatch.setattr(Path, "replace", same_volume_only)
    manifest = package.run(
        base, "70-10-20", output_dir=output, model_subdir="forecast_speed/models/rebuilt/70-10-20", label="synthetic"
    )
    assert len(manifest["models"]) == 6
    assert checksum(frozen_dir / "trials_validation.json") == original_hash
    assert json.loads((frozen_dir / "model_manifest.json").read_text()) == old_manifest
    assert len(list(output.glob("evaluation_*_validation.json"))) == 6
    assert manifest["selection_checksum"] == package.text_checksum(frozen_dir / "trials_validation.json")
    assert manifest["selection_record"].endswith("70-10-20/tt033/trials_validation.json")
    for entry in manifest["models"]:
        assert entry["relative_path"].startswith("forecast_speed/models/rebuilt/70-10-20/")
        package.load_model(base, manifest, entry["model_id"])
    with pytest.raises(ValueError, match="already exists"):
        package.run(
            base,
            "70-10-20",
            output_dir=output,
            model_subdir="forecast_speed/models/rebuilt/70-10-20",
            label="synthetic",
        )


def test_binary_checksum_remains_exact_when_only_line_endings_change(saved, monkeypatch):
    base, _, manifest, _, _, _ = saved
    bad = deepcopy(manifest)
    original = base / bad["models"][0]["relative_path"]
    # A binary change that would be invisible to text normalization must fail.
    payload = b"binary\npayload\n"
    path = original.parent / "changed-binary.pkl"
    path.write_bytes(payload.replace(b"\n", b"\r\n"))
    bad["models"][0]["relative_path"] = path.relative_to(base).as_posix()
    bad["models"][0]["checksum"] = "sha256:" + hashlib.sha256(payload).hexdigest()
    monkeypatch.setattr(package.pickle, "loads", lambda _: pytest.fail("Binary changes must fail before unpickling"))
    with pytest.raises(ValueError, match="checksum mismatch"):
        package.load_model(base, bad, bad["models"][0]["model_id"])


@pytest.mark.parametrize("absolute", [True, False])
def test_rebuild_binary_destination_cannot_escape_external_data(saved, tmp_path, absolute):
    base, _, _, _, _, _ = saved
    destination = tmp_path / "outside" if absolute else Path("../outside")
    with pytest.raises(ValueError, match="relative|inside"):
        package.run(base, "70-10-20", output_dir=tmp_path / "metadata", model_subdir=destination)


def publication_paths(tmp_path):
    data = tmp_path / "data-volume"
    output = tmp_path / "output-volume"
    staging = data / "staging/models"
    metadata = output / ".metadata-staging"
    staging.mkdir(parents=True)
    metadata.mkdir(parents=True)
    (staging / "model.pkl").write_bytes(b"synthetic model bytes")
    for name in ("evaluation_a.json", "evaluation_b.json", "model_manifest.json"):
        (metadata / name).write_bytes(b'{"label":"synthetic"}')
    return staging, data / "models", metadata, output


@pytest.mark.parametrize("failure", ["evaluation_b.json", "model_manifest.json"])
def test_failed_metadata_publish_rolls_back_binaries_and_allows_same_destination_retry(tmp_path, monkeypatch, failure):
    staging, binary_dir, metadata, output = publication_paths(tmp_path)
    replace = Path.replace
    injected = False

    def fail_once(source, destination):
        nonlocal injected
        if source.parent == metadata and Path(destination).parent == output and source.name == failure and not injected:
            assert binary_dir.is_dir()  # Exercise failure after binary publish.
            injected = True
            raise OSError(errno.EACCES, "simulated metadata publish failure")
        return replace(source, destination)

    monkeypatch.setattr(Path, "replace", fail_once)
    with pytest.raises(OSError, match="simulated metadata publish failure"):
        package.publish_package(staging, binary_dir, metadata, output)
    assert injected and not binary_dir.exists()
    assert (staging / "model.pkl").read_bytes() == b"synthetic model bytes"
    assert not list(output.glob("*.json"))
    assert {p.name for p in metadata.iterdir()} == {"evaluation_a.json", "evaluation_b.json", "model_manifest.json"}
    package.publish_package(staging, binary_dir, metadata, output)
    assert (binary_dir / "model.pkl").is_file()
    assert len(list(output.glob("*.json"))) == 3
    with pytest.raises(ValueError, match="already exists"):
        package.publish_package(staging, binary_dir, metadata, output)


@pytest.mark.parametrize("existing", ["binary", "evaluation_a.json", "model_manifest.json"])
def test_publication_refuses_existing_destinations_without_changing_them(tmp_path, existing):
    staging, binary_dir, metadata, output = publication_paths(tmp_path)
    if existing == "binary":
        binary_dir.mkdir()
        sentinel = binary_dir / "keep.txt"
    else:
        sentinel = output / existing
    sentinel.write_bytes(b"keep existing contents")
    with pytest.raises(ValueError, match="already exists"):
        package.publish_package(staging, binary_dir, metadata, output)
    assert sentinel.read_bytes() == b"keep existing contents"
    assert (staging / "model.pkl").exists()
