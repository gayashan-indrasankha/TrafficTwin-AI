"""Synthetic arithmetic fixtures, not experiment results."""

import json
import math
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, ValidationError

from ml.common.evaluation import (
    SCHEMA_PATH,
    baseline_comparison,
    evaluate_regression,
    per_group_metrics,
    regression_metrics,
    regression_plots,
    write_evaluation_artifact,
)


def test_hand_computed_metrics():
    # Truth mean=3, SSE=6, SST=8, absolute error sum=4.
    assert regression_metrics([1, 3, 5], [2, 2, 7]) == pytest.approx({"MAE": 4 / 3, "RMSE": math.sqrt(2), "R2": 0.25})
    assert regression_metrics([1, 3, 5], [1, 3, 5]) == {"MAE": 0, "RMSE": 0, "R2": 1}
    assert regression_metrics([1, 3], [5, 7])["R2"] == -15


@pytest.mark.parametrize("actual,predicted", [([2], [3]), ([2, 2], [2, 2]), ([2, 2], [3, 4])])
def test_undefined_r2(actual, predicted):
    assert regression_metrics(actual, predicted)["R2"] is None


def test_constant_target_r2_with_rounded_mean():
    # Synthetic completion rates: summing 49 copies of 1/49 rounds the mean.
    scores = regression_metrics([1.0] * 49, [0.99] * 49)
    assert scores["R2"] is None
    assert scores["MAE"] == pytest.approx(0.01)
    assert scores["RMSE"] == pytest.approx(0.01)


@pytest.mark.parametrize(
    "actual,predicted",
    [
        ([], []),
        ([1], [1, 2]),
        ([None], [1]),
        ([1], [float("nan")]),
        ([float("inf")], [1]),
        ([True], [1]),
        (["1"], [1]),
        ([[1]], [[1]]),
        ([1e308, -1e308], [-1e308, 1e308]),
    ],
)
def test_reject_invalid_pairs(actual, predicted):
    with pytest.raises(ValueError):
        regression_metrics(actual, predicted)


def test_per_group_hand_computed():
    # Interleaved groups verify membership rather than contiguous slicing.
    result = per_group_metrics([1, 10, 3, 14], [2, 8, 2, 16], ["a", "b", "a", "b"])
    assert result["a"] == pytest.approx({"MAE": 1, "RMSE": 1, "R2": 0})
    assert result["b"] == pytest.approx({"MAE": 2, "RMSE": 2, "R2": 0})


@pytest.mark.parametrize("groups", [["a"], ["a", ""], ["a", None], ["a", 1]])
def test_invalid_groups(groups):
    with pytest.raises(ValueError):
        per_group_metrics([1, 2], [1, 2], groups)


def test_baseline_win_and_alignment():
    table = baseline_comparison([1, 3], {"rf": [5, 7], "persistence": [1, 3]}, model_id="rf")
    assert [row["role"] for row in table] == ["model", "baseline"]
    assert [row["MAE"] for row in table] == [4, 0]
    for predictions in ({"rf": [1, 2]}, {"other": [1, 2], "base": [1, 2]}, {"rf": [1, 2], "base": [1]}):
        with pytest.raises(ValueError):
            baseline_comparison([1, 3], predictions, model_id="rf")


def artifact(experiment="RQ2"):
    evaluation = evaluate_regression(
        [1, 3, 5],
        {"rf": [2, 2, 7], "persistence": [1, 3, 5]},
        model_id="rf",
        target="speed_kmh",
        unit="km/h",
        groups=["sensor:a", "sensor:a", "sensor:b"],
        horizon_min=15,
    )
    return {
        "schema_version": "1.0",
        "label": "synthetic",
        "experiment": experiment,
        "dataset_id": "synthetic-arithmetic-fixture",
        "split": "validation",
        "model_id": "rf",
        "environment": {"python": "3.11", "seed": "42", "workspace": "bay-area"},
        **evaluation,
    }


def test_metric_records_and_undefined_limitation():
    payload = artifact()
    metrics = payload["metrics"]
    assert metrics[0] == {"target": "speed_kmh", "unit": "km/h", "metric": "MAE", "value": 4 / 3, "horizon_min": 15}
    assert metrics[2]["unit"] == "1"
    assert not any(m["metric"] == "R2" and m.get("group") == "sensor:b" for m in metrics)
    assert len(payload["limitations"]) == 2  # Both models' singleton group.
    assert all("sensor:b" in limitation and "omitted" in limitation for limitation in payload["limitations"])
    assert payload["baselines"][0]["metrics"][0]["value"] == 0


