# OpenClaw integration plan

> **Compatibility: UNVERIFIED.** Nothing here has been tested against OpenClaw yet.

## Target
OpenClaw is the first harness. Others, such as Hermes, come later behind the same serving layer.

## Serving (proposed)
- Use llama.cpp `llama-server` with the Petty GGUF on the RTX 3060, behind an OpenAI-compatible endpoint.
- Turn on native tool or function calling through the model's chat template (needs verification with the chosen base).

## Wiring (to verify)
- [ ] Find out how OpenClaw configures a custom or local OpenAI-compatible model provider.
- [ ] Confirm the tool-call format OpenClaw sends and expects, and that it matches the model's chat template.
- [ ] Map the ~10 eval tools onto OpenClaw tools or skills.
- [ ] Confirm the approval flow for destructive actions works end to end.
- [ ] Measure the overhead from context length and system prompt size.

## Later harnesses
- Hermes and others. The plan is to keep the model schema-agnostic (see the generalization notes in the training plan) so Petty doesn't need a new model per harness.
