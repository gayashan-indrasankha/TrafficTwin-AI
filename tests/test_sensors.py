import json
from collections import Counter
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import h5py
import jsonschema
import pyarrow.parquet as pq
import pytest

from ingestion.sensors.grid import STEP, align
from ingestion.sensors.run import ROOT, export, run
from ingestion.sensors.sources import FLOW, SPEED, SR87, largest, pems_bay, utc_time


def validate(table, payload):
    schema = json.loads((ROOT / "contracts" / f"{table}.schema.json").read_text())
    jsonschema.validate(payload, schema, format_checker=jsonschema.Draft202012Validator.FORMAT_CHECKER)


def test_flow_columns_and_time(tmp_path):
    path = tmp_path / "flow.h5"
    with h5py.File(path, "w") as file:
        group = file.create_group("t")
        group["axis0"] = [b"b", b"x", b"a"]
        group["block0_items"] = [b"b", b"x", b"a"]
        group["axis1"] = [1546300800000000000]
        group["block0_values"] = [[5, 8, 4]]
    assert list(largest(path, ["a", "b"])) == [(FLOW.start, (4, 5))]
    assert list(largest(path, ["x", "b"])) == [(FLOW.start, (8, 5))]
    with h5py.File(path, "r+") as file:
        file["t/block0_items"][0] = b"y"
    with pytest.raises(ValueError, match="indexes"):
        list(largest(path, ["a"]))


def test_speed_to_parquet(tmp_path):
    path = tmp_path / "speed.csv"
    path.write_text(",b,a\n2017-01-01 00:00:00,10,\n2017-01-01 00:05:00,0,20\n")
    dest = tmp_path / "speed.parquet"
    source = replace(SPEED, end=SPEED.start + 2 * STEP)
    report = export(pems_bay(path, ["a", "b"]), source, ["a", "b"], dest, label="synthetic")
    rows = pq.read_table(dest).to_pylist()
    assert [r["value"] for r in rows] == [None, pytest.approx(16.09344), pytest.approx(32.18688), 0]
    assert [r["quality_flag"] for r in rows] == ["missing", "valid", "valid", "suspect"]
    assert report["stations"]["a"]["completeness"] == 0.5
    assert report["stations"]["b"]["suspect"] == 1
    assert rows[0]["timestamp_utc"] == "2017-01-01T08:00:00Z"
    for row in rows:
        validate("Observation", row)
        assert row["label"] == "synthetic"


@pytest.mark.parametrize("csv", [",b,c\n", ",a,a\n", ",a,b\n2017-01-01,12\n"])
def test_bad_speed_columns(tmp_path, csv):
    path = tmp_path / "bad.csv"
    path.write_text(csv)
    with pytest.raises(ValueError):
        list(pems_bay(path, ["a"]))


def test_gaps_order_and_duplicate(tmp_path):
    t = FLOW.start
    source = replace(FLOW, end=t + 4 * STEP)
    rows = [(t + 2 * STEP, (0,)), (t, (3,)), (t, (3,)), (None, (1,))]
    dest = tmp_path / "flow.parquet"
    report = export(rows, source, ["a"], dest, label="synthetic")
    observations = pq.read_table(dest).to_pylist()
    assert [r["value"] for r in observations] == [3, None, 0, None]
    assert report["identical_duplicates"] == report["unresolved_wall_times"] == 1
    assert report["stations"]["a"] == {"expected": 4, "valid": 1, "missing": 2, "suspect": 1, "completeness": 0.5}
    for row in observations:
        validate("Observation", row)


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -1])
def test_invalid_is_missing(bad):
    source = replace(FLOW, end=FLOW.start + STEP)
    assert list(align([(FLOW.start, (bad,))], source, ["a"], Counter())) == [(FLOW.start, (None,))]


@pytest.mark.parametrize("offset", [timedelta(seconds=1), -STEP, FLOW.end - FLOW.start])
def test_reject_bad_grid(offset):
    with pytest.raises(ValueError, match="grid"):
        list(align([(FLOW.start + offset, (1,))], FLOW, ["a"], Counter()))


def test_duplicate_conflict():
    with pytest.raises(ValueError, match="Conflicting"):
        list(align([(FLOW.start, (3,)), (FLOW.start, (4,))], FLOW, ["a"], Counter()))


def test_dst():
    assert utc_time(datetime(2019, 3, 10, 2, 30)) is None
    assert utc_time(datetime(2019, 11, 3, 1, 30)) is None
    assert utc_time(datetime(2017, 3, 12, 1, 55)) + STEP == utc_time(datetime(2017, 3, 12, 3))
    assert utc_time(datetime(2019, 7, 1)) == datetime(2019, 7, 1, 7, tzinfo=UTC)


def test_manifest_and_source_guards(tmp_path):
    validate("DatasetManifest", json.loads((ROOT / "data/manifests/pems-bay.json").read_text()))
    assert len(set(SR87)) == 11
    with pytest.raises(ValueError, match="external"):
        run("largest", ROOT)
    (tmp_path / "PEMS-BAY.csv").write_text("unknown")
    with pytest.raises(ValueError, match="manifest"):
        run("pems-bay", tmp_path)
    assert not (tmp_path / "sensors").exists()
