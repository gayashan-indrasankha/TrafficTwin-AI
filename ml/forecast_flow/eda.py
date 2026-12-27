"""TT-041 observed training profiles for the SR-87 northbound corridor."""

import json
import os
from datetime import datetime
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from matplotlib.figure import Figure

from ingestion.sensors.grid import STEP
from ingestion.sensors.sources import FLOW, PACIFIC, SR87

ROOT = Path(__file__).resolve().parents[2]
LONG_ZERO_SLOTS = 12  # RQ5, fixed from Jan-Aug training data


def training_grid(path, start, end, stations=SR87):
    """Read only train rows and check the complete TT-040 station/time grid."""
    bounds = [t.strftime("%Y-%m-%dT%H:%M:%SZ") for t in (start, end)]
    expected = {
        "dataset_version": FLOW.version,
        "label": "observed",
        "metric": "flow",
        "unit": FLOW.unit,
        "interval_s": 300,
        "workspace": "bay-area",
    }
    table = pq.read_table(
        path,
        columns=["timestamp_utc", "location_id", "value", "quality_flag", *expected],
        filters=[("timestamp_utc", ">=", bounds[0]), ("timestamp_utc", "<", bounds[1])],
    )
    for field, value in expected.items():
        if table[field].unique().to_pylist() != [value]:
            raise ValueError(f"Unexpected {field}")
    times = [start + i * STEP for i in range((end - start) // STEP)]
    stamps = [t.strftime("%Y-%m-%dT%H:%M:%SZ") for t in times]
    table = table.sort_by([("location_id", "ascending"), ("timestamp_utc", "ascending")])
    columns = {}
    if table.num_rows != len(times) * len(stations):
        raise ValueError("Incomplete or extra grid rows")
    for i, station in enumerate(sorted(stations)):
        block = table.slice(i * len(times), len(times))
        if block["location_id"].unique().to_pylist() != [station] or block["timestamp_utc"].to_pylist() != stamps:
            raise ValueError("Unexpected station or timestamp grid")
        values = block["value"].to_numpy()
        missing = np.isnan(values)
        flags = np.where(missing, "missing", np.where(values == 0, "suspect", "valid"))
        if (
            np.isinf(values).any()
            or (values < 0).any()
            or missing.sum() != block["value"].null_count
            or not np.array_equal(flags, block["quality_flag"].to_numpy())
        ):
            raise ValueError("Invalid flow or inconsistent quality flag")
        columns[station] = values
    return [t.astimezone(PACIFIC) for t in times], np.column_stack([columns[s] for s in stations])


def run_bounds(mask):
    """Return inclusive starts and exclusive ends on one station's UTC grid."""
    if np.ndim(mask) != 1:
        raise ValueError("Expected one station at a time")
    edges = np.diff(np.r_[False, mask, False].astype(int))
    return np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)


def longest(mask):
    """Longest consecutive run in five-minute UTC slots."""
    starts, ends = run_bounds(mask)
    return int((ends - starts).max(initial=0))


def long_zero_mask(series):
    """Retrospective target flag for one complete partition. Never use as a feature."""
    starts, ends = run_bounds(np.asarray(series) == 0)
    flagged = np.zeros(len(series), dtype=bool)
    for start, end in zip(starts, ends, strict=True):
        if end - start >= LONG_ZERO_SLOTS:
            flagged[start:end] = True
    return flagged


def profiles(times, values):
    weekend = np.array([t.weekday() >= 5 for t in times])
    hour = np.array([t.hour for t in times])
    return np.array([[np.nanmean(values[group & (hour == h)]) for h in range(24)] for group in (~weekend, weekend)])


def main():
    manifest = json.loads((ROOT / "data/manifests/largest.json").read_text())
    start, end = map(datetime.fromisoformat, manifest["splits"]["train"].split("/"))
    path = Path(os.environ["TT_DATA_DIR"]) / "sensors" / f"{FLOW.version}.parquet"
    times, values = training_grid(path, start, end)
    print("observed | training station slots, missing, zero", values.size, np.isnan(values).sum(), (values == 0).sum())
    print("Station | Missing | Longest gap (slots) | Zeros | Longest zero run (slots)")
    runs = long_runs = long_slots = 0
    for station, series in zip(SR87, values.T, strict=True):
        gaps, zeros = np.isnan(series), series == 0
        print(station, gaps.sum(), longest(gaps), zeros.sum(), longest(zeros), sep=" | ")
        flagged = long_zero_mask(series)
        runs += len(run_bounds(zeros)[0])
        long_runs += len(run_bounds(flagged)[0])
        long_slots += int(flagged.sum())
    print(f"observed | {runs} zero runs, {long_runs} of at least {LONG_ZERO_SLOTS} slots covering {long_slots} zeros")

    fig = Figure(figsize=(9, 4.4), layout="constrained")
    ax = fig.subplots()
    weekend = np.array([t.weekday() >= 5 for t in times])
    for name, mask, curve, color in zip(
        ("Mon–Fri", "Sat–Sun"), (~weekend, weekend), profiles(times, values), ("#086788", "#be5017"), strict=True
    ):
        print(name, "mean", round(np.nanmean(values[mask]), 2), "hourly", curve.round(2).tolist())
        ax.plot(range(24), curve, label=name, color=color, marker="o", markersize=4, linewidth=2)
    ax.set(
        title="SR-87 northbound  |  11 stations  ·  Jan–Aug 2019  ·  observed",
        xlabel="Hour starting (Pacific time)",
        ylabel="Mean vehicles per station per 5 min",
        xticks=range(0, 24, 2),
        xlim=(0, 23),
        ylim=(0, None),
    )
    ax.grid(axis="y", alpha=0.25)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False)
    fig.savefig(ROOT / "docs/research/rq5-flow.png", dpi=150)


if __name__ == "__main__":
    main()
