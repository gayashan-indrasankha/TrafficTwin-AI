"""Hand-checked geometry, cleaning decisions and aggregate contract tests."""

import csv
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from ingestion.gps.clean import TripRejected, clean_file, clean_trip, haversine_km, parse_polyline

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "data" / "fixtures" / "gps_cleaning_synthetic.csv"


def sample_row(polyline: str = "[[0,0],[0,0.001],[0,0.002]]") -> dict[str, str]:
    return {
        "TRIP_ID": "synthetic-1",
        "CALL_TYPE": "B",
        "ORIGIN_STAND": "5",
        "TIMESTAMP": "1372636800",
        "MISSING_DATA": "False",
        "POLYLINE": polyline,
    }


def test_hand_calculated_distance_duration_speed_and_start_features() -> None:
    assert haversine_km((0, 0), (0, 1)) == pytest.approx(111.19508, abs=0.0001)
    clean = clean_trip(sample_row())
    assert clean["duration_s"] == 30
    assert clean["distance_km"] == pytest.approx(0.22239, abs=0.00001)
    assert clean["mean_speed_kmh"] == pytest.approx(26.6868, abs=0.001)
    assert clean["start_utc"] == "2013-07-01T00:00:00Z"
    assert clean["hour_utc"] == 0
    assert clean["weekday_utc"] == 0
    assert clean["destination_cell"] == "porto-g01-0-0"
    assert clean["call_type"] == "B"
    assert clean["taxi_stand_id"] == "5"
    assert clean["label"] == "observed"
    assert clean["workspace"] == "porto"


def test_later_positions_change_targets_but_not_start_features() -> None:
    first = clean_trip(sample_row("[[0,0],[0,0.001]]"))
    second = clean_trip(sample_row("[[0,0],[0,0.001],[0,0.002]]"))
    for field in ("start_utc", "origin_cell", "hour_utc", "weekday_utc", "call_type", "taxi_stand_id"):
        assert first[field] == second[field]
    assert first["duration_s"] != second["duration_s"]
    assert first["destination_cell"] == second["destination_cell"]


def test_destination_cell_uses_last_gps_point() -> None:
    clean = clean_trip(sample_row("[[0.009,0],[0.010,0]]"))
    assert clean["origin_cell"] == "porto-g01-0-0"
    assert clean["destination_cell"] == "porto-g01-1-0"


@pytest.mark.parametrize(
    ("polyline", "reason"),
    [
        ("not json", "invalid_polyline"),
        ("[]", "too_few_points"),
        ("[[0,0]]", "too_few_points"),
        ("[[0,0],[181,0]]", "invalid_coordinate"),
        ("[[0,0],[NaN,0]]", "invalid_coordinate"),
        ("[[0,0],[0,0]]", "near_zero_distance"),
        ("[[0,0],[0,0.008]]", "impossible_speed"),
        ("[[0,0],[0,0.02]]", "gps_jump"),
    ],
)
def test_bad_paths_are_rejected_with_reason(polyline: str, reason: str) -> None:
    with pytest.raises(TripRejected) as error:
        clean_trip(sample_row(polyline))
    assert error.value.reason == reason


def test_missing_data_and_invalid_timestamp_are_rejected() -> None:
    missing = sample_row()
    missing["MISSING_DATA"] = "True"
    with pytest.raises(TripRejected, match="missing_data"):
        clean_trip(missing)
    bad_time = sample_row()
    bad_time["TIMESTAMP"] = "no-time"
    with pytest.raises(TripRejected, match="invalid_timestamp"):
        clean_trip(bad_time)


def test_polyline_uses_longitude_then_latitude() -> None:
    assert parse_polyline("[[-8.612,41.14],[-8.611,41.14]]") == [(-8.612, 41.14), (-8.611, 41.14)]


def test_fixture_processing_and_aggregate_contract(tmp_path: Path) -> None:
    features = tmp_path / "features.csv"
    aggregates = tmp_path / "aggregates.jsonl"
    result = clean_file(FIXTURE, features, aggregates, min_trips=2)
    assert result == {
        "source_rows": 4,
        "kept_rows": 2,
        "removed_by_reason": {"gps_jump": 1, "missing_data": 1},
        "aggregate_groups_published": 1,
        "aggregate_trips_published": 2,
        "aggregate_groups_suppressed": 0,
    }
    with features.open(newline="", encoding="utf-8") as source:
        rows = list(csv.DictReader(source))
    assert [row["trip_id"] for row in rows] == ["synthetic-clean-001", "synthetic-clean-002"]
    assert rows[0]["duration_s"] == "30"
    assert rows[1]["duration_s"] == "15"
    assert rows[0]["destination_cell"]
    assert rows[1]["destination_cell"]
    aggregate = json.loads(aggregates.read_text(encoding="utf-8"))
    schema = json.loads((ROOT / "contracts" / "GpsAggregate.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER).validate(aggregate)
    assert aggregate["timestamp_utc"] == "2013-07-01T00:00:00Z"
    assert aggregate["count"] == 2


def test_sparse_aggregate_is_suppressed(tmp_path: Path) -> None:
    features = tmp_path / "features.csv"
    aggregates = tmp_path / "aggregates.jsonl"
    result = clean_file(FIXTURE, features, aggregates, min_trips=3)
    assert result["kept_rows"] == 2
    assert result["aggregate_groups_suppressed"] == 1
    assert result["aggregate_groups_published"] == 0
    assert aggregates.read_text(encoding="utf-8") == ""


def test_bad_source_does_not_leave_outputs(tmp_path: Path) -> None:
    source = tmp_path / "bad.csv"
    source.write_text("TRIP_ID\nsynthetic-1\n", encoding="utf-8")
    features = tmp_path / "features.csv"
    aggregates = tmp_path / "aggregates.jsonl"
    with pytest.raises(ValueError, match="source CSV must contain"):
        clean_file(source, features, aggregates)
    assert not features.exists()
    assert not aggregates.exists()


@pytest.mark.parametrize("name", ["porto_clean_features", "porto_clean_features_v2", "porto_hourly_aggregates"])
def test_derived_manifests_match_shared_contract(name: str) -> None:
    manifest = json.loads((ROOT / "data" / "manifests" / f"{name}.json").read_text(encoding="utf-8"))
    schema = json.loads((ROOT / "contracts" / "DatasetManifest.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER).validate(manifest)
    assert manifest["label"] == "observed"
