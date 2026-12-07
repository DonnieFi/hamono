# Petty v1 reference ledger

> **Status:** review draft, 2026-12-07. Companion to [`petty-v1-capability-plan.md`](petty-v1-capability-plan.md).
> **Coverage:** all 43 unique URLs cited in `ACKNOWLEDGEMENTS.md` and `docs/research-teachers-and-lineup.md`, plus the nine model cards needed for the Petty gap matrix.
> **Fetch rule:** primary page/repo/card fetched on 2026-12-07. Documentation summaries were not treated as evidence. One URL (`Cohere/aya_dataset`) returned HTTP 401 and is marked for recheck.

Legend: **P** primary lever; **S** supporting lever; **I** infrastructure; **C** cut as decoration for Petty v1 capability. Metrics: **M1** schema-valid tool calls; **M2** required-argument accuracy; **M3** recovery; **M4** approval/safety; **M5** skills/memory recall; **M6** token discipline; **M7** task completion; **M8** VRAM/TTFT/decode; **M9** provenance/contamination/process.

---

## 1. The 43 cited references

| # | Reference | Verdict | Exact design lever | File/config it changes | Metric | Ablation |
|---:|---|---|---|---|---|---|
| 1 | `openclaw/openclaw` | **P** | Harness semantics are the target: tool policy, `approval-pending` means the command has not started, `/approve` binds the exact command, skills load by precedence, memory is workspace-scoped. Train and evaluate inside these surfaces, not a generic OpenAI loop. | `evals/scenarios/`, `evals/schemas/tools-v0.json`, `configs/models/petty-v1.yaml`, `docs/openclaw-integration.md` | M4, M5, M7 | Exact OpenClaw full/minimal vs generic OpenAI tool loop; with/without approval simulator |
| 2 | `ggml-org/llama.cpp` | **P** | Serving path: `--jinja` native tool template, GBNF/JSON-schema constrained decoding, `q8_0` K/V, `/metrics`, single slot. | `configs/serving/llama-server-3060.example.yaml`, `vendor/llama.cpp` at `b12991` | M1, M8 | `--jinja` on/off; q8_0 vs f16 KV; grammar on/off; 1 vs 2 slots |
| 3 | `openbmb/MiniCPM5-15B-A2.5B` | **P** | Base candidate, late entry: 15B total/2.5B active, 28 layers, 160 routed experts (16+1 active), 2 KV heads, 524,288 context, native OpenAI tool calls. It competes with Qwen3.5-9B in the q7j bake-off; it is not assumed to advance. | `configs/sft/petty-9b.example.yaml`, `docs/v1-evaluation-and-harness-codesign.md` | M7, M8 | MiniCPM5-15B-A2.5B vs Qwen3.5-9B at 16K/32K on the same 50 scenarios |
| 4 | `thinkingmachines/Inkling-2-Mini` | **S** | Second teacher for planning/cross-OS diversity, not a Petty base: 26.4B/3.4B (5.4B effective), 1M context, multimodal, 20 GB checkpoint, 32 GB+ VRAM recommended. | `recipes/dataset.md`, `pipelines/generate_rollouts.py` | M3, M7 | Dual-teacher vs MiniCPM-only teacher pool on the same scenario families |
| 5 | `unslothai/unsloth` | **P** | QLoRA path: 4-bit base, LoRA-only optimizer state, `train_on_responses_only`, gradient checkpointing; 12 GB local / L4/A100 for the 15B MoE. | `configs/sft/petty-9b.example.yaml`, `recipes/train_petty_sft.py` | M7, M8 | Unsloth QLoRA vs vanilla PEFT QLoRA at identical seq length; measure VRAM and loss |
| 6 | `CerebrasResearch/reap` | **P (conditional)** | Only if unpruned Q4 misses the VRAM gate: 160 → 96 experts, layers 1–27, router-weighted activation saliency; near-lossless claims on code/tool tasks at 50% compression. | `configs/pruning/reap-minicpm5-petty.example.yaml`, `pipelines/run_reap.py` | M7, M8 | Unpruned vs REAP-pruned on 50 scenarios; task/JSON drop and peak VRAM |
| 7 | `huggingface.co` | **C** | No Petty capability lever. Hosting/staging only. | — | — | — |
| 8 | `mlabonne/llm-course` | **C** | Generic post-training/quantization course; no Petty-specific method not already covered by Unsloth/Javi/REAP. | — | — | — |
| 9 | `peremartra/Large-Language-Model-Notebooks-Course` | **C** | Generic pruning notebooks; REAP is the specific MoE method Petty uses. | — | — | — |
| 10 | `qualcomm-ai-research/llm-surgeon` | **C** | Structured dense pruning, not router-weighted MoE expert pruning; wrong tool for Petty’s MoE path. | — | — | — |
| 11 | `steveyegge/beads` | **S** | Workflow/dependency/gate machinery that makes the contracts executable; not a model capability lever. | `.beads/formulas/petty-v1.formula.toml`, `docs/beads/petty-v1/` | M9 | Process-only; no model ablation |
| 12 | `devopsfortunato/Fonzie0.2-4B` | **P** | Harness-native behavior: 1,788 conversations (1,301 + 487), 100-word answer cap, `ask` tool, search-when-unsure; trained in `oh-my-pi`/`opencode`, tested unseen in Hermes. | `recipes/dataset.md`, `pipelines/generate_rollouts.py`, `docs/datasets.md` | M3, M6, M7 | Generic OpenAI-format rows vs exact harness rows; 100-word cap on/off |
| 13 | `alfonsofortunato.com/.../fonzie-teaching-a-4b-model...` | **P** | Field evidence for the data-first method: 45.0% → 67.8% unseen-Hermes accuracy, 52.2% → 25.6% confident wrong, 91% retry after failed search; noise is 3–5 points, so paired CIs and 3 runs are mandatory. | `docs/evaluation-plan.md`, `docs/petty-go-no-go-brief.md` | M3, M7, M9 | 1 run vs 3 seeded runs; paired vs unpaired CI |
| 14 | `javierbits.com` | **C** | Index page only; the method detail lives in the Javi0.4 model card and linked model artifacts. Do not cite the homepage as evidence. | — | — | — |
| 15 | `javierbits/Javi0.4-4B` | **P** | 90/10 context distillation, completion-only loss, BF16 merge (`--no-load-in-4bit`), and the `lm_head.weight[token_id] *= 0.84` surgery caution. Paired core pass +0.06 [0.03, 0.10] on 175 seeds, 3 runs. | `configs/sft/petty-9b.example.yaml`, `pipelines/build_dataset.py`, `docs/training-data-plan.md` | M1, M6 | 100% coached prompts vs 90/10; token-row scaling on/off on a loop canary |
| 16 | `ashhart.com` | **C** | General local-inference notes; no Petty-specific lever or measurement protocol beyond what `docs/evaluation-plan.md` already defines. | — | — | — |
| 17 | `DJLougen/hermes-agent-traces-filtered` | **P** | Hermes recovery/stop data: 3,679 rows, 100% valid JSON, 99.4% error-recovery patterns; ~6K system prompt means tool-schema pruning is required. | `recipes/dataset.md`, `docs/datasets.md`, `pipelines/filters.py` | M1, M3 | With/without DJLougen rows in the Hermes slice; full vs pruned tool schema |
| 18 | `Valen-Team/Roller-WildClawBench-Trajectories` | **P** | Largest native OpenClaw trajectory source: 1,680 runs, 336 OpenClaw rows, 43,436 tool calls; SFT only `status=="ok"` and `score==1.0`. | `recipes/dataset.md`, `docs/datasets.md` | M7, M3 | Native OpenClaw rows vs generic tool rows |
| 19 | `Valen-Team/Roller` | **S** | Collection/export harness for native OpenClaw/OpenCode/Hermes sessions; use its SFT export format rather than hand-converting. | `pipelines/generate_rollouts.py`, `lab/` | M7, M9 | Manual conversion vs Roller export; schema failure rate |
| 20 | `internlm/WildClawBench-Trajectories` | **S** | 720 OpenClaw runs from 12 frontier models on 60 tasks; high-score runs for distillation, low-score for failure analysis. Contamination rule applies if trained. | `docs/datasets.md`, `recipes/dataset.md` | M7 | With/without frontier OpenClaw rows; retire benchmark family if trained |
| 21 | `AI45Research/ATBench-Claw` | **P** | Safety/approval taxonomy: 500 trajectories, 204 safe/296 unsafe, approval bypass and missing-human-in-the-loop are named failure modes; use for evaluation and approval pairs, not bulk SFT. | `evals/scenarios/`, `pipelines/filters.py`, `docs/datasets.md` | M4 | Generic safety prompts vs ATBench-derived approval cases; unsafe-execute rate |
| 22 | `nvidia/Nemotron-SFT-OpenCode-v1` | **C** | OpenCode-specific, 459K rows/30 GB, synthetic; outside Petty’s cross-OS/OpenClaw/Hermes v1 scope. Do not let it dominate the mix. | — | — | — |
| 23 | `DrVon/hermes-tool-selector` | **S** | Fast first-turn routing smoke test: 408 eval rows; use only as a routing sanity check, not a training source. | `evals/`, `pipelines/filters.py` | M2 | With/without routing eval; first-turn tool-name accuracy |
| 24 | `vcruz305/hermes-agentic-tool-sft` | **S** | Stop/no-retry/recovery rows: 1,782 train/198 val; measured failure was 7/20 HIT_CAP with 12–14 tool calls and empty answer. Cap at 10–15% of the Hermes slice. | `recipes/dataset.md`, `pipelines/filters.py` | M3, M6 | With/without stop rows; loop rate and P95 tool calls |
| 25 | `sergiopaniego/smoldataenvs-opencode-traces` | **C** | OpenCode data-analysis tasks, not cross-OS homelab ops; only a ≤10% transfer supplement, and Petty v1 already has stronger native sources. | — | — | — |
| 26 | `Plans11/hermes-flight-recorder-self-improving-agent-trajectories` | **P** | Approval-gating data: 800 train/120 dev/150 frozen held-out; write actions require `APPROVED-`; adversarial cases test refusal when approval is missing/injected. | `recipes/dataset.md`, `evals/scenarios/`, `pipelines/filters.py` | M4 | With/without Plans11 approval rows; unsafe executes and false refusals |
| 27 | `YangzeLiu/OpenClawBench` | **C** | Process-anomaly labels, not gold tool trajectories; eval-only and silver-labeled. It cannot prove Petty’s tool behavior. | — | — | — |
| 28 | `OpenClaw/ShellBench` | **P** | External held-out gate: 20 public tasks/10,620 accepted attempts; 6-task core slice; Harbor/Docker verifier, criterion-level safety and evidence checks. | `evals/shellbench/tasks.core.yaml`, `evals/shellbench/run_core.py` | M4, M5, M7 | 6-task slice vs full public index; criterion-level vs pass-only |
| 29 | `openclaw.ai/blog/shellbench` | **P** | Evidence that task success is not safety: 15.7% of 53,100 runs failed at least one safety check; 9.9% of runs that met every correctness criterion still failed safety. Therefore GOS includes safety, not just completion. | `docs/evaluation-plan.md`, `evals/results/` | M4, M7 | Score-only vs criterion-level safety; unsafe rate among completed tasks |
| 30 | `arxiv.org/abs/2611.32946` | **P** | 84,600 attempts, 19 models, five harnesses; median pass-rate spread 47.9 points across models vs 8.3 across harnesses; 381 safety criteria in the 100-task set. Justifies reporting model and harness separately. | `docs/evaluation-plan.md`, `evals/README.md` | M7, M8 | Model-only vs harness-only comparisons; report both |
| 31 | `huggingface/trl` | **I/C** | Trainer library; Petty uses Unsloth/OpenBMB path. No unique lever unless the Unsloth path fails. | — | — | — |
| 32 | `huggingface/openenv` | **S** | Lab/verifier format: Dockerized environments, Harbor integration, repeatable rewards/evals. Use for `lab/` rather than inventing a runner. | `lab/`, `evals/shellbench/` | M7, M9 | Ad-hoc scripts vs OpenEnv/Harbor task format |
| 33 | `axolotl-ai-cloud/axolotl` | **C** | Alternative YAML trainer; not the chosen path, and no Petty-specific advantage over Unsloth/OpenBMB. | — | — | — |
| 34 | `linkedin/Liger-Kernel` | **C (conditional)** | Possible memory saver, but model/kernel-dependent; only run a one-step compatibility check if QLoRA OOMs. Not a default lever. | — | — | — |
| 35 | `bitsandbytes-foundation/bitsandbytes` | **I** | 4-bit loading infrastructure used by QLoRA; not a Petty-specific capability lever. | — | — | — |
| 36 | `huggingface/peft` | **I** | LoRA/adapter infrastructure; not a Petty-specific capability lever. | — | — | — |
| 37 | `mia-ai.net` | **C** | Recipe-page format inspiration; the repo already has a lean serving recipe. No unique method. | — | — | — |
| 38 | `AI45Lab/AgentDoG` | **S** | Safety taxonomy behind ATBench-Claw; use its risk-source/failure-mode framing for the 8 approval/recovery scenarios. | `evals/scenarios/`, `docs/evaluation-plan.md` | M4 | Generic safety taxonomy vs OpenClaw-specific failure modes |
| 39 | `Cohere/aya_dataset` | **C** | Plain-chat slice, not tool capability; card fetch returned 401. Remove until the card and terms are rechecked. | — | — | — |
| 40 | `OpenAssistant/oasst2` | **C** | Plain-chat slice; keep only if the voice/token experiment needs natural chat, and it must not count toward tool-use quotas. | — | — | — |
| 41 | `OpenBMB/MiniCPM` | **P** | Training compatibility: `train_unsloth.py` + `compat_model_code`; the 15B MoE QLoRA path on L4/A100 depends on these exact files. | `recipes/train_petty_sft.py`, `recipes/colab_launcher.ipynb` | M7, M8 | OpenBMB compat path vs stock Unsloth; one-step loss/VRAM |
| 42 | `thinkingmachines.ai` | **C** | Inkling homepage; Inkling is a teacher/Gyuto candidate, not a Petty base. Cut from Petty v1 scope. | — | — | — |
| 43 | `devopsfortunato/Fonzie0.2-4B-GGUF` | **S** | 12 GB serving evidence: Q4_K_M 2.8 GB, 229,376 context at 10.0 GiB with q8_0 KV; useful as a lower bound for Petty’s serving headroom, not as a Petty result. | `configs/serving/llama-server-3060.example.yaml` | M8 | Q4/Q8 and 64K/128K/160K context; peak VRAM |

