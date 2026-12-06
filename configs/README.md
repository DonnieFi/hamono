# Training and serving configs

Declarative YAML configuration templates for pruning, post-training, and local serving. All `*.example.yaml` files are Phase 0 templates — base model IDs and hyperparameters will be locked only after Phase 2 baselines finish.

## Layout
- `pruning/` — Optional MoE expert pruning via REAP ([`reap-minicpm5-petty.example.yaml`](pruning/reap-minicpm5-petty.example.yaml): `MiniCPM5-15B-A2.5B-SFT` 15B → ~9.5B Petty)
- `sft/` — Supervised fine-tuning (QLoRA / LoRA) configs per knife tier:
  - [`ko-bocho-3b.example.yaml`](sft/ko-bocho-3b.example.yaml) (≤8 GB VRAM tier, ~2–4B)
  - [`petty-9b.example.yaml`](sft/petty-9b.example.yaml) (12 GB RTX 3060 main target, ~8–9.5B)
  - [`gyuto-12b.example.yaml`](sft/gyuto-12b.example.yaml) (16–24 GB VRAM tier, ~12–15B)
- `preference/` — Preference / verifier-RL configs ([`dpo-grpo.example.yaml`](preference/dpo-grpo.example.yaml))
- `serving/` — Target `llama-server` deployment profiles ([`llama-server-3060.example.yaml`](serving/llama-server-3060.example.yaml))

## Conventions
- Never put API keys, Hugging Face tokens, or local host paths in tracked configs (use environment variables or `*.local.yaml`, which is gitignored). Reference the local inference checkout as `vendor/llama.cpp/...`, not a maintainer-specific absolute path; see [`vendor/README.md`](../vendor/README.md).
- Train on assistant completions/tool calls only (`train_on_responses_only: true`) and merge QLoRA adapters onto **full-precision BF16** weights (`--no-load-in-4bit`) before `imatrix` GGUF quantization.
- Stream intermediate Colab checkpoints to a **Private HF Model repo** (`push_to_hub: true`, `save_steps: 50`) so session disconnects never lose runs.
