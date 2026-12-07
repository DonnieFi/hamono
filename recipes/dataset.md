# Dataset recipe (`recipes/dataset.md`)

> **Status: Phase 2 specification.** This recipe describes how Hamono turns opt-in collaborator evidence and verified teacher rollouts into the v1 Petty training set. The pipeline code lives under [`pipelines/`](../pipelines/README.md); no dataset has been generated yet.

This is the repeatable build order for the **~1,500–1,800 episode v1 Petty dataset**. Every step is deterministic until the calibrated judge stage, and every build emits a manifest that validates against [`data/schemas/manifest.schema.json`](../data/schemas/manifest.schema.json).

## 1. Target output

| Property | v1 target |
|---|---|
| Episodes | 1,500–1,800 |
| Context ceiling | ≤ 24,576 tokens per episode for eval/serving; **8K for 9B QLoRA and 4K for 12B QLoRA** on the 12 GB RTX 3060 |
| Decision mix | 38% direct / clarify / handoff, 52% successful tool use, 10–15% real error & `approval-pending` recovery |
| Harness mix | 40% OpenClaw `full`, 30% OpenClaw `minimal`, 30% Hermes Agent |
| OS mix | Balanced Linux / macOS / Windows |
| Voice | Hamono craftsperson default, with varied `SOUL.md` overrides that the answer yields to |
| Thinking | Off by default; ≤ 50-token `<think>` on ~15% of complex Petty rows only |
| Splits | `train`, `validation`, plus separate `imatrix` and REAP calibration corpora |

Tier derivatives are produced from this core, not collected separately:

- **Ko-bocho (~3B):** share ~85%; rewrite the ~15% complex/risky multi-step rows into inspect → evidence summary → clean handoff.
- **Gyuto (~12B+):** add deeper multi-service root-cause chains and an optional screenshot/vision verify-then-act slice.

## 2. Inputs and license allowlist

Only these sources may enter a build:

| Source | Role | Terms |
|---|---|---|
| Opt-in Clawtributor traces | Real cross-OS friction, error payloads, calibration prompts | Private tier only; never published raw |
| `openbmb/MiniCPM5-15B-A2.5B-SFT` rollouts | Primary teacher | Apache 2.0 |
| `thinkingmachines/Inkling-2-Mini` rollouts | Second teacher for planning/cross-OS diversity | Apache 2.0 + Model AUP |
| `Cohere/aya_dataset` | General-chat slice | Apache 2.0 |
| `OpenAssistant/oasst2` | General-chat slice | Apache 2.0 |
| Hamono-authored scenarios | Held-in task templates | MIT (project) |

**License policy:** public sources must be permissively licensed — **Apache-2.0**, **MIT**, or **CC-BY-4.0 with attribution**. No non-commercial, no-derivatives, share-alike, or unclear-license corpora.

**Excluded:** `no_robots`, `evol-instruct`, any non-commercial or unclear-license corpus, and anything containing real credentials or personal infrastructure. This tool-use manifest also excludes chat/encyclopedia Q&A datasets; the small Aya/OASST2 plain-chat slice above stays separate and is not part of the tool-use counts.

Before generation, freeze [`evals/scenarios/`](../evals/scenarios/README.md) and record its file hashes in the build manifest. Evaluation rows are never copied, paraphrased, or used as generation seeds.

### 2.1 Curated public harness datasets

The vetted public sources, verified row counts, licenses, and per-source filter rules live in the [dataset manifest](../docs/datasets.md). Core SFT sources are `DJLougen/hermes-agent-traces-filtered`, `Valen-Team/Roller-WildClawBench-Trajectories`, and the stop/recovery supplement `vcruz305/hermes-agentic-tool-sft`; `internlm/WildClawBench-Trajectories` is eval-only, `sergiopaniego/smoldataenvs-opencode-traces` is the primary OpenCode transfer source, `AI45Research/ATBench-Claw` and `YangzeLiu/OpenClawBench` are eval/guard-only, `nvidia/Nemotron-SFT-OpenCode-v1` is a sampled secondary source, `Plans11/hermes-flight-recorder-self-improving-agent-trajectories` is a conditional approval-gating source, and `DrVon/hermes-tool-selector` is conditional/eval-first.

Every public source must pass the same schema, scrub, deterministic-filter, and deduplication gates as Hamono-authored rows. Benchmark families used in training are permanently removed from the held-out suite; see the manifest's contamination rules.

## 3. Build order

### Step 0 — Preflight

1. Check out the intended commit and record `git rev-parse HEAD` in the manifest.
2. Verify the eval-scenario freeze hash and the license allowlist above.
3. Resolve every public dataset to a pinned revision (commit SHA or dataset version) and record its license, source models, and row counts.
4. Create private staging repositories for the dataset and checkpoints (Hugging Face private repos or equivalent). Never use a public repo for collaborator traces.
5. Confirm that `data/raw/`, `data/interim/`, and `data/processed/` are gitignored.

### Step 1 — Scrub collaborator traces locally

Run the opt-in scrub-and-tag CLI on the contributor's own machine. Nothing leaves that machine until the contributor reviews the export.

The scrubber must redact or replace:

- API keys, tokens, passwords, cookies, and SSH keys
- Tailscale/WireGuard node names, keys, MagicDNS names, and IPs
- LAN/WAN IPs, MAC addresses, SSIDs, and hostnames
- Usernames, emails, home directories, mounts, and absolute personal paths
- Personal `USER.md` / `MEMORY.md` content and private chat text

Tag each episode with observed friction (`prompt-bloat`, `bad-tool-call`, `os-mismatch`, `missed-skill`, `too-verbose`, `approval-pending`, and so on). Tagging informs scenario design; it is not training text.

