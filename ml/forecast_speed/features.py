"""TT-032 steps 1–2: origin-time features and direct future speed targets.

The requested transforms are stateless. No scaling, learned imputation, feature
selection or training statistics are applied. The CLI reads training only, once
per split scheme; later learned preprocessing must be fitted on training only.
"""

import argparse
import hashlib
import json
import os
from datetime import UTC, datetime
from itertools import pairwise
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

from ingestion.sensors.grid import STEP
from ingestion.sensors.run import ROOT
from ingestion.sensors.sources import PACIFIC, SPEED, SR87
from ml.forecast_speed.eda import read_training
from ml.forecast_speed.splits import SCHEMES

LAGS_STEPS = (0, 1, 2, 3, 6, 12)
ROLLING_STEPS = (3, 6, 12)
SPEED_FEATURES = tuple(f"speed_lag_{lag}_kmh" for lag in LAGS_STEPS) + tuple(
    f"speed_mean_previous_{width}_kmh" for width in ROLLING_STEPS
)
CALENDAR_FEATURES = ("hour_sin", "hour_cos", "weekday_sin", "weekday_cos")
FEATURE_NAMES = SPEED_FEATURES + CALENDAR_FEATURES
LOOKBACK_STEPS = max(*LAGS_STEPS, *ROLLING_STEPS)
FEATURE_VERSION = "speed-origin-features-v1"
HORIZONS_STEPS = (3, 6, 12)


def history_features(values):
    """Stateless TT-032 lags and trailing means. Callers apply source-specific zero rules."""
    values = np.asarray(values, dtype=float)
    count = len(values)
    arrays = []
    for lag in LAGS_STEPS:
        shifted = np.full_like(values, np.nan)
        if lag == 0:
            shifted[:] = values
        elif lag < count:
            shifted[lag:] = values[:-lag]
        arrays.append(shifted)
    for width in ROLLING_STEPS:
        rolling = np.full_like(values, np.nan)
        if width < count:
            windows = np.lib.stride_tricks.sliding_window_view(values, width, axis=0)
            rolling[width:] = np.mean(windows[:-1], axis=-1)
        arrays.append(rolling)
    eligible = np.logical_and.reduce([np.isfinite(array) for array in arrays])
    return arrays, eligible


def build_features(times, speeds, *, stations=SR87, scheme, label):
    """Build an internal ML table, preserving every origin and missing feature.

    Lag zero is the reading available at origin t. Positive lag k is t-k.
    A previous-w mean uses exactly [t-w, t), excluding the current reading.
    Every value in that window is required: no partial means or gap filling.
    Stations are never mixed. Calendar features use the origin's Pacific clock.
    """
    speeds = np.asarray(speeds, dtype=float)
    if (
        speeds.ndim != 2
        or not all(speeds.shape)
        or len(times) != len(speeds)
        or len(stations) != speeds.shape[1]
        or len(set(stations)) != len(stations)
        or any(not isinstance(station, str) or not station for station in stations)
        or label not in {"observed", "synthetic"}
        or scheme not in SCHEMES
        or np.isinf(speeds).any()
        or (speeds <= 0).any()
    ):
        raise ValueError("Expected labelled, zero-masked speed data for one known scheme")
    if any(not isinstance(t, datetime) or t.tzinfo is None for t in times):
        raise ValueError("Expected aware origin timestamps")
    times = [t.astimezone(UTC) for t in times]
    if any(t.second or t.microsecond or t.minute % 5 for t in times) or any(
        after - before != STEP for before, after in pairwise(times)
    ):
        raise ValueError("Expected consecutive five-minute UTC origins")
    count, sensor_count = speeds.shape
    arrays, eligible = history_features(speeds)
    local = [t.astimezone(PACIFIC) for t in times]
    hours = np.array([t.hour + t.minute / 60 for t in local])
    weekdays = np.array([t.weekday() for t in local])
    calendar = (
        np.sin(2 * np.pi * hours / 24),
        np.cos(2 * np.pi * hours / 24),
        np.sin(2 * np.pi * weekdays / 7),
        np.cos(2 * np.pi * weekdays / 7),
    )
    rows = count * sensor_count
    columns = {
        "label": [label] * rows,
        "workspace": ["bay-area"] * rows,
        "dataset_version": [SPEED.version] * rows,
        "feature_version": [FEATURE_VERSION] * rows,
        "scheme": [scheme] * rows,
        "origin_utc": [t.strftime("%Y-%m-%dT%H:%M:%SZ") for t in times for _ in stations],
        "location_id": list(stations) * count,
    }
    for name, array in zip(SPEED_FEATURES, arrays, strict=True):
        columns[name] = pa.array(array.ravel(), type=pa.float64(), from_pandas=True)
    for name, array in zip(CALENDAR_FEATURES, calendar, strict=True):
        columns[name] = pa.array(np.repeat(array, sensor_count), type=pa.float64())
    columns["feature_eligible"] = pa.array(eligible.ravel())
    return pa.table(columns)


