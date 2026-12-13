# Training, pruning, and export recipes (`recipes/`)

> **Status: Phase 4 (blocked on Phase 2 baselines and explicit maintainer go-ahead before spending Colab credits).**

Reproducible workflows targeting **Colab L4 / A100** (training & pruning) + **Private HF Model/Dataset repos** (checkpoint streaming) → **RTX 3060 12 GB** (`llama-server` GGUF inference). The data-side companions are the [v1 dataset recipe](dataset.md) and the [curated dataset manifest](../docs/datasets.md); the training trigger is the [Petty Go/No-Go brief](../docs/petty-go-no-go-brief.md).

## Planned Petty v1 workflow (strict order of operations)

Gyuto experiments follow [separate precision guidelines](../configs/README.md#conventions). The BF16 pruning and merge requirements below apply to Petty v1, not to Gyuto candidate selection.

0. **Build the dataset ([`dataset.md`](dataset.md)):** scrub collaborator traces locally → ingest pinned public harness datasets (see the [manifest](../docs/datasets.md)) → generate verified dual-teacher rollouts → run deterministic filters → assemble the 1,500–1,800-episode mix → emit a manifest and calibration corpora. No training run starts before this acceptance checklist passes and the [Go/No-Go brief](../docs/petty-go-no-go-brief.md) records a GO.
1. **Throwaway smoke test (~300–500 rows):**
   - Before a full run, verify the end-to-end `Colab → Private HF → BF16 merge → GGUF → RTX 3060 OpenClaw` pipeline on one small base so chat-template, output-dir, and renaming gotchas surface in minutes.
2. **Stage 0 (Optional, Route B) — REAP MoE Expert Pruning (`configs/pruning/`):**
   - Load `openbmb/MiniCPM5-15B-A2.5B-SFT` in **BF16** on Colab A100 (never prune an already-quantized or heavily RL-tuned checkpoint).
   - Run [`CerebrasResearch/reap`](https://github.com/CerebrasResearch/reap) over `reap_calibration.jsonl` to prune ~40% cold routed experts (`15B` → **~9.5B total / 2.5B active** for **Petty**).
3. **Stage 1 — QLoRA SFT / Healing (`configs/sft/*.yaml`):**
   - Train 1–2 epochs (`r=16`, `alpha=16`, `lr=1e-4`, `train_on_responses_only=True`) on ~1,500–2,000 curated episodes.
   - *MiniCPM5 + Unsloth note:* Use OpenBMB's `train_unsloth.py` (`FastModel`) + the 3 compatibility files from `finetune/minicpm5-15b-a2.5b/compat_model_code` (~20 GiB VRAM in 4-bit QLoRA on Colab L4; ~40 GiB BF16 on A100).
   - Stream checkpoints every 50–100 steps (`push_to_hub=True`) to a **Private HF Model repo** and manage `HF_HOME` disk space.
4. **Stage 2 (Optional) — Preference / Verifier RL (`configs/preference/*.yaml`) or Surgical Token Scaling:**
   - Run DPO/GRPO if approval gates or schema validity still drift.
   - For isolated single-tool overreach reflexes, evaluate zero-gradient single-row tied embedding scaling (`embed_tokens[id] *= 0.84`, `Javi0.4` technique) against loop canaries before running a full retrain.
5. **Stage 3 — Full-Precision Merge & `imatrix` GGUF Export:**
   - Merge the LoRA adapter into the **BF16** base (`--no-load-in-4bit` / `merge_into_bf16_base: true`) — never merge into the 4-bit `bnb` training base.
   - Generate a `llama.cpp` `imatrix` from sanitized homelab logs + tool schemas, then quantize (`Q4_K_M` / `IQ4_XS` / `Q8_0`) and immediately rename the output GGUF with model tier, dataset `build_id`, and quant.
6. **Stage 4 — Deterministic A/B & 50-Scenario Evaluation:**
   - Run greedy `--top-k 1` held-out A/B checks (Base vs. Fine-tune, and **BF16 vs. `Q4_K_M`**) plus the full 50-scenario [`evals/`](../evals/README.md) suite served with `q8_0` KV cache on the RTX 3060.
