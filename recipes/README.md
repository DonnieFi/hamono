# Training and export recipes (`recipes/`)

> **Status: Phase 4 (blocked on Phase 2 baselines and explicit maintainer go-ahead before spending Colab credits).**

Reproducible step-by-step training, preference tuning, and GGUF quantization recipes targeting Colab A100 (training) and RTX 3060 12 GB (inference).

## Planned workflow

1. **Vertical slice first:** Run the full pipeline on **one** student size first (**Ko-bocho ~3B** for fast iteration or **Petty ~9B** as the 3060 target) before scaling to all three sizes.
2. **Stage 1 — SFT (`configs/sft/*.yaml`):**
   - Train with QLoRA/LoRA (Unsloth / TRL / Axolotl — framework finalized in Phase 3) on `data/processed/sft_train.jsonl` with assistant-only loss masking.
   - Track exact dataset `build_id` from [`data/schemas/manifest.schema.json`](../data/schemas/manifest.schema.json), base model revision, and seed.
3. **Stage 2 — Preference / Verifier RL (`configs/preference/*.yaml`):**
   - Optional DPO / GRPO pass over verified vs. failed/unsafe tool-use pairs to harden approval gates and JSON schema compliance.
4. **Stage 3 — Merge & GGUF export:**
   - Merge LoRA adapter into base weights and convert via `llama.cpp` (`Q4_K_M`, `Q5_K_M`, `Q6_K`, `Q8_0` depending on tier).
   - Verify chat template + `--jinja` native tool calling against [`configs/serving/llama-server-3060.example.yaml`](../configs/serving/llama-server-3060.example.yaml).
5. **Stage 4 — Re-evaluate:**
   - Run the full 50-scenario held-out suite in [`evals/`](../evals/README.md) on the RTX 3060 and compare directly against Phase 2 baselines.