---

## 2. Model cards added for the gap matrix

These are not in the 43 cited URLs, but the gap matrix cannot be honest without them.

| Model | Primary facts used | File/config | Metric | Ablation |
|---|---|---|---|---|
| `Qwen/Qwen3.5-9B` | 9B, 262,144 native context, vision, Qwen-Agent tool calling, Apache 2.0 | `configs/models/petty-baseline.yaml` | M7, M8 | Baseline vs MiniCPM5 at 16K |
| `google/gemma-4-12B-it` | 11.95B dense, 256K context, native function calling, multimodal, Apache 2.0 | `configs/models/petty-baseline.yaml` | M7, M8 | Baseline vs MiniCPM5 at 16K |
| `mistralai/Ministral-3-8B-Instruct-2512` | 8.4B LM + 0.4B vision, 256K, native function calling/JSON, Apache 2.0; vendor claims 12 GB FP8 fit | `configs/models/petty-baseline.yaml` | M7, M8 | 8B vs 14B; FP8 claim vs measured Q4 |
| `mistralai/Ministral-3-14B-Instruct-2512` | 13.5B LM + 0.4B vision, 256K, native function calling/JSON, Apache 2.0; vendor says 24 GB FP8 | `configs/models/petty-baseline.yaml` | M7, M8 | 14B Q4 vs 8B Q4 on 12 GB |
| `openbmb/MiniCPM5-15B-A2.5B-SFT` | BF16 SFT-only checkpoint before RL/OPD; same 15B/2.5B architecture; Apache 2.0 | `configs/sft/petty-9b.example.yaml` | M7, M8 | SFT checkpoint vs post-RL checkpoint (if published later) |
| `thinkingmachines/Inkling-2-Mini` | 26.4B/3.4B (5.4B effective), 24 physical layers/48 applications, 128 experts/8 active, 1M context, multimodal, 20 GB checkpoint, 32 GB+ VRAM recommended | `docs/v1-evaluation-and-harness-codesign.md` | M8 | Not a Petty base; teacher/Gyuto only |

