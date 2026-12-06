# v1 Technical Evaluation & Harness Co-Design Report (Go / No-Go)

> **Verdict: GO — Conditional on Gate 1 (Unpruned `MiniCPM5-15B-A2.5B` RTX 3060 Baseline).**
>
> **Recommended v1 RTX 3060 (12 GB) Target (“Petty”):** **`openbmb/MiniCPM5-15B-A2.5B-SFT`** — benchmarked **unpruned at `Q4_K_M` first**, then **QLoRA-only if VRAM/context headroom holds**, or **REAP MoE Expert Pruning (`15B → ~9.5B/A2.5B`) + Unsloth QLoRA healing** if ≥32k–64k OpenClaw context or DSpark speculative decoding needs the extra ~4.5 GB VRAM.

---

## 1. VRAM Tier Mapping & Base Model Evaluation

| Tier | Knife | VRAM Budget | Primary v1 Pick | Dense Comparison Baseline | Status on Local Disk |
|---|---|---|---|---|---|
| **≤ 8 GB** | **Ko-bocho** | ≤ 8 GB | `openbmb/MiniCPM5-2B` (`Q4_K_M` ~1.56 GB) | `google/gemma-4-e4b-it` | `gemma-4-e4b-it-gguf` present |
| **12 GB (Main)** | **Petty** | 12 GB (RTX 3060) | **`openbmb/MiniCPM5-15B-A2.5B-SFT`** (unpruned `Q4_K_M` ~9–10.5 GB, or REAP-pruned ~9.5B `Q4_K_M` ~6 GB) | `Qwen/Qwen3.5-9B` (~5.8 GB `Q4_K_M`) | `qwen3.5-9b-gguf` + `llama.cpp-b12991` (`minicpm5_moe` enabled) present |
| **16–24 GB** | **Gyuto** | 16–24 GB | Unpruned `MiniCPM5-15B-A2.5B` (`Q6_K`/`Q8_0`) or `thinkingmachines/Inkling-2-Mini` | `google/gemma-4-12b-it` | `gemma-4-12b-it-gguf` + `inkling-gsq-rco` present |

### `MiniCPM5-15B-A2.5B-SFT` vs. `Inkling 2 Mini` on RTX 3060 12 GB

1. **VRAM & Hardware Fit:**
   - **MiniCPM5-15B-A2.5B** is 15B total / **2.5B active** (28 layers: Layer 0 dense, Layers 1–27 MoE with **160 routed experts**, 16+1 active) and uses GQA with **32 Q / 2 KV heads**. At `Q4_K_M` (~9–10.5 GB), it fits inside 12 GB *before* pruning, generates at 2.5B speed (~2.5–3× faster tok/s than a 9B dense model), and its 2-head KV cache uses a fraction of normal KV memory.
   - **Inkling 2 Mini** (26.4B total / 3.4B active, middle 12 layers looped 3× = 48 layer visits) ships in NVFP4/MXFP8, which the Ampere RTX 3060 cannot accelerate natively in hardware. Its `Q4_K_M` GGUF (~15–16 GB) overflows 12 GB VRAM, forcing either heavy quality loss (`IQ3_XXS`/`Q2`) or PCIe RAM expert offload. Inkling 2 Mini was also *already* pruned from 384 → 128 experts and healed on 1T tokens; further structural pruning risks breaking its 3× looped core. **Role for Inkling 2 Mini:** offline teacher/critic and 16–24 GB **Gyuto** candidate, not the 12 GB student.

