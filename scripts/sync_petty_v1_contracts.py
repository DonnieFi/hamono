#!/usr/bin/env python3
"""Extract the Petty v1 acceptance/design blocks from the capability plan.

The plan is the source of truth for review; this script materializes the
`bd update --acceptance` / `--design-file` inputs so the update is reproducible
instead of hand-copied.

Usage:
    python3 scripts/sync_petty_v1_contracts.py
    python3 scripts/sync_petty_v1_contracts.py --check
"""
from __future__ import annotations

import argparse
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
PLAN = ROOT / "docs" / "petty-v1-capability-plan.md"
OUT = ROOT / "docs" / "beads" / "petty-v1"

BEADS = [
    "hamono-g2a.2",
    "hamono-q7j",
    "hamono-g2a.3",
    "hamono-g2a.1",
    "hamono-3ym",
    "hamono-cmr",
    "hamono-y0j",
]


def fenced_block(section: str, label: str) -> str:
    """Return the first ```text block after `label` in a section."""
    idx = section.find(label)
    if idx < 0:
        raise ValueError(f"missing {label!r}")
    tail = section[idx:]
    match = re.search(r"```text\n(.*?)```", tail, re.S)
    if not match:
        raise ValueError(f"missing fenced block after {label!r}")
    return match.group(1).strip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="fail if files differ")
    args = parser.parse_args()

    text = PLAN.read_text(encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    changed = False

    for bead in BEADS:
        pattern = re.compile(
            rf"^### 4\.\d+ `{re.escape(bead)}`.*?(?=^### 4\.\d+ |\Z)",
            re.M | re.S,
        )
        match = pattern.search(text)
        if not match:
            print(f"missing section for {bead}", file=sys.stderr)
            return 1
        section = match.group(0)
        acceptance = fenced_block(section, "**Acceptance**")
        design = fenced_block(section, "**Design**")

        for suffix, content in (("acceptance", acceptance), ("design", design)):
            path = OUT / f"{bead}.{suffix}.md"
            if path.exists() and path.read_text(encoding="utf-8") == content:
                continue
            changed = True
            if args.check:
                print(f"would update {path.relative_to(ROOT)}", file=sys.stderr)
            else:
                path.write_text(content, encoding="utf-8")
                print(f"wrote {path.relative_to(ROOT)}")

    if args.check and changed:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
