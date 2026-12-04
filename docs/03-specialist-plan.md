# Specialist plan (not a generalist)

## Base

Start from the Unsloth or SquidInk OpenUnc Inkling-2-Mini GGUF. It's already strong on agentic coding benchmarks (SWE-bench, DeepSWE, MCP Atlas).

## Specialize

1. Try the existing LoRAs first (Pi-adapted and Tess-style).
2. If those fall short, train a coding-agent / tool-call LoRA on the Colab A100 hours with Unsloth's notebooks.

## Serve

- Run it on llama.cpp (`llama-server`, which has an OpenAI-compatible API).
- Point OpenClaw or Hermes at that endpoint.

## Next steps

- [ ] Pick the homelab host and VRAM budget, then the quant.
- [ ] Build a small tool-call eval set from real OpenClaw and Hermes traces.
- [ ] Benchmark the base quant against the existing LoRAs.
- [ ] Decide whether a custom LoRA run is worth the Colab hours.
