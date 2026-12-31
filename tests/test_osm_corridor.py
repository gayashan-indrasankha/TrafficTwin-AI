import hashlib
import json
import os
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from backend.app.services.contracts import contract_problems
from simulation.osm import corridor
from simulation.osm.build import shortest
from simulation.osm.check import scenario


def test_osm_manifest():
    path = Path(__file__).resolve().parents[1] / "data/manifests/sr87-osm.json"
    manifest = json.loads(path.read_bytes())
    assert not contract_problems("DatasetManifest", manifest)
    assert manifest["label"] == "observed"
    assert corridor.BUNDLE["network_sha256"] in " ".join(manifest["limitations"])
    assert manifest["period"]["start_utc"] == manifest["period"]["end_utc"]
    if root := os.getenv("TT_SR87_TEST_DATA"):
        corridor.network_path(Path(root))
        source = Path(root) / "sr87/roads.osm.xml"
        if source.exists():
            assert manifest["checksum"] == "sha256:" + hashlib.sha256(source.read_bytes()).hexdigest()
            meta = ET.parse(source).find("meta")
            assert meta.get("osm_base") == manifest["period"]["start_utc"]


def test_map(client):
    item = client.get("/api/v1/networks/sr87-n").json()
    assert not contract_problems("NetworkSpec", item)
    assert item in client.get("/api/v1/networks").json()
    assert client.get("/api/v1/networks/unknown").status_code == 404
    ids = {e["id"] for e in item["edges"]}
    assert len(item["eligible_closures"]) >= 5
    direct = corridor.ROUTES["open"]
    for key in item["eligible_closures"]:
        route = corridor.ROUTES[key]
        assert key in direct and key not in route
        assert set(route) <= ids and set(direct) <= ids
        assert (route[0], route[-1]) == (direct[0], direct[-1])


def test_disconnected_and_refused(client, monkeypatch):
    graph = {"s": ["a", "b"], "a": ["t"], "b": ["t"]}
    costs = {"a": 1, "b": 2, "t": 1}
    assert shortest(graph, costs, "s", "t", "a") == ["s", "b", "t"]
    with pytest.raises(ValueError, match="No passenger"):
        shortest(graph, costs, "s", "t", "t")
    for change in [
        {"closed_edges": ["AB"]},
        {"closed_edges": corridor.NETWORK["eligible_closures"][:2]},
        {"network_version": "other"},
        {"demand_vph": 0},
        {"seed": 2**32},
        {"route_policy": "other"},
    ]:
        assert client.post("/api/v1/simulations", json=scenario() | change).status_code == 422
    monkeypatch.setitem(corridor.ROUTES, "open", [])
    assert client.post("/api/v1/simulations", json=scenario()).json()["error"]["code"] == "no_route"


def test_missing_import(client, settings, tmp_path):
    settings.data_dir = tmp_path
    assert client.post("/api/v1/simulations", json=scenario()).status_code == 503


def test_closed_lanes_and_flow(tmp_path):
    edge = corridor.NETWORK["eligible_closures"][0]
    src = tmp_path / "src.xml"
    src.write_text(f'<net><edge id="{edge}"><lane allow="passenger"/><lane/></edge></net>')
    assert corridor.prepare(scenario(edge), tmp_path, src) == 75
    lanes = ET.parse(tmp_path / "network.net.xml").findall("edge/lane")
    assert all(l.get("disallow") == "all" and l.get("allow") is None for l in lanes)
    assert edge not in ET.parse(tmp_path / "routes.rou.xml").find("route").get("edges").split()


@pytest.mark.sumo
@pytest.mark.parametrize("edge", [None, *corridor.NETWORK["eligible_closures"]])
def test_imported_corridor_api(edge, client, settings, tmp_path):
    if not os.getenv("TT_SR87_TEST_DATA"):
        pytest.skip("Set TT_SR87_TEST_DATA to the prepared external data root")
    settings.data_dir = Path(os.environ["TT_SR87_TEST_DATA"])
    settings.simulation_dir = tmp_path
    response = client.post("/api/v1/simulations", json=scenario(edge))
    assert response.status_code == 202, response.text
    deadline = time.monotonic() + 80
    while time.monotonic() < deadline:
        status = client.get("/api/v1/jobs/" + response.json()["job_id"]).json()
        if status["state"] in ("succeeded", "failed"):
            break
        time.sleep(0.1)
    assert status["state"] == "succeeded", status
    result = client.get("/api/v1/simulations/" + status["result_ref"]).json()
    assert not contract_problems("SimulationResult", result)
    assert result["run_status"] == "completed"
    assert result["requested"] == result["arrived"] == 75
    assert result["trips_via_detour"] == (75 if edge else 0)
