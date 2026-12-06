# Training and data plan (Hamono)

**Nothing collected, uploaded, or trained yet.** Pipeline architecture lives under [`pipelines/`](../pipelines/README.md) and schemas under [`data/`](../data/README.md).

## Dataset sizing & decision balance

Following field-proven small-agent builds (`Fonzie0.2-4B`, `Javi0.3/0.4` — see [research notes](research-teachers-and-lineup.md)), Hamono targets a **high-signal ~1,500–2,000-episode v1 dataset** (1–2 epochs, LoRA `r=16`, `train_on_responses_only`) rather than noisy 100k-row generic Q&A.

To prevent over-eager tool calling and teach real failure recovery, every build enforces an explicit **decision distribution**:
- **~35–38% No immediate mutation / direct response:** Direct answers where no tool is needed, clarifying questions for ambiguous prompts, false-premise catches, and **explicit approval requests** before destructive actions.
- **~50–52% Successful tool trajectories:** Complete multi-turn episodes (`inspect → diagnose → act within authorization → verify`).
- **~10–15% Real error & failure recovery:** Episodes containing authentic Linux/Docker/OpenClaw errors (container missing, permission denied, port in use, timeout, non-zero exit) where the model reads the error, updates its hypothesis, and recovers cleanly.

## Context distillation & multi-harness generalization
- **90/10 context distillation:** Teachers generate trajectories under rich homelab diagnostic/restraint coaching; ~90% of student training rows strip extra coaching prose while keeping authentic harness system prompts (`10%` retain explicit extra coaching overrides).
- **40 / 30 / 30 harness prompt split:** Format training episodes as **40% OpenClaw `full`**, **30% OpenClaw `minimal`** (sub-agent surface without `Execution Bias` / `Memory` boilerplate), and **30% Hermes Agent** (`Stable → Context → Volatile`), plus schema perturbations so models read active schemas rather than memorizing fixed tool names. See [v1 Evaluation & Harness Co-Design](v1-evaluation-and-harness-codesign.md).

## Data sources

### 1. Dual-teacher lab trajectories (synthetic, execution-verified)
- Generate episodes inside [`lab/`](../lab/README.md) with **Inkling 2 Mini** and **MiniCPM5-15B-A2.5B**, keeping only rows that pass both **deterministic Python filters** and the **scripted lab end-state verifier**.
- *(Closed frontier models may assist with scenario design, edge-case rubrics, or private prototyping, while public HF dataset/model releases remain strictly Apache 2.0-clean.)*

### 2. Real OpenClaw tool calls and session logs (sanitized)
- Extract real homelab ops sessions into gitignored `data/raw/openclaw/`, scrub all secrets/PII/IPs/hostnames, and normalize into [`data/schemas/trajectory.schema.json`](../data/schemas/trajectory.schema.json).
- Also extract a sanitized calibration text corpus (`data/processed/imatrix_calibration.txt` and `reap_calibration.jsonl`) for `llama.cpp` `imatrix` quantization and optional REAP MoE expert pruning.

### 3. Targeted v0.2 failure-fix episodes
- After running v0.1 inside OpenClaw against held-out scenarios, author targeted counter-examples for observed failure modes (hallucinated flags, repeated identical calls, skipped verification).

## Deterministic code checks (before any LLM judge or training run)
Every candidate row must pass automated Python checks:
1. Valid JSON against `trajectory.schema.json` and active tool schemas (up to `24,576` tokens max sequence length so long OpenClaw + multi-turn tool traces aren't truncated mid-episode)
2. Zero repeated identical `(tool_name, arguments)` loops, and non-log prose summaries capped at ~100 words
3. Every host/container/port/metric cited in the assistant's summary exists in prior tool outputs (rows rejected *only* for extra ungrounded summary details can be surgically stripped of those details and re-checked, per `Fonzie0.2`)
4. **Anti-boilerplate n-gram check:** no identical sentence appears across >5 assistant answers in the dataset build
5. **15-row human calibration** of any LLM judge (`≥14/15` agreement) before bulk scoring, plus strict exclusion of non-commercial datasets (e.g., `no_robots`; use Apache-2.0 `Cohere/aya_dataset` or `OpenAssistant/oasst2` if a small plain-chat slice is needed)
6. Zero secret-scanner or personal-identifier regex hits (`secret_scan_clean == true`)
7. Zero exact or near-duplicate overlap with [`evals/scenarios/`](../evals/scenarios/README.md)

## Storage & licensing
- Stage working JSONL splits and Colab checkpoints in **Private Hugging Face Dataset & Model repos** (never HF Spaces, and never raw logs).
- Public release to Hugging Face Hub follows all gates in [hf-dataset-plan.md](hf-dataset-plan.md) with a signed provenance manifest ([`manifest.schema.json`](../data/schemas/manifest.schema.json)).
