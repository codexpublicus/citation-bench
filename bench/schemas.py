"""The JSON schemas under schema/, as validators. Needs jsonschema (uv run --with jsonschema)."""

import json
from pathlib import Path

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parent.parent


def validator(name):
    """A validator for schema/<name>.schema.json, with the schemas it refers to."""
    schemas = {
        p.name: json.loads(p.read_text()) for p in (ROOT / "schema").glob("*.json")
    }
    registry = Registry().with_resources(
        (s["$id"], Resource.from_contents(s)) for s in schemas.values()
    )
    return Draft202012Validator(schemas[f"{name}.schema.json"], registry=registry)


def problems(check, items, label=lambda item: item.get("id", "?")):
    """One line per schema error over items."""
    return [
        f"{label(item)} {'/'.join(map(str, e.absolute_path)) or '(entry)'}: {e.message[:300]}"
        for item in items
        for e in check.iter_errors(item)
    ]