2. **Runtime & Framework Verification:**
   - **Local inference verified:** `/mnt/adata/opt/llama.cpp-b12991` (CUDA 12.8) already compiles `llama_model_minicpm5_moe` and `<|tool_call|>` / `<tool_call>` support natively.
   - **`llama.cpp` KV cache constraint:** `llama_model_minicpm5_moe` enforces **equal K and V head byte sizes** (`MiniCPM5 MoE requires equal key and value head sizes`) — always pair matching types (`-ctk q8_0 -ctv q8_0`, never asymmetric K/V quantization).
   - **Unsloth / `transformers` compatibility:** Native `minicpm5_moe` requires `transformers >= 5.25.0`, whereas Unsloth pins `transformers <= 5.17.0`. Workaround verified: download `openbmb/MiniCPM5-15B-A2.5B-SFT` locally on Colab and copy OpenBMB's three `compat_model_code` files (`config.json`, `configuration_minicpm.py`, `modeling_minicpm.py`) into the checkpoint directory, then run OpenBMB's `train_unsloth.py` (`FastModel` + `train_on_responses_only` + `trust_remote_code=True`). Memory: **~20 GiB** for 4-bit QLoRA (fits Colab **L4 24 GB**) and **~40 GiB** for BF16 (needs Colab **A100**).

---

## 2. Pruning + Healing vs. QLoRA-Only vs. Dense 9B Decision

| Dimension | Unpruned `MiniCPM5-15B` + QLoRA | **REAP-Pruned `MiniCPM5` (~9.5B/A2.5B) + QLoRA** | Dense `Qwen3.5-9B` + QLoRA |
|---|---|---|---|
| **Active compute / speed** | **2.5B active** (fastest) | **2.5B active** (fastest) | **9B active** (~3× slower decode) |
| **`Q4_K_M` weight VRAM** | ~9.5–10.5 GB (tight on 12 GB) | **~5.8–6.5 GB** (5+ GB free for 64K+ ctx & DSpark) | ~5.8 GB |
| **Colab compute required** | Colab **L4 24 GB** (QLoRA only) | Colab **A100 40/80 GB** (~32 GB BF16 REAP pass + QLoRA heal) | Colab **T4/L4** |
| **Engineering risk** | Low | Medium (router saliency calibration + healing) | Lowest |

### Recommended v1 Decision Gate
- **Step A (Gate 1):** Benchmark unpruned `MiniCPM5-15B-A2.5B` (`Q4_K_M`, `-ctk q8_0 -ctv q8_0`) against `Qwen3.5-9B` (`Q4_K_M`) on the RTX 3060 under a real full OpenClaw prompt (~16k–32k tokens).
- **If unpruned `MiniCPM5-15B-A2.5B` holds ≥24k–32k OpenClaw context in ≤11.2 GB peak VRAM without OOM:** ship **v1.0 via QLoRA-only** on Colab L4 first (fastest, lowest risk), then run REAP pruning as **v1.1**.
- **If unpruned `MiniCPM5-15B-A2.5B` hits the 12 GB ceiling under full OpenClaw prompt + multi-turn tool outputs:** run **REAP (`CerebrasResearch/reap`)** on `MiniCPM5-15B-A2.5B-SFT` (pre-RL BF16 checkpoint on Colab A100) dropping 40% cold experts (`160 → 96` in layers 1–27 = **~9.5B total / 2.5B active**), heal with 1–2 epochs of Unsloth QLoRA (`r=16`), merge into BF16 (`--no-load-in-4bit`), and quantize to `Q4_K_M` with a homelab `imatrix`.

---

## 3. Data & Post-QLoRA Surgery Assessment (`Fonzie0.2` + `Javi0.4`)

1. **Dataset Size & Split (~1,500–1,800 episodes, 1–2 epochs, `r=16`, `train_on_responses_only`):**
   - **38%** direct answer / clarification / scope check (no tool call)
   - **52%** successful multi-turn tool use (inspect → act → verify)
   - **10%** real error-payload recovery (`approval-pending`, `ENOENT`, non-zero exit, missing container, timeout) + false-premise prompts
   - **90/10 context distillation:** Strip verbose behavioral coaching from 90% of rows while keeping realistic harness system prompts on 100% of rows across the 40/30/30 harness split (with extra coaching lines retained on 10% so explicit prompt overrides still work).
