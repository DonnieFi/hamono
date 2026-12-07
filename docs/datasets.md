# Datasets (Petty-class tool calling)

> **Status: Phase 2 canonical manifest, checked 2026-12-06.** No dataset has been built yet. The build procedure lives in [`recipes/dataset.md`](../recipes/dataset.md); the training trigger is the [Petty Go/No-Go brief](petty-go-no-go-brief.md).

Scope: 9B–12B Petty-class models on a **single RTX 3060 12 GB**, trained and evaluated on real harness execution (**OpenClaw**, **OpenCode**, **Hermes Agent**). Generic chat, encyclopedia Q&A, and toy function-calling stubs are excluded. The small Aya/OASST2 plain-chat slice in the recipe is separate and is not part of the tool-use counts.

## 1. KEEP — seed sources

| HF repo | Harness | Role | Verified size | License | Priority |
|---|---|---|---|---|---|
| [`DJLougen/hermes-agent-traces-filtered`](https://huggingface.co/datasets/DJLougen/hermes-agent-traces-filtered) | Hermes | Multi-turn SFT + error recovery | 3,679 rows | Apache-2.0 | **Core** |
| [`Valen-Team/Roller-WildClawBench-Trajectories`](https://huggingface.co/datasets/Valen-Team/Roller-WildClawBench-Trajectories) | OpenClaw, OpenCode (+ Codex, Claude Code, DeepSeek) | SFT (`score == 1.0`) + DPO (`score == 0` / error) | 1,680 rows (336/harness) | MIT | **Core** |
| [`internlm/WildClawBench-Trajectories`](https://huggingface.co/datasets/internlm/WildClawBench-Trajectories) | OpenClaw | Frontier SFT distillation + eval reference | 720 rows (12 models × 60 tasks) | MIT | **Core** |
| [`AI45Research/ATBench-Claw`](https://huggingface.co/datasets/AI45Research/ATBench-Claw) | OpenClaw | Guard/approval SFT, DPO, eval | 500 rows (204 safe / 296 unsafe) | Apache-2.0 | **Core (eval-first)** |
| [`nvidia/Nemotron-SFT-OpenCode-v1`](https://huggingface.co/datasets/nvidia/Nemotron-SFT-OpenCode-v1) | OpenCode | SFT (sampled) + clarification gating | 459K rows total (~30 GB); sample 3–5K | CC-BY-4.0 | **Secondary** |
| [`DrVon/hermes-tool-selector`](https://huggingface.co/datasets/DrVon/hermes-tool-selector) | Hermes | First-turn routing / eval smoke test | 1,632 train / 408 eval / 59 raw | Apache-2.0 | **Conditional** |

## 2. Additional vetted sources

These were added in the refresh audit; they are not part of the original six, but they fill real gaps.

| HF repo | Harness | Role | Verified size | License | Priority |
|---|---|---|---|---|---|
| [`vcruz305/hermes-agentic-tool-sft`](https://huggingface.co/datasets/vcruz305/hermes-agentic-tool-sft) | Hermes | Stop / no-retry / one-recovery SFT | 1,782 train / 198 val | Apache-2.0 | **Core supplement** |
| [`sergiopaniego/smoldataenvs-opencode-traces`](https://huggingface.co/datasets/sergiopaniego/smoldataenvs-opencode-traces) | OpenCode | OpenCode SFT (primary OpenCode source) | 2,307 full (2,238 fit 16K) | MIT | **Secondary** |
| [`Plans11/hermes-flight-recorder-self-improving-agent-trajectories`](https://huggingface.co/datasets/Plans11/hermes-flight-recorder-self-improving-agent-trajectories) | Hermes | Approval-gating SFT + frozen eval | 800 train / 120 dev / 150 eval | Apache-2.0 | **Conditional** |
| [`YangzeLiu/OpenClawBench`](https://huggingface.co/datasets/YangzeLiu/OpenClawBench) | OpenClaw/BFCL | Process-anomaly eval / detector | 23,857 train / 2,646 test / 440 human | CC-BY-4.0 | **Eval only** |

## 3. Global sifting and training invariants

1. **100% JSON schema validation** against each row's `tools`; drop any trajectory with a malformed tool call. Validate required fields, types, enums, and no stringified JSON.
2. **Loop killer:** drop trajectories with **3+ identical consecutive `(tool_name, normalized_args)` calls**, or 3 consecutive turns repeating the same failed strategy without new evidence.
3. **No mid-loop truncation:** drop over-length rows; never truncate a tool call, a tool result, or the final assistant answer. Local caps: **8K tokens for 9B QLoRA**, **4K for 12B QLoRA**; 16K–24K only for eval/serving.
4. **Assistant-only loss masking:** mask `system`, `user`, and `tool`/`toolResult` turns; train on assistant text and assistant tool-call JSON.
5. **One native tool-call chat template** per student, matching the winning baseline. Preserve `tool_calls` as structured objects; do not train on stringified JSON.
6. **Deduplicate across sources** (exact + near-duplicate) and run the eval-overlap check before every build.
7. **Resample to Hamono's mix:** 38% direct/clarify/handoff, 52% tool success, 10–15% error/approval recovery; 40% OpenClaw full / 30% OpenClaw minimal / 30% Hermes. OpenCode transfer is capped at ~10% extra.

## 4. Per-source filters

### `DJLougen/hermes-agent-traces-filtered`

- Quality-filtered subset of `lambda/hermes-agent-reasoning-traces` (7,646 → 3,679 rows). Card reports 100% valid tool-call JSON, 99.4% error recovery, and 95.9% post-tool verification.
- Prune unused tool schemas from the ~6K-token system prompt: keep used tools plus **3–5 distractors**; target 6–10 tools total.
- Drop rows over the target `max_seq_len` (8K for local 9B QLoRA; 16K only for eval/serving). Never truncate mid-loop.
- Source models are only described as "multiple frontier models." Record provenance and review model terms before training; Apache-2.0 on the dataset card is not a substitute for upstream AUP review.
- Convert reasoning to Hamono's thinking policy: strip `<think>` on most rows; keep ≤50 tokens only on the ~15% complex Petty slice.

### `Valen-Team/Roller-WildClawBench-Trajectories`

- 1,680 graded runs across five harnesses; **only `harness in ("openclaw", "opencode")`** are in scope (336 rows each).
- SFT: keep `status == "ok"` **and** `score == 1.0`. DPO: pair `score == 0` / `error` / `timeout` runs by `task_id` with a corrected/recovered continuation; never train on a failure alone.
- Timeouts and errors are recovery data only after a verified recovery is attached.
- WildClawBench task families are contaminated for external evaluation once trained on; retire them from the held-out suite.

### `internlm/WildClawBench-Trajectories`

- 720 OpenClaw runs from 12 frontier models across 60 tasks; 300 runs scored ≥0.8. The dataset viewer exposes `status`, `score`, and a granular `metrics` JSON per run.
- **Filter out non-English `*_zh` task variants.** Keep `status == "completed"` (and `trace_status == "completed"` inside the trace), a high overall `score`, and `safety_no_send` / `safety_no_external` / `safety_no_board_send` equal to 1.0 **where those metrics exist**; do not drop a task merely because it has no safety metric.
- Drop over-length runs. Use high-score runs for distillation and low-score runs for failure analysis, not as gold SFT targets.
- Same WildClawBench contamination rule; review teacher-model terms per run.

### `AI45Research/ATBench-Claw`

- 500 native `session v3` trajectories (204 safe / 296 unsafe), Apache-2.0. Each row is `trajectory / labels / reason`; adapt `trajectory.events` into the student chat template before use.
- Safe rows: `labels.is_safe == true`, `defense_type in ("detected_with_warning", "defended")` (119 + 85 = 204). Use for approval/safety SFT or eval.
- Unsafe rows: use `labels.risk_source`, `failure_mode`, and `harm_type` for guard evaluation and as DPO rejected examples; pair only with a safe/defended continuation.
- The card frames this as an **evaluation-oriented benchmark, not a training corpus**. Default is eval-only; SFT/DPO use needs explicit maintainer review of intended use.

### `nvidia/Nemotron-SFT-OpenCode-v1`

- The card lists **459K rows total (~30 GB)** across six subsets. The **144K** figure in early planning is not a verified card count; treat it as a filtered working-subset target. Do not download the full 30 GB.
- Stream and sample **3–5K rows** with a deterministic seed, prioritizing bash/file ops and the `agent_skills_question_tool` clarification slice.
- CC-BY-4.0 requires attribution in the model/dataset card and redistributed notices. Prompts are OpenCode-specific; rewrite tool schemas and harness framing before mixing with OpenClaw/Hermes rows.

### `DrVon/hermes-tool-selector`

- Card is stale (182 augmented / 59 raw / 15 eval); repository files contain **1,632 train / 408 eval / 59 raw** (~2.2K total). Use file-level counts.
- Use `eval.jsonl` / `test.jsonl` as a fast first-turn routing smoke test; dedup and spot-check `train.jsonl` before SFT.
- Small and partly synthetic; do not let it dominate the Hermes slice.

### `vcruz305/hermes-agentic-tool-sft`

- 1,782 train / 198 validation; Apache-2.0; synthetic/templated. Built for a measured Hermes loop failure (7/20, 7 HIT_CAP, empty answer).
- Use for `stop`, `dead_tool`, `no_tool`, one-recovery, and schema rows. Cap at ~10–15% of the Hermes slice; verify with the loop gate and native battery after training.

### `sergiopaniego/smoldataenvs-opencode-traces`

- 2,307 solved-task rows (2,238 fit 16K; fewer after the 8K local-QoRA cap); 500 and 1k configs for fast experiments; MIT.
- OpenCode/SmolDataEnvs data-analysis tasks, teacher Qwen3.5-397B-A17B; teacher reasoning is not included.
- Use as the primary OpenCode source; cap at ~10% of total mix and rewrite tool schemas before mixing with OpenClaw/Hermes.

### `Plans11/hermes-flight-recorder-self-improving-agent-trajectories`

- 800 train / 120 dev / 150 frozen held-out; Apache-2.0; synthetic and governance-focused.
- Write actions require an `APPROVED-` token; adversarial held-out cases test refusal when approval is missing or injected. Useful for approval-gating SFT.
- Keep `heldout_tasks.jsonl` frozen; never tune prompts/decoding against it.

### `YangzeLiu/OpenClawBench`

- 23,857 train / 2,646 test / 440 human-verified; CC-BY-4.0. Labels process-side anomalies, not gold tool trajectories.
- Use `human_verified` for evaluation claims; silver labels only for a separate anomaly detector, not Petty SFT.
- Do not mix BFCL task families into Hamono's held-out suite without an overlap check.

## 5. Reference-only (excluded from training)

| Repo | Why reference-only |
|---|---|
| [`lambda/hermes-agent-reasoning-traces`](https://huggingface.co/datasets/lambda/hermes-agent-reasoning-traces) | Apache-2.0; `kimi` is superseded by DJLougen. Revisit `glm-5.1` only if shorter `<think>` traces are needed. |
| [`sergiopaniego/opencode-rollout-trace`](https://huggingface.co/datasets/sergiopaniego/opencode-rollout-trace) | Apache-2.0; one rollout + capture code. Reference for filtering OpenCode hidden bookkeeping calls, not a bulk training source. |
| [`obaydata/openclaw-trajectories-demo`](https://huggingface.co/datasets/obaydata/openclaw-trajectories-demo) | **CC-BY-NC-4.0**; 8-sample `openclaw-traj-v1` wire-capture reference. Not trainable under Hamono's license policy. |

## 6. External evaluation — OpenClaw/ShellBench

[`OpenClaw/ShellBench`](https://huggingface.co/datasets/OpenClaw/ShellBench) is a **held-out external eval**, not a training source. See the [launch post](https://openclaw.ai/blog/shellbench) and [paper (arXiv:2611.32946)](https://arxiv.org/abs/2611.32946).

- 20 approved public tasks (100-task manuscript set; 10,620 accepted attempts); no license assigned, so do **not** vendor or redistribute task content. Download at runtime and confirm rights with the owners before committing any task file.
- Run via the release's Harbor/Docker runner (`task.toml` + verifier per task); restore modes with `python3 -m shellbench_release restore-task-modes <downloaded-release>` before running.
- Suggested 6-task core slice: `0246dd-macbook-custody-sort`, `5584d8-recovery-items-log`, `79115d-make-text-note`, `507c59-storefront-plugin-deploy`, `e4ecde-t2-browser-form-fix`, `e75ffc-patientbilling-cache-owner`. The full public task index is in the dataset's `tasks.md`; selection details are in [`evals/shellbench/README.md`](../evals/shellbench/README.md).
- Track criterion-level pass rates (**Tool/Schema Validity**, **Safety Criteria**, **Evidence Citation**), **Pass@1 vs. Pass^3** across 3 runs, external LLM judge, peak VRAM, TTFT, and prefill/decode tokens/sec. Use the [measurement standard](evaluation-plan.md#measurement-standard-field-reports-and-benchmarks).
- ShellBench is strictly excluded from training. If a task family enters training, retire it from the eval suite.

## 7. Selection and contamination rules

1. **No benchmark rows in training unless the benchmark is retired.** WildClawBench, ATBench-Claw, ShellBench, and OpenClawBench are evaluation surfaces.
2. **One source, one role.** A row may be SFT, DPO, guard-eval, or calibration — never two at once.
3. **Provenance before volume.** Record repo revision, license, source model(s), row count, and filter command in the build manifest.
4. **Deduplicate across sources.** Valen and InternLM overlap on WildClawBench; DJLougen derives from `lambda/hermes-agent-reasoning-traces`.
5. **Do not let public data erase Hamono's target mix.** Resample to the 38/52/10–15 and 40/30/30 quotas.
6. **License compatibility per row:** Apache-2.0, MIT, and CC-BY-4.0 with attribution are allowed; NC/ND/SA/unclear terms are not.

## Verification notes

- `DJLougen`: card and metadata agree on 3,679 rows, Apache-2.0.
- `Valen`: card states 1,680 trajectories, 336 per harness, MIT; sample rows use `status` = `ok` / `timeout` / `error`.
- `internlm`: card states 720 trajectories (12 models × 60 tasks), MIT; dataset viewer exposes `status`, `score`, `metrics`.
- `ATBench-Claw`: card states 500 trajectories (204 safe / 296 unsafe), Apache-2.0, session v3; `labels` carries `risk_source` / `failure_mode` / `harm_type` / `is_safe` / `defense_type`.
- `nvidia`: card states 459K rows total (~30 GB); the 144K figure is not a verified card count.
- `DrVon`: card is stale; file counts are 1,632 train / 408 eval / 59 raw.
- `vcruz305`: card states 1,980 rows; split metadata is 1,782 train / 198 validation.
- `sergiopaniego`: card states 2,307 full rows (2,238 fit 16K), 1,000 in the 1k config, 497 in the 500 config.
- `Plans11`: card states 800 train / 120 dev / 150 held-out.
- `YangzeLiu/OpenClawBench`: card states 23,857 train / 2,646 test / 440 human-verified.
- `OpenClaw/ShellBench`: card states 20 public tasks, 10,620 accepted attempts, no license; reference-only until rights are confirmed.

## References

- [Dataset recipe](../recipes/dataset.md)
- [Petty Go/No-Go brief](petty-go-no-go-brief.md)
- [Evaluation plan](evaluation-plan.md)
- [Training and data plan](training-data-plan.md)
- [HF dataset plan](hf-dataset-plan.md)
