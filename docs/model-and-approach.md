# Model and approach: Hamono knife lineup

**Base models and final training hyperparameters are not finalized.** Baselines in Phase 2 will decide which base families advance to training. See [Teachers and lineup research](research-teachers-and-lineup.md) for primary-source specifications.

## Dual-teacher strategy (why larger models train smaller students)

Rather than compressing or weight-merging incompatible architectures, Hamono uses **dual-teacher verified distillation**:

1. **Inkling 2 Mini** (`thinkingmachines/Inkling-2-Mini`)
   - ~26.4B total parameters (Looped MoE, 24 physical / 48 logical layers, ~3.4B–5.4B active, 8/128 experts, 1M context).
   - Apache 2.0 + Thinking Machines Model AUP. Strong deep reasoning and coding/tool benchmarks, but tight on 12 GB VRAM (~10.8 GiB+ before KV cache).
2. **MiniCPM5-15B-A2.5B** (`openbmb/MiniCPM5-15B-A2.5B`)
   - 15B total parameters (Sparse MoE, 2.5B active, 160 experts, 524K context), Apache 2.0, day-0 GGUFs.
   - Fast active compute and post-trained for local coding/agent harnesses.

Because these two models have completely different architectures and tokenizers, their weights cannot be merged. Instead, both teachers run against the disposable lab ([`lab/`](../lab/README.md)), and only trajectories that pass **scripted end-state verification** and **authorization checks** enter the training dataset.

## Student lineup (one dataset, three sizes)

All three students train on the same sanitized, verified trajectory dataset (plus preference pairs):

| Student | Target size | Target hardware / role | Shortlisted Apache 2.0 candidates (to baseline) |
|---|---|---|---|
| **Ko-bocho** (小包丁) | ~2–4B | Ultra-fast edge/triage, low VRAM, fast vertical-slice iteration | `MiniCPM5-2B`, `Ministral-3-3B-Instruct-2512`, `Qwen3.5-2B` / `Qwen3.5-4B` / `Qwen3-4B`, `Gemma 4 E2B` / `E4B` |
| **Petty** (ペティ) | ~8–9B | Primary RTX 3060 12 GB daily driver with 16k+ context | `Qwen3.5-9B`, `Qwen3-8B`, `Ministral-3-8B-Instruct-2512` |
| **Gyuto** (牛刀) | ~12–15B | Heavier workhorse (tight Q4 on 12 GB; 16–24 GB / unified memory) | `Gemma 4 12B`, `Ministral-3-14B-Instruct-2512`, `Qwen3-14B`, `MiniCPM5-15B-A2.5B` (MoE) |

### Execution order
- Prove the full lab → eval → data → SFT/preference → GGUF loop on **one vertical-slice student** first (Ko-bocho or Petty), then scale the exact same pipeline to all three.
- Selecting candidates from a **single tokenizer family** across sizes is a bonus because it enables Ko-bocho to act as a speculative drafter for Petty/Gyuto in `llama.cpp`.

## Candidate training methods (to finalize in Phase 3/4)
- **Stage 1 — SFT (QLoRA / LoRA or full SFT):** Train on complete verified multi-turn episodes (inspect → diagnose → authorize → act → recover → verify) with assistant-only loss masking.
- **Stage 2 — Preference / Verifier RL (DPO or GRPO):** Use lab pass/fail outcomes, tool-schema validity, and destructive-action approval checks to suppress hallucinated arguments and unauthorized actions.

See [`configs/`](../configs/README.md) and [`recipes/`](../recipes/README.md) for template layouts.

## Fallback
If small dense students cannot match baselines on 12 GB VRAM, serve `MiniCPM5-15B-A2.5B` or quantized Inkling 2 Mini with a light task-specific LoRA on top.
