"""TT-031 steps 1–2: training-only plots and descriptive quality checks."""

import argparse
import hashlib
import json
import os
from datetime import UTC, datetime
from itertools import pairwise
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from matplotlib import colormaps
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from ingestion.sensors.grid import STEP
from ingestion.sensors.run import ROOT, SCHEMA
from ingestion.sensors.sources import PACIFIC, SPEED, SR87


def read_training(path, start, end, *, stations=SR87, label="observed"):
    """Read only a half-open training window and verify its complete UTC grid."""
    if start.tzinfo is None or end.tzinfo is None:
        raise ValueError("Expected an aware, nonempty five-minute window")
    start, end = start.astimezone(UTC), end.astimezone(UTC)
    if end <= start or (end - start) % STEP:
        raise ValueError("Expected an aware, nonempty five-minute window")
    bounds = [t.strftime("%Y-%m-%dT%H:%M:%SZ") for t in (start, end)]
    table = pq.read_table(path, filters=[("timestamp_utc", ">=", bounds[0]), ("timestamp_utc", "<", bounds[1])])
    if not table.schema.equals(SCHEMA) or label not in {"observed", "synthetic"}:
        raise ValueError("Expected labelled Observation rows")
    expected = {
        "schema_version": "1.0",
        "label": label,
        "source_id": SPEED.name,
        "dataset_version": SPEED.version,
        "workspace": "bay-area",
        "metric": "speed",
        "unit": "km/h",
        "interval_s": 300,
    }
    for field, value in expected.items():
        if table[field].unique().to_pylist() != [value]:
            raise ValueError(f"Unexpected {field}")
    count = (end - start) // STEP
    times = [start + i * STEP for i in range(count)]
    stamps = [t.strftime("%Y-%m-%dT%H:%M:%SZ") for t in times]
    if not stations or len(set(stations)) != len(stations) or table.num_rows != count * len(stations):
        raise ValueError("Incomplete or unexpected station grid")
    table = table.sort_by([("location_id", "ascending"), ("timestamp_utc", "ascending")])
    columns = {}
    for index, station in enumerate(sorted(stations)):
        block = table.slice(index * count, count)
        if block["location_id"].unique().to_pylist() != [station] or block["timestamp_utc"].to_pylist() != stamps:
            raise ValueError("Unexpected station/timestamp grid")
        values = block["value"].to_numpy()
        missing = np.isnan(values)
        if (
            np.isinf(values).any()
            or (values <= 0).any()
            or missing.sum() != block["value"].null_count
            or not np.array_equal(np.where(missing, "missing", "valid"), block["quality_flag"].to_numpy())
        ):
            raise ValueError("Expected zero-masked speed values and consistent quality flags")
        columns[station] = values
    return times, np.column_stack([columns[station] for station in stations])


def _values(values):
    values = np.asarray(values, dtype=float)
    if values.ndim != 2 or not all(values.shape) or np.isinf(values).any() or (values <= 0).any():
        raise ValueError("Expected a nonempty time-by-station matrix of positive speeds or NaN")
    return values


def _mean(values, axis=None):
    count = np.sum(~np.isnan(values), axis=axis)
    return np.divide(np.nansum(values, axis=axis), count, out=np.full(np.shape(count), np.nan), where=count > 0)


