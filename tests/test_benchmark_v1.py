"""TT-022 design, publication and failure checks without SUMO."""

import csv
import hashlib
import json
from collections import Counter
from itertools import product

import pytest

from backend.app.services.contracts import contract_problems
from simulation.benchmark import v1


def test_approved_design():
    plan = json.loads(v1.PLAN.read_bytes())
    jobs = list(v1.scenarios(plan))
    assert Counter(s for s, _ in jobs) == {"train": 160, "val": 40, "test": 40}
    assert {(x["demand_vph"], x["seed"], bool(x["closed_edges"])) for _, x in jobs} == set(
        product(range(300, 1401, 100), range(1, 11), (True, False))
    )
    for split, x in jobs:
        assert not contract_problems("ScenarioSpec", x)
        assert x["sim_end_s"] == 1800 and x["network_version"] == "six-node-v1"
        assert x["closed_edges"] in ([], ["AB"])
        d = x["demand_vph"]
        assert split == ("test" if d in (600, 1100) else "val" if d in (500, 1000) else "train")


@pytest.mark.parametrize("change", ["leak", "swap", "approval"])
def test_reject_plan_drift(change):
    plan = json.loads(v1.PLAN.read_bytes())
    if change == "leak":
        plan["demand_vph"]["train"].append(600)
    elif change == "swap":
        plan["demand_vph"].update(test=[500, 1000], val=[600, 1100])
    else:
        plan["protocol_commit"] = ""
    with pytest.raises(ValueError, match="protocol"):
        list(v1.scenarios(plan))


@pytest.mark.parametrize("failed", [False, True])
def test_publish(tmp_path, monkeypatch, failed):
    out = tmp_path / "dataset"

    def simulate(spec, output_root):
        assert (out / v1.PLAN.name).read_bytes() == v1.PLAN.read_bytes()
        return {
            "scenario": spec,
            "sumo_version": "Eclipse SUMO sumo 1.29.0",
            "run_status": "failed" if failed and spec["seed"] == 1 else "completed",
            "label": "simulated",
        }

    monkeypatch.setattr(v1, "run_scenario", simulate)
    if failed:
        with pytest.raises(ValueError, match="Investigate"):
            v1.generate(out)
        assert not (out / "manifest.json").exists()
        return
    v1.generate(out)
    manifest = json.loads((out / "manifest.json").read_bytes())
    assert not contract_problems("DatasetManifest", manifest)
    path = out / "runs.csv"
    assert manifest["checksum"] == "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()
    with path.open(newline="") as f:
        assert Counter(row["split"] for row in csv.DictReader(f)) == v1.COUNTS
    with pytest.raises(FileExistsError):
        v1.generate(out)
