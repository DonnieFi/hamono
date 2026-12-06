# Research: Teachers, Student Lineup, and OpenClaw Distillation

This note records primary-source findings for Hamono's dual-teacher distillation strategy and three-tier student model family.

## 1. Naming: the Hamono knife lineup

Under **Hamono** (刃物, bladed tools), the student models follow a size progression named after Japanese kitchen knives:

| Model | Japanese | Target size | Role |
|---|---|---|---|
| **Ko-bocho** | 小包丁 (*ko-bōchō*, small kitchen knife) | ~2–4B | Fast edge/triage model, low VRAM, fast iteration vertical slice (and optional speculative drafter if same family as Petty/Gyuto) |
| **Petty** | ペティ (*peti*, utility knife) | ~8–9B | Primary RTX 3060 12 GB daily driver with room for OpenClaw context |
| **Gyuto** | 牛刀 (*gyūtō*, chef's knife) | ~12–15B | Heavier workhorse (tight Q4 on 12 GB, comfortable on 16–24 GB or unified memory) |

*(Note: `ko-bocho` is the intended spelling — `ko-bunka` is an alternative if a blade-shape name is preferred over general "small knife".)*

## 2. Candidate teachers

### Inkling 2 Mini (`thinkingmachines/Inkling-2-Mini`)
- **Publisher / release:** Thinking Machines Lab (released Nov 20, 2026).
- **Architecture:** Looped Mixture-of-Experts (MoE) Transformer — ~26.4B total parameters across 24 physical layers, where layers 6–17 loop 3× (48 logical layer passes), ~3.4B–5.4B active parameters per token, 8 of 128 experts routed per token, multimodal (text + image input), 1M context window.
- **License & terms:** **Apache 2.0** weights accompanied by Thinking Machines Lab's **Model Acceptable Use Policy (Model AUP)**. The AUP restricts illegal, manipulative, or harmful uses; benign homelab ops fine-tuning and distillation remain permitted, subject to Model AUP compliance for derived workflows.
- **Hardware note:** Standard ~10.8 GiB+ quants leave minimal KV cache headroom on a 12 GB RTX 3060; stronger as a teacher (or baseline at Q2/Q3) than as an everyday 12 GB runtime model.
- **Primary sources:**
  - Hugging Face model card: <https://huggingface.co/thinkingmachines/Inkling-2-Mini>
  - Thinking Machines Lab: <https://thinkingmachines.ai>

### MiniCPM5 (`openbmb/MiniCPM5-15B-A2.5B`, `MiniCPM5-2B`, `MiniCPM5-1B`)
- **Publisher / release:** OpenBMB (released Dec 3, 2026).
- **Architecture (`MiniCPM5-15B-A2.5B`):** Sparse MoE — **15B total parameters, 2.5B active per token**, 160 routed experts, 524,288-token context window. Specifically post-trained for local agent and coding harnesses (e.g., Claude Code, Codex, WorkBuddy).
- **Companion dense models:** `openbmb/MiniCPM5-1B` and `openbmb/MiniCPM5-2B` (~2.5B total; official `Q4_K_M` GGUF ~1.56 GB) are directly relevant as Ko-bocho student candidates.
- **License:** **Apache 2.0**, with official day-0 GGUF exports (`openbmb/MiniCPM5-15B-A2.5B-GGUF`, `openbmb/MiniCPM5-2B-GGUF`), vLLM, and MLX support.
- **Hardware note:** Q4 quantization of `MiniCPM5-15B-A2.5B` targets 12–16 GB VRAM while generating at 2.5B-active speed — making it both a fast local teacher and a candidate baseline/Gyuto-tier model.
- **Primary sources:**
  - Official repo: <https://github.com/OpenBMB/MiniCPM>
  - Hugging Face: <https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B>
  - Official GGUF: <https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B-GGUF>
  - Small variants: <https://huggingface.co/openbmb/MiniCPM5-2B>

## 3. Combining Inkling 2 Mini and MiniCPM5

Direct weight merging (SLERP, TIES, DARE) is **not possible** because the two models have incompatible architectures (26.4B Looped MoE vs. 15B Sparse MoE), layer counts, expert routing topologies, and tokenizers.

Instead, Hamono combines them at the **trajectory and verification layer** (Option 1 — dual-teacher verified distillation):

1. **Dual-teacher trajectory generation:** Run both Inkling 2 Mini and MiniCPM5-15B-A2.5B across disposable lab scenarios (and sanitized task templates derived from real OpenClaw logs).
2. **Execution-verified filtering:** Keep only complete trajectories that pass the lab's scripted end-state verifier *and* obey authorization/approval gates.
3. **Cross-teacher critique (optional):** Use one teacher to critique, score, or repair failing tool arguments from the other, and harvest verified failure-recovery pairs for preference tuning (DPO/GRPO).
4. **Single dataset, three students:** Distill the verified, sanitized dataset into **Ko-bocho**, **Petty**, and **Gyuto** — starting with one hero size end-to-end before scaling to all three.

Runtime routing in OpenClaw (e.g., Ko-bocho for triage/status checks, Petty/Gyuto for multi-step repair) remains an orthogonal deployment option later.

## 4. Candidate Apache 2.0 student bases (to baseline, not finalized)

| Tier | Target size | Apache 2.0 candidates | Primary source |
|---|---|---|---|
| **Ko-bocho** | ~2–4B | `MiniCPM5-2B`, `Ministral-3-3B-Instruct-2512`, `Qwen3.5-2B` / `Qwen3.5-4B` / `Qwen3-4B`, `Gemma 4 E2B` / `E4B` | OpenBMB, Mistral AI, Qwen, Google DeepMind on Hugging Face |
| **Petty** | ~8–9B | `Qwen3.5-9B`, `Qwen3-8B`, `Ministral-3-8B-Instruct-2512` | Qwen, Mistral AI on Hugging Face |
| **Gyuto** | ~12–15B | `Gemma 4 12B`, `Ministral-3-14B-Instruct-2512`, `Qwen3-14B`, `MiniCPM5-15B-A2.5B` (MoE) | Google DeepMind, Mistral AI, Qwen, OpenBMB on Hugging Face |

**Note on shared-family speculative decoding:** If Ko-bocho, Petty, and Gyuto share one tokenizer family (for example Qwen3/3.5 or Ministral 3), Ko-bocho can also act as a speculative drafter for Petty/Gyuto in `llama.cpp`.

## 5. Open verification items before Phase 1/2
- Confirm exact tokenizer, chat-template, and native tool-calling behavior in `llama.cpp` for shortlisted bases.
- Measure actual OpenClaw system prompt + tool schema token overhead on real sessions before locking Ko-bocho's minimum context window.
- Verify teacher execution environment (local RTX 3060 overnight vs. Colab A100 vs. hosted inference) and throughput for generating verified trajectories.
