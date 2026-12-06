# Data, scrubbing, and distillation pipelines (`pipelines/`)

> **Status: Phase 1/2 (opt-in collaborator scrubber is first up).**

Offline tooling for opt-in local collaborator log scrubbing, public harness dataset ingestion, dual-teacher synthetic rollout verification, deterministic Python filtering, and tier-specific dataset packaging (`#1 Petty 9B → #2 Ko-bocho 3B → #3 Gyuto 12B+`). Verified public sources and licenses live in the [dataset manifest](../docs/dataset-manifest.md); the build order is in the [dataset recipe](../recipes/dataset.md).

## Planned stages

```text
0. Opt-In Local Collaborator Scrub-and-Tag CLI (runs on contributor's own machine)
        │
        ├──► Select specific ~/.openclaw or ~/.hermes sessions (never bulk-upload blind)
        ├──► Strip secrets, keys, Tailscale/WG nodes, IPs, hostnames, paths, USER.md/MEMORY.md
        └──► Tag friction (`prompt-bloat`, `bad-tool-call`, `os-mismatch`, `missed-skill`, `too-verbose`)
                │
                ▼ (Private collaborator evidence pool — informs evals & synthetic templates)
1. Curated Public Harness Dataset Ingestion (pinned HF revisions)
        │
        ├──► License/provenance gate (Apache-2.0, MIT, CC-BY-4.0 + attribution)
        ├──► Keep eval-only sources out of SFT (WildClawBench, ATBench-Claw, OpenClawBench)
        └──► Re-run schema, scrub, loop, truncation, approval, and dedup gates
                │
                ▼
2. Dual-Teacher Rollouts (MiniCPM5-15B-A2.5B + Inkling 2 Mini across Linux/macOS/Windows templates)
        │
        ├──► Scripted verifier + OS/schema check
        ▼
3. Deterministic Code Filters & Formatting (before any calibrated LLM judge)
        ├──► Enforce 38% direct/clarify / 52% tool-success / 10%+ real error & approval-pending recovery
        ├──► Enforce 40% OpenClaw full / 30% OpenClaw minimal / 30% Hermes + 90/10 context distillation
        ├──► Enforce Hamono craftsperson voice + SOUL.md yield (zero filler clichés, ≤5-answer sentence cap)
        ├──► Loop killer, no mid-loop truncation, approval-gate correctness, cross-source dedup
        ├──► Zero secret hits + zero overlap vs. evals/scenarios/
        └──► Emit sanitized calibration corpora for REAP MoE pruning & llama.cpp imatrix
        ▼
4. Tier Adaptation (`9B -> 3B -> 12B+`)
        ├──► Petty (9B): full guarded multi-step core (text-only)
        ├──► Ko-bocho (3B): rewrite ~15% complex multi-step mutations into inspect + early handoff (`thinking` off)
        └──► Gyuto (12B+): deeper multi-service chains + optional screenshot/vision verify-then-act slice
```

## Non-negotiable guardrails
- Raw logs never leave a contributor's machine; scrubbed collaborator logs remain in the private tier.
- No row enters `data/processed/` unless `secret_scan_clean` and deterministic Python checks pass.
- Public rows keep their pinned revision, license, and source-model provenance; benchmark-only sources stay eval-only.
