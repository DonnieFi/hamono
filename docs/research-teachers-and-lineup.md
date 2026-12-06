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

### From Alfonso Fortunato's `Fonzie0.2-4B` (`devopsfortunato/Fonzie0.2-4B` & `-GGUF`)
Sources: <https://huggingface.co/devopsfortunato/Fonzie0.2-4B>, <https://huggingface.co/devopsfortunato/Fonzie0.2-4B-GGUF>, <https://alfonsofortunato.com/writing/fonzie-teaching-a-4b-model-when-to-look-things-up>
1. **Test inside real harnesses, check with code, fix v0.1 failures with targeted v0.2 data:** Trained on `oh-my-pi` (678), `opencode` (537), and plain agent format (573), `Fonzie0.2-4B` jumped zero-shot accuracy in unseen **Hermes Agent** from **45.0% → 67.8%**, cut confident wrong answers from **52.2% → 25.6%**, and raised post-failure retry rate from **72% → 91%** — with **1 epoch SFT and zero RL**.
2. **Dataset recipe & license hygiene (1,788 conversations, up to `24,576` tokens):**
   - `1,301` base rows (after purging 89 `no_robots` / `evol-instruct` non-commercial rows and replacing general chat with Apache-2.0 **Cohere `Aya`** and **`oasst2`**) + `487` targeted v0.2 failure fixes (`170` real-error recoveries, `141` "latest X" verify-first, `36` false premises, `52` clarification `ask` tool calls).
   - Trained with Unsloth (`Qwen3.5-4B`, LoRA `r=16`, BF16, `lr=1e-4`, **1 epoch**, max seq **`24,576`** tokens).
3. **Explicit tool-decision balance:** **38%** direct answer, **52%** tool call succeeds, **10%** tool call fails (forcing grounded recovery or honest blocker reporting), with non-task answers capped at **100 words**.
4. **Deterministic code filters + judge calibration + rewrite loop:**
   - Python checks first: matches reference, no guessed answers in queries, every cited link/entity present in tool output, short reasoning, zero repeated identical calls, **no sentence repeated across >5 answers**, and zero test-question overlap.
   - LLM judge calibrated on 15 hand-checked conversations (**15/15 agreement**); rows rejected only for ungrounded extra details had those details stripped and were re-judged instead of wasted.
5. **Honest paired-CI evals & `Q4_K_M` quantization drift:**
   - Evaluated across **3 runs** against a pinned local index with **paired 95% bootstrap confidence intervals**, tracking side-effects explicitly: *confident wrong answers*, *unnecessary tool calls*, *loops/timeouts* (watched Hermes loops rise `7.8% → 14.4%` when adding retry bias), and *ungrounded/invented citations* (caught `Q4_K_M` rising from **`2.6%` in BF16 → `7.2%` in `Q4_K_M`**).
6. **Measured 12 GB `llama-server` setup (`Fonzie0.2-4B-GGUF` on 12 GB RTX 4070 Ti):**
   - Fixed footprint without vision projector/MTP is **3.0 GiB** (`Qwen3.5-4B` `Q4_K_M` = 2.8 GB), hitting **118.1 tok/s** (and **157.0 tok/s** with `--spec-type draft-mtp --spec-draft-n-max 2`), fitting **262k text context in 10.0 GiB** with `-ctk q8_0 -ctv q8_0` (leaving ~2 GiB headroom for desktop/X11 apps). Key flags: `-ngl 99 -np 1 -ctk q8_0 -ctv q8_0 --jinja --reasoning-format deepseek --min-p 0`.

### From `@javierbits` (`javierbits/Javi0.4-4B`, `Javi0.4-2B` & Unsloth Spark notes)
Sources: <https://huggingface.co/javierbits/Javi0.4-4B>, <https://javierbits.com>, `jvr0x/Qwen3-4B-Pirate-GGUF`
1. **Context distillation (90/10 system-prompt split):** Prompt teachers with detailed behavioral rules, strip extra coaching from ~90% of rows while keeping standard prompts on ~10%+ so behavior bakes into weights without breaking runtime system prompts.
2. **Completion-only loss & full-precision BF16 merge (`--no-load-in-4bit`):** Grade assistant/tool turns only (`train_on_completions` / `train_on_responses_only`), and always merge QLoRA into **BF16** weights so 4-bit `bnb` rounding isn't baked in twice.
3. **Crisp non-thinking ops sampling:** `enable_thinking=False`, `temperature: 0.2`, `top_p: 0.8`, `top_k: 20`, `min_p: 0` (plus greedy `--top-k 1` for deterministic A/B regression checks).
4. **Zero-gradient single-row weight surgery (`Javi0.4` control & limits):** Scaling token `51187` (`=open_page`) by `0.84` on `Javi0.3-4B` gave **+0.06 [0.03, 0.10]** paired core-pass gain across 175 pinned seeds (3 runs, 95% bootstrap CI), *but* left renamed tool aliases (`webfetch`/`web_fetch`) untouched — confirming row scaling is a **last-mile harness-specific polish** (and on untied `MiniCPM5`, must target **`lm_head.weight[token_id]`** rather than `embed_tokens`).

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
- **Curated public harness data:** [dataset manifest](dataset-manifest.md) and [dataset recipe](../recipes/dataset.md)
- **Training trigger & 12 GB budgets:** [Petty Go/No-Go brief](petty-go-no-go-brief.md)
- **Local sparse-MoE runtime & memory benchmarking:** Ash Hart (`ashhart.com` / TensorFold)
