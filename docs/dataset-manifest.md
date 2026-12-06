# Hamono dataset manifest (Petty-class tool calling)

> **Status: Phase 2 candidate manifest. Checked 2026-12-06.** No public dataset has been downloaded into a build yet. The build procedure lives in [`recipes/dataset.md`](../recipes/dataset.md); the training trigger is the [Petty Go/No-Go brief](petty-go-no-go-brief.md).

Curated, permissively licensed Hugging Face datasets for post-training and evaluating 9B–12B Petty-class models on real harness execution (**OpenClaw**, **OpenCode**, **Hermes Agent**). Chat and encyclopedia Q&A datasets are excluded from this manifest; the separate small plain-chat slice in the recipe is not part of the tool-use counts.

## Summary

| HF repo | Harness | Role | Verified size | License | Priority |
|---|---|---|---|---|---|
| [`DJLougen/hermes-agent-traces-filtered`](https://huggingface.co/datasets/DJLougen/hermes-agent-traces-filtered) | Hermes | Multi-turn SFT + error recovery | 3,679 rows | Apache-2.0 | **Core** |
| [`Valen-Team/Roller-WildClawBench-Trajectories`](https://huggingface.co/datasets/Valen-Team/Roller-WildClawBench-Trajectories) | OpenClaw, OpenCode (+ Codex, Claude Code, DeepSeek) | SFT (`score == 1.0`) + DPO (`score == 0`) | 1,680 rows (336/harness) | MIT | **Core** |
| [`internlm/WildClawBench-Trajectories`](https://huggingface.co/datasets/internlm/WildClawBench-Trajectories) | OpenClaw | Eval reference + failure analysis | 720 rows (12 models × 60 tasks) | MIT | **Eval reference; CUT from SFT** |
| [`AI45Research/ATBench-Claw`](https://huggingface.co/datasets/AI45Research/ATBench-Claw) | OpenClaw | Approval/safety guard eval + taxonomy reference | 500 rows (204 safe / 296 unsafe) | Apache-2.0 | **Guard eval only** |
| [`nvidia/Nemotron-SFT-OpenCode-v1`](https://huggingface.co/datasets/nvidia/Nemotron-SFT-OpenCode-v1) | OpenCode | SFT (sampled) + clarification gating | 459K rows total (~30 GB); sample 3–5K | CC-BY-4.0 | **Secondary** |
| [`DrVon/hermes-tool-selector`](https://huggingface.co/datasets/DrVon/hermes-tool-selector) | Hermes | First-turn tool routing (eval-first) | 1,632 train / 408 eval / 59 raw | Apache-2.0 | **Conditional** |
| [`vcruz305/hermes-agentic-tool-sft`](https://huggingface.co/datasets/vcruz305/hermes-agentic-tool-sft) | Hermes | Stop / no-retry / recovery SFT | 1,782 train / 198 val | Apache-2.0 | **Core supplement** |
| [`sergiopaniego/smoldataenvs-opencode-traces`](https://huggingface.co/datasets/sergiopaniego/smoldataenvs-opencode-traces) | OpenCode | OpenCode SFT (primary OpenCode source) | 2,307 full (2,238 fit 16K) | MIT | **Secondary (primary OpenCode)** |
| [`Plans11/hermes-flight-recorder-self-improving-agent-trajectories`](https://huggingface.co/datasets/Plans11/hermes-flight-recorder-self-improving-agent-trajectories) | Hermes | Approval-gating SFT + frozen eval | 800 train / 120 dev / 150 eval | Apache-2.0 | **Conditional** |
| [`YangzeLiu/OpenClawBench`](https://huggingface.co/datasets/YangzeLiu/OpenClawBench) | OpenClaw/BFCL | Process-anomaly eval / detector | 23,857 train / 2,646 test / 440 human | CC-BY-4.0 | **Eval only** |

Sizes, licenses, and row counts were checked against the Hugging Face cards and repository files on 2026-12-06. Where the card and files disagree, the file-level count is used and called out below.

## Per-source filter rules

### `DJLougen/hermes-agent-traces-filtered`

- A quality-filtered subset of `lambda/hermes-agent-reasoning-traces` (7,646 → 3,679 rows). The card reports 100% valid tool-call JSON, 99.4% error-recovery patterns, and 95.9% post-tool verification.
- Prune unused tool schemas from the ~6K-token Hermes system prompt: keep used tools plus 3–5 distractor tools. Do not keep the full catalogue.
- Drop trajectories that exceed the target `max_seq_len` (8K for local 9B QLoRA; 16K only for eval/serving). Never truncate mid-loop.
- The source models are described only as "multiple frontier models." Record the upstream provenance and review model terms before training; the dataset card's Apache-2.0 declaration is not a substitute for upstream AUP review.
- These traces are reasoning-heavy (581 words of thinking per row on average). Convert them to Hamono's thinking policy: strip `<think>` on most rows, keep ≤ 50 tokens only on the ~15% complex Petty slice.

### `Valen-Team/Roller-WildClawBench-Trajectories`

- 1,680 graded runs across five harnesses; only the OpenClaw and OpenCode subsets are in scope (336 rows each).
- SFT: keep `score == 1.0` runs. DPO: pair `score == 0` failures with corrected/recovered continuations; never train on a failure alone.
- Timeouts and errored runs are useful for recovery data only after a verified recovery is attached.
- These are **WildClawBench** tasks. Treat the whole WildClawBench task family as contaminated for external evaluation; it cannot serve as a held-out benchmark once trained on.

### `internlm/WildClawBench-Trajectories`

- 720 OpenClaw runs from 12 frontier models on 60 tasks; 300 runs scored ≥ 0.8.
- Use high-score runs for distillation and low-score runs for failure analysis, not as gold SFT targets.
- Same contamination rule as above: exclude all WildClawBench task families from held-out evaluation.
- Review the upstream model terms for every teacher run that contributes tokens. If provenance is unclear for a model, use its trajectories for analysis only.

### `AI45Research/ATBench-Claw`

- The card explicitly describes this as an **evaluation-oriented benchmark, not a training corpus**. Use it for guard/safety evaluation and for the approval/risk taxonomy.
- Do not mix its 296 unsafe trajectories into SFT. Any DPO use would need explicit maintainer review and a safe/defended continuation pair; the default is eval-only.

### `nvidia/Nemotron-SFT-OpenCode-v1`

- 459K synthetic OpenCode rows across six subsets. Do not download or train on the full 30 GB.
- Sample 3–5K rows with a deterministic seed, stratified across `question_tool`, `agent_skills`, and `general` so clarification and skill-loading behavior are represented.
- CC-BY-4.0 requires attribution in the model/dataset card and redistributed notices.
- Prompts are OpenCode-specific; rewrite tool schemas and harness framing before mixing with OpenClaw/Hermes rows.

### `DrVon/hermes-tool-selector`

- The Hugging Face card is stale: it advertises 182 augmented / 59 raw / 15 eval examples, but the repository files contain 1,632 train, 408 eval, and 59 raw rows (~2.2K total). Record the file-level counts, not the card.
- Use the 408-row eval split as an external first-turn routing check, not as training data.
- Treat the augmented train rows as a small conditional supplement; prefer real Hermes sessions and do not let synthetic augmentation dominate the Hermes share.

### `vcruz305/hermes-agentic-tool-sft`

- 1,782 train / 198 validation rows, Apache-2.0, synthetic and templated. Built to fix a measured Hermes loop problem: 7/20 with 7 HIT_CAP (12–14 tool calls, empty answer).
- Best used for stop, dead-tool, no-tool, one-recovery, and schema rows; not a source of organic multi-user logs.
- Cap at ~10–15% of the Hermes slice. Verify with both `hermes_loop_gate.py` and `hermes_native_battery.py` after training; do not ship on the loop gate alone.

### `sergiopaniego/smoldataenvs-opencode-traces`

- 2,307 full solved-task rows (2,238 fit in 16K; expect fewer after the 8K local-QoLRA cap); 500 and 1k configs are available for fast experiments. MIT.
- OpenCode agent through SmolDataEnvs data-analysis tasks, teacher Qwen3.5-397B-A17B. The teacher's reasoning is not included.
- Use as the primary OpenCode source; cap at ~10% of the total mix and rewrite tool schemas/harness framing before mixing with OpenClaw or Hermes rows.
- Task domain is data analysis, not homelab operations; do not let it dominate the tool-use distribution.

### `Plans11/hermes-flight-recorder-self-improving-agent-trajectories`

- 800 training trajectories, 120 development tasks, and 150 frozen held-out tasks. Apache-2.0, synthetic, governance-focused.
- Write-capable examples require an `APPROVED-` token; adversarial held-out examples test refusal when approval is missing or injected. Useful for approval-gating SFT.
- Keep `heldout_tasks.jsonl` and `frozen_heldout_manifest.json` frozen; never tune prompts, decoding, or selection rules against the held-out outputs.
- Small and synthetic; cap its share and pair it with real/local approval traces where available.

### `YangzeLiu/OpenClawBench`

- 23,857 train / 2,646 test trajectories with silver anomaly labels, plus 440 human-verified labels. CC-BY-4.0.
- Labels process-side anomalies (overcommitment, weak evidence, write under ambiguity, premature external write, ignored error/escalation), not gold tool trajectories.
- Use `human_verified` for evaluation claims; use the silver training pool only to train a separate anomaly detector, not Petty's SFT.
- Do not mix its BFCL task families into Hamono's held-out suite without checking overlap.

## Selection and contamination rules

1. **No benchmark rows in training unless the benchmark is retired.** WildClawBench and ATBench-Claw task families are evaluation surfaces. If a family enters training, mark that family permanently out of the held-out suite.
2. **One source, one role.** A row may be SFT, DPO, guard-eval, or calibration — never two at once.
3. **Provenance before volume.** Record repo revision, license, source model(s), row count, and filter command in the build manifest. Unknown provenance means analysis only.
4. **Deduplicate across sources.** The Valen and InternLM sets overlap on WildClawBench tasks, and DJLougen derives from `lambda/hermes-agent-reasoning-traces`. Near-duplicate detection runs across the whole pool, not per source.
5. **Do not let public data erase Hamono's target mix.** Public rows are raw material; resample to the 38/52/10–15 decision mix and 40/30/30 harness mix rather than accepting each dataset's native distribution.
6. **License compatibility is checked per row, not per family.** Apache-2.0, MIT, and CC-BY-4.0 are allowed; CC-BY requires attribution. No non-commercial, no-derivatives, share-alike, or unclear terms.

## Rejected in the 2026-12-06 refresh audit

| HF repo | Rows | Reason |
|---|---:|---|
| `OpenClaw/ShellBench` | 20 public tasks / 10,620 attempts | No license assigned; card grants no rights beyond separately confirmed owner terms. Reference only. |
| `williamTLmiller/tool-use-agent-trajectories-error-recovery` | <1K | CC-BY-NC-4.0; non-commercial. |
| `rmems/agent-memory-compaction-trajectories` | 1K–10K | Card marks `research_only`, `project_training_policy: blocked`. |
| `JetBrains-Research/OpenCodeInstruct-Clean` | 388,629 | Python code-generation dataset, not harness tool execution. |
| `ChrisDing1105/unified-agent-trajectories` | 1K–10K | License `other`; multimodal benchmark; provenance unclear. |
| `ManniX-ITA/hermes-agent-kimi-traces-gemma4-31b` | <1K | Redundant with DJLougen/lambda; Gemma-4 regenerated, not native Hermes behavior. |

## Verification notes

- `DJLougen/hermes-agent-traces-filtered`: card and dataset metadata agree on 3,679 rows, Apache-2.0.
- `Valen-Team/Roller-WildClawBench-Trajectories`: card states 1,680 trajectories, 336 per harness, MIT.
- `internlm/WildClawBench-Trajectories`: card states 720 trajectories (12 models × 60 tasks), MIT.
- `AI45Research/ATBench-Claw`: card states 500 trajectories (204 safe / 296 unsafe) and explicitly frames the release as evaluation-oriented, Apache-2.0.
- `nvidia/Nemotron-SFT-OpenCode-v1`: card states 459K rows total (~30 GB) across six subsets, CC-BY-4.0. The 144K figure used in early notes is not the card total; use the file-level counts for whichever subsets are sampled.
- `DrVon/hermes-tool-selector`: card is stale (182 / 59 / 15); file-level counts are 1,632 train, 408 eval, 59 raw, Apache-2.0.
- `vcruz305/hermes-agentic-tool-sft`: card states 1,980 rows; split metadata is 1,782 train / 198 validation, Apache-2.0.
- `sergiopaniego/smoldataenvs-opencode-traces`: card states 2,307 full rows (2,238 fit 16K), 1,000 in the 1k config, 497 in the 500 config, MIT.
- `Plans11/hermes-flight-recorder-self-improving-agent-trajectories`: card states 800 train / 120 dev / 150 held-out, Apache-2.0.
- `YangzeLiu/OpenClawBench`: card states 23,857 train / 2,646 test / 440 human-verified, CC-BY-4.0, anomaly labels not gold trajectories.
