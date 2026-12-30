import xml.etree.ElementTree as ET
from collections import defaultdict

from backend.app.services.contracts import contract_problems
from simulation.benchmark import truck_pilot as pilot


def test_pairs():
    pairs = defaultdict(list)
    for spec in pilot.scenarios():
        assert not contract_problems("ScenarioSpec", spec)
        factors = spec["factors"]
        key = (factors["demand_vph"], tuple(spec["closed_edges"]), spec["seed"], factors["detour_speed_kmh"])
        pairs[key].append(factors["heavy_vehicle_share"])
    assert len(pairs) == 20
    assert all(mixes == [0.0, 0.2] for mixes in pairs.values())


def test_flow_unchanged_across_mixes(tmp_path, monkeypatch):
    monkeypatch.setattr(pilot.runner, "sumo_binary", lambda name: name)
    monkeypatch.setattr(pilot.six_node.subprocess, "run", lambda *args, **kwargs: None)
    flows = []
    for spec in list(pilot.scenarios())[:2]:
        pilot.prepare(spec, tmp_path)
        routes = ET.parse(tmp_path / "routes.rou.xml")
        flows.append(routes.find("flow").attrib)
        assert routes.find("vTypeDistribution").get("vTypes") == "car truck"
        assert routes.find("vType[@id='truck']").get("speedFactor") == "0.9"
        assert routes.find("vTypeDistribution").get("probabilities").split()[1] == str(
            spec["factors"]["heavy_vehicle_share"]
        )
    assert flows[0] == flows[1]
