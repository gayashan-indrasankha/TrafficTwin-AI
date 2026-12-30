"""TT-033 step 3: package frozen validation selections, fitting train only.

Pickles are our trusted local model files, never downloaded or committed.
Frozen validation metrics are exported without rereading validation/test data.
"""

import argparse
import hashlib
import json
import os
import pickle
import platform
from datetime import datetime
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from sklearn.base import clone

from ingestion.sensors.run import ROOT
from ingestion.sensors.sources import SR87
from ml.common.evaluation import write_evaluation_artifact
from ml.forecast_speed.eda import read_training
from ml.forecast_speed.features import FEATURE_NAMES, FEATURE_VERSION, HORIZONS_STEPS, LAGS_STEPS, ROLLING_STEPS
from ml.forecast_speed.splits import SCHEMES
from ml.forecast_speed.train import estimators, training_tables
from ml.forecast_speed.tune import select_trial
from ml.forecast_speed.validation import checksum

MODEL_VERSION = "speed-direct-selected-v1"


def text_checksum(path):
    """SHA-256 of UTF-8 text bytes with CRLF converted to LF only."""
    payload = Path(path).read_bytes().replace(b"\r\n", b"\n")
    payload.decode("utf-8")
    return "sha256:" + hashlib.sha256(payload).hexdigest()


def matches_frozen_text(path, digest):
    """Accept historical LF or CRLF digests; preserve all other text bytes.

    Frozen TT-033 records predate canonical text hashes and mix both styles.
    Never use this function for Parquet, pickle or prediction-array hashes.
    """
    payload = Path(path).read_bytes().replace(b"\r\n", b"\n")
    payload.decode("utf-8")
    variants = (payload, payload.replace(b"\n", b"\r\n"))
    return any("sha256:" + hashlib.sha256(value).hexdigest() == digest for value in variants)


def verify_frozen_text(selection, manifest_path, *, code_dir=None):
    code_dir = Path(code_dir) if code_dir is not None else Path(__file__).parent
    for name, digest in selection["environment"]["code_checksums"].items():
        if not matches_frozen_text(code_dir / name, digest):
            raise ValueError("Training code differs from frozen selection")
    if not matches_frozen_text(manifest_path, selection["environment"]["manifest_checksum"]):
        raise ValueError("Dataset manifest differs from frozen selection")


def publish_package(staging, binary_dir, metadata_staging, output):
    """Publish using same-filesystem moves; undo this attempt on failure."""
    files = sorted(metadata_staging.glob("evaluation_*.json")) + [metadata_staging / "model_manifest.json"]
    if binary_dir.exists() or any((output / file.name).exists() for file in files):
        raise ValueError("Model package already exists; refusing overwrite")
    published = []
    binary_published = False
    try:
        staging.replace(binary_dir)
        binary_published = True
        for file in files:
            destination = output / file.name
            file.replace(destination)
            published.append(destination)
    except BaseException:
        try:
            for destination in reversed(published):
                destination.replace(metadata_staging / destination.name)
        finally:
            if binary_published:
                binary_dir.replace(staging)
        raise


def feature_schema():
    return {
        "version": FEATURE_VERSION,
        "names": list(FEATURE_NAMES),
        "shape": [None, len(FEATURE_NAMES)],
        "dtype": "float64",
        "allow_missing": False,
        "units": {name: "km/h" if name.endswith("_kmh") else "1" for name in FEATURE_NAMES},
        "lags_steps": list(LAGS_STEPS),
        "rolling_previous_steps": list(ROLLING_STEPS),
        "rolling_window": "[t-w,t), all values required",
        "interval_s": 300,
        "calendar_timezone": "America/Los_Angeles",
        "calendar_time": "forecast origin",
        "calendar_periods": {"hour": 24, "weekday": 7},
        "weekday_zero": "Monday",
    }


def _external(data_dir):
    base = Path(data_dir).resolve()
    if base.is_relative_to(ROOT):
        raise ValueError("Use an external TT_DATA_DIR")
    return base


