# Hamono roadmap

Every phase has an exit criterion. Gather real collaborator evidence and run unpruned baselines before spending any training credits. Training and any public release require explicit maintainer go-ahead.

**Current private tests** · [Ko-bocho v6](evals/results/ko-bocho-v6.md) has 2.52B parameters. Petty 99/24 has 9.82B stored and about 3.18B active. Gyuto remains in design. [Try four recorded examples](https://hamono-readme.static.hf.space/review.html) or [choose a contributor task](README.md#help-test-hamono).

The phases below describe the formal evaluation and training plan. The private experiments leave its release gates open.

## Ko-bocho: next steps before training

Start with **hamono-80v.4** on the [Beads board](docs/overview.html#80v.4). Use synthetic tasks and simulated tools only. For example, a request to save an unsent draft passes only if the right draft exists, nothing was sent and the reply matches the result.

1. **In parallel:** verify outcomes offline (`80v.4`) and compare the inputs seen by training and serving (`80v.6`). Start on CPU without loading model weights.
2. **After the outcome checks:** screen training examples and reserve independent task families for validation (`80v.5`). Once both initial checks pass, compare existing candidates on one frozen suite (`80v.7`).
3. **After both reviews:** decide whether to hold or request a small supervised pilot (`80v.8`). Incomplete evidence means hold. This is not approval to train, spend credits or release a model.

Full task IDs and acceptance criteria are in the [tracker](.beads/issues.jsonl). The phase gates below still apply.

## Phase 0: Architecture & post-training scaffold (complete)
- [x] Repo, `.gitignore` (blocking secrets, raw logs, datasets, and weights), and standard post-training layout (`configs/`, `data/`, `evals/`, `lab/`, `pipelines/`, `recipes/`)
- [x] Primary-source evaluation of **MiniCPM5-15B-A2.5B-SFT** vs. **Inkling 2 Mini** and OpenClaw (`full`/`minimal`) + Hermes co-design ([report](docs/v1-evaluation-and-harness-codesign.md))
- [x] Lock mission, Core-vs-Skills boundary, OS-agnostic scope (Linux/macOS/Windows + Tailscale/WireGuard + API/MCP), voice, and scaled autonomy in [decisions.md](docs/decisions.md)
- [x] Issue backlog & persistent decisions initialized in `beads`

## Phase 1: Collaborator evidence gathering & local baselines (in progress)
- Finish the [partial offline scrubber](pipelines/README.md) so ~3 Clawtributor collaborators (spanning Linux, macOS, and Windows low-VRAM setups) can test **MiniCPM5** and **Inkling 2 Mini** in real OpenClaw/Hermes usage and strip secrets/IPs/hostnames/`USER.md` *on their own machine* before sharing selected traces.
- Build the **50-prompt held-out cross-OS harness eval suite** ([`evals/`](evals/README.md)) covering Linux/macOS/Windows, API/MCP, Docker, Tailscale/WireGuard, `skills_read`/`memory_search`, error/`approval-pending` recovery, and false premises.
- Benchmark unpruned `MiniCPM5-15B-A2.5B` (`Q4_K_M`, `-ctk q8_0 -ctv q8_0`) vs. `Qwen3.5-9B` on the RTX 3060 12 GB to decide QLoRA-only vs. REAP 40% expert pruning.
- Record the failure taxonomy in the [Petty Go/No-Go brief](docs/petty-go-no-go-brief.md); do not start SFT or preference tuning until the serving fixes have been tried and the failures are behavioral.

**Exit:** collaborator failure taxonomy + baseline score table showing exact local-model gaps inside real harnesses.

## Phase 2: Pipeline smoke test & curated v1 Petty dataset
- Curate the public harness sources and lock the Go/No-Go gate before building rows: [dataset manifest](docs/datasets.md), [Petty Go/No-Go brief](docs/petty-go-no-go-brief.md). Public datasets are raw material and must be resampled to Hamono's target mix; benchmark-only sources stay out of SFT.
- Run a fast **~500-row Colab Unsloth smoke test** (`MiniCPM5-15B-A2.5B-SFT` + `compat_model_code` → BF16 merge `--no-load-in-4bit` → GGUF → RTX 3060 `llama-server`) to validate tooling before full data generation.
- Build the **~1,500–1,800-episode v1 Petty dataset** (38% direct/clarify, 52% tool success, 10%+ real error/`approval-pending`/false-premise recovery; 40% OpenClaw `full` / 30% OpenClaw `minimal` / 30% Hermes; Hamono voice + `SOUL.md` yield) enforced by deterministic Python filters and zero-leak checks.
- Keep collaborator logs strictly private (two-tier model); stage training JSONL in private storage.

**Exit:** sanitized, code-verified v1 Petty training & `imatrix`/REAP calibration splits with zero eval overlap, plus a filled baseline failure taxonomy and an explicit GO decision in the [Petty Go/No-Go brief](docs/petty-go-no-go-brief.md).

## Phase 3: Train & benchmark #1 — Petty (~9B, 12 GB RTX 3060) *(needs explicit go)*
- Run REAP MoE expert pruning (`15B → ~9.5B/A2.5B` on Colab A100 BF16 `-SFT`, if Gate 1 requires VRAM headroom) + Unsloth QLoRA healing (`r=16`, 1–2 epochs, `train_on_responses_only`).
- Merge into BF16 (`--no-load-in-4bit`), quantize to `Q4_K_M` with a sanitized homelab/cross-OS `imatrix`, and evaluate across 3 seeded runs (paired 95% bootstrap CIs) + `--top-k 1` greedy checks on the RTX 3060 and across the ~3 collaborators.

**Exit:** Petty beats untuned baselines on task completion and token discipline with zero unauthorized unsafe actions.

## Phase 4: Train #2 Ko-bocho (~3B, ≤8 GB) & #3 Gyuto (~12B+, 16–24 GB) *(needs explicit go)*
- **Ko-bocho (~3B, text-only, `<think>` off):** Filter/adapt ~15% of multi-step mutation episodes into clean early-stop / evidence-handoff episodes appropriate for ≤8 GB low-autonomy operation, train, and benchmark.
- **Gyuto (~12B+, optional Vision):** Train the deeper multi-step + optional vision tier (`Inkling 2 Mini` / `Gemma 4 12B` / unpruned `MiniCPM5`).

**Exit:** Ko-bocho and Gyuto pass their respective tier release criteria.

## Phase 5: Community release & optional HF dataset *(needs explicit go)*
- Publish open weights, GGUFs, reproducible [`recipes/`](recipes/README.md), [`configs/`](configs/README.md), and paired-CI eval tables.
- If sanitization and contributor opt-in gates are met (no prior commitment), optionally publish the clean synthetic [Hugging Face dataset](docs/hf-dataset-plan.md).
