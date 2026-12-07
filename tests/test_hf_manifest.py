from __future__ import annotations

import json
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parents[1]


def test_example_manifest_validates() -> None:
    schema = json.loads((ROOT / "data/schemas/hf-artifact-manifest.schema.json").read_text())
    manifest = json.loads(
        (ROOT / "data/hf/examples/hf-artifact-manifest.example.json").read_text()
    )
    jsonschema.validate(instance=manifest, schema=schema)


def test_manifest_rejects_public_visibility() -> None:
    schema = json.loads((ROOT / "data/schemas/hf-artifact-manifest.schema.json").read_text())
    manifest = json.loads(
        (ROOT / "data/hf/examples/hf-artifact-manifest.example.json").read_text()
    )
    manifest["visibility"] = "public"
    try:
        jsonschema.validate(instance=manifest, schema=schema)
    except jsonschema.ValidationError:
        return
    raise AssertionError("public visibility must be rejected")