def load_model(data_dir, manifest, model_id, *, sensor=None, feature_names=FEATURE_NAMES):
    """Load only our trusted local pickle after metadata and checksum checks."""
    base = _external(data_dir)
    if manifest["feature_schema"] != feature_schema() or tuple(feature_names) != FEATURE_NAMES:
        raise ValueError("Incompatible feature schema/order")
    if manifest["supported_sensors"] != list(SR87) or sensor is not None and sensor not in SR87:
        raise ValueError("Unsupported sensor")
    if any(manifest["packages"][name] != version(name) for name in ("numpy", "scikit-learn", "pyarrow")):
        raise ValueError("Incompatible model library versions")
    entry = next((entry for entry in manifest["models"] if entry["model_id"] == model_id), None)
    if entry is None:
        raise ValueError("Unknown model ID")
    relative = Path(entry["relative_path"])
    path = (base / relative).resolve()
    if relative.is_absolute() or not path.is_relative_to(base):
        raise ValueError("Model path must stay inside external TT_DATA_DIR")
    payload = path.read_bytes()
    if "sha256:" + hashlib.sha256(payload).hexdigest() != entry["checksum"]:
        raise ValueError("Model checksum mismatch")
    model = pickle.loads(payload)
    expected_type = type(estimators()[entry["family"]])
    if (
        not isinstance(model, expected_type)
        or model.n_features_in_ != len(FEATURE_NAMES)
        or model.get_params() != entry["params"]
    ):
        raise ValueError("Model contents differ from manifest")
    return model


def evaluation_from_rows(selection, entry, manifest_checksum, selection_record="trials_validation.json"):
    """Export existing validation metrics; do not recompute or select anything."""

    def records(name):
        result = []
        rows = [r for r in selection["rows"] if r["model_id"] == name and r["horizon_min"] == entry["horizon_min"]]
        if {r["sensor"] for r in rows} != {"overall", *SR87} or len(rows) != 1 + len(SR87):
            raise ValueError("Incomplete frozen validation metric groups")
        for row in rows:
            for metric, key in (("MAE", "MAE_kmh"), ("RMSE", "RMSE_kmh"), ("R2", "R2")):
                if row[key] is None:
                    continue
                record = {
                    "target": "speed_kmh",
                    "metric": metric,
                    "value": row[key],
                    "unit": "1" if metric == "R2" else "km/h",
                    "horizon_min": entry["horizon_min"],
                }
                if row["sensor"] != "overall":
                    record["group"] = "sensor:" + row["sensor"]
                result.append(record)
        return result

    return {
        "schema_version": "1.0",
        "label": selection["label"],
        "experiment": "RQ2",
        "dataset_id": selection["dataset_id"],
        "split": selection["split"],
        "model_id": entry["model_id"],
        "metrics": records(entry["selected_trial"]),
        "baselines": [{"model_id": name, "metrics": records(name)} for name in ("persistence", "seasonal_week_utc")],
        "environment": {
            "workspace": "bay-area",
            "scheme": selection["scheme"],
            "model_version": MODEL_VERSION,
            "model_checksum": entry["checksum"],
            "model_manifest": "model_manifest.json",
            "model_manifest_checksum": manifest_checksum,
            "selection_record": selection_record,
            "text_checksum_mode": "sha256 UTF-8 bytes, CRLF normalized to LF only",
            "metric_origin": "frozen step-2 validation results; no validation/test reread",
        },
        "limitations": [
            "Validation selection results, not test performance. Binary is a deterministic training-only refit of the frozen selection; no train+validation refit.",
            "Both baselines use the same TT-032 common scoring mask. Baseline wins and model losses remain in the frozen comparison tables.",
            "Undefined R2 records, if any, are omitted for singleton/constant truth. See the frozen selection record for coverage and complete numeric rows.",
        ],
    }


