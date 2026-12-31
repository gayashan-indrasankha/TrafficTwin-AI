"""Run a prepared network in a private directory. Keep raw files outside Git."""

import json
import math
import os
import shutil
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET
from collections.abc import Callable
from pathlib import Path
from threading import BoundedSemaphore

from backend.app.services.contracts import contract_problems
from backend.app.settings import REPO_ROOT
from simulation import six_node
from simulation.metrics import read_metrics

_SLOTS = BoundedSemaphore(2)


def sumo_binary(name: str) -> str:
    """Resolve a trusted tool name from the wheel or a system installation."""
    try:
        import sumo
    except ImportError:
        pass
    else:
        path = Path(sumo.SUMO_HOME) / "bin" / (name + (".exe" if os.name == "nt" else ""))
        if path.is_file():
            return str(path)
    path_name = shutil.which(name)
    if not path_name:
        raise FileNotFoundError(f"{name} not installed")
    return str(Path(path_name).resolve())


class RunFailed(RuntimeError):
    """A simulator or output failure without sufficient counters for a result."""

    run_status = "failed"

    def __init__(self, work: Path, reason: str):
        self.work = work
        super().__init__(f"{work.name}: {reason}")


def run_scenario(scenario: dict, *, output_root: Path, timeout_s: float = 60) -> dict:
    """Run six-node-v1 with externally supplied storage and fixed routing policy."""
    if errors := contract_problems("ScenarioSpec", scenario):
        raise ValueError(errors)
    six_node.validate(scenario)
    return _run_prepared(
        scenario,
        output_root=output_root,
        timeout_s=timeout_s,
        prepare=lambda spec, work: six_node.prepare(spec, work, sumo_binary("netconvert")),
        is_detour=six_node.is_detour,
    )


def _run_prepared(
    scenario: dict,
    *,
    output_root: Path,
    prepare: Callable[[dict, Path], int],
    is_detour: Callable[[ET.Element], bool],
    detectors: bool = False,
    timeout_s: float = 60,
) -> dict:
    """Trusted prepare writes network.net.xml and routes.rou.xml and returns requested count.

    Only scenario comes from clients. The caller supplies the network adapter
    and storage location. timeout_s bounds the SUMO processes after preparation.
    """
    if errors := contract_problems("ScenarioSpec", scenario):
        raise ValueError(errors)
    payload = json.dumps(scenario, allow_nan=False)
    if not math.isfinite(timeout_s) or not 0 < timeout_s <= 60:
        raise ValueError("SUMO timeout must be in (0, 60] seconds")
    root = output_root.resolve()
    if root.is_relative_to(REPO_ROOT):
        raise ValueError("Keep SUMO artifacts outside the repository")
    root.mkdir(parents=True, exist_ok=True)
    with _SLOTS:
        work = Path(tempfile.mkdtemp(prefix="sumo-", dir=root))
        (work / "scenario.json").write_text(payload, encoding="utf-8")
        try:
            requested = prepare(json.loads(payload), work)
            if type(requested) is not int or requested < 0:
                raise ValueError("Adapter must provide a nonnegative requested count")
            binary = sumo_binary("sumo")
            deadline = time.monotonic() + timeout_s
            with (work / "sumo.log").open("w", encoding="utf-8") as log:
                version = subprocess.run(
                    [binary, "--version"],
                    cwd=work,
                    check=True,
                    timeout=timeout_s,
                    stdout=subprocess.PIPE,
                    stderr=log,
                    text=True,
                ).stdout.splitlines()
                if not version:
                    raise ValueError("Missing SUMO version")
                command = [
                    binary,
                    "-n",
                    "network.net.xml",
                    "-r",
                    "routes.rou.xml",
                    "--seed",
                    str(int(scenario["seed"])),
                    "--end",
                    str(int(scenario["sim_end_s"])),
                    "--tripinfo-output",
                    "tripinfo.xml",
                    "--tripinfo-output.write-unfinished",
                    "true",
                    "--statistic-output",
                    "stats.xml",
                    "--time-to-teleport",
                    "300",
                    "--no-step-log",
                    "true",
                ]
                if detectors:
                    command.extend(
                        [
                            "--additional-files",
                            "loops.add.xml",
                            "--queue-output",
                            "queues.xml",
                            "--queue-output.period",
                            "3599",
                        ]
                    )
                start = time.monotonic()
                subprocess.run(
                    command,
                    cwd=work,
                    check=True,
                    timeout=max(0, deadline - start),
                    stdout=log,
                    stderr=subprocess.STDOUT,
                )
                runtime = time.monotonic() - start
            result = {
                "schema_version": "1.0",
                "label": "simulated",
                "scenario": json.loads(payload),
                "run_id": work.name,
                "requested": requested,
                "runtime_s": runtime,
                "sumo_version": version[0],
                **read_metrics(work, is_detour),
            }
            if (
                scenario["network_id"] == "six-node"
                and "AB" in scenario["closed_edges"]
                and result["trips_via_detour"] != result["arrived"]
            ):
                result["run_status"] = "failed"
            if errors := contract_problems("SimulationResult", result):
                raise ValueError(errors)
            (work / "result.json").write_text(json.dumps(result, allow_nan=False), encoding="utf-8")
            return result
        except (OSError, subprocess.SubprocessError, ET.ParseError, KeyError, ValueError, OverflowError) as exc:
            (work / "failure.json").write_text(
                json.dumps({"run_status": "failed", "error": str(exc)}), encoding="utf-8"
            )
            raise RunFailed(work, str(exc)) from exc
