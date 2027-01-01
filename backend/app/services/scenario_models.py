"""Serve only the fixed TT-024 validation-selected six-node v1 bundle."""

import hashlib
import json
import pickle
from functools import lru_cache

from backend.app.errors import ApiError
from simulation import six_node

# Trusted commit a4cb6c8, artifacts/surrogate/selection_v1.json. Never trust
# a hash supplied by the caller or an unverified local pickle sidecar.
SELECTION = "8fdabb915597176ad7388367d4516fcabef454bed994ee2a171ce0859a03c544"


@lru_cache(maxsize=2)
def load_bundle(root):
    import sklearn

    folder = root / "tt024-validation/v1"
    raw = (folder / "reports/selection_v1.json").read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != SELECTION:
        raise ValueError("Unexpected selection")
    info = json.loads(raw)
    if sklearn.__version__ != info["environment"]["scikit-learn"]:
        raise ValueError("Incompatible model version")
    bundle = {}
    for name, meta in info["targets"].items():
        data = (folder / meta["binary"]).read_bytes()
        if "sha256:" + hashlib.sha256(data).hexdigest() != meta["checksum"]:
            raise ValueError("Unexpected model")
        bundle[name] = meta, pickle.loads(data)
    return bundle


def estimate(spec, root):
    try:
        six_node.validate(spec)
        if spec["sim_end_s"] != 1800 or spec["seed"] > 2147483647:
            raise ValueError
    except ValueError as exc:
        raise ApiError(
            422, "unsupported_domain", "Use six-node v1, 300–1400 veh/h, 1800 s, AB open or closed."
        ) from exc
    missing = ApiError(503, "model_unavailable", "Install the verified TT-024 v1 models and matching libraries.")
    if root is None:
        raise missing
    try:
        bundle = load_bundle(root)
    except (OSError, ValueError, ImportError, pickle.UnpicklingError) as exc:
        raise missing from exc
    d = spec["demand_vph"]
    flag = int(bool(spec["closed_edges"]))
    features = {"demand_vph": d, "ab_closed": flag, "demand_x_closure": d * flag}
    predictions = {}
    for name, (meta, model) in bundle.items():
        row = [features[k] for k in meta["input_order"]]
        predictions[name] = float(model.predict([row])[0])
    return {
        "schema_version": "1.0",
        "label": "ml_estimate",
        "model_id": "six-node-v1-selected",
        "model_version": SELECTION[:12],
        "in_supported_domain": True,
        "predictions": predictions,
        "units": {name: meta["unit"] for name, (meta, _) in bundle.items()},
    }
