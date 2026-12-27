"""Synthetic validation scoring, common-mask and held-out access checks."""

import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from jsonschema import Draft202012Validator

from ingestion.sensors.grid import STEP
from ingestion.sensors.run import ROOT, SCHEMA
from ingestion.sensors.sources import SPEED, SR87
from ml.common.evaluation import SCHEMA_PATH
from ml.forecast_speed import validation


def example():
    times = [datetime(2017, 1, 1, tzinfo=UTC) + i * STEP for i in range(2068)]
    speeds = np.column_stack([np.arange(2068) + 1, np.arange(2068) + 10001]).astype(float)
    return times, speeds


def score(times, speeds):
    return validation.score_validation(
        times,
        speeds,
        start=times[2028],
        end=times[-1] + STEP,
        scheme="70-15-15",
        label="synthetic",
        stations=("a", "b"),
    )


def test_shared_scoring_hand_computed_linear_series_and_boundary_targets():
    times, speeds = example()
    scores, coverage, rows = score(times, speeds)
    assert len(rows) == 3 * 2 * 3
    for row in rows:
        expected = row["horizon_min"] // 5 if row["baseline"] == "persistence" else 2016
        assert row["MAE_kmh"] == pytest.approx(expected)
        assert row["RMSE_kmh"] == pytest.approx(expected)
        assert row["n"] == (80 if row["sensor"] == "overall" else 40)
    for horizon in ("3", "6", "12"):
        for counts in coverage[horizon]["stations"].values():
            assert counts["candidates"] == counts["scored"] == 40
            assert counts["first_target_utc"] == times[2028].strftime("%Y-%m-%dT%H:%M:%SZ")
            assert counts["last_target_utc"] == times[-1].strftime("%Y-%m-%dT%H:%M:%SZ")
    assert scores["baselines"][0]["model_id"] == "seasonal_week_utc"
    assert {m.get("group") for m in scores["metrics"]} == {None, "sensor:a", "sensor:b"}


def test_common_mask_excludes_missing_seasonal_history_from_both_baselines():
    times, speeds = example()
    # First validation target's week-earlier reading; not in any origin feature window.
    speeds[12, 0] = np.nan
    _, coverage, rows = score(times, speeds)
    for horizon in ("3", "6", "12"):
        a, b = (coverage[horizon]["stations"][s] for s in ("a", "b"))
        assert a["scored"] == 39 and a["baseline_missing_with_valid_target_and_features"] == 1
        assert b["scored"] == 40
    assert all(r["n"] == 39 for r in rows if r["sensor"] == "a")


def test_exclusions_are_disjoint_and_missing_target_not_filled():
    times, speeds = example()
    speeds[2033, 0] = np.nan
    _, coverage, rows = score(times, speeds)
    for info in coverage.values():
        a = info["stations"]["a"]
        assert a["target_missing"] == 1
        assert a["candidates"] == sum(
            a[k]
            for k in (
                "scored",
                "target_missing",
                "feature_ineligible_with_valid_target",
                "baseline_missing_with_valid_target_and_features",
            )
        )
        assert info["stations"]["b"]["scored"] == 40
    for horizon in (15, 30, 60):
        selected = [r for r in rows if r["sensor"] == "a" and r["horizon_min"] == horizon]
        assert selected[0]["n"] == selected[1]["n"]


def test_empty_sensor_common_mask_fails_instead_of_silently_omitting_sensor():
    times, speeds = example()
    speeds[:, 0] = np.nan
    with pytest.raises(ValueError, match="No common validation pairs for sensor a"):
        score(times, speeds)


@pytest.mark.parametrize("scheme", ["70-10-20", "70-15-15"])
def test_runner_only_reads_own_train_and_validation_and_writes_valid_artifact(tmp_path, monkeypatch, scheme):
    repo = tmp_path / "repo"
    (repo / "data/manifests").mkdir(parents=True)
    (repo / "docs/research").mkdir(parents=True)
    (repo / "docs/research/ML_PROTOCOL.md").write_text("synthetic protocol")
    base = tmp_path / "external"
    start = SPEED.start
    boundary, end = start + 2028 * STEP, start + 2068 * STEP
    manifest = {
        "dataset_id": "synthetic-speed-validation",
        "source_url": "https://example.com/synthetic",
        "licence": "CC0-1.0",
        "splits": {
            f"{scheme}.train": f"{start.isoformat()}/{boundary.isoformat()}",
            f"{scheme}.validation": f"{boundary.isoformat()}/{end.isoformat()}",
        },
    }
    (repo / "data/manifests/pems-bay-corridor.json").write_text(json.dumps(manifest))
    folder = base / "forecast_speed/splits" / scheme
    folder.mkdir(parents=True)
    for partition, first, last in (("train", 0, 2028), ("validation", 2028, 2068)):
        rows = [
            SPEED.observation(station, start + i * STEP, 1 + i, "valid", "synthetic")
            for i in range(first, last)
            for station in SR87
        ]
        pq.write_table(pa.Table.from_pylist(rows, schema=SCHEMA), folder / f"{partition}.parquet")
    (folder / "test.parquet").write_bytes(b"Forbidden held-out data")
    other = base / "forecast_speed/splits" / ("70-15-15" if scheme == "70-10-20" else "70-10-20")
    other.mkdir(parents=True)
    for partition in ("train", "validation", "test"):
        (other / f"{partition}.parquet").write_bytes(b"Forbidden other scheme")
    reader = pq.read_table
    opened = []

    def guarded(path, *args, **kwargs):
        path = Path(path)
        assert path in (folder / "train.parquet", folder / "validation.parquet")
        opened.append(path)
        return reader(path, *args, **kwargs)

    monkeypatch.setattr(pq, "read_table", guarded)
    monkeypatch.setattr(validation, "ROOT", repo)
    output = tmp_path / "artifacts" / scheme
    report = validation.run(base, scheme, output_dir=output, label="synthetic")
    assert opened == [folder / "train.parquet", folder / "validation.parquet"]
    artifact = json.loads((output / "evaluation_baselines_validation.json").read_text())
    schema = json.loads(SCHEMA_PATH.read_text())
    Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER).validate(artifact)
    assert artifact["label"] == "synthetic" and artifact["split"] == f"{scheme}.validation"
    assert artifact["environment"]["train_file_checksum"] == validation.checksum(opened[0])
    assert artifact["environment"]["target_end_utc_exclusive"] == end.strftime("%Y-%m-%dT%H:%M:%SZ")
    assert len(report["rows"]) == 72
    assert (output / "validation.md").is_file()
    assert json.loads((output / "coverage_validation.json").read_text())["coverage"] == report["coverage"]


def test_runner_rejects_repo_data_and_unknown_scheme():
    with pytest.raises(ValueError, match="external"):
        validation.run(ROOT, "70-15-15")
    with pytest.raises(ValueError, match="scheme"):
        validation.run(ROOT, "random")
