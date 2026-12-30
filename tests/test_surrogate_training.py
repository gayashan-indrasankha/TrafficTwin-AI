import itertools
import json

import numpy as np
import pytest

from ml.surrogate import design, train


def sample():
    for demand, flag, seed in itertools.product(range(300, 1401, 100), [0, 1], range(1, 11)):
        split = "test" if demand in (600, 1100) else "val" if demand in (500, 1000) else "train"
        yield {
            "label": "simulated",
            "split": split,
            "demand_vph": str(demand),
            "seed": str(seed),
            "ab_closed": str(flag),
        }


def test_no_holdouts_or_identifiers():
    rows = design.development_rows("v1", sample())
    assert [len(rows[k]) for k in ("train", "val")] == [160, 40]
    assert all(len(x) == 2 and x[0] not in (600, 1100) for split in rows.values() for x, _ in split)
    assert design.FEATURES["v2"] == ["demand_vph", "detour_speed_kmh", "heavy_vehicle_share", "ab_closed"]


def test_reject_overlap_and_duplicates():
    rows = list(sample())
    with pytest.raises(ValueError):
        design.development_rows("v1", rows[:-1])
    with pytest.raises(ValueError):
        design.development_rows("v1", rows + [rows[0]])
    rows[0]["split"] = "val"
    with pytest.raises(ValueError):
        design.development_rows("v1", rows)


def test_mask_and_interaction():
    rows = [
        ((1, 1), {"run_status": s, "target": v})
        for s, v in [("completed", "2"), ("partial", "0"), ("failed", "3"), ("completed", "nan"), ("completed", "")]
    ]
    x, y = design.eligible(rows, "target")
    assert y.tolist() == [2, 0]
    assert train.model_inputs("linear", x).tolist() == [[1, 1, 1]] * 2
    assert train.model_inputs("linear", np.array([[900, 0]])).tolist() == [[900, 0, 0]]


def test_point_weighting_clamp_ties_and_zero_spread():
    x = np.array([[300, 25, 0.1, 0], [300, 25, 0.1, 0], [500, 25, 0.1, 0], [300, 25, 0.1, 1], [500, 25, 0.1, 1]])
    state = design.fit_baselines(x, np.array([1, 3, 6, 20, 40]))
    assert state["center"][0] == 400 and state["scale"][0] == 100
    p = design.predict_baselines(state, np.array([[400, 25, 0.1, 0], [800, 25, 0.1, 1], [200, 25, 0.1, 1]]))
    assert p["nearest"] == [2, 40, 20]
    assert p["piecewise"] == [4, 40, 20]
    assert p["closure_mean"] == pytest.approx([10 / 3, 30, 30])


def test_frozen_trial_selection_and_contracts(tmp_path):
    for version in design.FEATURES:
        folder = design.ROOT / "artifacts/surrogate"
        summary = json.loads((folder / f"selection_{version}.json").read_bytes())
        assert summary["completion_rate"]["fit"] is False
        for target in design.TARGETS:
            entry = summary["targets"][target]
            trials = entry["trials"]
            names = [n for n, _ in train.candidates()]
            baselines = ["global_mean", "closure_mean", "piecewise"] + (["nearest"] if version == "v2" else [])
            assert list(trials) == baselines + names
            assert entry["model_id"] == min(names, key=lambda n: trials[n]["MAE"])
            assert entry["baseline_id"] == min(baselines, key=lambda n: trials[n]["MAE"])
            for name in names:
                file = folder / f"evaluation_{version}_val_{target}_{name}.json"
                doc = json.loads(file.read_bytes())
                assert doc["split"] == "val"
                assert {m.get("group") for m in doc["metrics"]} == {None, "ab:open", "ab:closed"}
                train.evaluation.write_evaluation_artifact(tmp_path / file.name, doc)