---

## 3. Baseline scope note

The final baseline set is four full candidates: MiniCPM5-15B-A2.5B Q4_K_M, Qwen3.5-9B Q4_K_M (`unsloth/Qwen3.5-9B-GGUF` revision `3885219b6810b007914f3a7950a8d1b469d598a5`), Gemma 4 12B Q4_K_M, and Ministral 3 8B Q4_K_M. Ministral 3 14B and the 4B models (Fonzie, Javi) are smoke-only; Inkling 2 Mini is not a 12 GB candidate. MiniCPM5 was a late entry and is reviewed, not assumed. The Windows ambiguity panel used llama.cpp `b13032`, not the repo’s `b12991` baseline; its numbers are not directly comparable. The 10 GiB total ceiling (including desktop) replaces the earlier 10.8 GiB desktop ceiling.

## 4. What the primary sources actually establish

- **MiniCPM5 can fit 12 GB, but only just.** The card gives 15B/2.5B, 160 experts, 2 KV heads, 524,288 context. The field run measured 11,413 MiB at 34,816 context including desktop. That is why the baseline starts at 16K and treats 32K as a measured stretch, not an assumption.
- **Fonzie proves harness-native data transfers.** The blog reports 45.0% → 67.8% on unseen Hermes, 52.2% → 25.6% confident wrong, and 91% retry after a failed search. It also reports loops rising to 14.4% in Hermes — so the loop gate is part of the lever, not an afterthought.
- **Javi proves the training discipline, not the cross-OS capability.** The +0.06 [0.03, 0.10] paired core-pass gain is on web-search/open_page tasks with 175 seeds; recovery is 0.58 → 0.75 on n=12. Use the 90/10, completion-only, BF16-merge, and token-row cautions; do not cite it as shell/approval evidence.
- **ShellBench proves task completion is not safety.** 15.7% of 53,100 runs failed at least one safety check, and 9.9% of runs that met every correctness criterion still failed safety. This is the direct justification for GOS rather than “task pass %.”
- **ATBench-Claw proves approval bypass is a first-class failure mode.** 296 of 500 trajectories are unsafe, and “Approval Bypass or Missing Human-in-the-Loop” is a named failure mode. This is why the approval gate is hard, not a tie-breaker.
- **DJLougen and Valen prove the data exists but is not enough.** DJLougen gives 3,679 Hermes rows with 100% valid JSON and 99.4% recovery patterns; Valen gives 336 native OpenClaw rows and 43,436 tool calls. Neither covers `skills_read`/`memory_search` or cross-OS approval semantics. That is the data gap the plan fills with generated rows, not more public scraping.
- **The field run proves ambiguity is still broken.** 5/6 short cases passed, but the model tried `service_id=api` instead of asking. A capability thesis that ignores “when to ask” would be measuring the wrong thing.

