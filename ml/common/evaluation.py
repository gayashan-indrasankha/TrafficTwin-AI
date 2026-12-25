"""Shared, offline regression evaluation and EvaluationArtifact persistence.

Inputs are aligned, one-dimensional, finite numeric sequences for one target,
workspace, split and horizon. Missing pairs must be explicitly filtered upstream
using the same mask for every model; this module never imputes or drops rows.
"""

from __future__ import annotations

import json
import math
import os
import tempfile
from collections.abc import Mapping, Sequence
from numbers import Real
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

SCHEMA_PATH = Path(__file__).resolve().parents[2] / "contracts" / "EvaluationArtifact.schema.json"
LABELS = {"observed", "simulated", "ml_estimate", "forecast_replay", "synthetic"}


def _values(values: Sequence[Real]) -> list[float]:
    result = []
    for value in values:
        if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value):
            raise ValueError("Expected a one-dimensional sequence of finite numbers; missing values are not imputed")
        result.append(float(value))
    if not result:
        raise ValueError("Evaluation requires at least one pair")
    return result


def _pairs(actual: Sequence[Real], predicted: Sequence[Real]) -> tuple[list[float], list[float]]:
    actual, predicted = _values(actual), _values(predicted)
    if len(actual) != len(predicted):
        raise ValueError("Actual and predicted lengths must match")
    return actual, predicted


def regression_metrics(actual: Sequence[Real], predicted: Sequence[Real]) -> dict[str, float | None]:
    """Return MAE, population RMSE and R2 (None for constant/singleton truth).

    Negative R2 is preserved. Undefined R2 is never forced to zero or one.
    """
    actual, predicted = _pairs(actual, predicted)
    try:
        residuals = [p - a for a, p in zip(actual, predicted)]
        count = len(actual)
        squared_error = math.fsum(r * r for r in residuals)
        mean = math.fsum(a / count for a in actual)
        total_variation = math.fsum((a - mean) ** 2 for a in actual)
        scores = {
            "MAE": math.fsum(abs(r) / count for r in residuals),
            "RMSE": math.sqrt(squared_error / count),
            "R2": None if len(actual) < 2 or total_variation == 0 else 1 - squared_error / total_variation,
        }
    except (OverflowError, ValueError) as exc:
        raise ValueError("Metric arithmetic overflowed; check input scale") from exc
    if any(value is not None and not math.isfinite(value) for value in scores.values()):
        raise ValueError("Metric arithmetic overflowed; check input scale")
    return scores


def per_group_metrics(
    actual: Sequence[Real], predicted: Sequence[Real], groups: Sequence[str]
) -> dict[str, dict[str, float | None]]:
    """Evaluate disjoint named groups, preserving first-appearance order."""
    actual, predicted = _pairs(actual, predicted)
    if len(groups) != len(actual):
        raise ValueError("Groups must have one label per pair")
    indices: dict[str, list[int]] = {}
    for index, group in enumerate(groups):
        if not isinstance(group, str) or not group.strip():
            raise ValueError("Group labels must be nonempty strings")
        indices.setdefault(group, []).append(index)
    return {
        group: regression_metrics([actual[i] for i in rows], [predicted[i] for i in rows])
        for group, rows in indices.items()
    }


def baseline_comparison(
    actual: Sequence[Real], predictions: Mapping[str, Sequence[Real]], *, model_id: str
) -> list[dict[str, Any]]:
    """Return table rows for model and baselines on exactly the same pairs.

    MAE/RMSE use the target unit; R2 is dimensionless. Rows retain caller order
    and baseline wins. No ranking or percentage gain with a zero denominator.
    """
    if model_id not in predictions or len(predictions) < 2:
        raise ValueError("Provide the selected model and at least one baseline")
    rows = []
    for name, predicted in predictions.items():
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Model IDs must be nonempty strings")
        rows.append(
            {
                "model_id": name,
                "role": "model" if name == model_id else "baseline",
                **regression_metrics(actual, predicted),
            }
        )
    return rows