@pytest.mark.parametrize("horizon", [0, 20, True, 15.0])
def test_invalid_horizon(horizon):
    with pytest.raises(ValueError):
        evaluate_regression(
            [1, 2], {"rf": [1, 2], "base": [1, 2]}, model_id="rf", target="speed_kmh", unit="km/h", horizon_min=horizon
        )


@pytest.mark.parametrize("experiment", ["RQ1", "RQ2", "RQ3", "RQ5", "RQ6"])
def test_artifact_round_trip(tmp_path, experiment):
    payload = artifact(experiment)
    if experiment == "RQ3":
        # Custom count/throughput records use the same writer.
        payload["metrics"].append(
            {
                "target": "vehicle_count",
                "metric": "relative_error",
                "value": 0.1,
                "unit": "1",
                "group": "direction:north",
            }
        )
        payload["metrics"].append({"target": "processing", "metric": "FPS", "value": 12, "unit": "frames/s"})
    path = write_evaluation_artifact(tmp_path / "nested" / "evaluation.json", payload)
    reloaded = json.loads(path.read_text(encoding="utf-8"))
    assert reloaded == payload
    Draft202012Validator(json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))).validate(reloaded)


@pytest.mark.parametrize(
    "change,error",
    [
        ({"baselines": []}, ValidationError),
        ({"label": "live"}, ValidationError),
        ({"extra": True}, ValidationError),
        ({"experiment": "RQ4"}, ValidationError),
        ({"metrics": [{"target": "x", "metric": "MAE", "unit": "s", "value": None}]}, ValidationError),
        ({"metrics": [{"target": "x", "metric": "MAE", "unit": "s", "value": float("nan")}]}, ValueError),
        ({"metrics": [{"target": "x", "metric": "MAE", "unit": "s", "value": float("inf")}]}, ValueError),
    ],
)
def test_invalid_artifact_preserves_destination(tmp_path, change, error):
    path = tmp_path / "evaluation.json"
    path.write_text("previous result", encoding="utf-8")
    with pytest.raises(error):
        write_evaluation_artifact(path, {**artifact(), **change})
    assert path.read_text(encoding="utf-8") == "previous result"
    assert list(tmp_path.iterdir()) == [path]


def test_write_failure_preserves_previous_artifact_and_cleans_temp(tmp_path, monkeypatch):
    path = tmp_path / "evaluation.json"
    path.write_text("previous result", encoding="utf-8")

    def fail_replace(source, destination):
        raise PermissionError("destination is locked")

    monkeypatch.setattr("ml.common.evaluation.os.replace", fail_replace)
    with pytest.raises(PermissionError, match="locked"):
        write_evaluation_artifact(path, artifact())
    assert path.read_text(encoding="utf-8") == "previous result"
    assert list(tmp_path.iterdir()) == [path]


def test_optional_group_and_horizon_absent():
    scores = evaluate_regression(
        [1, 3], {"rf": [2, 2], "base": [2, 2]}, model_id="rf", target="journey_time_s", unit="s"
    )
    assert scores["limitations"] == []
    assert all("group" not in metric and "horizon_min" not in metric for metric in scores["metrics"])


def test_plot_data_and_labels(tmp_path, monkeypatch):
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

    captured = []
    savefig = Figure.savefig

    def capture(self, *args, **kwargs):
        axis = self.axes[0]
        assert isinstance(axis, Axes)
        captured.append(
            (axis.get_title(), axis.get_xlabel(), axis.get_ylabel(), axis.collections[0].get_offsets().tolist())
        )
        return savefig(self, *args, **kwargs)

    monkeypatch.setattr(Figure, "savefig", capture)
    paths = regression_plots([1, 3, 5], [2, 2, 7], tmp_path, target="speed_kmh", unit="km/h", label="synthetic")
    assert captured[0] == ("speed_kmh [synthetic]", "Actual (km/h)", "Predicted (km/h)", [[1, 2], [3, 2], [5, 7]])
    assert captured[1][3] == [[2, 1], [2, -1], [7, 2]]
    assert "predicted - actual" in captured[1][2]
    assert set(paths) == {"predicted_vs_actual", "residuals"}
    for path in paths.values():
        assert Path(path).read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def test_invalid_plot_no_output(tmp_path):
    output = tmp_path / "plots"
    with pytest.raises(ValueError):
        regression_plots([1], [2], output, target="speed_kmh", unit="km/h", label="live")
    assert not output.exists()
