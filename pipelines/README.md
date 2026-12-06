# Data and distillation pipelines (`pipelines/`)

> **Status: Phase 3 (not implemented yet).**

Offline data engineering pipeline producing curated ~1,500–2,000-episode SFT splits, preference pairs, REAP/`imatrix` calibration sets, and Hugging Face Parquet exports.

## Planned stages

```text
1. Teacher Rollouts (Inkling 2 Mini + MiniCPM5-15B-A2.5B in disposable lab/)
        │
        ├──► Scripted lab verifier + unsafe-action gate
        │       ├─ PASS ──► SFT candidate pool
        │       └─ FAIL ──► Cross-teacher repair / rejected half for DPO pairs
        ▼
2. Real OpenClaw Log Ingestion (gitignored data/raw/openclaw/)
        │
        ├──► Filter homelab ops sessions + harvest real tool error payloads
        ├──► Multi-stage sanitizer (secret scan + deterministic IP/host/user/domain redaction)
        └──► Normalize to data/schemas/trajectory.schema.json
        ▼
3. Deterministic Code Filters & Balancing (before any LLM judge)
        ├──► Reject repeated identical tool calls & ungrounded citations
        ├──► Enforce ~38% direct/approval / ~52% tool-success / ~10%+ error-recovery mix
        ├──► Apply 90/10 context distillation & multi-harness format mix (OpenClaw + OpenCode + plain)
        ├──► Exact + near-duplicate dedupe & zero-leak check vs. evals/scenarios/
        └──► Emit sanitized calibration corpora for REAP MoE pruning & llama.cpp imatrix
        ▼
4. Staging & HF Export
        ├──► Manual inspection of ≥50 rows + human spot-check sign-off
        ├──► Push working splits to Private HF Dataset repo for Colab streaming
        └──► Emit manifest.schema.json + Parquet splits for Phase 5 public HF release
```

## Non-negotiable guardrails
- Raw OpenClaw logs and raw teacher traces never leave gitignored `data/raw/`.
- No episode moves to `data/processed/` unless deterministic Python checks and `secret_scan_clean` pass.
- Eval scenarios in [`evals/scenarios/`](../evals/scenarios/README.md) are strictly read-only inputs to the overlap checker.
