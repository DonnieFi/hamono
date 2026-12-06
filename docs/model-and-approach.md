# Model and approach: Hamono knife lineup

**Base models and final training hyperparameters are not finalized.** Baselines in Phase 2 will decide which base families and compression paths advance to training. See [Teachers, lineup, and pruning research](research-teachers-and-lineup.md) for full specifications and primary sources.

## Dual-teacher strategy + MoE surgery option

Hamono combines larger teachers at the **verified trajectory layer** and evaluates two concrete routes to the 12 GB RTX 3060 target (**Petty**):

1. **Teachers:**
   - **Inkling 2 Mini** (`thinkingmachines/Inkling-2-Mini`, 26.4B total / 3.4B active Looped MoE, Apache 2.0 + Model AUP) — strong deep reasoning, DeepSWE, and MCP Atlas performance.
   - **MiniCPM5-15B-A2.5B** (`openbmb/MiniCPM5-15B-A2.5B`, 15B total / 2.5B active Sparse MoE, 160 experts, **2 KV heads**, Apache 2.0) — built for local coding/tool agents, with pre-RL **`-SFT`** and **`-Midtrain`** BF16 checkpoints plus **DSpark** draft heads.
2. **Two candidate routes to Petty (12 GB RTX 3060):**
   - **Route A (Distill into dense ~8–9B base):** Fine-tune `Qwen3.5-9B`, `Qwen3-8B`, or `Ministral-3-8B-Instruct-2512` on verified trajectories.
   - **Route B (REAP MoE Expert Pruning on `MiniCPM5-15B-A2.5B-SFT`):** Use [`CerebrasResearch/reap`](https://github.com/CerebrasResearch/reap) on homelab calibration data on Colab A100 to prune ~35–40% of cold experts (160 → ~96 experts), shrinking **15B → ~9.5B total / 2.5B active** (~5.5–6.5 GB at `Q4_K_M`, leaving 5+ GB VRAM for 64K–128K `q8_0` KV cache + DSpark drafter), followed by QLoRA healing (`configs/pruning/reap-minicpm5-petty.example.yaml`).

## Student lineup (mapped to VRAM tiers)

| Student | VRAM tier | Target size | Candidate paths (to baseline in Phase 2) |
|---|---|---|---|
| **Ko-bocho** (小包丁) | **≤ 8 GB** | ~2–4B | `MiniCPM5-2B` (~1.56 GB Q4), `Qwen3.5-4B` / `Qwen3-4B`, `Ministral-3-3B-Instruct-2512`, `Gemma 4 E4B` |
| **Petty** (ペティ) | **12 GB (RTX 3060 main)** | ~8–9.5B | REAP-pruned `MiniCPM5-15B-A2.5B-SFT` (~9.5B/A2.5B), `Qwen3.5-9B`, `Qwen3-8B`, `Ministral-3-8B-Instruct-2512` |
| **Gyuto** (牛刀) | **16–24 GB** (tight Q4 on 12 GB) | ~12–15B+ | Unpruned `MiniCPM5-15B-A2.5B` (Q6/Q8), `Gemma 4 12B`, `Ministral-3-14B-Instruct-2512`, `Qwen3-14B`, or expert-pruned `Inkling 2 Mini` |

## Post-training recipe principles
- **Order of operations:** `Prune (BF16 -SFT, if MoE) → QLoRA Heal/SFT (r=16, 1–2 epochs, train_on_responses_only) → Optional Preference/GRPO → Merge into BF16 (--no-load-in-4bit) → Homelab imatrix GGUF → Greedy (--top-k 1) & 50-scenario BF16-vs-GGUF eval`.
- **Optional post-QLoRA surgical fix:** Single-row tied embedding scaling (`Javi0.4` method, e.g. `embed_tokens[id] *= 0.84`) if a trained model exhibits one stubborn tool-overreach reflex, validated against loop canaries.

See [`configs/`](../configs/README.md) and [`recipes/`](../recipes/README.md).
