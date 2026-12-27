"""Synthetic fixtures independent of the TT-020 six-node configuration."""

import json
import subprocess
from pathlib import Path

import pytest

from backend.app.services.contracts import contract_problems
from backend.app.settings import REPO_ROOT
from simulation import runner
from simulation.metrics import read_metrics


@pytest.fixture
def spec():
    return json.loads((REPO_ROOT / "contracts/fixtures/ScenarioSpec.json").read_text())


def write_outputs(work, *, loaded=4, running=1, waiting=1, jumps=0, trips=""):
    (work / "stats.xml").write_text(
        f'<statistics><vehicles loaded="{loaded}" inserted="{loaded - waiting}" running="{running}" waiting="{waiting}"/>'
        f'<teleports total="{jumps}"/></statistics>'
    )
    (work / "tripinfo.xml").write_text(f"<tripinfos>{trips}</tripinfos>")


def arrivals():
    # Two arrivals, one in transit and one waiting outside.
    trips = (
        '<tripinfo id="a" arrival="12" duration="10" routeLength="100" departDelay="2" timeLoss="1"/>'
        '<tripinfo id="b" arrival="26" duration="20" routeLength="100" departDelay="6" timeLoss="3"/>'
        '<tripinfo id="c" arrival="-1"/>'
    )
    return trips


def test_partial_means_and_counts(tmp_path):
    write_outputs(tmp_path, trips=arrivals())
    result = read_metrics(tmp_path, lambda t: t.get("id") == "b")
    assert result == {
        "loaded": 4,
        "departed": 3,
        "arrived": 2,
        "unfinished": 2,
        "teleport_count": 0,
        "trips_via_detour": 1,
        "completion_rate": 0.5,
        "mean_speed_kmh": 27,
        "mean_entry_wait_s": 4,
        "mean_time_loss_s": 2,
        "mean_total_delay_s": 6,
        "mean_journey_time_s": 19,
        "run_status": "partial",
    }


@pytest.mark.parametrize("loaded,rate", [(0, None), (1, 0)])
def test_empty_means(tmp_path, loaded, rate):
    write_outputs(tmp_path, loaded=loaded, running=0, waiting=loaded)
    row = read_metrics(tmp_path, lambda _: False)
    assert row["completion_rate"] == rate
    assert all(v is None for k, v in row.items() if k.startswith("mean_"))


def test_invalid_output_and_teleports(tmp_path):
    write_outputs(tmp_path, trips=arrivals(), jumps=1)
    assert read_metrics(tmp_path, lambda _: False)["run_status"] == "failed"
    for trips in ("", arrivals() * 2, arrivals().replace('duration="10"', 'duration="nan"')):
        write_outputs(tmp_path, trips=trips)
        with pytest.raises(ValueError):
            read_metrics(tmp_path, lambda _: False)


def test_validate_before_launch(tmp_path, spec):
    options = {
        "output_root": tmp_path,
        "prepare": lambda *_: pytest.fail("unexpected launch"),
        "is_detour": lambda _: False,
    }
    for update in ({"seed": "1; echo test"}, {"sim_end_s": 3601}, {"demand_vph": float("inf")}):
        with pytest.raises(ValueError):
            runner._run_prepared(spec | update, **options)
    with pytest.raises(ValueError):
        runner._run_prepared(spec, timeout_s=61, **options)
    with pytest.raises(ValueError):
        runner._run_prepared(spec, **(options | {"output_root": REPO_ROOT}))
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("failure", ["timeout", "exit", "missing"])
def test_failed_process_keeps_logs(spec, tmp_path, monkeypatch, failure):
    def fake(cmd, **kw):
        assert isinstance(cmd, list) and not kw.get("shell")
        assert 0 < kw["timeout"] <= 60
        if "--version" in cmd:
            return subprocess.CompletedProcess(cmd, 0, "test version")
        assert cmd[cmd.index("--seed") + 1] == str(spec["seed"])
        if failure == "timeout":
            raise subprocess.TimeoutExpired(cmd, 1)
        if failure == "exit":
            raise subprocess.CalledProcessError(1, cmd)
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(runner, "sumo_binary", lambda _: "/test/sumo")
    monkeypatch.setattr(runner.subprocess, "run", fake)
    with pytest.raises(runner.RunFailed) as error:
        runner._run_prepared(spec, output_root=tmp_path, prepare=lambda *_: 1, is_detour=lambda _: False)
    work = error.value.work
    assert json.loads((work / "failure.json").read_text())["run_status"] == "failed"
    assert (work / "sumo.log").exists()
    assert not (work / "result.json").exists()


