# Contributing to Hamono

## Setup and checks

Clone the repo using the [README](README.md) instructions. The current checks use Git and Python 3.9 or newer. Stage any new Markdown files so the link check can find them. From the repository root, run these commands.

```sh
python3 scripts/check-doc-links.py
git diff --check main
```

Open the rendered Markdown and verify any external links or commands you changed. If you add runnable lab or eval code, include the exact validation commands and results in your PR.

## Coordinate the work

- Start with the [roadmap](ROADMAP.md) and [open issues](https://github.com/DonnieFi/hamono/issues). Comment on an existing issue before taking it on, or open one if the work has no issue yet.
- State what you plan to cover and wait for scope feedback before starting a large experiment or a change to the project direction. If you're stepping away, leave a short handoff on the issue.
- Use issues for proposals and progress. Record agreed changes to the approach in the [decision log](docs/decisions.md).
- Get a go-ahead from the maintainer before spending shared credits, running training, or publishing artifacts.

## Branches and PRs

Create a focused branch from current `main`. Use a fork if you don't have branch push access and GitHub allows it. Open the PR against `main`, link the issue, and include the checks you ran and any follow-up work. Ask @DonnieFi for review and resolve review conversations before merging.

## Report experiments

Record the commit, model revision and quant, harness and lab versions, hardware, settings (including context and seed where applicable), scenario IDs, and the command needed to reproduce the run. Report measured outcomes and failures against the [evaluation plan](docs/evaluation-plan.md). Mark metrics you skipped.

Use disposable environments, keep evaluation scenarios separate from training data, and share sanitized summaries. Keep credentials, real homelab identifiers, raw logs, datasets, weights, checkpoints, and generated outputs out of Git. Preserve third-party notices and record the provenance and license of any external material you propose to add. [Training data plan](docs/training-data-plan.md)
