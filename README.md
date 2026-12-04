# Inkling Tool-Call Specialist

Homelab plan for an OpenClaw / Hermes tool-call and coding specialist, built on
[SquidInk-Inkling-2-Mini-OpenUnc v0.1 GGUF](https://huggingface.co/vincentkoc/SquidInk-Inkling-2-Mini-OpenUnc-v0.1-GGUF).

## TL;DR

- Don't shrink the model's architecture to a true ~9B. Specialize the 26B MoE instead.
- Get the ~9 GB footprint from existing quants (for example Unsloth `UD-Q2_K_XL`).
- Specialize with existing LoRAs, or train a coding-agent LoRA on the Colab A100 hours.
- Serve with llama.cpp to OpenClaw or Hermes.

## Layout

- [docs/01-model.md](docs/01-model.md): what the model is and why a deep prune is hard
- [docs/02-size-reduction.md](docs/02-size-reduction.md): get the size down with quants, not architecture changes
- [docs/03-specialist-plan.md](docs/03-specialist-plan.md): base, LoRA, serving
- [docs/04-decisions.md](docs/04-decisions.md): decisions and open questions