def build_horizons(times, speeds, *, start, end, stations=SR87, scheme, label):
    """Pair unchanged origin features with same-sensor t+h truth per horizon.

    Target membership is [start, end), not origin membership. Earlier observed
    history is allowed; out-of-partition or unavailable targets remain null.
    No target or eligibility flag is a model input (use FEATURE_NAMES only).
    """
    if any(not isinstance(t, datetime) or t.tzinfo is None for t in (start, end)):
        raise ValueError("Expected aware target partition bounds")
    start, end = start.astimezone(UTC), end.astimezone(UTC)
    if end <= start or any(t.second or t.microsecond or t.minute % 5 for t in (start, end)):
        raise ValueError("Expected nonempty five-minute target partition bounds")
    features = build_features(times, speeds, stations=stations, scheme=scheme, label=label)
    speeds = np.asarray(speeds, dtype=float)
    times = [t.astimezone(UTC) for t in times]
    count, sensor_count = speeds.shape
    feature_eligible = features["feature_eligible"].to_numpy().reshape(speeds.shape)
    tables = {}
    for horizon in HORIZONS_STEPS:
        target_times = [t + horizon * STEP for t in times]
        in_partition = np.array([start <= t < end for t in target_times])
        actual = np.full_like(speeds, np.nan)
        if horizon < count:
            actual[:-horizon] = speeds[horizon:]
        actual[~in_partition] = np.nan
        eligible = feature_eligible & np.isfinite(actual) & in_partition[:, None]
        table = features.append_column("horizon_steps", pa.array([horizon] * features.num_rows))
        table = table.append_column("horizon_min", pa.array([horizon * 5] * features.num_rows))
        table = table.append_column(
            "target_utc", pa.array([t.strftime("%Y-%m-%dT%H:%M:%SZ") for t in target_times for _ in stations])
        )
        table = table.append_column("target_in_partition", pa.array(np.repeat(in_partition, sensor_count)))
        table = table.append_column("target_speed_kmh", pa.array(actual.ravel(), from_pandas=True))
        tables[horizon] = table.append_column("sample_eligible", pa.array(eligible.ravel()))
    return tables


