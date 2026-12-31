import os
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

from simulation.calibration import hour
from simulation.calibration.check import check
from simulation.calibration.mapping import IDS, project, stations
from simulation.osm.corridor import ROUTES


def test_ordered_mainline():
    assert [s["sensor_id"] for s in hour.STATIONS] == IDS
    position = -1
    for site in hour.STATIONS:
        assert site["offset_m"] <= 50 and 0 < site["fraction"] < 1
        value = ROUTES["open"].index(site["edge_id"]) + site["fraction"]
        assert value > position
        position = value
    error, fraction = project({"geometry": {"coordinates": [[0, 0], [0, 0.1], [0, 0.2]]}}, 0, 0.15)
    assert error == pytest.approx(0, abs=1e-7)
    assert fraction == pytest.approx(0.75)


@pytest.mark.parametrize(
    "values",
    [
        (0, 1, 0, 1),
        (600, 0, 0, 1),
        (600, 1, 1.2, 1),
        (600, 1, -0.2, 1),
        (600, float("nan"), 0, 1),
        (600, 1, 0, True),
        (6000, 2, 0, 1),
    ],
)
def test_invalid(values):
    with pytest.raises(ValueError):
        hour.parameters(*values)


def test_interval_coverage(tmp_path, monkeypatch):
    monkeypatch.setattr(hour, "STATIONS", [{"sensor_id": "station", "map_lanes": 2}])
    path = tmp_path / "counts.xml"
    root = ET.Element("detector")

    def add(i):
        ET.SubElement(root, "interval", id=f"station_{i}", begin="0", end="3600", nVehContrib=str(i * 5))
        ET.ElementTree(root).write(path)

    add(0)
    with pytest.raises(ValueError):
        hour.read_counts(path)
    add(1)
    assert hour.read_counts(path) == {"station": 5}
    add(1)
    with pytest.raises(ValueError):
        hour.read_counts(path)


def test_demands_and_routes(tmp_path, monkeypatch):
    monkeypatch.setattr(hour.corridor, "copy_network", lambda *args: None)
    monkeypatch.setattr(hour, "loops", lambda work: None)
    spec = hour.parameters(600, 1.5, 0.1, 17)
    assert hour.prepare(spec, tmp_path, None) == 900
    vehicles = ET.parse(tmp_path / "routes.rou.xml").findall("vehicle")
    assert Counter(v.get("route") for v in vehicles) == {"open": 810, hour.BYPASS: 90}
    assert sum(v.get("id").startswith("bypass.") for v in vehicles) == 90
    assert hour.BYPASS not in ROUTES[hour.BYPASS]


@pytest.mark.sumo
def test_real_detectors(tmp_path):
    if not os.getenv("TT_SR87_TEST_DATA"):
        pytest.skip("Set TT_SR87_TEST_DATA for real corridor runs")
    data = Path(os.environ["TT_SR87_TEST_DATA"])
    if (data / "ca_meta.csv").is_file():
        assert stations(data / "ca_meta.csv") == hour.STATIONS
    base, higher, split = check(data, tmp_path)
    assert len(base) == 11
    assert all(higher[k] > base[k] for k in IDS)
    assert split["404452"] < base["404452"]


@pytest.mark.parametrize("total,share", [(3600, 0), (3750, 0), (4000, 0), (4500, 0), (4500, 0.025), (6000, 1)])
def test_departures_fit_whole_seconds(tmp_path, monkeypatch, total, share):
    monkeypatch.setattr(hour.corridor, "copy_network", lambda *args: None)
    monkeypatch.setattr(hour, "loops", lambda work: None)
    assert hour.prepare(hour.parameters(total, 1, share, 17), tmp_path, None) == total
    vehicles = ET.parse(tmp_path / "routes.rou.xml").findall("vehicle")
    assert len(vehicles) == len({v.attrib["id"] for v in vehicles}) == total
    assert sum(v.attrib["route"] == hour.BYPASS for v in vehicles) == round(total * share)
    steps = [int(v.attrib["depart"]) for v in vehicles]
    assert steps == sorted(steps)
    assert steps[0] == 0 and steps[-1] == 3599


@pytest.mark.sumo
@pytest.mark.parametrize("multiplier", [1.25, 1.5])
def test_high_demand_no_bypass(tmp_path, multiplier):
    if not os.getenv("TT_SR87_TEST_DATA"):
        pytest.skip("Set TT_SR87_TEST_DATA for real corridor runs")
    record = hour.simulate_hour(
        data=Path(os.environ["TT_SR87_TEST_DATA"]),
        output_root=tmp_path,
        base_vph=3000,
        multiplier=multiplier,
        route_split=0,
        seed=17,
    )
    result = record["result"]
    assert result["loaded"] == result["requested"] == int(3000 * multiplier)
    assert result["teleport_count"] == 0
    assert set(record["counts"]) == set(IDS)


def test_grid_keeps_failed_seed_and_does_not_overwrite(tmp_path, monkeypatch):
    import json

    from simulation.calibration import grid

    assert len(set(grid.GRID)) == len(grid.GRID) == 45
    assert {share for _, share, _ in grid.GRID} == {0, 0.025, 0.05}
    assert {seed for _, _, seed in grid.GRID} == {17, 18, 19}
    monkeypatch.setattr(grid, "GRID", grid.GRID[:3])

    def fake_run(data, case):
        return {"seed": case[2], **({"error": "failed"} if case[2] == 18 else {})}

    monkeypatch.setattr(grid, "inspect_run", fake_run)
    output = tmp_path / "grid.jsonl"
    with pytest.raises(ValueError, match="1 failures"):
        grid.check_grid(tmp_path, output)
    with pytest.raises(FileExistsError):
        grid.check_grid(tmp_path, output)
    assert [json.loads(line) for line in output.read_text().splitlines()] == [
        {"seed": 17},
        {"seed": 18, "error": "failed"},
        {"seed": 19},
    ]