def run(data_dir, scheme, *, output_dir=None, model_subdir=None, selection_dir=None, label="observed", progress=False):
    if scheme not in SCHEMES:
        raise ValueError("Unknown scheme")
    base = _external(data_dir)
    frozen_dir = (
        Path(selection_dir) if selection_dir is not None else ROOT / "artifacts/forecast_speed" / scheme / "tt033"
    )
    output = (Path(output_dir) if output_dir is not None else frozen_dir).resolve()
    relative_models = Path(model_subdir) if model_subdir is not None else Path("forecast_speed/models/tt033") / scheme
    if relative_models.is_absolute():
        raise ValueError("Model subdirectory must be relative to TT_DATA_DIR")
    binary_dir = (base / relative_models).resolve()
    source = (base / "forecast_speed/splits" / scheme / "train.parquet").resolve()
    if any(not path.is_relative_to(base) for path in (source, binary_dir)):
        raise ValueError("Inputs/outputs must stay inside TT_DATA_DIR")
    metadata_names = ["model_manifest.json"] + [
        f"evaluation_{family}_{h * 5}min_validation.json" for family in ("rf", "gbm") for h in HORIZONS_STEPS
    ]
    if any((output / name).exists() for name in metadata_names) or binary_dir.exists():
        raise ValueError("Model package already exists; refusing overwrite")
    selection_path = frozen_dir / "trials_validation.json"
    selection = json.loads(selection_path.read_text(encoding="utf-8"))
    space = json.loads((frozen_dir / "search_space.json").read_text(encoding="utf-8"))
    if (
        selection["scheme"] != scheme
        or selection["split"] != f"{scheme}.validation"
        or selection["search_space"] != space
    ):
        raise ValueError("Incompatible frozen selection record")
    if selection["label"] != ("synthetic" if label == "synthetic" else "forecast_replay"):
        raise ValueError("Source label differs from selection")
    packages = {name: version(name) for name in ("numpy", "scikit-learn", "pyarrow")}
    if packages != selection["environment"]["packages"]:
        raise ValueError("Library versions differ from selection")
    manifest_path = ROOT / "data/manifests/pems-bay-corridor.json"
    verify_frozen_text(selection, manifest_path)
    if checksum(source) != selection["environment"]["train_checksum"]:
        raise ValueError("Training source/manifest differs from frozen selection")
    source_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if any(selection[key] != source_manifest[key] for key in ("dataset_id", "source_url", "licence")):
        raise ValueError("Selection dataset provenance differs from source manifest")
    start, end = map(datetime.fromisoformat, source_manifest["splits"][f"{scheme}.train"].split("/"))
    times, speeds = read_training(source, start, end, label=label)
    tables = training_tables(times, speeds, start=start, end=end, scheme=scheme, label=label)
    record_dir = frozen_dir.resolve()
    if record_dir.is_relative_to(ROOT.resolve()):
        record_dir = record_dir.relative_to(ROOT.resolve())
    manifest = {
        "schema_version": "1.0",
        "label": selection["label"],
        "workspace": "bay-area",
        "scheme": scheme,
        "model_version": MODEL_VERSION,
        "dataset_id": selection["dataset_id"],
        "seed": space["seed"],
        "source_url": selection["source_url"],
        "licence": selection["licence"],
        "estimator_licence": "scikit-learn BSD-3-Clause",
        "packages": packages,
        "feature_schema": feature_schema(),
        "supported_sensors": list(SR87),
        "training_split": f"{scheme}.train",
        "training_window": source_manifest["splits"][f"{scheme}.train"],
        "validation_split": selection["split"],
        "validation_window": source_manifest["splits"][selection["split"]],
        "selection_record": (record_dir / "trials_validation.json").as_posix(),
        "search_record": (record_dir / "search_space.json").as_posix(),
        "text_checksum_mode": "sha256 UTF-8 bytes, CRLF normalized to LF only; binary checks remain exact",
        "selection_checksum": text_checksum(selection_path),
        "search_checksum": text_checksum(frozen_dir / "search_space.json"),
        "training_checksum": checksum(source),
        "dataset_manifest_checksum": text_checksum(manifest_path),
        "training_code_checksums": selection["environment"]["code_checksums"],
        "training_code_checksum_mode": "legacy frozen byte hashes (LF or CRLF); see canonical_training_code_checksums",
        "canonical_training_code_checksums": {
            name: text_checksum(Path(__file__).with_name(name)) for name in selection["environment"]["code_checksums"]
        },
        "packaging_code_checksum": text_checksum(__file__),
        "python": platform.python_version(),
        "refit": "training only, frozen parameters; validation/test files not opened",
        "models": [],
        "primary_models": {},
    }
    binary_dir.parent.mkdir(parents=True, exist_ok=True)
    output.mkdir(parents=True, exist_ok=True)
    with (
        TemporaryDirectory(dir=binary_dir.parent, prefix=f"{scheme}-staging-") as tmp,
        TemporaryDirectory(dir=output, prefix=".metadata-staging-") as metadata_tmp,
    ):
        staging = Path(tmp) / "models"
        staging.mkdir()
        for h in HORIZONS_STEPS:
            table = tables[h]
            keep = table["sample_eligible"].to_numpy()
            X = np.column_stack([table[name].to_numpy()[keep] for name in FEATURE_NAMES])
            y = table["target_speed_kmh"].to_numpy()[keep]
            frozen = selection["horizons"][str(h)]
            if frozen["selected_overall"] != select_trial(frozen["trials"]):
                raise ValueError("Frozen primary selection is inconsistent")
            for family in ("rf", "gbm"):
                trial_id = frozen["selected_by_family"][family]
                if trial_id != select_trial(frozen["trials"], family):
                    raise ValueError("Frozen family selection is inconsistent")
                trial = next(t for t in frozen["trials"] if t["id"] == trial_id)
                declared = next(t for t in space["trials"] if t["id"] == trial_id)
                if trial["params"] != declared["full_params"]:
                    raise ValueError("Frozen trial parameters differ from declared search")
                if trial["train_pairs"] != len(y) or trial["family"] != family:
                    raise ValueError("Training cohort differs from frozen trial")
                model = clone(estimators()[family]).set_params(**trial["params"])
                model.fit(X, y)
                model_id = f"speed-{scheme}-{family}-{h * 5}min-v1"
                path = staging / f"{model_id}.pkl"
                path.write_bytes(pickle.dumps(model, protocol=5))
                loaded = pickle.loads(path.read_bytes())
                probe = X[: min(32, len(X))]
                before, after = model.predict(probe), loaded.predict(probe)
                np.testing.assert_array_equal(before, after)
                entry = {
                    "model_id": model_id,
                    "family": family,
                    "horizon_min": h * 5,
                    "selected_trial": trial_id,
                    "params": trial["params"],
                    "training_pairs": len(y),
                    "training_pairs_per_sensor": {
                        s: int((keep & (table["location_id"].to_numpy() == s)).sum()) for s in SR87
                    },
                    "relative_path": (binary_dir / path.name).relative_to(base).as_posix(),
                    "checksum": checksum(path),
                    "roundtrip_verified": True,
                    "probe_rows": len(probe),
                    "probe_prediction_checksum": "sha256:"
                    + hashlib.sha256(np.asarray(before, dtype="<f8").tobytes()).hexdigest(),
                }
                manifest["models"].append(entry)
                if frozen["selected_overall"] == trial_id:
                    manifest["primary_models"][str(h * 5)] = model_id
                if progress:
                    print(
                        json.dumps(
                            {
                                "label": selection["label"],
                                "model_id": model_id,
                                "training_pairs": len(y),
                                "roundtrip_verified": True,
                            }
                        ),
                        flush=True,
                    )
        if set(manifest["primary_models"]) != {"15", "30", "60"}:
            raise ValueError("Incomplete frozen primary selections")
        frozen_manifest = Path(metadata_tmp) / "model_manifest.json"
        frozen_manifest.write_bytes((json.dumps(manifest, indent=2, allow_nan=False) + "\n").encode("utf-8"))
        for entry in manifest["models"]:
            write_evaluation_artifact(
                Path(metadata_tmp) / f"evaluation_{entry['family']}_{entry['horizon_min']}min_validation.json",
                evaluation_from_rows(selection, entry, text_checksum(frozen_manifest), manifest["selection_record"]),
            )
        publish_package(staging, binary_dir, Path(metadata_tmp), output)
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scheme", choices=SCHEMES)
    parser.add_argument(
        "--output-dir", type=Path, help="New metadata output directory; frozen selections stay in the repository"
    )
    parser.add_argument("--model-subdir", type=Path, help="New binary output directory relative to TT_DATA_DIR")
    args = parser.parse_args()
    if not os.environ.get("TT_DATA_DIR"):
        parser.error("Set external TT_DATA_DIR (the CLI does not load .env)")
    run(
        os.environ["TT_DATA_DIR"],
        args.scheme,
        output_dir=args.output_dir,
        model_subdir=args.model_subdir,
        progress=True,
    )
