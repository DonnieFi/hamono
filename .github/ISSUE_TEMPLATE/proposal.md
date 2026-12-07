---
name: Proposal or experiment
about: Propose a lab, evaluation, OpenClaw integration, or model experiment
title: "[proposal] "
---

## What should we try, and why?

<!-- Link related issues or roadmap work. Say if you plan to take this on. -->

## Bead / issue

- **Bead:**
- **Status:** open / closed
- **Note:** evidence beads stay open until every acceptance criterion is met; partial runs add notes.

## Acceptance criteria

<!-- What must be true for this to count as done? Include the verifier or human check. -->

## Evidence plan

- **Hardware:**
- **Model / revision / quant:**
- **Runtime:** `llama.cpp` commit, server flags, context, KV cache, slots
- **Harness / mode:** OpenClaw / Hermes / OpenCode, full / minimal / direct
- **Dataset(s) and license:**
- **Task type:** real / synthetic
- **Metrics:** prompt/output tokens, cold/warm TTFT, prefill tok/s, decode tok/s, peak VRAM
- **Compute / credits needed:**
- **Contamination check:** eval-only sources kept out of training; task families retired if trained on

## Results, if available

<!-- Include reproducible settings, measured outcomes and failures, and a sanitized summary. Mark skipped metrics. -->

## Sanitization

- [ ] Removed credentials, tokens, private hostnames, IPs, and personal paths.
- [ ] Logs and datasets are sanitized; no raw private sessions or `USER.md`/`MEMORY.md` content.
- [ ] Third-party notices and licenses are preserved.
