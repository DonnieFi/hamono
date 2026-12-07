#!/usr/bin/env python3
"""Prepare the private Hamono Petty v1 Hugging Face assets.

--check    validate the local prep tree only; no network writes
--dry-run  print the exact HF commands; no network writes
--apply    create the private bucket/repos/Space/collection (requires HF_TOKEN)

The script never prints the token and never passes it on a command line.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
OWNER = "donniefi"
ASSETS = {
    "bucket": f"{OWNER}/hamono-petty-v1-artifacts",
    "evidence": f"{OWNER}/hamono-petty-v1-evidence-private",
    "data": f"{OWNER}/hamono-petty-v1-data-private",
    "model": f"{OWNER}/hamono-petty-v1-private",
    "space": f"{OWNER}/hamono-petty-v1-project",
}
COLLECTION_TITLE = "Hamono Petty v1 project"
COLLECTION_NAMESPACE = OWNER
TOKEN_RE = re.compile(r"hf_[A-Za-z0-9]{20,}")


def fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)


def read_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def front_matter(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        fail(f"{path} has no YAML front matter")
    _, rest = text.split("---\n", 1)
    meta, _ = rest.split("\n---", 1)
    return yaml.safe_load(meta) or {}


def check() -> None:
    required = [
        ROOT / "docs/hf-artifact-buckets.md",
        ROOT / "docs/hf-access-matrix.md",
        ROOT / "docs/hf-dataset-plan.md",
        ROOT / "data/hf/README.md",
        ROOT / "data/hf/manifest-contract.md",
        ROOT / "data/hf/cards/README.md",
        ROOT / "data/hf/cards/evidence-private.md",
        ROOT / "data/hf/cards/data-private.md",
        ROOT / "data/hf/cards/model-private.md",
        ROOT / "data/hf/cards/artifacts-bucket.md",
        ROOT / "data/hf/space/index.html",
        ROOT / "data/hf/space/README.md",
        ROOT / "data/schemas/hf-artifact-manifest.schema.json",
        ROOT / "configs/serving/llama-server-3060.example.yaml",
        ROOT / "configs/sft/petty-9b.example.yaml",
    ]
    for path in required:
        if not path.exists():
            fail(f"missing {path.relative_to(ROOT)}")

    for name, asset in ASSETS.items():
        if asset != asset.lower():
            fail(f"{name} asset name is not lowercase: {asset}")
        if not asset.startswith(f"{OWNER}/"):
            fail(f"{name} asset is not owned by {OWNER}: {asset}")

    serving = read_yaml(ROOT / "configs/serving/llama-server-3060.example.yaml")
    ceiling = serving.get("hardware", {}).get("vram_ceiling_gib")
    if ceiling != 10.0:
        fail(f"serving vram_ceiling_gib must be 10.0, found {ceiling!r}")

    sft = read_yaml(ROOT / "configs/sft/petty-9b.example.yaml")
    base = str(sft.get("base_model", ""))
    if base.strip().upper() == "TBD":
        fail("sft base_model is still TBD")
    if "MiniCPM5" not in base or "Qwen3.5-9B" not in base:
        fail("sft base_model must name the MiniCPM5 vs Qwen3.5-9B bake-off")

    dataset_readme = (ROOT / "data/hf/README.md").read_text(encoding="utf-8")
    if "NOT PUBLIC-READY" not in dataset_readme:
        fail("data/hf/README.md must say NOT PUBLIC-READY")
    if "license: apache-2.0" in dataset_readme:
        fail("data/hf/README.md must not claim Apache-2.0 before the audit")

    plan = (ROOT / "docs/hf-dataset-plan.md").read_text(encoding="utf-8")
    if "No public Apache-2.0 dataset exists or is ready." not in plan:
        fail("docs/hf-dataset-plan.md must explicitly say no public Apache-2.0 dataset is ready")

    evidence = front_matter(ROOT / "data/hf/cards/evidence-private.md")
    data = front_matter(ROOT / "data/hf/cards/data-private.md")
    model = front_matter(ROOT / "data/hf/cards/model-private.md")
    if evidence.get("license") != "other" or not evidence.get("license_name"):
        fail("evidence card must use license: other + license_name")
    if data.get("license") != "other" or not data.get("license_name"):
        fail("data card must use license: other + license_name")
    if model.get("license") != "apache-2.0":
        fail("model card must use license: apache-2.0 for the current candidates")

    scan_roots = [ROOT / "docs", ROOT / "data", ROOT / "scripts", ROOT / "configs"]
    for root in scan_roots:
        for path in root.rglob("*"):
            if not path.is_file() or path.suffix in {".png", ".jpg", ".jpeg", ".gif", ".webp"}:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            if TOKEN_RE.search(text):
                fail(f"possible HF token literal in {path.relative_to(ROOT)}")

    print("check: ok")


def commands() -> list[list[str]]:
    return [
        ["hf", "buckets", "create", ASSETS["bucket"], "--private", "--exist-ok"],
        ["hf", "repos", "create", ASSETS["evidence"], "--type", "dataset", "--private", "--exist-ok"],
        ["hf", "repos", "create", ASSETS["data"], "--type", "dataset", "--private", "--exist-ok"],
        ["hf", "repos", "create", ASSETS["model"], "--type", "model", "--private", "--exist-ok"],
        ["hf", "repos", "create", ASSETS["space"], "--type", "space", "--space-sdk", "static", "--private", "--exist-ok"],
        [
            "hf",
            "collections",
            "create",
            COLLECTION_TITLE,
            "--namespace",
            COLLECTION_NAMESPACE,
            "--private",
            "--description",
            "Private Petty v1 evidence, data, and model artifacts",
            "--exists-ok",
        ],
    ]


def dry_run() -> None:
    check()
    for command in commands():
        print(" ".join(command))
    print("# then: capture the collection slug and add the bucket/datasets/model/Space as collection items")


def run(command: list[str]) -> str:
    result = subprocess.run(command, check=True, capture_output=True, text=True)
    if result.stdout:
        print(result.stdout.rstrip())
    return result.stdout


def collection_slug(output: str) -> str | None:
    match = re.search(rf"{re.escape(OWNER)}/[A-Za-z0-9-]+", output)
    return match.group(0) if match else None


def apply() -> None:
    check()
    if not os.environ.get("HF_TOKEN"):
        fail("HF_TOKEN is not set; apply requires a fine-grained token scoped to the five private assets")

    run(commands()[0])
    for command in commands()[1:5]:
        run(command)
    output = run(commands()[5])
    slug = collection_slug(output)
    if not slug:
        fail("created the collection but could not parse its slug; add items manually")

    items = [
        (ASSETS["bucket"], "bucket"),
        (ASSETS["evidence"], "dataset"),
        (ASSETS["data"], "dataset"),
        (ASSETS["model"], "model"),
        (ASSETS["space"], "space"),
    ]
    for item_id, item_type in items:
        run(["hf", "collections", "add-item", slug, item_id, item_type])
    print(f"apply: complete; collection={slug}")


def main() -> int:
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true")
    group.add_argument("--dry-run", action="store_true")
    group.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    if args.check:
        check()
    elif args.dry_run:
        dry_run()
    else:
        apply()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
