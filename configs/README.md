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
- Train on assistant completions/tool calls only (`train_on_responses_only: true`). The standard GGUF path merges QLoRA adapters onto BF16 weights (`--no-load-in-4bit`) before `imatrix` quantization. Petty v1 keeps this requirement.
- **Gyuto experiments (hamono-80v.1–3):** Original BF16 weights are optional. Test native mixed precision, converted weights or adapter-only serving when supported. Record the precision history and compare quality, safety and memory against the unpruned control. Upcasting quantized weights does not restore the original precision.
- Stream intermediate Colab checkpoints to a **Private HF Model repo** (`push_to_hub: true`, `save_steps: 50`) so session disconnects never lose runs.
