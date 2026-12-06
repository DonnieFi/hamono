# Research: Teachers, Student Lineup, Pruning, and Post-Training Playbook

This note records primary-source specifications and practitioner lessons guiding Hamono's model lineup, distillation/pruning options, and training pipeline.

## 1. Naming and VRAM tiers: the Hamono knife lineup

Under **Hamono** (刃物, bladed tools), the models map onto three consumer VRAM budgets:

| Model | Japanese | Target VRAM tier | Target size | Role |
|---|---|---|---|---|
| **Ko-bocho** | 小包丁 (*ko-bōchō*, small kitchen knife) | **≤ 8 GB VRAM** | ~2–4B dense (or ~6–7B heavily pruned MoE) | Edge/low-VRAM nodes, fast triage, rapid pipeline smoke-test |
| **Petty** | ペティ (*peti*, utility knife) | **12 GB VRAM (RTX 3060)** | ~8–9.5B (dense or REAP-pruned MoE) | **Primary target:** daily homelab ops driver with large KV cache |
| **Gyuto** | 牛刀 (*gyūtō*, chef's knife) | **16–24 GB VRAM** (or tight Q4 on 12 GB) | ~12–15B+ | Heavier workhorse (`MiniCPM5-15B-A2.5B` unpruned Q6/Q8, `Gemma 4 12B`, or expert-pruned `Inkling 2 Mini`) |

*(Spelling note: `ko-bocho` = small knife; `ko-bunka` is an optional blade-shape alternative.)*

---

## 2. Side-by-side: MiniCPM5-15B-A2.5B vs. Inkling 2 Mini

| Specification | **MiniCPM5-15B-A2.5B** (OpenBMB, Dec 3, 2026) | **Inkling 2 Mini** (Thinking Machines Lab, Nov 20, 2026) |
|---|---|---|
| **Total / Active params** | **15B** total / **2.5B** active | **26.4B** total / **3.4B** active (~5.4B effective across 3 loops) |
| **Layer & MoE layout** | 28 layers (Layer 0 dense; Layers 1–27 MoE with **160 routed experts**, 16+1 active, intermediate size 512) | 24 physical layers, middle 12 looped 3× (48 logical visits; **128 routed experts**, 8 active, already pruned from 384 + healed on 1T tokens) |
| **KV cache & context** | **524K** context, GQA (32 Q / **2 KV heads** — tiny KV cache footprint) | **1M** context, hybrid local/global attention |
| **Modalities & harness fit** | Text; post-trained for local coding/tool agents (Codex, Claude Code, OpenCode) with switchable Think/No-Think | Multimodal (Text + Vision); strong on SWE-bench, DeepSWE, and MCP Atlas |
| **4-bit VRAM reality on RTX 3060** | **~9–11 GB** at Q4 (`Q4_K_M` fits inside 12 GB *before* any pruning) | **~15–16 GB** at GGUF Q4 (RTX 3060 Ampere lacks native FP4 tensor cores for NVFP4; requires `IQ3_XXS`/Q2 or RAM expert offload on 12 GB) |
| **Open checkpoints** | Final RL+OPD, **`MiniCPM5-15B-A2.5B-SFT`**, **`-Midtrain`** (BF16), plus **DSpark** speculative draft heads, plus `MiniCPM5-2B` & `MiniCPM5-1B` | Final open weights (NVFP4/MXFP8) + community GGUFs + DSpark drafter |
| **License** | **Apache 2.0** | **Apache 2.0** + Thinking Machines **Model Acceptable Use Policy (Model AUP)** |
| **Primary sources** | <https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B>, <https://github.com/OpenBMB/MiniCPM> | <https://huggingface.co/thinkingmachines/Inkling-2-Mini>, <https://thinkingmachines.ai> |

---

## 3. Combining teachers + two paths to Petty (9B)

Direct weight merging (SLERP/TIES/DARE) between Inkling 2 Mini and MiniCPM5 is impossible due to incompatible architectures and tokenizers. Instead, Hamono combines them via **verified trajectory distillation** and evaluates **two student paths** against Phase 2 baselines:

### Path A — Dual-Teacher Verified Distillation into small bases
- Run **Inkling 2 Mini** (deep reasoning, strong MCP/tool planning) and **MiniCPM5-15B-A2.5B** (fast agentic habits) inside the disposable lab ([`lab/`](../lab/README.md)), keeping only trajectories that pass scripted verification and deterministic Python checks.
- *(Note on frontier models: closed frontier models like Gemini can assist with prompt/fault design, edge-case rubric design, or private prototyping, while any public Hugging Face weights/datasets strictly use Apache 2.0-compatible sources.)*
- Fine-tune clean Apache 2.0 student bases:
  - **Ko-bocho (≤8 GB):** `MiniCPM5-2B`, `Qwen3.5-4B` / `Qwen3-4B`, `Ministral-3-3B-Instruct-2512`, `Gemma 4 E4B`
  - **Petty (12 GB):** `Qwen3.5-9B`, `Qwen3-8B`, `Ministral-3-8B-Instruct-2512`
  - **Gyuto (16–24 GB):** `MiniCPM5-15B-A2.5B` (unpruned), `Gemma 4 12B`, `Ministral-3-14B-Instruct-2512`, `Qwen3-14B`

### Path B — MoE Expert Pruning (`MiniCPM5-15B-A2.5B-SFT` → ~9.5B Petty)
Why `MiniCPM5-15B-A2.5B-SFT` is unusually suited to MoE surgery:
1. **Pre-RL `-SFT` BF16 checkpoint exists:** Pruning after heavy RL often triggers policy collapse; starting from `MiniCPM5-15B-A2.5B-SFT` avoids that.
2. **160 fine-grained experts (vs. Inkling's looped 128 already-pruned experts):** Dropping cold non-homelab experts in standard MoE layers 1–27 does not break looped layer geometry.
3. **REAP (`CerebrasResearch/reap`, ICLR 2026):** *Router-weighted Expert Activation Pruning* hooks MoE routers on homelab calibration prompts and drops the coldest ~35–40% of experts (160 → ~96 experts + shared expert), shrinking **15B → ~9.5B total / 2.5B active** (~5.5–6.5 GB at `Q4_K_M`). Combined with MiniCPM5's **2 KV heads**, that frees ~5+ GB on the 12 GB RTX 3060 for 64K–128K context plus its **DSpark** draft head.
4. **Strict order of operations:** `Prune (BF16 -SFT on A100) → Heal/Refine (QLoRA) → Merge into BF16 (--no-load-in-4bit) → Quantize (homelab imatrix GGUF)`. Never quantize before pruning.

---

## 4. Field-tested small-agent post-training lessons to adopt

### From Alfonso Fortunato's `Fonzie0.2-4B` (`devopsfortunato`)
Source: <https://alfonsofortunato.com/writing/fonzie-teaching-a-4b-model-when-to-look-things-up>
1. **Test inside the real harness, check with code, fix failures with targeted data:** Evaluate inside OpenClaw (not synthetic single-turn chat), log exact failure modes (hallucinated flags, tool loops, skipped verification), and add targeted counter-examples in v0.2.
2. **High-signal small datasets beat 100k generic rows:** `Fonzie0.2-4B` needed only **1,788 conversations** trained with Unsloth (`r=16`, `lr=1e-4`, **1 epoch**, BF16). Aim for **~1,500–2,000 curated episodes** rather than noisy bulk generation.
3. **Explicit tool-decision balance (don't train on 100% happy-path tool calls):**
   - **~38%** direct answer / clarification / approval prompt / false premise (no immediate tool execution)
   - **~52%** tool calls that succeed (inspect → act → verify)
   - **~10%+** tool calls that hit **real error messages** (container missing, permission denied, non-zero exit, timeout → model reads the error and recovers)
4. **Deterministic code filters *before* any LLM judge:** Automatically reject rows with repeated identical tool calls, cited hostnames/ports/statuses absent from tool outputs, invalid JSON schemas, or leaked answers inside tool arguments.
5. **Multi-harness format mix:** Mixing 2–3 agent prompt templates (e.g., OpenClaw + OpenCode + plain tool format, plus a small non-agent plain-chat slice) prevents prompt overfitting and enables zero-shot transfer to new harnesses like Hermes.
6. **12 GB quantization checks:** Serve with **`q8_0` KV cache**, and always benchmark `Q4_K_M` directly against `BF16` on the exact 50 scenarios because quantization can silently introduce tool loops even when perplexity looks unchanged.

### From `@javierbits` (`Javi0.3` / `Javi0.4` & Unsloth Spark notes)
Sources: <https://javierbits.com>, `jvr0x/Qwen3-4B-Pirate-GGUF`
1. **Context distillation (90/10 system-prompt split):** Prompt teachers with detailed behavioral rules, then strip those heavy instructions from ~90% of student training rows while keeping a standard harness/assistant system prompt on ~10%+. Behavior bakes into the weights without breaking when OpenClaw sends its own system prompt.
2. **Completion-only loss (`train_on_completions` / `train_on_responses_only`):** Mask user prompts and tool outputs so LoRA capacity goes entirely into assistant reasoning and tool calls.
3. **Avoid the 4-bit merge trap (`--no-load-in-4bit`):** QLoRA adapters record the 4-bit base in metadata; always merge adapters back into the **full-precision BF16** base before GGUF export so 4-bit rounding noise isn't baked in twice.
4. **Deterministic A/B smoke tests (`--top-k 1`):** Compare untuned base vs. fine-tune greedily on held-out prompts; falling training loss only proves memorization, not preserved accuracy or clean stopping.
5. **Crisp tool-calling sampling defaults:** Disable extended thinking (`enable_thinking: false`) for routine ops turns and evaluate around `temperature: 0.2`, `top_p: 0.8`, `top_k: 20`.
6. **Zero-gradient single-row embedding surgery (`Javi0.4` trick):** If a fine-tuned checkpoint is 95% solid but over-triggers one risky/noisy tool token (e.g., reaching for `service_control` before `service_status`), scaling that single tied token embedding row (e.g., `embed_tokens[token_id] *= 0.84`) shifts logit preference without retraining — always validated against a blocked/loop canary.

### Operational Colab + Hugging Face notes
- **Use Private HF Dataset & Model repos (not HF Spaces)** for staging data and streaming checkpoints (`push_to_hub=True` every 50–100 steps to survive Colab disconnects; manage `HF_HOME` disk quota).
- **MiniCPM5 + Unsloth compatibility:** Because Unsloth pins older `transformers` versions than native `minicpm5_moe`, use OpenBMB's `train_unsloth.py` (`FastModel` + `train_on_responses_only`) with the three drop-in files from `finetune/minicpm5-15b-a2.5b/compat_model_code` (`~20 GiB` VRAM in 4-bit QLoRA on Colab L4; `~40 GiB` in BF16 on Colab A100).
- **Homelab `imatrix` calibration:** Build a `llama.cpp` importance matrix from sanitized homelab logs and tool schemas before quantizing to `Q4_K_M` / `IQ4_XS` so JSON syntax weights stay protected.

---

## 5. Key engineering references
- **MoE pruning:** [`CerebrasResearch/reap`](https://github.com/CerebrasResearch/reap) (ICLR 2026 Router-weighted Expert Activation Pruning)
- **MiniCPM5 weights & Unsloth cookbooks:** [`openbmb/MiniCPM5-15B-A2.5B`](https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B) & [`OpenBMB/MiniCPM`](https://github.com/OpenBMB/MiniCPM)
- **Colab post-training & quantization workflows:** [`mlabonne/llm-course`](https://github.com/mlabonne/llm-course)
- **Structured dense pruning:** [`peremartra/Large-Language-Model-Notebooks-Course`](https://github.com/peremartra/Large-Language-Model-Notebooks-Course) & [`qualcomm-ai-research/llm-surgeon`](https://github.com/qualcomm-ai-research/llm-surgeon)
- **Small-model agent harnesses & surgical edits:** Alfonso Fortunato (`Fonzie0.2-4B`) & Javier (`@javierbits` / `Javi0.4`)
- **Local sparse-MoE runtime & memory benchmarking:** Ash Hart (`ashhart.com` / TensorFold)
