"""TT-090 API integration with synthetic inputs and the real TT-021 runner."""

import time

import pytest

from backend.app.routers import scenarios
from backend.app.services.contracts import contract_problems

SPEC = {
    "schema_version": "1.0",
    "label": "synthetic",
    "network_id": "six-node",
    "network_version": "six-node-v1",
    "closed_edges": [],
    "seed": 42,
    "sim_end_s": 1800,
    "route_policy": "shortest",
    "demand_vph": 600,
}
URL = "/api/v1/simulations"


def run(client, spec):
    response = client.post(URL, json=spec)
    assert response.status_code == 202
    job = response.json()
    assert not contract_problems("JobStatus", job)
    assert job["state"] == "queued"
    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        status = client.get("/api/v1/jobs/" + job["job_id"]).json()
        if status["state"] in ("succeeded", "failed"):
            assert not contract_problems("JobStatus", status)
            return status
        time.sleep(0.05)
    pytest.fail("Simulation did not finish")


@pytest.mark.sumo
@pytest.mark.parametrize("closed", [[], ["AB"]])
def test_real_six_node(client, settings, tmp_path, closed):
    settings.simulation_dir = tmp_path
    spec = {**SPEC, "closed_edges": closed}
    status = run(client, spec)
    assert status["state"] == "succeeded", status
    result = client.get(URL + "/" + status["result_ref"]).json()
    assert not contract_problems("SimulationResult", result)
    assert result["scenario"] == spec and result["run_id"] == status["result_ref"]
    assert result["arrived"] > 0 and result["run_status"] == "completed"
    assert result["trips_via_detour"] == (result["arrived"] if closed else 0)


def test_unsupported_input_and_unknown_id(client):
    assert client.post(URL, json={}).status_code == 400
    for change in [{"closed_edges": ["BT"]}, {"demand_vph": 5000}, {"sim_end_s": 50}, {"seed": 2**32}]:
        assert client.post(URL, json={**SPEC, **change}).status_code == 422
    assert client.get(URL + "/run-1").status_code == 404


def test_worker_failure_hides_paths(client, monkeypatch, settings, tmp_path):
    settings.simulation_dir = tmp_path

    def fail(*args, **kwargs):
        raise OSError("private-folder/missing")

    monkeypatch.setattr(scenarios, "run_scenario", fail)
    status = run(client, SPEC)
    assert status["state"] == "failed" and status["result_ref"] is None
    assert status["error"]["code"] == "simulation_failed" and "private-folder" not in str(status)


def test_corrupt_result_is_never_returned(client, settings, tmp_path):
    settings.simulation_dir = tmp_path
    folder = tmp_path / "simulations" / "sumo-abcdefgh"
    folder.mkdir(parents=True)
    (folder / "result.json").write_text('{"private":"hidden"}')
    response = client.get(URL + "/sumo-abcdefgh")
    assert response.status_code == 500 and "hidden" not in response.text
