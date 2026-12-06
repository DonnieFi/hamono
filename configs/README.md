# Training and serving configs

Declarative YAML configuration templates for post-training and local serving. All `*.example.yaml` files are Phase 0 templates — base model IDs and hyperparameters will be locked only after Phase 2 baselines finish.

## Layout
- `sft/` — Supervised fine-tuning (QLoRA / LoRA / full SFT) configs per knife tier:
  - [`ko-bocho-3b.example.yaml`](sft/ko-bocho-3b.example.yaml) (~2–4B)
  - [`petty-9b.example.yaml`](sft/petty-9b.example.yaml) (~8–9B)
  - [`gyuto-12b.example.yaml`](sft/gyuto-12b.example.yaml) (~12–15B)
- `preference/` — Preference / verifier-RL configs ([`dpo-grpo.example.yaml`](preference/dpo-grpo.example.yaml))
- `serving/` — Target `llama-server` deployment profiles ([`llama-server-3060.example.yaml`](serving/llama-server-3060.example.yaml))

## Conventions
- Never put API keys, Hugging Face tokens, or local host paths in tracked configs (use environment variables or `*.local.yaml`, which is gitignored).
- Keep sequence length aligned with the measured OpenClaw context overhead from Phase 0/1.
- Mask loss on system, user, and tool-output turns (`assistant_only_loss: true`) so models learn tool invocation and reasoning rather than memorizing shell outputs.
