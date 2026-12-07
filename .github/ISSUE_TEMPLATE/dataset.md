---
name: Dataset or eval source
about: Propose a public dataset, harness trace source, or external evaluation
title: "[data] "
---

## Source

- **HF repo / URL:**
- **Harness:** OpenClaw / OpenCode / Hermes / other
- **License / terms:**
- **Size and schema:**

## Intended role

- **Role:** SFT / DPO / eval / guard-eval / calibration
- **Eval-only?** yes / no
- **Why it fits Petty (9B–12B, 12 GB):**

## Filters and provenance

- **Source models and revisions:**
- **Filter criteria:** schema validity, loop killer, max sequence, tool-schema pruning, dedup
- **Known gotchas:** malformed JSON, bloat, language split, license/provenance, hidden bookkeeping calls
- **Contamination check:** does this overlap `evals/scenarios/` or a held-out benchmark?

## Evidence / sample

- **Sample command:**
- **Sanitized sample or stats:**
- **Training or eval recommendation:**
