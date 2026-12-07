---
name: Bug or docs correction
about: Report a broken instruction, link, or reproducible failure
title: "[bug] "
---

## What happened?

<!-- Link the file, instruction, or tool. Say what you expected and what happened. -->

## Reproduction

- **Commit or version:**
- **OS / harness:**
- **Command:**
- **Expected:**
- **Actual:**

## Evidence (field reports and benchmarks)

<!-- Optional for a plain docs bug; required when the report includes a model run. Use the project measurement standard and mark unknown fields as unknown. -->

- **Hardware:**
- **Model / revision / quant:**
- **Runtime:** `llama.cpp` commit, server flags, context, KV cache, slots
- **Harness / mode:** OpenClaw / Hermes / OpenCode, full / minimal / direct
- **Task type:** real / synthetic
- **Tokens:** prompt / output
- **TTFT:** cold / warm, 3-run median
- **Prefill throughput:** tok/s
- **Decode throughput:** tok/s, separate from prefill
- **Peak VRAM:** MiB, sampling command/interval, desktop baseline

## Bead / issue

- **Bead:**
- **Status:** open / closed
- **Note:** evidence beads stay open until every acceptance criterion is met; partial runs add notes.

## Sanitization

- [ ] Removed credentials, tokens, private hostnames, IPs, and personal paths.
- [ ] Logs are minimal and sanitized; no raw private sessions or `USER.md`/`MEMORY.md` content.
- [ ] Third-party notices and licenses are preserved where relevant.
