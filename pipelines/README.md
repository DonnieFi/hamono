# Data and distillation pipelines (`pipelines/`)

> **Status: Phase 3 (not implemented yet).**

End-to-end offline data engineering pipeline that produces verified training splits (`data/processed/`) and Hugging Face exports (`data/hf/`) from two teachers and real OpenClaw logs.

## Planned stages

```text
1. Teacher Rollouts (Inkling 2 Mini + MiniCPM5-15B-A2.5B in disposable lab/)
        │
        ├──► Scripted lab verifier + unsafe-action gate
        │       ├─ PASS ──► SFT candidate pool
        │       └─ FAIL ──► Cross-teacher critique / rejected half for DPO pairs
        ▼
2. Real OpenClaw Log Ingestion (gitignored data/raw/openclaw/)
        │
        ├──► Session filter (keep homelab ops; drop unrelated personal chats)
        ├──► Multi-stage sanitizer (secret scan + deterministic IP/host/user/domain redaction)
        └──► Normalize to data/schemas/trajectory.schema.json
        ▼
3. Generalization & Quality Filters
        ├──► Schema perturbation (tool renaming, param reordering, optional field variation)
        ├──► Exact + near-duplicate deduplication
        └──► Eval contamination check against evals/scenarios/ (MUST be 0 leaks)
        ▼
4. Build & HF Export
        ├──► Human spot-check sign-off
        ├──► Emit data/schemas/manifest.schema.json
        └──► Write Parquet splits (sft + preferences) matching data/hf/README.md
```

## Non-negotiable guardrails
- Raw OpenClaw logs and raw teacher traces stay in gitignored `data/raw/`.
- No episode moves to `data/processed/` if `secret_scan_clean` is false or schema validation fails.
- Eval scenarios in [`evals/scenarios/`](../evals/scenarios/README.md) are read-only inputs to the contamination checker and never enter training prompts.