def profiles(times, values):
    """Pacific clock profiles; every available station reading has equal weight."""
    values = _values(values)
    if len(times) != len(values) or any(t.tzinfo is None for t in times):
        raise ValueError("Expected one timezone-aware timestamp per matrix row")
    local = [t.astimezone(PACIFIC) for t in times]
    slot = np.array([t.hour * 12 + t.minute // 5 for t in local])
    weekday = np.array([t.weekday() for t in local])
    return {
        "daily": np.array([_mean(values[slot == s], axis=0) for s in range(288)]),
        "daytype": np.array(
            [[_mean(values[(slot == s) & group]) for s in range(288)] for group in (weekday < 5, weekday >= 5)]
        ),
        "weekday_hour": np.array(
            [[_mean(values[(weekday == day) & (slot // 12 == hour)]) for hour in range(24)] for day in range(7)]
        ),
    }


def pairwise_correlation(values):
    """Pearson r and paired support counts; constants/<2 pairs stay undefined."""
    values = _values(values)
    size = values.shape[1]
    correlation = np.full((size, size), np.nan)
    counts = np.zeros((size, size), dtype=int)
    for first in range(size):
        for second in range(first, size):
            mask = ~np.isnan(values[:, first]) & ~np.isnan(values[:, second])
            x, y = values[mask, first], values[mask, second]
            counts[first, second] = counts[second, first] = len(x)
            if len(x) >= 2 and np.ptp(x) > 0 and np.ptp(y) > 0:
                correlation[first, second] = correlation[second, first] = np.clip(np.corrcoef(x, y)[0, 1], -1, 1)
    return correlation, counts


def anomaly_summary(times, values, stations, *, label):
    """Describe gaps, exact flat runs and adjacent changes, without flagging faults.

    Missing slots break flat runs and changes. UTC adjacency is required so a
    missing row or a local clock change cannot silently alter run lengths.
    """
    values = _values(values)
    if (
        len(times) != len(values)
        or len(stations) != values.shape[1]
        or len(set(stations)) != len(stations)
        or label not in {"observed", "synthetic"}
        or any(t.tzinfo is None for t in times)
    ):
        raise ValueError("Expected matching labelled stations and aware timestamps")
    times = [t.astimezone(UTC) for t in times]
    if any(after - before != STEP for before, after in pairwise(times)):
        raise ValueError("Expected consecutive five-minute UTC timestamps")

    def stamp(t):
        return t.strftime("%Y-%m-%dT%H:%M:%SZ")

    def run_record(starts, ends):
        if not len(starts):
            return None
        index = int(np.argmax(ends - starts))  # Earliest run breaks ties.
        first, end = int(starts[index]), int(ends[index])
        return {
            "slots": end - first,
            "start_utc": stamp(times[first]),
            "end_utc_exclusive": stamp(times[end - 1] + STEP),
        }

    result = {
        "label": label,
        "interval_s": 300,
        "expected_slots_per_station": len(times),
        "utc_grid_complete": True,
        "stations": {},
        "missing_events": [],
        "local_clock_changes": [],
    }
    for station, series in zip(stations, values.T, strict=True):
        missing = np.isnan(series)
        edges = np.diff(np.r_[False, missing, False].astype(int))
        starts, ends = np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)
        valid = ~missing
        flat_start = np.flatnonzero(valid & np.r_[True, missing[:-1] | (series[1:] != series[:-1])])
        flat_end = np.flatnonzero(valid & np.r_[missing[1:] | (series[:-1] != series[1:]), True]) + 1
        pairs = np.flatnonzero(valid[:-1] & valid[1:])
        change = None
        if len(pairs):
            changes = series[pairs + 1] - series[pairs]
            largest = int(np.argmax(np.abs(changes)))
            first = int(pairs[largest])
            change = {
                "absolute_change_kmh": float(abs(changes[largest])),
                "signed_change_kmh": float(changes[largest]),
                "from_utc": stamp(times[first]),
                "to_utc": stamp(times[first + 1]),
            }
        result["stations"][station] = {
            "valid": int(valid.sum()),
            "missing": int(missing.sum()),
            "missing_runs": len(starts),
            "longest_missing_run": run_record(starts, ends),
            "minimum_speed_kmh": float(series[valid].min()) if valid.any() else None,
            "maximum_speed_kmh": float(series[valid].max()) if valid.any() else None,
            "longest_exact_flat_run": run_record(flat_start, flat_end),
            "adjacent_valid_pairs": len(pairs),
            "largest_adjacent_change": change,
        }
    for index in np.flatnonzero(np.isnan(values).any(axis=1)):
        result["missing_events"].append(
            {
                "timestamp_utc": stamp(times[index]),
                "stations": [station for station, value in zip(stations, values[index]) if np.isnan(value)],
            }
        )
    for before, after in pairwise(times):
        local_before, local_after = before.astimezone(PACIFIC), after.astimezone(PACIFIC)
        delta = local_after.replace(tzinfo=None) - local_before.replace(tzinfo=None)
        if delta != STEP:
            result["local_clock_changes"].append(
                {
                    "previous_utc": stamp(before),
                    "current_utc": stamp(after),
                    "previous_local": local_before.isoformat(),
                    "current_local": local_after.isoformat(),
                    "wall_clock_delta_min": delta.total_seconds() / 60,
                    "utc_delta_s": (after - before).total_seconds(),
                }
            )
    return result


def plot_training(times, values, stations, output_dir, *, label="observed"):
    """Write four labelled PNGs. Peak view uses speed, not measured traffic flow."""
    values = _values(values)
    if label not in {"observed", "synthetic"} or len(stations) != values.shape[1]:
        raise ValueError("Expected one station name per column and a data label")
    summary = profiles(times, values)
    correlation, paired_counts = pairwise_correlation(values)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    paths = {}
    period = f"{times[0]:%Y-%m-%d} to {times[-1]:%Y-%m-%d} UTC"
    for name in ("daily_profile", "weekday_weekend", "sensor_correlation", "peak_periods"):
        fig = Figure(figsize=(8.5, 5.5), layout="constrained")
        FigureCanvasAgg(fig)
        ax = fig.subplots()
        fig.suptitle(f"{label} | PEMS-BAY SR-87 northbound | training only\n{period}", fontsize=11)
        fig.supxlabel(
            "Source: Semin Kwak, PEMS-BAY v5 (CC BY 4.0) | Aggregated by TrafficTwin AI"
            if label == "observed"
            else "Synthetic test data | No observed PEMS-BAY readings",
            fontsize=7,
        )
        if name == "daily_profile":
            colors = colormaps["tab20"](np.linspace(0, 1, len(stations)))
            for station, curve, color in zip(stations, summary["daily"].T, colors, strict=True):
                ax.plot(np.arange(288) / 12, curve, label=station, linewidth=1, color=color)
            ax.set(
                title="Daily speed profile by sensor",
                xlabel="Pacific clock hour",
                ylabel="Mean speed (km/h)",
                xticks=range(0, 25, 3),
                xlim=(0, 24),
            )
            ax.legend(ncol=3, fontsize=8)
        elif name == "weekday_weekend":
            for name_label, curve in zip(
                ("Mon-Fri (includes weekday holidays)", "Sat-Sun"), summary["daytype"], strict=True
            ):
                ax.plot(np.arange(288) / 12, curve, label=name_label, linewidth=2)
            ax.set(
                title="Weekday and weekend speed profiles",
                xlabel="Pacific clock hour",
                ylabel="Mean speed (km/h)",
                xticks=range(0, 25, 3),
                xlim=(0, 24),
            )
            ax.legend(fontsize=8)
        elif name == "sensor_correlation":
            image = ax.imshow(np.ma.masked_invalid(correlation), cmap="coolwarm", vmin=-1, vmax=1)
            ticks = range(len(stations))
            ax.set(
                title="Pairwise Pearson correlation (aligned five-minute readings)",
                xticks=ticks,
                yticks=ticks,
                xticklabels=stations,
                yticklabels=stations,
            )
            ax.tick_params(axis="x", rotation=70)
            for i in ticks:
                for j in ticks:
                    ax.text(
                        j,
                        i,
                        f"{correlation[i, j]:.2f}" if np.isfinite(correlation[i, j]) else "NA",
                        ha="center",
                        va="center",
                        fontsize=7,
                    )
            fig.colorbar(image, ax=ax, label="Pearson r (dimensionless)")
        else:
            image = ax.imshow(np.ma.masked_invalid(summary["weekday_hour"]), aspect="auto", cmap="viridis")
            ax.set(
                title="Peak-period view: mean speed by weekday/hour (not flow)",
                xlabel="Hour starting (Pacific time)",
                ylabel="Calendar weekday",
                xticks=range(0, 24, 3),
                yticks=range(7),
                yticklabels=("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"),
            )
            fig.colorbar(image, ax=ax, label="Mean speed (km/h)")
        paths[name] = output_dir / f"{name}.png"
        fig.savefig(paths[name], dpi=150)
        fig.clear()
    return paths, paired_counts


def run(data_dir, output_dir=None):
    """Use the common training split only. Do not open validation/test files."""
    base = Path(data_dir).resolve()
    path = (base / "forecast_speed/splits/70-15-15/train.parquet").resolve()
    if base.is_relative_to(ROOT) or not path.is_relative_to(base):
        raise ValueError("Use an external TT_DATA_DIR")
    manifest = json.loads((ROOT / "data/manifests/pems-bay-corridor.json").read_text())
    window = manifest["splits"]["70-15-15.train"]
    if window != manifest["splits"]["70-10-20.train"]:
        raise ValueError("Training windows differ; run independent EDA per scheme")
    start, end = map(datetime.fromisoformat, window.split("/"))
    times, values = read_training(path, start, end)
    output_dir = Path(output_dir) if output_dir is not None else ROOT / "docs/research/figures/rq2"
    paths, counts = plot_training(times, values, SR87, output_dir)
    with path.open("rb") as file:
        checksum = "sha256:" + hashlib.file_digest(file, "sha256").hexdigest()
    report = {
        "label": "observed",
        "dataset_id": manifest["dataset_id"],
        "source_url": manifest["source_url"],
        "licence": manifest["licence"],
        "workspace": "bay-area",
        "training_start_utc": window.split("/")[0],
        "training_end_utc_exclusive": window.split("/")[1],
        "training_input_checksum": checksum,
        "rows": int(values.size),
        "stations": list(SR87),
        "time_zone": "America/Los_Angeles",
        "unit": "km/h",
        "missing": int(np.isnan(values).sum()),
        "correlation_pair_counts": counts.tolist(),
        "plots": {key: value.name for key, value in paths.items()},
    }
    (output_dir / "plot_metadata.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    audit = anomaly_summary(times, values, SR87, label="observed")
    audit.update(
        {
            key: report[key]
            for key in (
                "dataset_id",
                "source_url",
                "licence",
                "training_start_utc",
                "training_end_utc_exclusive",
                "training_input_checksum",
            )
        }
    )
    (output_dir / "training_audit.json").write_text(
        json.dumps(audit, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    if not os.environ.get("TT_DATA_DIR"):
        parser.error("Set TT_DATA_DIR to the external data directory (the CLI does not load .env)")
    print(json.dumps(run(os.environ["TT_DATA_DIR"]), indent=2))
