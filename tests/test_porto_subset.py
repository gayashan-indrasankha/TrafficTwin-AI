"""Tests for the bounded Porto source selection, using synthetic trips only."""

import csv
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from zipfile import ZipFile

import pytest
from jsonschema import Draft202012Validator

from ingestion.gps.porto_subset import REPO_ROOT, main, select_subset

FIXTURE = Path(__file__).resolve().parents[1] / "data" / "fixtures" / "porto_trips_synthetic.csv"
START = datetime(2013, 7, 1, tzinfo=UTC)
END = datetime(2013, 9, 1, tzinfo=UTC)
FIELDS = ["TRIP_ID", "TIMESTAMP", "MISSING_DATA", "POLYLINE"]


def make_zip(path: Path, rows: list[dict[str, str]], fields: list[str] = FIELDS) -> None:
    import io

    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)
    with ZipFile(path, "w") as archive:
        archive.writestr("train.csv", stream.getvalue())


def trip(trip_id: str, timestamp: datetime, missing: str = "False") -> dict[str, str]:
    return {
        "TRIP_ID": trip_id,
        "TIMESTAMP": str(int(timestamp.timestamp())),
        "MISSING_DATA": missing,
        "POLYLINE": "[[-8.6,41.1],[-8.61,41.11]]",
    }


def test_window_is_half_open_and_missing_trips_are_excluded(tmp_path: Path) -> None:
    source = tmp_path / "train.csv.zip"
    output = tmp_path / "subset.csv"
    make_zip(
        source,
        [
            trip("before", datetime(2013, 6, 30, 23, 59, 59, tzinfo=UTC)),
            trip("start", START),
            trip("missing", START, "True"),
            trip("last", datetime(2013, 8, 31, 23, 59, 59, tzinfo=UTC)),
            trip("end", END),
        ],
    )
    assert select_subset(source, output, START, END) == {
        "source_rows": 5,
        "window_rows": 3,
        "missing_data_rows": 1,
        "subset_rows": 2,
    }
    with output.open(newline="", encoding="utf-8") as file:
        assert [row["TRIP_ID"] for row in csv.DictReader(file)] == ["start", "last"]


def test_committed_synthetic_fixture(tmp_path: Path) -> None:
    source = tmp_path / "train.csv.zip"
    with ZipFile(source, "w") as archive:
        archive.write(FIXTURE, "train.csv")
    output = tmp_path / "subset.csv"
    counts = select_subset(source, output, START, END)
    assert counts == {"source_rows": 3, "window_rows": 2, "missing_data_rows": 1, "subset_rows": 1}
    with output.open(newline="", encoding="utf-8") as file:
        assert [row["TRIP_ID"] for row in csv.DictReader(file)] == ["synthetic-001"]


@pytest.mark.parametrize("bad_value", ["", "unknown"])
def test_invalid_missing_flag_fails_without_output(tmp_path: Path, bad_value: str) -> None:
    source = tmp_path / "train.csv.zip"
    output = tmp_path / "subset.csv"
    make_zip(source, [trip("bad", START, bad_value)])
    with pytest.raises(ValueError, match="MISSING_DATA"):
        select_subset(source, output, START, END)
    assert not output.exists()
    assert not output.with_name("subset.csv.part").exists()


def test_missing_required_column_fails(tmp_path: Path) -> None:
    source = tmp_path / "train.csv.zip"
    output = tmp_path / "subset.csv"
    make_zip(source, [{"TRIP_ID": "a"}], ["TRIP_ID"])
    with pytest.raises(ValueError, match="source CSV must contain"):
        select_subset(source, output, START, END)
    assert not output.exists()


def test_invalid_timestamp_fails_without_output(tmp_path: Path) -> None:
    source = tmp_path / "train.csv.zip"
    output = tmp_path / "subset.csv"
    row = trip("bad", START)
    row["TIMESTAMP"] = "not-a-timestamp"
    make_zip(source, [row])
    with pytest.raises(ValueError, match="invalid TIMESTAMP"):
        select_subset(source, output, START, END)
    assert not output.exists()


def test_invalid_window_and_existing_output(tmp_path: Path) -> None:
    source = tmp_path / "train.csv.zip"
    output = tmp_path / "subset.csv"
    with pytest.raises(ValueError, match="timezone-aware and ordered"):
        select_subset(source, output, END, START)
    output.write_text("existing", encoding="utf-8")
    with pytest.raises(FileExistsError):
        select_subset(source, output, START, END)
    assert output.read_text(encoding="utf-8") == "existing"


def test_cli_rejects_data_dir_inside_repository(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TT_DATA_DIR", str(REPO_ROOT / "data"))
    monkeypatch.setattr(
        sys,
        "argv",
        ["porto_subset", "--source", "source.zip", "--output", "subset.csv", "--start", "2013-07-01", "--end", "2013-09-01"],
    )
    with pytest.raises(SystemExit, match="2"):
        main()


def test_porto_manifest_matches_shared_contract() -> None:
    root = Path(__file__).resolve().parents[1]
    manifest = json.loads((root / "data" / "manifests" / "porto.json").read_text(encoding="utf-8"))
    schema = json.loads((root / "contracts" / "DatasetManifest.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER).validate(manifest)
    assert manifest["dataset_id"] == "porto-taxi-2013-07-08-v1"
    assert manifest["label"] == "observed"
