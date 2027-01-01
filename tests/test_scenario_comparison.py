import os
from pathlib import Path

import pytest

from backend.app.services import scenario_models
from backend.app.services.contracts import contract_problems

URL = "/api/v1/predictions/scenario"


def request_body(**options):
    scenario = {
        "schema_version": "1.0",
        "label": "synthetic",
        "network_id": "six-node",
        "network_version": "six-node-v1",
        "demand_vph": 600,
        "route_policy": "shortest",
        "sim_end_s": 1800,
        "seed": 42,
        "closed_edges": [],
    }
    return {"schema_version": "1.0", "label": "synthetic", "scenario": scenario | options}


def test_both_networks(client):
    networks = client.get("/api/v1/networks").json()
    assert {n["network_id"] for n in networks} == {"six-node", "sr87-n"}
    for n in networks:
        assert not contract_problems("NetworkSpec", n)
        assert client.get("/api/v1/networks/" + n["network_id"]).json() == n
        assert set(n["eligible_closures"]) <= {e["id"] for e in n["edges"]}


@pytest.mark.parametrize(
    "bad",
    [
        {"network_id": "sr87-n"},
        {"demand_vph": 299},
        {"demand_vph": 1401},
        {"sim_end_s": 3600},
        {"closed_edges": ["SA"]},
    ],
)
def test_invalid_domain(client, bad):
    assert client.post(URL, json=request_body(**bad)).json()["error"]["code"] == "unsupported_domain"


def test_missing_bundle_and_bad_request(client, settings, tmp_path):
    settings.data_dir = tmp_path
    assert client.post(URL, json={}).status_code == 400
    assert client.post(URL, json=request_body()).status_code == 503


def test_input_order_and_units(client, settings, tmp_path, monkeypatch):
    settings.data_dir = tmp_path

    class Linear:
        def predict(self, rows):
            assert rows == [[600, 1, 600]]
            return [33.0]

    meta = {"unit": "km/h", "input_order": ["demand_vph", "ab_closed", "demand_x_closure"]}
    monkeypatch.setattr(scenario_models, "load_bundle", lambda root: {"mean_speed_kmh": (meta, Linear())})
    result = client.post(URL, json=request_body(closed_edges=["AB"])).json()
    assert not contract_problems("SurrogateResult", result)
    assert result["predictions"]["mean_speed_kmh"] == 33
    assert result["units"]["mean_speed_kmh"] == "km/h"


@pytest.mark.skipif(not os.getenv("TT_MODEL_TEST_DATA"), reason="External TT-024 bundle required")
def test_local_bundle(client, settings):
    settings.data_dir = Path(os.environ["TT_MODEL_TEST_DATA"])
    for demand in [300, 1400]:
        for edges in [[], ["AB"]]:
            result = client.post(URL, json=request_body(demand_vph=demand, closed_edges=edges)).json()
            assert not contract_problems("SurrogateResult", result)
            assert len(result["predictions"]) == 3
