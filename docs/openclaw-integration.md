# OpenClaw integration plan

> **Compatibility: UNVERIFIED.** Nothing here has been tested end-to-end against OpenClaw yet.

## Target
OpenClaw is the first harness. Other harnesses (such as Hermes) come later behind the same OpenAI-compatible serving layer.

## Serving (proposed)
- Serve **Ko-bocho**, **Petty**, or **Gyuto** GGUFs via `llama.cpp` `llama-server` on the RTX 3060 behind an OpenAI-compatible `/v1/chat/completions` endpoint (see [`configs/serving/llama-server-3060.example.yaml`](../configs/serving/llama-server-3060.example.yaml)).
- Enable native tool/function calling (`--jinja`) through the student base's chat template, verified per base family in Phase 2.
- Optional future optimization: tiered routing (Ko-bocho for fast read-only triage, Petty/Gyuto for multi-step repair) or same-family speculative decoding.

## Wiring checklist (Phase 0/1 verification)
- [ ] Measure real OpenClaw prompt overhead (system prompt + active skills + tool JSON schemas) in tokens so we set realistic context budgets for Ko-bocho (3B) and Petty (9B).
- [ ] Confirm how OpenClaw configures a custom/local OpenAI-compatible provider (base URL, API key placeholder, context window, tool-choice flags).
- [ ] Confirm the exact tool-call payload OpenClaw sends and parses (OpenAI `tools` / `tool_calls` vs. XML/custom tags) and verify round-trip parsing with `llama-server`.
- [ ] Map the ~10 eval tools in [`evals/schemas/tools-v0.json`](../evals/schemas/tools-v0.json) onto OpenClaw tools/skills.
- [ ] Verify the destructive-action approval flow works end to end without breaking multi-turn tool state.

## Sourcing real OpenClaw tool calls and logs (Phase 3)
To keep post-training grounded in real OpenClaw behavior rather than purely synthetic prompts:
- [ ] Locate OpenClaw's session transcript / tool-call log format and write an offline extractor into gitignored `data/raw/openclaw/`.
- [ ] Filter for homelab ops sessions (Linux, Docker/Compose, networking, storage, services) and discard unrelated personal/chat sessions.
- [ ] Pass every extracted session through the sanitization pipeline ([`pipelines/README.md`](../pipelines/README.md)) to strip secrets, hostnames, IPs, domains, usernames, and private payloads before normalization to [`data/schemas/trajectory.schema.json`](../data/schemas/trajectory.schema.json).
- [ ] Record contributor consent and provenance in the dataset manifest before including sanitized logs in any HF dataset release.
