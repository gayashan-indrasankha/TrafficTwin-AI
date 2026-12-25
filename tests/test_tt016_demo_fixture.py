"""Validate the small synthetic frontend demo against the shared network contract."""

import json
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]


def test_tt016_demo_network_is_synthetic_and_contract_valid() -> None:
    fixture = json.loads((ROOT / "data/fixtures/tt016_demo.json").read_text(encoding="utf-8"))
    schema = json.loads((ROOT / "contracts/NetworkSpec.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator(schema).validate(fixture["network"])
    assert fixture["network"]["label"] == "synthetic"
    assert len(fixture["network"]["edges"]) > len(fixture["network"]["eligible_closures"])
    assert fixture["history"][1]["value"] is None
