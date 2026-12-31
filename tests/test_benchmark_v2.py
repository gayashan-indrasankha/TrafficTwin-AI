import csv
import hashlib
import json
import math
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import pytest

from backend.app.services.contracts import contract_problems
from simulation.benchmark import report_v2, truck_pilot, v2

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "simulation/benchmark/results"


def test_frozen_design():
    plan = json.loads((RESULTS / "split.json").read_bytes())
    assert plan["points"] == v2.design()
    assert plan["protocol_commit"].startswith("7a92834")
    points = plan["points"]
    for key, base, width in [
        ("demand_vph", 300, 10),
        ("detour_speed_kmh", 20, 0.25),
        ("heavy_vehicle_share", 0, 0.2 / 120),
    ]:
        assert sorted(p["factors"][key] for p in points) == pytest.approx(
            [base + (i + 0.5) * width for i in range(120)]
        )
    for p in points:
        i = p["demand_stratum"]
        assert p["split"] == (
            "v2_high_demand" if i >= 100 else "v2_in_range" if i % 5 == 4 else "val" if i % 5 == 2 else "train"
        )
    batch = list(v2.jobs(points))
    assert Counter(s for _, s, _ in batch) == {"train": 600, "val": 200, "v2_high_demand": 200, "v2_in_range": 200}
    assert len({(i, j["seed"], tuple(j["closed_edges"])) for i, _, j in batch}) == 1200
    points[0]["point_id"] = points[1]["point_id"]
    with pytest.raises(ValueError):
        list(v2.jobs(points))


def test_variable_speed(tmp_path, monkeypatch):
    monkeypatch.setattr(v2.runner, "sumo_binary", lambda n: n)
    monkeypatch.setattr(v2.six_node.subprocess, "run", lambda *a, **kw: None)
    _, _, spec = next(v2.jobs(v2.design()))
    assert not contract_problems("ScenarioSpec", spec)
    truck_pilot.prepare(spec, tmp_path, variable_speed=True)
    for edge in ET.parse(tmp_path / "edges.xml").findall("edge"):
        speed = float(edge.get("speed"))
        if edge.get("id") in ("AC", "CD", "DB"):
            assert speed * 3.6 == pytest.approx(spec["factors"]["detour_speed_kmh"])
        else:
            assert speed == 13.89


def test_weighted_noise_keeps_closures_separate():
    rows = [
        {"point_id": pid, "ab_closed": closed, "x": v, "run_status": status}
        for pid, closed, values, status in [
            (0, 0, [0, 2], "completed"),
            (0, 1, [9, 10, 11], "partial"),
            (1, 1, [4, None, float("nan")], "partial"),
            (2, 1, [8], "failed"),
        ]
        for v in values
    ]
    assert report_v2.noise(rows, "x") == {
        "noise": pytest.approx(math.sqrt(7 / 5)),
        "groups": 2,
        "rows": 5,
        "excluded_groups": 2,
        "excluded_rows": 4,
    }
    assert report_v2.noise(rows[-1:], "x")["noise"] is None


def test_published_benchmark():
    manifest = json.loads((ROOT / "data/manifests/six_node_benchmark_v2.json").read_bytes())
    assert not contract_problems("DatasetManifest", manifest)
    table = RESULTS / "benchmark_v2.csv"
    assert manifest["checksum"] == "sha256:" + hashlib.sha256(table.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    with table.open(newline="") as f:
        rows = list(csv.DictReader(f))
    assert len({r["run_id"] for r in rows}) == 1200
    for row, (pid, split, spec) in zip(rows, v2.jobs(v2.design()), strict=True):
        assert (int(row["point_id"]), row["split"], int(row["seed"])) == (pid, split, spec["seed"])
        assert int(row["ab_closed"]) == int(bool(spec["closed_edges"]))
        assert all(float(row[k]) == v for k, v in spec["factors"].items())
        assert row["loaded"] == row["arrived"] and row["teleport_count"] == "0"
        if spec["closed_edges"]:
            assert row["trips_via_detour"] == row["arrived"]
        for key in report_v2.TARGETS:
            row[key] = float(row[key])
    summary = json.loads((RESULTS / "noise.json").read_bytes())
    for split, states in summary["noise_by_split"].items():
        for state, closed in [("all", None), ("open", "0"), ("closed", "1")]:
            subset = [r for r in rows if r["split"] == split and (closed is None or r["ab_closed"] == closed)]
            for key in report_v2.TARGETS:
                assert report_v2.noise(subset, key) == states[state][key]


def test_no_overwrite_or_repo_data(tmp_path):
    with pytest.raises(FileExistsError):
        v2.generate(tmp_path)
    with pytest.raises(ValueError):
        v2.generate(ROOT / "runs")
