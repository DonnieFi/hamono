## Summary

<!-- What changed, why, and which bead/issue it relates to. -->

## Bead / issue

- **Bead:**
- **Status:** open / closed
- **Why:** <!-- Evidence beads stay open until every acceptance criterion is met. Partial runs add notes and keep the bead open. -->

## Evidence (required for field reports and benchmarks)

<!-- Use the measurement standard in docs/evaluation-plan.md. Mark unknown fields as "unknown"; do not estimate. -->

- **Hardware:**
- **Model:** HF repo, revision SHA, quant, GGUF SHA-256
- **Runtime:** llama.cpp commit/tag, server flags, context, KV cache, slots, Flash Attention, speculation
- **Harness:** OpenClaw / Hermes / OpenCode version and mode (full / minimal / direct)
- **Task type:** real / synthetic
- **Decoding:** temperature, top_p, top_k, min_p, repeat penalty, thinking, seed
- **Tokens:** prompt / output (from server usage)
- **TTFT:** cold / warm, 3-run median, cached-token count
- **Prefill throughput:** tok/s, separate from decode
- **Decode throughput:** tok/s, separate from prefill
- **Peak VRAM:** MiB, sampling command/interval, desktop baseline
- **Scenario IDs:**
- **Command:**
- **Raw logs shared:** no / yes (never commit credentials, personal data, or raw private traces)

## Validation

<!-- List commands and results, and anything you did not run. Include reproducible settings and sanitized results for experiment work. -->

## Follow-up

<!-- Note known limits, deferred work, or third-party notices where relevant. -->

## Merge danger

<!-- Door: one-way / two-way. Blast radius: docs / data / code / release. -->
