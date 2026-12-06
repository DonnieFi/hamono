# Hamono

Hamono is a post-training project to build a family of small, local models for homelab operations through [OpenClaw](https://github.com/openclaw/openclaw). The goal is for each model to use tools to inspect a system, diagnose a problem, act within the user's authorization, recover from failures, and verify the result. Scope: Linux, Docker and Compose, networking, storage, and service troubleshooting.

## The knife lineup (planned students)

Hamono uses **dual-teacher verified distillation** — running larger teachers (**Inkling 2 Mini** and **MiniCPM5-15B-A2.5B**) inside a disposable lab and combining them with sanitized real OpenClaw tool-call logs — to train three student sizes from one verified dataset:

| Model | Target size | Role |
|---|---|---|
| **Ko-bocho** (小包丁) | ~2–4B | Fast triage, low-VRAM edge model, and fast-iteration vertical slice |
| **Petty** (ペティ) | ~8–9B | Primary RTX 3060 12 GB daily driver with ample context headroom |
| **Gyuto** (牛刀) | ~12–15B | Heavier workhorse (tight Q4 on 12 GB, or 16–24 GB / unified memory) |

See [Model and approach](docs/model-and-approach.md) and [Teachers and lineup research](docs/research-teachers-and-lineup.md).

## Status

Hamono is in **Phase 0 (planning & post-training scaffold)**. This repo holds the architecture plans, folder structure, tool schemas, config stubs, and issue backlog (`beads`). There is no runnable lab or eval harness, no collected dataset, no trained weights, and no verified OpenClaw benchmark results yet.

## Repository layout

Organized like a standard post-training ML repository:

- [`configs/`](configs/README.md) — SFT, preference (DPO/GRPO), and `llama-server` YAML config templates
- [`data/`](data/README.md) — Trajectory/manifest JSON schemas and Hugging Face dataset card template (all raw/processed datasets remain gitignored)
- [`docs/`](docs/decisions.md) — Decisions, research notes, model approach, eval, data, HF dataset, and OpenClaw integration plans
- [`evals/`](evals/README.md) — Held-out evaluation scenarios, initial tool JSON schemas, and baseline result tables
- [`lab/`](lab/README.md) — Disposable resettable homelab environment design
- [`pipelines/`](pipelines/README.md) — Dual-teacher rollout, real OpenClaw log ingestion/sanitization, overlap checks, and HF export
- [`recipes/`](recipes/README.md) — Reproducible Colab A100 / local training and GGUF export workflows
- [`scripts/`](scripts/check-doc-links.py) — Repo hygiene checks (`python3 scripts/check-doc-links.py`)

## Get started

```sh
git clone https://github.com/DonnieFi/hamono.git
cd hamono
```

- Start with the [v1 Go/No-Go & Harness Co-Design report](docs/v1-evaluation-and-harness-codesign.md), [roadmap](ROADMAP.md), [open decisions](docs/decisions.md), and [teachers & lineup research](docs/research-teachers-and-lineup.md).
- Read the [evaluation plan](docs/evaluation-plan.md), [training data plan](docs/training-data-plan.md), and [Hugging Face dataset plan](docs/hf-dataset-plan.md).
- Read the [OpenClaw integration plan](docs/openclaw-integration.md) for serving, tool-call format, and real-log capture.

If you edit docs, run `python3 scripts/check-doc-links.py` and `git diff --check main` from the repository root (Python 3.9+ only; no ML runtime needed yet).

## Roadmap summary

1. Close Phase 0 decisions (lab stack, OpenClaw prompt footprint, shortlisted bases).
2. Build a resettable disposable lab, tool schemas, and eval replay harness (Phase 1).
3. Author 50 held-out eval scenarios and baseline teachers + candidate student bases on the RTX 3060 (Phase 2).
4. Generate dual-teacher verified trajectories, ingest and sanitize real OpenClaw logs, and build a reviewed Hugging Face dataset (Phase 3).
5. Train one vertical-slice student first, then scale across Ko-bocho, Petty, and Gyuto and re-evaluate (Phase 4; needs explicit go-ahead).
6. Release weights, GGUFs, recipes, eval results, and eligible HF dataset splits (Phase 5; needs explicit go-ahead).

## How to help

Check open issues (or `.beads/` if using `bd`) and read [CONTRIBUTING.md](CONTRIBUTING.md). Never commit credentials, personal infrastructure details, raw OpenClaw logs, datasets, or weights.

## License

Original project code and documentation are under the [MIT License](LICENSE). Third-party notices and terms still apply. Model weights and datasets retain their respective licenses.