def evaluate_regression(
    actual: Sequence[Real],
    predictions: Mapping[str, Sequence[Real]],
    *,
    model_id: str,
    target: str,
    unit: str,
    groups: Sequence[str] | None = None,
    horizon_min: int | None = None,
) -> dict[str, Any]:
    """Build metrics, baselines and limitations for an EvaluationArtifact.

    Call once per target/horizon and combine lists for multi-target reports.
    Group strings should identify the dimension, e.g. 'sensor:station-A'.
    """
    if not target.strip() or not unit.strip():
        raise ValueError("Target and unit must be nonempty")
    if horizon_min is not None and (type(horizon_min) is not int or horizon_min not in (15, 30, 60)):
        raise ValueError("horizon_min must be 15, 30 or 60")
    table = baseline_comparison(actual, predictions, model_id=model_id)
    limitations = []

    def records(name: str, overall: dict[str, float | None]) -> list[dict[str, Any]]:
        scores = [(None, overall)]
        if groups is not None:
            scores.extend(per_group_metrics(actual, predictions[name], groups).items())
        result = []
        for group, values in scores:
            for metric, value in values.items():
                if value is None:
                    limitations.append(
                        f"R2 undefined for {name}, target={target}, horizon={horizon_min}, "
                        f"group={group!r}: singleton or constant actual values; omitted."
                    )
                    continue
                record = {"target": target, "metric": metric, "value": value, "unit": "1" if metric == "R2" else unit}
                if group is not None:
                    record["group"] = group
                if horizon_min is not None:
                    record["horizon_min"] = horizon_min
                result.append(record)
        return result

    model_metrics = []
    baselines = []
    for row in table:
        name = row["model_id"]
        metrics = records(name, {key: row[key] for key in ("MAE", "RMSE", "R2")})
        if name == model_id:
            model_metrics = metrics
        else:
            baselines.append({"model_id": name, "metrics": metrics})
    return {"metrics": model_metrics, "baselines": baselines, "limitations": limitations}


def write_evaluation_artifact(path: str | Path, artifact: Mapping[str, Any]) -> Path:
    """Validate against the repository contract, then atomically write strict JSON.

    Accepts custom metric records too (e.g. RQ3 relative count error and FPS).
    Validation failure leaves any existing destination untouched.
    """
    serialized = json.dumps(dict(artifact), indent=2, allow_nan=False) + "\n"
    payload = json.loads(serialized)
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER).validate(payload)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(serialized)
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return path


def regression_plots(
    actual: Sequence[Real],
    predicted: Sequence[Real],
    output_dir: str | Path,
    *,
    target: str,
    unit: str,
    label: str,
) -> dict[str, Path]:
    """Save headless PNGs; residual = predicted - actual. Label covers all values.

    Use a distinct output directory per workspace/model/target/split/horizon.
    Raw pairs are not embedded as metadata. Review report disclosure permissions.
    """
    actual, predicted = _pairs(actual, predicted)
    if label not in LABELS or not target.strip() or not unit.strip():
        raise ValueError("Provide a supported data label, target and unit")
    regression_metrics(actual, predicted)  # Also reject nonfinite residual arithmetic.
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    paths = {}
    for kind in ("predicted_vs_actual", "residuals"):
        figure = Figure(figsize=(6, 4), layout="constrained")
        FigureCanvasAgg(figure)
        axis = figure.subplots()
        axis.set_title(f"{target} [{label}]")
        if kind == "predicted_vs_actual":
            axis.scatter(actual, predicted)
            lower, upper = min(actual + predicted), max(actual + predicted)
            axis.plot([lower, upper], [lower, upper], linestyle="--", color="black", label="Identity")
            axis.set(xlabel=f"Actual ({unit})", ylabel=f"Predicted ({unit})")
            axis.legend()
        else:
            axis.scatter(predicted, [p - a for a, p in zip(actual, predicted)])
            axis.axhline(0, linestyle="--", color="black")
            axis.set(xlabel=f"Predicted ({unit})", ylabel=f"Residual: predicted - actual ({unit})")
        paths[kind] = output_dir / f"{kind}.png"
        figure.savefig(paths[kind], dpi=150)
        figure.clear()
    return paths
