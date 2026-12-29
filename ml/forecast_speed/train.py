"""TT-033 step 1: fixed-setting direct RF/GBM fits, training data only.

Models stay in memory. No tuning, validation/test reads, scoring or persistence.
"""

import argparse
import json
import os
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor

from ingestion.sensors.run import ROOT
from ingestion.sensors.sources import SR87
from ml.forecast_speed.eda import read_training
from ml.forecast_speed.features import FEATURE_NAMES, FEATURE_VERSION, HORIZONS_STEPS, build_horizons
from ml.forecast_speed.splits import SCHEMES
from ml.forecast_speed.validation import checksum

SEED = 42
MODEL_VERSION = "speed-direct-initial-v1"


def estimators():
    """Fresh, fixed initial models; these settings are not validation-selected."""
    return {
        "rf": RandomForestRegressor(
            n_estimators=64,
            max_depth=12,
            min_samples_leaf=5,
            max_samples=0.2,
            random_state=SEED,
            n_jobs=1,
        ),
        "gbm": HistGradientBoostingRegressor(
            max_iter=100,
            max_leaf_nodes=31,
            min_samples_leaf=20,
            learning_rate=0.1,
            early_stopping=False,
            random_state=SEED,
        ),
    }


def training_tables(times, speeds, *, start, end, scheme, label, stations=SR87):
    """Build validated training-only horizon tables, shared with tuning."""
    # Restrict the source before constructing any features or labels, even if
    # a caller supplied additional validation/test observations in memory.
    if any(not isinstance(t, datetime) or t.tzinfo is None for t in (start, end)):
        raise ValueError("Expected aware training bounds")
    if end <= start or any(not isinstance(t, datetime) or t.tzinfo is None for t in times):
        raise ValueError("Expected a nonempty aware training window")
    speeds = np.asarray(speeds, dtype=float)
    if speeds.ndim != 2 or len(times) != len(speeds):
        raise ValueError("Expected one speed matrix row per timestamp")
    inside = np.array([start <= time < end for time in times])
    times = [time for time, keep in zip(times, inside, strict=True) if keep]
    tables = build_horizons(
        times,
        speeds[inside],
        start=start,
        end=end,
        stations=stations,
        scheme=scheme,
        label=label,
    )
    # Fail before any fit if a required sensor/horizon has no usable pairs.
    for horizon, table in tables.items():
        available = table["sample_eligible"].to_numpy()
        locations = table["location_id"].to_numpy()
        if any(not (available & (locations == station)).any() for station in stations):
            raise ValueError(f"No eligible training pairs for every sensor at horizon {horizon}")
    return tables


def fit_direct(times, speeds, *, start, end, scheme, label, stations=SR87):
    """Fit two independent direct estimators per horizon on pooled sensors.

    Only ordered FEATURE_NAMES enter X; no station/horizon/eligibility metadata,
    future truth or recursive predictions. Missing pairs are never imputed.
    """
    tables = training_tables(times, speeds, start=start, end=end, scheme=scheme, label=label, stations=stations)
    models, counts = {}, {}
    for horizon in HORIZONS_STEPS:
        table = tables[horizon]
        keep = table["sample_eligible"].to_numpy()
        per_sensor = {station: int((keep & (table["location_id"].to_numpy() == station)).sum()) for station in stations}
        X = np.column_stack([table[name].to_numpy()[keep] for name in FEATURE_NAMES])
        y = table["target_speed_kmh"].to_numpy()[keep]
        models[horizon] = estimators()
        for model in models[horizon].values():
            model.fit(X, y)
        counts[str(horizon)] = {
            "horizon_min": horizon * 5,
            "origins": table.num_rows,
            "fit_pairs": int(keep.sum()),
            "excluded": int((~keep).sum()),
            "per_sensor": per_sensor,
        }
    metadata = {
        "label": label,
        "workspace": "bay-area",
        "scheme": scheme,
        "split": "train",
        "model_version": MODEL_VERSION,
        "feature_version": FEATURE_VERSION,
        "feature_names": list(FEATURE_NAMES),
        "supported_sensors": list(stations),
        "seed": SEED,
        "training_start_utc": start.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "training_end_utc_exclusive": end.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "strategy": "direct, pooled sensors; one independent RF and GBM per horizon",
        "settings_status": "fixed initial settings; no tuning or selection",
        "parameters": {name: model.get_params() for name, model in models[3].items()},
        "horizons": counts,
    }
    return models, metadata


def run(data_dir, scheme, *, label="observed"):
    """Read only selected train Observations and return in-memory models."""
    if scheme not in SCHEMES:
        raise ValueError("Unknown scheme")
    base = Path(data_dir).resolve()
    path = (base / "forecast_speed/splits" / scheme / "train.parquet").resolve()
    if base.is_relative_to(ROOT) or not path.is_relative_to(base):
        raise ValueError("Use an external TT_DATA_DIR with inputs inside it")
    manifest = json.loads((ROOT / "data/manifests/pems-bay-corridor.json").read_text(encoding="utf-8"))
    start, end = map(datetime.fromisoformat, manifest["splits"][f"{scheme}.train"].split("/"))
    times, speeds = read_training(path, start, end, label=label)
    models, metadata = fit_direct(times, speeds, start=start, end=end, scheme=scheme, label=label)
    metadata.update(
        {
            "dataset_id": manifest["dataset_id"],
            "source_url": manifest["source_url"],
            "licence": manifest["licence"],
            "source_file_checksum": checksum(path),
        }
    )
    return models, metadata


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scheme", choices=SCHEMES)
    args = parser.parse_args()
    if not os.environ.get("TT_DATA_DIR"):
        parser.error("Set TT_DATA_DIR to the external data directory (the CLI does not load .env)")
    _, metadata = run(os.environ["TT_DATA_DIR"], args.scheme)
    print(json.dumps(metadata, indent=2, allow_nan=False))
