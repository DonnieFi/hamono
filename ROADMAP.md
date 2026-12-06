# Hamono roadmap

Every phase has an exit criterion. Run baselines before spending any training credits. Training (Phase 4) and publishing (Phase 5) require an explicit go-ahead.

## Phase 0: Scaffold and architecture (current)
- [x] Repo, README, planning docs, and `.gitignore` covering secrets, raw logs, datasets, and weights
- [x] Standard post-training folder scaffold (`configs/`, `data/`, `evals/`, `lab/`, `pipelines/`, `recipes/`)
- [x] Dual-teacher distillation research (**Inkling 2 Mini** + **MiniCPM5-15B-A2.5B**) and 3-tier knife lineup (**Ko-bocho 3B**, **Petty 9B**, **Gyuto 12B**)
- [x] Issue backlog initialized in `beads`
- [ ] Measure real OpenClaw system prompt + tool-schema token footprint
- [ ] Assign owners and close open questions in the [decision log](docs/decisions.md)

**Exit:** plans are reviewed, OpenClaw context overhead is measured, and Phase 1 stack choices are locked.

## Phase 1: Disposable lab, tool schemas, and replay harness
- Build a disposable lab (containers or VMs that reset cleanly between episodes).
- Finalize the ~10 initial tool JSON schemas in [`evals/schemas/tools-v0.json`](evals/schemas/tools-v0.json) aligned with OpenClaw.
- Build a replay harness that runs a scenario through OpenClaw (or an OpenAI-compatible `llama-server` proxy) and executes the scripted verifier.

**Exit:** one scenario can be reset, executed end-to-end, and scored automatically.

## Phase 2: Held-out evaluation suite and baselines
- Author 50 realistic, held-out evaluation scenarios under [`evals/scenarios/`](evals/scenarios/README.md).
- Baseline candidate teachers (**Inkling 2 Mini** quants, **MiniCPM5-15B-A2.5B**) and untuned student bases (**Ko-bocho ~3B**, **Petty ~8–9B**, **Gyuto ~12–15B**) on the RTX 3060 12 GB.
- Record task completion, argument validity, unsafe actions, latency (TTFT, tok/s, wall time), and peak VRAM.

**Exit:** a baseline table showing the capability gap and confirming whether post-training is justified.

## Phase 3: Verified trajectories, real OpenClaw logs, and HF dataset
- Run dual-teacher trajectory generation (**Inkling 2 Mini** + **MiniCPM5-15B-A2.5B**) in the disposable lab, keeping only verifier-passing episodes.
- Build the real OpenClaw tool-call & session log ingestion and sanitization pipeline (secret scanning, PII/hostname/IP scrubbing, schema normalization).
- Generate preference pairs (valid vs. invalid tool calls, safe approval requests vs. unauthorized destructive actions).
- Run overlap/contamination checks against `evals/scenarios/` and prepare the [Hugging Face dataset](docs/hf-dataset-plan.md) build + provenance manifest.

**Exit:** a sanitized, license-audited, overlap-verified dataset ready for training (and staged for HF publication after Phase 5 sign-off).

## Phase 4: Train (spends Colab credits; needs explicit go)
- Prove the full recipe on one vertical-slice student first (e.g., **Ko-bocho 3B** for fast iteration or **Petty 9B** as the 3060 target) using SFT + optional preference/verifier RL (DPO/GRPO).
- Scale the same dataset and recipe across **Ko-bocho**, **Petty**, and **Gyuto**.
- Re-run the full 50-scenario eval suite and RTX 3060 benchmarks on quantized GGUFs.

**Exit:** each target student beats its untuned base (and Petty beats the best 12 GB baseline) on task completion with zero unauthorized unsafe actions.

## Phase 5: Release (needs explicit go)
- Publish eligible [Hugging Face dataset](docs/hf-dataset-plan.md) splits with full dataset card and provenance manifest.
- Publish Ko-bocho, Petty, and Gyuto weights/GGUFs, reproducible [`recipes/`](recipes/README.md), [`configs/`](configs/README.md), eval tables, and OpenClaw setup docs.
