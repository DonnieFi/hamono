# Decisions

| Date | Decision | Why |
|------|----------|-----|
| 2026-12-04 | Don't force a 9B generalist; keep the 26B strengths and specialize on top | A deep prune needs about 1T tokens of healing, which 100 hours of A100 can't cover |
| 2026-12-04 | Get the size down with existing quants (for example `UD-Q2_K_XL`) | It's already solved and works better for homelab VRAM |
| 2026-12-04 | Specialize with LoRA: existing ones first, then a custom one on Colab | Cheap, and it fits the compute budget |
| 2026-12-04 | Serve with llama.cpp to OpenClaw or Hermes | Simple local, OpenAI-compatible serving |

## Open questions

- Which homelab machine hosts it, and how much VRAM does it have?
- Do we serve to OpenClaw only, or to Hermes as well?
