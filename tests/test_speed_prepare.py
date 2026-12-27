"""Synthetic TT-030 extraction and missingness checks; no dataset results."""

import json
from dataclasses import replace
from datetime import datetime

import jsonschema
import pyarrow.parquet as pq
import pytest

from ingestion.sensors.grid import STEP
from ingestion.sensors.sources import FLOW, SPEED, SR87, pems_bay, utc_time
from ml.forecast_speed.prepare import ROOT, prepare, run


def test_extract_sensors_mask_zeros_and_audit_without_changing_csv(tmp_path):
    raw = tmp_path / "speed.csv"
    text = (
        ",unused,b,a\n2017-01-01 00:10:00,99,30,-1\n"
        "2017-01-01 00:00:00,99,10,0\n"
        "2017-01-01 00:00:00,99,10,0\n"
        "2017-01-01 00:05:00,99,,20\n"
    )
    raw.write_text(text)
    output = tmp_path / "prepared.parquet"
    source = replace(SPEED, end=SPEED.start + 4 * STEP)
    report = prepare(pems_bay(raw, ["a", "b"]), output, source=source, stations=["a", "b"], label="synthetic")
    rows = pq.read_table(output).to_pylist()
    assert [row["location_id"] for row in rows] == ["a", "b"] * 4
    assert [row["value"] for row in rows] == [
        None,
        pytest.approx(16.09344),
        pytest.approx(32.18688),
        None,
        None,
        pytest.approx(48.28032),
        None,
        None,
    ]
    assert report["stations"]["a"] == {
        "expected": 4,
        "valid": 1,
        "missing": 3,
        "source_missing": 2,
        "zero_as_missing": 1,
        "missing_fraction": 0.75,
        "completeness": 0.25,
    }
    assert report["stations"]["b"]["zero_as_missing"] == 0
    assert report["stations"]["b"]["source_missing"] == 2
    assert report["identical_duplicates"] == 1
    assert report["label"] == "synthetic"
    assert raw.read_text() == text
    schema = json.loads((ROOT / "contracts/Observation.schema.json").read_text())
    for row in rows:
        jsonschema.validate(row, schema, format_checker=jsonschema.FormatChecker())
        assert row["label"] == "synthetic"
        assert row["timestamp_utc"].endswith("Z")
        assert row["unit"] == "km/h"
        assert row["quality_flag"] == ("missing" if row["value"] is None else "valid")


def test_all_approved_corridor_sensors_and_zero_counts(tmp_path):
    output = tmp_path / "prepared.parquet"
    source = replace(SPEED, end=SPEED.start + STEP)
    report = prepare([(SPEED.start, (0,) * len(SR87))], output, source=source, label="synthetic")
    assert len(report["stations"]) == 11
    assert list(report["stations"]) == list(SR87)
    assert pq.read_table(output)["value"].null_count == 11
    assert all(counts["zero_as_missing"] == 1 for counts in report["stations"].values())


def test_spring_dst_transition_is_regular_utc_not_a_gap(tmp_path):
    start = utc_time(datetime(2017, 3, 12, 1, 55))
    source = replace(SPEED, start=start, end=start + 2 * STEP)
    raw = tmp_path / "speed.csv"
    raw.write_text(",a\n2017-03-12 01:55:00,10\n2017-03-12 03:00:00,20\n")
    output = tmp_path / "prepared.parquet"
    report = prepare(pems_bay(raw, ["a"]), output, source=source, stations=["a"], label="synthetic")
    assert report["stations"]["a"]["missing"] == 0
    assert pq.read_table(output)["timestamp_utc"].to_pylist() == ["2017-03-12T09:55:00Z", "2017-03-12T10:00:00Z"]


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf"), -1])
def test_invalid_readings_remain_missing(value, tmp_path):
    source = replace(SPEED, end=SPEED.start + STEP)
    output = tmp_path / "prepared.parquet"
    report = prepare([(SPEED.start, (value,))], output, source=source, stations=["a"], label="synthetic")
    assert pq.read_table(output)["value"].to_pylist() == [None]
    assert report["stations"]["a"]["source_missing"] == 1
    assert report["stations"]["a"]["zero_as_missing"] == 0


@pytest.mark.parametrize(
    "rows",
    [
        [(SPEED.start + STEP / 2, (1,))],
        [(SPEED.start, (1,)), (SPEED.start, (2,))],
        [(SPEED.start, (1, 2))],
    ],
)
def test_bad_grid_or_duplicates_preserve_existing_output(tmp_path, rows):
    output = tmp_path / "prepared.parquet"
    output.write_bytes(b"previous")
    with pytest.raises(ValueError):
        prepare(rows, output, source=replace(SPEED, end=SPEED.start + STEP), stations=["a"], label="synthetic")
    assert output.read_bytes() == b"previous"
    assert list(tmp_path.iterdir()) == [output]


def test_wrong_release_and_unverified_source_rejected(tmp_path):
    with pytest.raises(ValueError, match="PEMS-BAY"):
        prepare([], tmp_path / "out.parquet", source=FLOW)
    with pytest.raises(ValueError, match="external"):
        run(ROOT)
    (tmp_path / "PEMS-BAY.csv").write_text("wrong release")
    with pytest.raises(ValueError, match="manifest"):
        run(tmp_path)
    assert not (tmp_path / "forecast_speed").exists()


@pytest.mark.parametrize("header", [",a,a\n", ",other\n"])
def test_missing_or_duplicate_sensor_headers(tmp_path, header):
    raw = tmp_path / "speed.csv"
    raw.write_text(header)
    with pytest.raises(ValueError, match="exactly one column"):
        prepare(pems_bay(raw, ["a"]), tmp_path / "out.parquet", stations=["a"], label="synthetic")
