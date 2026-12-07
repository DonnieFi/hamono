# Model and approach: Hamono knife lineup

Hamono builds an **OS-agnostic (Linux, macOS, Windows), low-VRAM offline tool-calling assistant** family for OpenClaw, Hermes, and open agent harnesses. Base choices and pruning gates are validated empirically in Phase 1 before spending Colab credits. See the [v1 Evaluation & Harness Co-Design Report](v1-evaluation-and-harness-codesign.md) and [Research notes](research-teachers-and-lineup.md).

## Execution order, modalities, and autonomy ladder (`9B → 3B → 12B+`)

Rather than treating 3B, 9B, and 12B+ as identical models at different sizes, Hamono scales **modality, thinking, and autonomy** to match each VRAM budget:

| Build order | Blade | VRAM tier | Modality & `<think>` | Autonomy contract | Primary candidates |
|---:|---|---|---|---|---|
| **1st** | **Petty** (ペティ) | **12 GB (RTX 3060)** | **Text-only**; `<think>` off by default (switchable `≤50` tok) | **Guarded multi-step:** inspect → act (via harness `/approve` gates) → verify; escalate after 2 failed attempts | `openbmb/MiniCPM5-15B-A2.5B-SFT` (unpruned `Q4_K_M` or REAP-pruned `~9.5B/A2.5B`), vs. `Qwen3.5-9B` dense baseline |
| **2nd** | **Ko-bocho** (小包丁) | **≤ 8 GB** | **Text-only**; `<think>` strictly **off** | **Low autonomy:** read-only checks, `skills_read`, API/MCP calls, safe 1-step commands; ~15% complex/risky multi-step repairs replaced with crisp evidence + early handoff/clarification | `openbmb/MiniCPM5-2B`, `Qwen/Qwen3.5-4B`, `google/gemma-4-e4b-it`, `mistralai/Ministral-3-3B-Instruct-2512` |
| **3rd** | **Gyuto** (牛刀) | **16–24 GB** | **Text + optional Vision**; switchable `<think>` | **Higher autonomy:** deeper cross-OS/multi-service root-cause chains, config synthesis, and screenshot/photo diagnostics | `thinkingmachines/Inkling-2-Mini`, `google/gemma-4-12b-it`, unpruned `MiniCPM5-15B-A2.5B` (`Q6_K`/`Q8_0`) |

## Hardware coverage

The RTX 3060 12 GB is the **reference** target, not the only target. The lineup scales by model size, quant, context, and available memory across NVIDIA (8/12/16/24/32/48/80–96 GB), AMD RDNA 4/3, Apple Silicon unified memory, and CPU fallback. See the [hardware matrix](hardware-matrix.md) for the lookup chart, sizing rule, Mac unified-memory caveats, and training-vs-serving split.

The Petty v1 **serving gate** is 10 GiB total including desktop; training and preparation may exceed it.

## Core weights vs. runtime Skills

- **Trained into core weights:** Cross-OS commands and file conventions (`bash`/`zsh` on Linux/macOS, `PowerShell`/WSL on Windows), REST API & MCP tool invocations, Docker/Compose, networking + **Tailscale / WireGuard**, proactive `skills_read` / `skills_search` / `memory_search` usage, `approval-pending` & real error recovery, and the default **Hamono craftsperson voice** (yielding cleanly to `SOUL.md`).
- **Left to Skills / MCP at runtime:** Personal or specialized stacks (3D printing, UniFi, Home Assistant, custom apps). Models receive only light exposure so they reliably load the matching `SKILL.md` rather than hallucinating flags.

## Evidence-first teacher & pruning pipeline

0. **Go/No-Go gate:** Record the baseline failure taxonomy and apply the [Petty Go/No-Go brief](petty-go-no-go-brief.md) before training. Serving/template/schema fixes come first; SFT and SFT + ORPO are reserved for behavioral failures that survive those fixes.
1. **Collaborator field evidence (~3 Clawtributors):** Run `MiniCPM5` and `Inkling 2 Mini` across real Linux, macOS, and Windows OpenClaw/Hermes setups using an opt-in local scrub-and-tag tool before generating training data.
2. **Dual-teacher verified distillation:** Combine **Inkling 2 Mini** and **MiniCPM5-15B-A2.5B** rollouts filtered by deterministic Python checks (`Fonzie0.2` 38/52/10 tool-decision balance, 40/30/30 OpenClaw `full` / `minimal` / Hermes prompt split, 90/10 context distillation).
3. **Curated public harness data:** Verified sources, licenses, and per-source filters live in the [dataset manifest](datasets.md). Public rows are resampled to the target mix; WildClawBench, ATBench-Claw, and OpenClawBench stay eval-only.
4. **Pruning + healing order (Petty v1):** `REAP 40% cold-expert prune on BF16 -SFT (if Gate 1 requires VRAM headroom) → Unsloth QLoRA (r=16, 1–2 epochs, train_on_responses_only) → Full-precision BF16 merge (--no-load-in-4bit) → Sanitized imatrix GGUF → Optional lm_head.weight[id] surgical polish → 3-run paired-CI + --top-k 1 eval`.