def tiny_network(scenario, work: Path):
    (work / "nodes.xml").write_text('<nodes><node id="a" x="0" y="0"/><node id="b" x="200" y="0"/></nodes>')
    (work / "edges.xml").write_text('<edges><edge id="road" from="a" to="b" speed="10"/></edges>')
    subprocess.run(
        [runner.sumo_binary("netconvert"), "-n", "nodes.xml", "-e", "edges.xml", "-o", "network.net.xml"],
        cwd=work,
        timeout=30,
        check=True,
    )
    (work / "routes.rou.xml").write_text(
        '<routes><vehicle id="one" depart="0"><route edges="road"/></vehicle></routes>'
    )
    return 1


@pytest.mark.sumo
def test_real_sumo_repeats(spec, tmp_path):
    spec["sim_end_s"] = 120
    rows = []
    for _ in range(2):
        row = runner._run_prepared(spec, output_root=tmp_path, prepare=tiny_network, is_detour=lambda _: False)
        assert not contract_problems("SimulationResult", row)
        assert row["run_status"] == "completed" and row["arrived"] == 1
        work = tmp_path / row["run_id"]
        assert json.loads((work / "result.json").read_text()) == row
        rows.append({k: v for k, v in row.items() if k not in ("run_id", "runtime_s")})
    assert len(list(tmp_path.iterdir())) == 2
    assert rows[0] == rows[1]


@pytest.fixture
def six(spec):
    return spec | {
        "network_id": "six-node",
        "network_version": "six-node-v1",
        "sim_end_s": 1800,
        "demand_vph": 300,
        "seed": 1,
    }


@pytest.mark.parametrize(
    "change", [{"closed_edges": ["SA"]}, {"network_version": "v0"}, {"route_policy": "other"}, {"sim_end_s": 899}]
)
def test_reject_unsupported_scenario(six, tmp_path, change):
    with pytest.raises(ValueError):
        runner.run_scenario(six | change, output_root=tmp_path)
    assert not list(tmp_path.iterdir())


@pytest.mark.sumo
@pytest.mark.parametrize("closed", [False, True])
def test_frozen_six_node(six, tmp_path, closed):
    from xml.etree import ElementTree as ET

    six["closed_edges"] = ["AB"] if closed else []
    rows = []
    for _ in range(2):
        result = runner.run_scenario(six, output_root=tmp_path)
        work = tmp_path / result["run_id"]
        assert (ET.parse(work / "network.net.xml").find("edge[@id='AB']") is None) == closed
        assert result["run_status"] == "completed"
        assert result["requested"] == 75
        assert result["loaded"] == result["arrived"] > 0
        assert result["trips_via_detour"] == (result["arrived"] if closed else 0)
        assert not contract_problems("SimulationResult", result)
        rows.append({k: v for k, v in result.items() if k not in ("run_id", "runtime_s")})
    assert rows[0] == rows[1]


@pytest.mark.parametrize(
    "closed_edges,second_length,status",
    [(["AB"], 1500, "failed"), (["AB"], 2100, "partial"), ([], 1500, "partial")],
)
def test_detour_required_only_for_arrivals_with_ab_closed(six, tmp_path, monkeypatch, closed_edges, second_length, status):
    six["closed_edges"] = closed_edges
    trips = arrivals().replace('routeLength="100"', 'routeLength="2100"', 1)
    trips = trips.replace('routeLength="100"', f'routeLength="{second_length}"')

    def fake(cmd, **kw):
        if "--tripinfo-output" in cmd:
            write_outputs(kw["cwd"], trips=trips)
        return subprocess.CompletedProcess(cmd, 0, "test version")

    monkeypatch.setattr(runner, "sumo_binary", lambda name: name)
    monkeypatch.setattr(runner.subprocess, "run", fake)
    result = runner.run_scenario(six, output_root=tmp_path)
    assert result["arrived"] == 2
    assert result["trips_via_detour"] == (2 if second_length == 2100 else 1)
    assert result["run_status"] == status
    assert json.loads((tmp_path / result["run_id"] / "result.json").read_text()) == result
