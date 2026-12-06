# Contributing to Hamono

## Setup and checks

Clone the repo using the [README](README.md) instructions. The current checks use Git and Python 3.9 or newer. Stage any new Markdown files so the link check can find them. From the repository root, run these commands.

```sh
python3 scripts/check-doc-links.py
git diff --check main
```

Open the rendered Markdown and verify any external links or commands you changed. If you add runnable lab or eval code, include the exact validation commands and results in your PR.

## Coordinate the work

- Start with the [roadmap](ROADMAP.md), the visual board ([docs/overview.html](docs/overview.html)), and [open issues](https://github.com/DonnieFi/hamono/issues). Comment on an existing issue or claim a ready bead before starting.
- State what you plan to cover and wait for scope feedback before starting a large experiment or a change to the project direction. If you're stepping away, leave a short handoff on the issue or bead.
- Record agreed changes to the approach in the [decision log](docs/decisions.md).
- For data work, register public sources and licenses in the [dataset manifest](docs/dataset-manifest.md), follow the [dataset recipe](recipes/dataset.md), and do not start training until the [Petty Go/No-Go brief](docs/petty-go-no-go-brief.md) records a GO.
- Get a go-ahead from the maintainer before spending shared credits, running training, or publishing artifacts.

### Updating Beads in a PR

If your PR claims, updates, or closes a bead:

```sh
bd update <id> --claim
bd export -o .beads/issues.jsonl
python3 scripts/build-overview.py
```

Commit `.beads/issues.jsonl` and `docs/overview.html` alongside your changes. Keep local Dolt runtime files (`.beads/embeddeddolt/`, `.beads/redirect`, `*.lock`) untracked.

**Evidence beads stay open.** Do not close a bead on a partial field run just because a PR merged. Add the results to `notes`, leave the status `open`, and close it only when every acceptance criterion is met and the maintainer agrees. A PR that records partial evidence should say so in the body and keep the bead open.

## Path conventions

Use repo-relative paths in docs, configs, and recipes: `vendor/llama.cpp/`, `lab/`, `data/`, `recipes/`, and `evals/`. Do not commit maintainer-specific absolute paths (`/home/...`, `/mnt/...`, `/Users/...`). If a local root is unavoidable, use `HAMONO_ROOT` or `$HOME` placeholders and document the expected layout. The local `llama.cpp` checkout convention is in [`vendor/README.md`](vendor/README.md).

## Branches and PRs

Create a focused branch from current `main`. Use a fork if you don't have branch push access and GitHub allows it. Open the PR against `main`, link the issue, and include the checks you ran and any follow-up work. Ask @DonnieFi for review and resolve review conversations before merging.

## Report experiments

Record the commit, model revision and quant, harness and lab versions, hardware, settings (including context and seed where applicable), scenario IDs, and the command needed to reproduce the run. Report measured outcomes and failures against the [evaluation plan](docs/evaluation-plan.md). Mark metrics you skipped.

### Field evidence and benchmark reporting

Use the measurement standard in the [evaluation plan](docs/evaluation-plan.md#measurement-standard-field-reports-and-benchmarks). At minimum, report:

- **Model:** HF repo, revision SHA, quant, and GGUF SHA-256 if locally converted.
- **Runtime:** `llama.cpp` commit/tag, server flags, context, KV cache type, slots, Flash Attention, and speculation off/on.
- **Harness:** OpenClaw/Hermes/OpenCode version and prompt mode; label the task as real or synthetic.
- **Decoding:** temperature, `top_p`, `top_k`, `min_p`, repeat penalty, thinking on/off, and seed.
- **Tokens:** prompt and output tokens separately, from server usage.
- **TTFT:** cold and warm, 3-run median, with cached-token count.
- **Prefill and decode throughput:** separate numbers; never combine them.
- **Peak VRAM:** `nvidia-smi` peak with sampling interval and desktop baseline.
- **Reproduction:** exact command and scenario IDs.

If you cannot supply a field, mark it unknown rather than estimating it. Partial runs are welcome as bead notes; they are not benchmark results.

Use disposable environments, keep evaluation scenarios separate from training data, and share sanitized summaries. Keep credentials, real homelab identifiers, raw logs, datasets, weights, checkpoints, and generated outputs out of Git. Preserve third-party notices and record the provenance and license of any external material you propose to add. [Training data plan](docs/training-data-plan.md)
