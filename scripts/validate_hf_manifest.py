#!/usr/bin/env python3
"""Validate a Hamono HF artifact manifest against its JSON Schema."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SCHEMA = ROOT / "data" / "schemas" / "hf-artifact-manifest.schema.json"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--schema", default=str(DEFAULT_SCHEMA))
    args = parser.parse_args()

    schema = json.loads(Path(args.schema).read_text(encoding="utf-8"))
    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    jsonschema.validate(instance=manifest, schema=schema)
    print(f"valid: {args.manifest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
