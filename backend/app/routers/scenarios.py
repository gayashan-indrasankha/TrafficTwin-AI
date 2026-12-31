"""Road networks, SUMO simulations and surrogate estimates. Owner: Lasal (TT-027)."""

import json
import math
import re
from pathlib import Path

from fastapi import APIRouter

from backend.app.dependencies import JobRunnerDep, SettingsDep
from backend.app.errors import ApiError
from backend.app.jobs.models import JobStatus
from backend.app.jobs.runner import JobContext, JobFailed
from backend.app.services.contracts import contract_problems
from backend.app.services.scenario_models import estimate
from backend.app.settings import REPO_ROOT
from simulation import six_node
from simulation.osm import corridor
from simulation.runner import RunFailed, run_scenario

router = APIRouter(tags=["scenarios"])


def benchmark_network():
    edges = []
    for edge, speed in six_node.SPEEDS.items():
        points = [six_node.NODES[n] for n in edge]
        edges.append(
            {
                "id": edge,
                "length_m": math.dist(*points),
                "lanes": 1,
                "speed_kmh": speed * 3.6,
                "geometry": {"type": "LineString", "coordinates": [[x / 111320, y / 111320] for x, y in points]},
            }
        )
    return {
        "schema_version": "1.0",
        "label": "synthetic",
        "kind": "six_node",
        "workspace": "six-node",
        "network_id": "six-node",
        "version": "six-node-v1",
        "eligible_closures": ["AB"],
        "edges": edges,
        "attribution": "TrafficTwin synthetic schematic. Coordinates are illustrative.",
    }


@router.get("/networks")
def list_networks() -> list[dict]:
    return [benchmark_network(), corridor.NETWORK]


@router.get("/networks/{network_id}")
def get_network(network_id: str) -> dict:
    if network_id == corridor.NETWORK["network_id"]:
        return corridor.NETWORK
    if network_id == "six-node":
        return benchmark_network()
    raise ApiError(404, "network_not_found", "Unknown network.")


def _storage(settings: SettingsDep) -> Path:
    base = settings.simulation_dir or settings.data_dir or Path.home() / ".traffictwin"
    root = (base / "simulations").resolve()
    if root.is_relative_to(REPO_ROOT) or not root.is_relative_to(base.resolve()):
        raise ApiError(503, "storage_unavailable", "Simulation storage is unavailable.")
    return root


@router.post("/simulations", status_code=202)
def start_simulation(scenario: dict, runner: JobRunnerDep, settings: SettingsDep) -> JobStatus:
    """Validate before scheduling a six-node or an imported corridor run."""
    if contract_problems("ScenarioSpec", scenario):
        raise ApiError(400, "invalid_input", "Expected a valid ScenarioSpec.")
    osm = scenario["network_id"] == corridor.NETWORK["network_id"]
    try:
        if osm:
            corridor.validate(scenario)
            corridor.network_path(settings.data_dir)
        else:
            six_node.validate(scenario)
        if scenario["seed"] > 2147483647:
            raise ValueError
    except corridor.NoRoute as exc:
        raise ApiError(422, "no_route", "No through route. All requested traffic would be unserved.") from exc
    except OSError as exc:
        raise ApiError(503, "network_unavailable", "Build the SR-87 network in TT_DATA_DIR first.") from exc
    except ValueError as exc:
        raise ApiError(422, "unsupported_domain", "Use supported network settings and an eligible closure.") from exc
    root = _storage(settings)

    def work(context: JobContext) -> str:
        context.report_progress(0.1)
        try:
            if osm:
                result = corridor.run(scenario, output_root=root, data=settings.data_dir)
            else:
                result = run_scenario(scenario, output_root=root)
        except (RunFailed, OSError, ValueError) as exc:
            raise JobFailed("simulation_failed", "Check SUMO, netconvert and writable simulation storage.") from exc
        return result["run_id"]

    return runner.submit("simulation", "simulated", work)


@router.get("/simulations/{run_id}")
def get_simulation(run_id: str, settings: SettingsDep) -> dict:
    root = _storage(settings)
    missing = ApiError(404, "run_not_found", "No simulation result has this ID.")
    if not re.fullmatch(r"sumo-[a-z0-9_]{8}", run_id):
        raise missing
    path = root / run_id / "result.json"
    if path.resolve() != path or not path.is_file():
        raise missing
    try:
        result = json.loads(path.read_text(encoding="utf8"))
        if contract_problems("SimulationResult", result) or result["run_id"] != run_id:
            raise ValueError
    except (OSError, ValueError) as exc:
        raise ApiError(500, "invalid_result", "The simulation result could not be verified.") from exc
    return result


@router.post("/predictions/scenario")
def predict_scenario(payload: dict, settings: SettingsDep) -> dict:
    if contract_problems("SurrogateRequest", payload):
        raise ApiError(400, "invalid_input", "Expected a valid SurrogateRequest.")
    return estimate(payload["scenario"], settings.data_dir)
