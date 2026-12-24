"""Validate the shared examples offline, including nested schema references."""

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, ValidationError
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parents[1] / "contracts"
NAMES = [
    "NetworkSpec",
    "ScenarioSpec",
    "SimulationResult",
    "SurrogateRequest",
    "SurrogateResult",
    "Observation",
    "ForecastRequest",
    "ForecastResult",
    "CalibrationResult",
    "VideoAnalysis",
    "GpsAggregate",
    "TravelTimePrediction",
    "JobStatus",
    "EvaluationArtifact",
    "DatasetManifest",
]
SCHEMAS = {
    p.name.removesuffix(".schema.json"): json.loads(p.read_text(encoding="utf-8")) for p in ROOT.glob("*.schema.json")
}
REGISTRY = Registry().with_resources((schema["$id"], Resource.from_contents(schema)) for schema in SCHEMAS.values())


def example(name):
    return json.loads((ROOT / "fixtures" / f"{name}.json").read_text(encoding="utf-8"))


def validator(name):
    return Draft202012Validator(SCHEMAS[name], registry=REGISTRY, format_checker=Draft202012Validator.FORMAT_CHECKER)


def test_architecture_coverage():
    assert set(NAMES) <= SCHEMAS.keys()
    assert SCHEMAS.keys() == {p.stem for p in (ROOT / "fixtures").glob("*.json")}
    assert len({schema["$id"] for schema in SCHEMAS.values()}) == len(SCHEMAS)


@pytest.mark.parametrize("name", sorted(SCHEMAS))
def test_contract(name):
    Draft202012Validator.check_schema(SCHEMAS[name])
    data = example(name)
    check = validator(name)
    check.validate(data)
    for key in ("schema_version", "label"):
        with pytest.raises(ValidationError):
            check.validate({**data, key: "unknown"})
    for key in SCHEMAS[name]["required"]:
        with pytest.raises(ValidationError):
            check.validate({k: v for k, v in data.items() if k != key})


@pytest.mark.parametrize(
    ("name", "changes"),
    [
        ("Observation", {"timestamp_utc": "2020-02-31T10:00:00Z"}),
        ("Observation", {"timestamp_utc": "2020-01-01T10:00:00+02:00"}),
        ("Observation", {"value": 0}),
        ("Observation", {"quality_flag": "valid"}),
        ("Observation", {"unit": "km/h"}),
        ("ForecastRequest", {"horizons_min": [15, 15, 60]}),
        ("ForecastResult", {"values": [12, 13]}),
        ("ForecastResult", {"label": "observed"}),
        ("ScenarioSpec", {"sim_end_s": 3601}),
        ("ScenarioSpec", {"factors": {"demand": 1}}),
        ("SimulationResult", {"scenario": {}}),
        ("JobStatus", {"state": "failed"}),
        ("JobStatus", {"state": "succeeded"}),
        ("JobStatus", {"type": "simulation", "label": "ml_estimate"}),
        ("CalibrationResult", {"label": "simulated"}),
        ("GpsAggregate", {"workspace": "bay-area"}),
        ("VideoAnalysis", {"counts": [{"count": -1}]}),
        ("VideoAnalysis", {"fps": 25}),
        ("VideoAnalysis", {"clip_fps": 0}),
        ("VideoAnalysis", {"processing_fps": -1}),
        ("VideoAnalysis", {"thresholds": {"confidence": 1.1}}),
        ("VideoAnalysis", {"tracker_settings": {"lost_track_buffer": -1}}),
        ("VideoAnalysis", {"tracker_settings": {"lost_track_buffer": 1.5}}),
        ("EvaluationArtifact", {"baselines": []}),
        ("DatasetManifest", {"source_url": "invalid url"}),
    ],
)
def test_invalid_payload(name, changes):
    with pytest.raises(ValidationError):
        validator(name).validate({**example(name), **changes})


@pytest.mark.parametrize("label", ["observed", "synthetic", "ml_estimate"])
def test_video_labels(label):
    video = example("VideoAnalysis")
    if label == "observed":
        del video["tracker_settings"]
    validator("VideoAnalysis").validate({**video, "label": label})
    validator("JobStatus").validate({**example("JobStatus"), "type": "video_analysis", "label": label})


def test_alternative_inputs():
    validator("JobStatus").validate({**example("JobStatus"), "type": "simulation", "label": "simulated"})
    scenario = example("ScenarioSpec")
    del scenario["demand_vph"]
    validator("ScenarioSpec").validate({**scenario, "factors": {"demand": 1.2}})
    validator("Observation").validate({**example("Observation"), "value": 0, "quality_flag": "valid"})
    validator("ForecastResult").validate({**example("ForecastResult"), "metric": "speed", "unit": "km/h"})