def run(data_dir, scheme, *, label="observed"):
    """Write only the selected scheme's training features and provenance audit."""
    if scheme not in SCHEMES:
        raise ValueError("Unknown scheme")
    base = Path(data_dir).resolve()
    path = (base / "forecast_speed/splits" / scheme / "train.parquet").resolve()
    output = (base / "forecast_speed/features" / scheme).resolve()
    if base.is_relative_to(ROOT) or any(not p.is_relative_to(base) for p in (path, output)):
        raise ValueError("Use an external TT_DATA_DIR with local inputs and outputs")
    manifest = json.loads((ROOT / "data/manifests/pems-bay-corridor.json").read_text())
    window = manifest["splits"][f"{scheme}.train"]
    start, end = map(datetime.fromisoformat, window.split("/"))
    times, speeds = read_training(path, start, end, label=label)
    table = build_features(times, speeds, scheme=scheme, label=label)
    horizons = build_horizons(times, speeds, start=start, end=end, scheme=scheme, label=label)
    eligible = np.asarray(table["feature_eligible"].to_pylist()).reshape(speeds.shape)
    warmup = np.arange(len(times)) < LOOKBACK_STEPS
    stations = {}
    for index, station in enumerate(SR87):
        origin_missing = np.isnan(speeds[:, index])
        stations[station] = {
            "origins": len(times),
            "eligible": int(eligible[:, index].sum()),
            "warmup": int(warmup.sum()),
            "origin_missing_after_warmup": int((~warmup & origin_missing).sum()),
            "history_missing_after_warmup": int((~warmup & ~origin_missing & ~eligible[:, index]).sum()),
        }
    with path.open("rb") as file:
        checksum = "sha256:" + hashlib.file_digest(file, "sha256").hexdigest()
    report = {
        "label": label,
        "dataset_id": f"pems-bay-speed-features-{scheme}-v1",
        "source_dataset_id": SPEED.version,
        "source_url": manifest["source_url"],
        "licence": manifest["licence"],
        "workspace": "bay-area",
        "scheme": scheme,
        "split": "train",
        "training_start_utc": window.split("/")[0],
        "training_end_utc_exclusive": window.split("/")[1],
        "source_file_checksum": checksum,
        "feature_version": FEATURE_VERSION,
        "feature_names": list(FEATURE_NAMES),
        "lags_steps": list(LAGS_STEPS),
        "rolling_previous_steps": list(ROLLING_STEPS),
        "interval_s": 300,
        "learned_preprocessing": "none: stateless lags, strict past rolling means and fixed calendar encoding",
        "rows": table.num_rows,
        "eligible_origins": int(eligible.sum()),
        "stations": stations,
        "horizons": {},
    }
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as tmp:
        feature_path = Path(tmp) / "train.parquet"
        pq.write_table(table, feature_path)
        with feature_path.open("rb") as file:
            report["feature_file_checksum"] = "sha256:" + hashlib.file_digest(file, "sha256").hexdigest()
        for horizon, samples in horizons.items():
            sample_path = Path(tmp) / f"train_h{horizon}.parquet"
            pq.write_table(samples, sample_path)
            with sample_path.open("rb") as file:
                sample_checksum = "sha256:" + hashlib.file_digest(file, "sha256").hexdigest()
            in_partition = samples["target_in_partition"].to_numpy().reshape(speeds.shape)
            actual = samples["target_speed_kmh"].to_numpy().reshape(speeds.shape)
            sample_eligible = samples["sample_eligible"].to_numpy().reshape(speeds.shape)
            report["horizons"][str(horizon)] = {
                "horizon_min": horizon * 5,
                "file": sample_path.name,
                "checksum": sample_checksum,
                "stations": {
                    station: {
                        "origins": len(times),
                        "eligible": int(sample_eligible[:, i].sum()),
                        "target_outside_partition": int((~in_partition[:, i]).sum()),
                        "target_missing_or_unavailable": int((in_partition[:, i] & ~np.isfinite(actual[:, i])).sum()),
                        "feature_ineligible_with_valid_target": int(
                            (in_partition[:, i] & np.isfinite(actual[:, i]) & ~eligible[:, i]).sum()
                        ),
                    }
                    for i, station in enumerate(SR87)
                },
            }
        audit = Path(tmp) / "feature_audit.json"
        audit.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        feature_path.replace(output / feature_path.name)
        for horizon in horizons:
            name = f"train_h{horizon}.parquet"
            (Path(tmp) / name).replace(output / name)
        audit.replace(output / audit.name)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scheme", choices=SCHEMES)
    args = parser.parse_args()
    if not os.environ.get("TT_DATA_DIR"):
        parser.error("Set TT_DATA_DIR to the external data directory (the CLI does not load .env)")
    print(json.dumps(run(os.environ["TT_DATA_DIR"], args.scheme), indent=2, allow_nan=False))
