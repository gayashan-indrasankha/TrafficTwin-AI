"""TT-032 step 3: stateless persistence and weekly seasonal predictions.

No fitting, target access, scoring or partition reads. Caller supplies only the
selected scheme's observed history. Weekly offsets are exact UTC grid steps,
including across Pacific DST; this is not a local-wall-clock calendar lookup.
"""

from datetime import UTC

import numpy as np
import pyarrow as pa

from ingestion.sensors.grid import STEP
from ingestion.sensors.sources import SR87
from ml.forecast_speed.features import HORIZONS_STEPS, build_features

WEEK_STEPS = 7 * 24 * 12
BASELINE_VERSION = "speed-persistence-weekly-utc-v1"
PREDICTION_COLUMNS = ("persistence_speed_kmh", "seasonal_speed_kmh")


def build_baselines(times, speeds, *, stations=SR87, scheme, label):
    """Return per-horizon predictions aligned to origin/station feature rows.

    Persistence: y(t). Seasonal: y(t+h-2016), not y(t-2016).
    Missing origin/history stays null. Prediction availability is independent
    of feature warm-up and target availability; scoring masks belong to caller.
    """
    features = build_features(times, speeds, stations=stations, scheme=scheme, label=label)
    speeds = np.asarray(speeds, dtype=float)
    count = len(speeds)
    times = [t.astimezone(UTC) for t in times]
    identity = features.select(["workspace", "dataset_version", "scheme", "origin_utc", "location_id"])
    predictions = {}
    for horizon in HORIZONS_STEPS:
        offset = WEEK_STEPS - horizon
        seasonal = np.full_like(speeds, np.nan)
        if offset < count:
            seasonal[offset:] = speeds[:-offset]
        table = identity.append_column(
            "label", pa.array(["synthetic" if label == "synthetic" else "forecast_replay"] * identity.num_rows)
        )
        table = table.append_column("baseline_version", pa.array([BASELINE_VERSION] * identity.num_rows))
        table = table.append_column("horizon_steps", pa.array([horizon] * identity.num_rows))
        table = table.append_column("horizon_min", pa.array([horizon * 5] * identity.num_rows))
        table = table.append_column(
            "target_utc",
            pa.array([(t + horizon * STEP).strftime("%Y-%m-%dT%H:%M:%SZ") for t in times for _ in stations]),
        )
        table = table.append_column("persistence_speed_kmh", pa.array(speeds.ravel(), from_pandas=True))
        table = table.append_column("seasonal_speed_kmh", pa.array(seasonal.ravel(), from_pandas=True))
        predictions[horizon] = table.append_column(
            "both_baselines_available", pa.array((np.isfinite(speeds) & np.isfinite(seasonal)).ravel())
        )
    return predictions
