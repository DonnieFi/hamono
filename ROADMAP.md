# Hamono roadmap

Every phase has an exit criterion. Run the baselines before spending any training credits. Training in Phase 4 needs an explicit go-ahead.

## Phase 0: Scaffold (current)
- [x] Repo, README, and planning docs
- [x] `.gitignore` covering secrets, raw logs, datasets, and weights
- [x] Initial GitHub issues

**Exit:** the plans are reviewed and the open questions in the [decision log](docs/decisions.md) have owners.

## Phase 1: Disposable lab and tools
- Build a disposable lab (VMs or containers that can be reset to a known state).
- Define about 10 initial tools with JSON schemas (see the [evaluation plan](docs/evaluation-plan.md)).
- Run a harness that can replay scenarios against OpenClaw.

**Exit:** a scenario can be reset, run, and scored automatically.

## Phase 2: Evaluation suite and baselines
- Write 50 realistic evaluation scenarios, held out from all training data.
- Baseline the candidate models on the RTX 3060: Inkling 2 Mini quants, candidate 8–9B bases for Petty, and any existing LoRAs.
- Record task completion, argument validity, unsafe actions, latency, and VRAM.

**Exit:** a baseline table that shows where the gap is and whether training is worth it.

## Phase 3: Training data
- Generate and collect complete tool-use trajectories, with Inkling as a candidate teacher.
- Vary environments and tool schemas.
- Run the provenance, licensing, and sanitization pipeline.

**Exit:** a sanitized, license-reviewed dataset with zero overlap with the eval set.

## Phase 4: Train (spends Colab credits; needs explicit go)
- Fine-tune Petty (the chosen 8–9B student) on Colab A100.
- Re-run the full eval and benchmark on the RTX 3060.

**Exit:** Petty beats the best baseline on task completion with no increase in unsafe actions.

## Phase 5: Release (needs explicit go)
- Petty weights and GGUF, the recipe, suitable datasets, evals, and setup docs.
