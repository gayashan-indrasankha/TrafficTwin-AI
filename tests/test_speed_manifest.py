"""Contract and end-to-end checks using only the committed synthetic fixture."""

import hashlib
import json
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import jsonschema
import pyarrow.parquet as pq
import pytest

from ingestion.sensors.grid import STEP
from ingestion.sensors.sources import SPEED, SR87, pems_bay
from ml.forecast_speed.prepare import prepare, run
from ml.forecast_speed.splits import PARTITIONS, SCHEMES, split_table

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "data/fixtures/pems_bay_corridor_synthetic.csv"


def manifest(name):
    return json.loads((ROOT / "data/manifests" / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", ["pems-bay-corridor.json", "pems_bay_corridor_synthetic.json"])
def test_speed_manifests_validate_against_existing_contract(name):
    schema = json.loads((ROOT / "contracts/DatasetManifest.schema.json").read_text())
    jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker()).validate(manifest(name))


def test_prepared_manifest_has_complete_contiguous_release_windows():
    prepared = manifest("pems-bay-corridor.json")
    original = manifest("pems-bay.json")
    assert prepared["label"] == "observed"
    assert prepared["dataset_id"] != original["dataset_id"]
    assert prepared["checksum"] != original["checksum"]  # Prepared Parquet, not the raw CSV.
    assert prepared["period"] == original["period"]
    assert prepared["licence"] == original["licence"]
    assert prepared["source_url"] == original["source_url"]
    assert prepared["interval_s"] == 300
    for scheme, expected_counts in [("70-15-15", [36481, 7818, 7817]), ("70-10-20", [36481, 5212, 10423])]:
        cursor = SPEED.start
        for name, expected in zip(PARTITIONS, expected_counts, strict=True):
            start, end = map(datetime.fromisoformat, prepared["splits"][f"{scheme}.{name}"].split("/"))
            assert start == cursor
            assert (end - start) // STEP == expected
            cursor = end
        assert cursor == SPEED.end


def test_committed_fixture_prepares_and_splits_with_declared_provenance(tmp_path):
    sample = manifest("pems_bay_corridor_synthetic.json")
    assert sample["label"] == "synthetic"
    assert sample["checksum"] == "sha256:" + hashlib.sha256(FIXTURE.read_bytes()).hexdigest()
    assert FIXTURE.stat().st_size < 4096
    assert b"\r" not in FIXTURE.read_bytes()
    start, end = [datetime.fromisoformat(sample["period"][name]) for name in ("start_utc", "end_utc")]
    source = replace(SPEED, start=start, end=end)
    path = tmp_path / "prepared.parquet"
    audit = prepare(pems_bay(FIXTURE), path, source=source, label="synthetic")
    assert sum(counts["zero_as_missing"] for counts in audit["stations"].values()) == 3
    assert sum(counts["source_missing"] for counts in audit["stations"].values()) == 3
    table = pq.read_table(path)
    rows = table.to_pylist()
    assert len(rows) == 220
    assert {row["location_id"] for row in rows} == set(SR87)
    assert {row["label"] for row in rows} == {"synthetic"}
    missing = {(row["location_id"], row["timestamp_utc"]) for row in rows if row["value"] is None}
    assert missing == {
        ("401129", "2017-03-12T09:30:00Z"),
        ("404451", "2017-03-12T09:40:00Z"),
        ("400178", "2017-03-12T09:45:00Z"),
        ("401957", "2017-03-12T10:20:00Z"),
        ("404452", "2017-03-12T10:45:00Z"),
        ("404453", "2017-03-12T11:00:00Z"),
    }
    observation = jsonschema.Draft202012Validator(
        json.loads((ROOT / "contracts/Observation.schema.json").read_text()), format_checker=jsonschema.FormatChecker()
    )
    for row in rows:
        observation.validate(row)
    for scheme in SCHEMES:
        parts, details = split_table(table, scheme, source=source)
        assert [part["value"].null_count for part in parts.values()] == [4, 1, 1]
        for name, window in details["partitions"].items():
            assert sample["splits"][f"{scheme}.{name}"] == f"{window['start_utc']}/{window['end_utc']}"


def test_production_preparation_rejects_synthetic_fixture_as_observed_source(tmp_path):
    (tmp_path / "PEMS-BAY.csv").write_bytes(FIXTURE.read_bytes())
    with pytest.raises(ValueError, match="Source does not match"):
        run(tmp_path)
    assert not (tmp_path / "forecast_speed").exists()
