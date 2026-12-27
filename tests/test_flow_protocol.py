"""Check the RQ5 split against the observed source and its schema."""

import json
from datetime import datetime
from pathlib import Path

import jsonschema

from ingestion.sensors.grid import STEP
from ingestion.sensors.sources import FLOW, PACIFIC

ROOT = Path(__file__).resolve().parents[1]


def test_rq5_split():
    manifest = json.loads((ROOT / "data/manifests/largest.json").read_text())
    schema = json.loads((ROOT / "contracts/DatasetManifest.schema.json").read_text())
    jsonschema.validate(manifest, schema, format_checker=jsonschema.FormatChecker())
    cursor = FLOW.start
    for split, month, slots in [("train", 1, 69972), ("validation", 9, 17568), ("test", 11, 17580)]:
        start, end = map(datetime.fromisoformat, manifest["splits"][split].split("/"))
        assert start == cursor == datetime(2019, month, 1, tzinfo=PACIFIC)
        assert end - start == slots * STEP
        cursor = end
    assert cursor == FLOW.end