**Exit gate:** contributor spot-check signed off; automated secret scan returns zero hits.

### Step 2 — Generate verified teacher rollouts

For each held-in scenario template:

1. Run **MiniCPM5-15B-A2.5B-SFT** and **Inkling 2 Mini** inside the disposable lab with the matching OS/harness prompt surface.
2. Allow multi-turn tool use with the harness's real approval semantics.
3. Run the scripted verifier against the lab's end state.
4. Keep only episodes that pass the verifier. Harvest failure and unsafe pairs separately for preference data.

Do not ask a teacher to narrate a task it did not execute. A rollout without a verifier result is rejected, not judged.

### Step 2b — Ingest curated public trajectories

For every **KEEP/ADD training** repo in the [dataset manifest](../docs/datasets.md):

1. Pin the dataset revision and download only the required config/split; stream where possible.
2. Run the same schema validation, scrub, and deterministic filters as Hamono-authored rows. A public row does not inherit trust from its source.
3. Apply the per-source filter rules and contamination rules in the [dataset manifest](../docs/datasets.md).
4. Record the source repo, revision, license, source model(s), and row counts before and after filtering.
5. Deduplicate against the full pool, not just the same source.

**Exit gate:** every public row maps to a pinned source and a recorded license; no benchmark family enters training without being retired from the held-out suite. External eval sources such as `OpenClaw/ShellBench` are never ingested.

### Step 3 — Apply deterministic filters

Run these checks in Python before any LLM judge:

1. Valid JSON/XML against [`trajectory.schema.json`](../data/schemas/trajectory.schema.json) and the active tool schemas.
2. ≤ 24,576 tokens for evaluation/serving; ≤ 8K for 9B QLoRA and ≤ 4K for 12B QLoRA; assistant prose ≤ ~100 words outside tool calls.
3. OS sanity: no `systemctl` on macOS/Windows rows; no unescaped POSIX paths in native PowerShell rows.
4. No repeated identical `(tool_name, arguments)` loops.
5. Every cited IP, peer, container, path, or metric appears in a prior tool or user turn.
6. No sycophantic filler (`"Certainly!"`, `"I'd be happy to..."`, and similar).
7. No identical sentence appears in more than five answers across the build.
8. `secret_scan_clean == true`.
9. Zero exact or near-duplicate overlap with the frozen eval scenarios.

Rows that fail only because of ungrounded extra summary prose are stripped and re-checked. Rows that fail a structural or safety check are discarded.

### Step 4 — Calibrate the judge, then assemble

1. Hand-check 15 episodes, then require the judge to reproduce those labels (target 15/15 agreement) before judging the full pool.
2. Enforce the decision and harness quotas from §1. Prefer quality over filling a quota; record any shortfall in the manifest.
3. Apply the 90/10 context-distillation split: strip extra behavioral coaching from ~90% of system prompts, retain standard prompts on ~10% so behavior bakes into the weights without breaking runtime prompts.
4. Vary `SOUL.md` personas across rows and verify the assistant yields to each one.
5. Build `train` / `validation` splits with no scenario-family leakage between them.

### Step 5 — Emit auxiliary corpora

From the same verified pool, emit:

- **`imatrix` calibration:** sanitized tool schemas plus representative cross-OS tool-call episodes, used before `Q4_K_M` quantization.
- **REAP calibration:** homelab/tool-use prompts for router activation statistics, not general chat.
- **Preference pairs (optional):** verifier-failing or unsafe trajectories paired with corrected recoveries, for DPO/GRPO only if approval-gate or schema drift persists after SFT.

### Step 6 — Manifest and acceptance

Emit a manifest containing at least:

- source commit and build ID
- every source repo and pinned revision, with license and source-model provenance
- teacher model revisions and quantizations
- eval-scenario freeze hash
- row counts per split, decision bucket, harness, OS, and tier
- filter pass/fail counts and judge calibration result
- license allowlist confirmation and secret-scan result
- output file hashes

**Acceptance checklist:**

- [ ] Every row validates against the trajectory schema.
- [ ] Every row fits the target training cap: 8K for 9B QLoRA or 4K for 12B QLoRA (24K only for eval/serving).
- [ ] Every public row has a pinned source revision, license, and source-model provenance.
- [ ] No benchmark family used in training remains in the held-out suite.
- [ ] Decision mix within ±3 points of 38/52/10–15.
- [ ] Harness mix within ±3 points of 40/30/30.
- [ ] All three OS families represented, with no single OS above 45%.
- [ ] Zero eval overlap; zero secret hits; zero ungrounded citations.
- [ ] `train`/`validation` split has no scenario-family leakage.
- [ ] Manifest validates against the manifest schema and is committed with the build.
- [ ] Maintainer spot-check completed before training.

## 4. What not to do

- Do not bulk-upload collaborator sessions or skip local scrubbing.
- Do not train on held-out evaluation scenarios or their paraphrases.
- Do not let an LLM judge replace verifier results or deterministic checks.
- Do not mix general chat into the tool-use buckets to pad counts.
- Do not commit raw logs, JSONL, Parquet, weights, or checkpoints.
- Do not publish a dataset without the separate opt-in and license gates in [`docs/hf-dataset-plan.md`](../docs/hf-dataset-plan.md).

## 5. References

- [Training and data plan](../docs/training-data-plan.md) — sizing, distributions, and deterministic checks
- [HF dataset plan](../docs/hf-dataset-plan.md) — private/public tiers and release gates
- [Pipelines](../pipelines/README.md) — scrubber, rollout, filter, and packaging stages
- [Trajectory schema](../data/schemas/trajectory.schema.json) and [manifest schema](../data/schemas/manifest.schema.json)
- [Evaluation plan](../docs/evaluation-plan.md) — held-out suite and reporting rules
