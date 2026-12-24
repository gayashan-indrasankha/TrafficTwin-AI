"""Checks data against the JSON Schemas in contracts/, so the API and the contracts cannot drift apart."""

import json
from functools import cache
from typing import Any

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

from backend.app.settings import REPO_ROOT

CONTRACTS_DIR = REPO_ROOT / "contracts"


@cache
def _registry() -> Registry:
    # Schemas refer to each other by "$id", so all of them are loaded together.
    schemas = [json.loads(path.read_text(encoding="utf-8")) for path in CONTRACTS_DIR.glob("*.schema.json")]
    return Registry().with_resources((schema["$id"], Resource.from_contents(schema)) for schema in schemas)


@cache
def _validator(name: str) -> Draft202012Validator:
    schema = json.loads((CONTRACTS_DIR / f"{name}.schema.json").read_text(encoding="utf-8"))
    return Draft202012Validator(schema, registry=_registry(), format_checker=Draft202012Validator.FORMAT_CHECKER)


def contract_problems(name: str, data: Any) -> list[str]:
    """Return one line per problem, for example "metrics.0.value: ...". An empty list means the data is valid."""
    errors = sorted(_validator(name).iter_errors(data), key=lambda error: error.json_path)
    return [f"{'.'.join(map(str, error.absolute_path)) or 'document'}: {error.message}" for error in errors]