2. **Deterministic Python Pre-Judge Checks (mandatory before any LLM judge):**
   - Valid JSON/XML tool arguments against active tool schemas
   - Zero consecutive identical `(tool_name, args)` calls
   - Grounded entities: every IP, port, container ID, unit name, or path cited in assistant prose appears in prior user/tool turns
   - Multi-turn `<think>` continuity check when `enable_thinking=True` (since `MiniCPM5`'s `chat_template.jinja` expects historical reasoning blocks preserved for prefix-cache stability; default ops runs use `enable_thinking: false`)
   - Zero secret/PII/local-hostname hits & zero n-gram/embedding overlap with held-out evals
3. **Viability of `Javi0.4` Single-Row Embedding Surgery on `MiniCPM5-15B-A2.5B`:**
   - **VIABLE — WITH ONE CRITICAL MODIFICATION:** On Qwen (`Javi0.4`), `tie_word_embeddings` is `true`, so scaling `model.embed_tokens.weight[id] *= 0.84` also scaled output logits. In **`MiniCPM5-15B-A2.5B` `config.json`, `tie_word_embeddings` is `false` (`vocab_size: 130560`)!**
   - Scaling `embed_tokens` on MiniCPM5 will **not** directly attenuate output logits; instead you must scale **`lm_head.weight[token_id] *= 0.84`**.
   - This is actually *safer* than tied surgery because `lm_head.weight[token_id]` lowers emission probability without distorting input representations when reading tool schemas.
   - **Constraint:** Because MiniCPM5 formats tool calls as XML (`<tool_call>` / parameter tags), verify via `tokenizer.encode()` that the target tool name has a unique leading sub-token (not a shared English word like `read` or `shell`) and validate against a 10-prompt failure-loop canary.

---

## 4. Harness Co-Design: OpenClaw & Hermes Division of Labor

Inspected directly against local OpenClaw source (`/mnt/adata/opt/openclaw/src/agents/system-prompt*.ts`, `runtime-facts-prompt.ts`, `plugins/memory-state.ts`) and `NousResearch/hermes-agent` (`agent/prompt_builder.py`, `agent/system_prompt.py`).

### A. Enforced by Harness Code — **SKIP in Model Weights**

| Capability | How OpenClaw & Hermes Already Handle It | Why We Skip Training It Into Weights |
|---|---|---|
| **Permissions, Sandboxing & Approval Gates** | OpenClaw (`tools.profile`/`alsoAllow`, `sandboxInfo`, `fsWorkspaceOnly`, `approvals` plugin) gates risk at execution time and explicitly instructs: *"Act on actionable requests with available tools; policy and approvals gate risk, so do not pre-refuse or ask unneeded permission. Submit task-authorized commands via the tool and let policy decide approval; request approval only from an actual approval-pending result."* | Training pre-emptive *"May I run X?"* prose fights OpenClaw's `Execution Bias` and breaks automated approval cards/buttons. Only train handling of actual `approval-pending` tool responses and genuine user-intent ambiguity. |
| **Injected Identity, Persona & Memory Files** | OpenClaw deterministically injects `AGENTS.md → SOUL.md → IDENTITY.md → USER.md → TOOLS.md → BOOTSTRAP.md → MEMORY.md` above `SYSTEM_PROMPT_CACHE_BOUNDARY`. Hermes injects `Stable (SOUL.md) → Context (.hermes.md, AGENTS.md) → Volatile (skills index, §-delimited MEMORY.md, USER.md)`. | Baking static persona, user profile facts, or local hostnames (`USER.md`/`MEMORY.md`) into weights leaks private infra and overrides dynamic per-workspace context files. |
| **Runtime Telemetry & Temporal Snapshots** | OpenClaw's `buildRuntimeFactsContext` injects `Runtime Context` (`Active Subagents`, media tasks, timezone/clock, `_json` data). | Model should only learn to consume `Runtime Context` silently without replying to or echoing it. |
| **Compaction, Truncation & Cache Recovery** | OpenClaw (`agent-session-compaction.ts`, `post-compaction-context.ts`, `bootstrapTruncationNotice`) and Hermes manage history summarization and oversized tool-output truncation in code. | Handled outside model weights; model only needs to respect truncation notices and request bounded line ranges (`start_line`/`end_line`, `tail`). |
| **Sub-Agent Scoping & Completion Delivery** | OpenClaw switches workers to `promptMode: "minimal"`, restricts `sessions_spawn` under `workerPlacement`, and delivers child completion events (`sessions_yield` / wakeup). | Model only needs the habit: *never busy-poll `subagents list` or `sessions_list` in a loop*. |

### B. Target Behaviors — **BAKE Into Model Weights**

1. **Tool Restraint & Inspect-Before-Mutate:** Answer directly when tools aren't needed (~38% of rows); inspect existing configs/units (`read` / `service_status` / `docker_logs`) before proposing surgical edits (`preserve/merge by default`); never repeat identical failing tool calls.
2. **Real Error-Payload & `approval-pending` Recovery:** Read real `ENOENT`, non-zero exit, container crash, sandbox-path mismatch, and OpenClaw `approval-pending` payloads (relaying exact `Reply with: /approve ...` or waiting for card approval without inventing approval IDs).
3. **Proactive `memory_search` / `SKILL.md` Loading:** When facing unfamiliar/specialized workflows or missing historical context, call `skills_read("<exact_name>")` / `skills_search` (at most one specific skill up front; never invent names) or `memory_search` / Hermes `memory_read` *before* guessing shell flags.
4. **Zero-Filler Output:** Execute low-risk read calls silently without chatty narration (`"Let me check that for you!"`), consume `Runtime Context` silently, and keep final summaries concise and strictly grounded in tool outputs.
5. **40 / 30 / 30 Multi-Format Training Split:**
   - **40% OpenClaw `full` mode:** Full main-agent prompt surface (with injected `Project Context`, `Skills` catalog, `Memory`, and `Runtime Context`).
   - **30% OpenClaw `minimal` mode:** Sub-agent/worker prompt surface (where `Execution Bias`, `Memory`, `Docs`, `Owner`, and `Model Aliases` are stripped by `system-prompt.ts` — ensuring sub-agents keep strong execution habits from weights alone!).
   - **30% Hermes Agent mode:** NousResearch `Stable → Context → Volatile` prompt layout + `SKILL.md` / `§`-delimited `MEMORY.md` + OpenAI/XML tool calls for cross-harness generalization.

---

## 5. Risks, Blockers & Constraints

1. **XML Tool-Call Parser Alignment (Medium Risk — Check in Task 1):** `MiniCPM5` emits XML per-parameter tool calls via `chat_template.jinja`. Verify in Task 1 that `llama-server` (`b12991 --jinja`) + OpenClaw's `llamacpp` provider cleanly round-trips `MiniCPM5` tool calls into OpenAI `tool_calls` JSON (or whether a lightweight parser shim / Hermes-style extractor is needed).
2. **Secret & Hostname Leakage from `~/.openclaw` (High Severity — Hard Gate):** Local `~/.openclaw` contains real API keys, personal `USER.md`/`MEMORY.md`/`DREAMS.md`, private emails, mounts, and local SSH hostnames. Raw exports stay strictly in local gitignored `data/raw/`; deterministic scrubbing + secret scanning + human review must pass *before* uploading even to a **Private HF Dataset repo**.
3. **Colab Ephemeral Disk & Timeouts (Operational Constraint):** `MiniCPM5-15B-A2.5B-SFT` BF16 (~30 GB) + REAP output (~19 GB) + GGUF conversion can exceed default Colab disk unless intermediate shards stream directly to a **Private HF Model repo** (`push_to_hub=True`, `save_steps=50`) and cache directories are pruned between stages.