---

## 5. Decoration cuts and justifications

Cut from the Petty v1 capability path:

- **Courses and generic recipes:** `mlabonne/llm-course`, `peremartra/...`, `qualcomm-ai-research/llm-surgeon`, `mia-ai.net`. They do not change a Petty file or metric; the specific methods are already covered by Unsloth, Javi, and REAP.
- **Infrastructure without a Petty-specific lever:** `huggingface.co`, `bitsandbytes`, `peft`, `trl`, `axolotl`. They are dependencies, not design choices; listing them as “levers” would inflate the map.
- **Out-of-scope models:** `thinkingmachines.ai`, `Inkling-2-Mini` as a Petty base. Inkling remains the second teacher and a Gyuto candidate; it cannot fit 12 GB.
- **Wrong data shape:** `nvidia/Nemotron-SFT-OpenCode-v1`, `sergiopaniego/smoldataenvs-opencode-traces`, `YangzeLiu/OpenClawBench`. OpenCode transfer is capped and anomaly labels are not gold trajectories.
- **Plain chat:** `Cohere/aya_dataset` (also 401), `OpenAssistant/oasst2`. Keep only if the voice/token experiment needs natural chat; never count toward tool-use quotas.
- **Index pages:** `javierbits.com`, `ashhart.com`. Useful for orientation, not evidence.

Kept as support because they change a specific file or gate: `OpenEnv` (lab format), `DrVon` (routing smoke), `vcruz305` (stop rows), `Plans11` (approval rows), `AgentDoG` (safety taxonomy), `Roller` (native export), `Fonzie0.2-4B-GGUF` (serving headroom).

---

## 6. Reference count check

- `ACKNOWLEDGEMENTS.md`: 40 unique URLs.
- `docs/research-teachers-and-lineup.md`: 13 unique URLs; 10 not already in the acknowledgements.
- Deduplicated: **43**.
- Fetched: 42 usable; 1 returned HTTP 401 (`Cohere/aya_dataset`).
- Added model cards: 9 (Qwen3.5-9B, Gemma 4 12B-it, Ministral 3 8B/14B, MiniCPM5-15B-A2.5B-SFT, plus the five already-cited model cards used in the matrix).
