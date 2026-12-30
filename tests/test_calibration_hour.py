import os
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
    flows = ET.parse(tmp_path / "routes.rou.xml").findall("flow")
    assert [(f.get("id"), int(f.get("number"))) for f in flows] == [("through", 810), ("bypass", 90)]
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
