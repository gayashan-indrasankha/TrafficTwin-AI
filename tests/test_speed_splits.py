"""Synthetic UTC grids for TT-030 chronological split guarantees."""

from dataclasses import replace
from datetime import UTC, datetime

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from ingestion.sensors.grid import STEP
from ingestion.sensors.run import ROOT, SCHEMA
from ingestion.sensors.sources import SPEED
from ml.forecast_speed.splits import PARTITIONS, run, split_table


def grid(count=20, start=SPEED.start):
    source = replace(SPEED, start=start, end=start + count * STEP)
    rows = [
        source.observation(
            station, start + i * STEP, None if i == 15 else i + 1, "missing" if i == 15 else "valid", "synthetic"
        )
        for i in range(count)
        for station in ("a", "b")
    ]
    return source, pa.Table.from_pylist(rows, schema=SCHEMA)


@pytest.mark.parametrize("scheme,counts", [("70-15-15", (14, 3, 3)), ("70-10-20", (14, 2, 4))])
def test_chronological_partitions_share_sensor_boundaries_and_preserve_missing(scheme, counts):
    source, table = grid()
    # Input ordering must not determine temporal assignment.
    table = table.take(pa.array(list(reversed(range(table.num_rows)))))
    parts, report = split_table(table, scheme, source=source, stations=("a", "b"))
    all_keys = set()
    previous_end = "2017-01-01T08:00:00Z"
    for name, count in zip(PARTITIONS, counts, strict=True):
        part = parts[name]
        audit = report["partitions"][name]
        assert part.schema == table.schema
        assert part.num_rows == 2 * count
        assert audit["start_utc"] == previous_end
        previous_end = audit["end_utc"]
        keys = {(row["location_id"], row["timestamp_utc"]) for row in part.to_pylist()}
        assert not all_keys & keys
        all_keys |= keys
        station_times = {station: [stamp for s, stamp in sorted(keys) if s == station] for station in ("a", "b")}
        assert station_times["a"] == station_times["b"]
        assert all(audit["start_utc"] <= stamp < audit["end_utc"] for _, stamp in keys)
    assert all_keys == {(row["location_id"], row["timestamp_utc"]) for row in table.to_pylist()}
    assert sum(part["value"].null_count for part in parts.values()) == 2
    assert pa.concat_tables(list(parts.values())).equals(
        table.sort_by([("timestamp_utc", "ascending"), ("location_id", "ascending")])
    )
    assert parts["validation"]["value"].null_count == 2
    assert report["label"] == "synthetic"
    assert previous_end == "2017-01-01T09:40:00Z"


def test_rounding_uses_time_slots_including_missing_not_flattened_rows():
    source, table = grid(23)
    parts, _ = split_table(table, "70-10-20", source=source, stations=("a", "b"))
    assert [part.num_rows // 2 for part in parts.values()] == [16, 2, 5]


def test_spring_dst_uses_continuous_utc_boundaries():
    start = datetime(2017, 3, 12, 9, 30, tzinfo=UTC)
    source, table = grid(start=start)
    parts, report = split_table(table, "70-15-15", source=source, stations=("a", "b"))
    assert sum(part.num_rows for part in parts.values()) == 40
    assert report["partitions"]["train"]["end_utc"] == "2017-03-12T10:40:00Z"


@pytest.mark.parametrize("fault", ["gap", "duplicate", "off_grid", "wrong_station", "flow", "zero", "bad_flag"])
def test_reject_corrupt_or_unprepared_input(fault):
    source, table = grid()
    rows = table.to_pylist()
    if fault == "gap":
        rows.pop()
    elif fault == "duplicate":
        rows[-1] = rows[-3].copy()
    elif fault == "off_grid":
        rows[-1]["timestamp_utc"] = "2017-01-01T09:36:00Z"
    elif fault == "wrong_station":
        rows[-1]["location_id"] = "c"
    elif fault == "flow":
        rows[0]["metric"] = "flow"
    elif fault == "zero":
        rows[0]["value"] = 0
    else:
        rows[0]["quality_flag"] = "missing"
    with pytest.raises(ValueError):
        split_table(pa.Table.from_pylist(rows, schema=SCHEMA), "70-15-15", source=source, stations=("a", "b"))


def test_invalid_scheme_and_empty_partitions():
    source, table = grid()
    with pytest.raises(ValueError, match="scheme"):
        split_table(table, "random", source=source, stations=("a", "b"))
    source, table = grid(2)
    with pytest.raises(ValueError, match="nonempty"):
        split_table(table, "70-10-20", source=source, stations=("a", "b"))


def test_external_output_guard_and_no_writes_when_input_invalid(tmp_path):
    with pytest.raises(ValueError, match="external"):
        run(ROOT)
    folder = tmp_path / "forecast_speed"
    folder.mkdir()
    _, table = grid()
    pq.write_table(table, folder / "pems-bay-corridor-step1.parquet")
    with pytest.raises(ValueError, match="station grid"):
        run(tmp_path)  # A truncated synthetic grid must not masquerade as the release.
    assert not (folder / "splits").exists()
    assert not (folder / "pems-bay-corridor-splits.json").exists()
