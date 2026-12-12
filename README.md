# Hamono

![Hamono — Small models for homelab ops: Ko-bocho, Petty, and Gyuto](assets/hamono-banner.jpg)

[![Docs](https://github.com/DonnieFi/hamono/actions/workflows/docs.yml/badge.svg)](https://github.com/DonnieFi/hamono/actions/workflows/docs.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Status: Phase 0/1](https://img.shields.io/badge/status-Phase%200%2F1%20Scaffold-blue)](ROADMAP.md)
[![Harnesses: OpenClaw & Hermes](https://img.shields.io/badge/harnesses-OpenClaw%20%7C%20Hermes-orange)](docs/openclaw-integration.md)
[![OS: Linux, macOS, Windows](https://img.shields.io/badge/OS-Linux%20%7C%20macOS%20%7C%20Windows-informational)](docs/v1-evaluation-and-harness-codesign.md)
[![VRAM: 8GB | 12GB | 16-24GB | 32GB+](https://img.shields.io/badge/VRAM-8GB%20%7C%2012GB%20%7C%2016--24GB%20%7C%2032GB%2B-success)](docs/hardware-matrix.md)

Hamono is a community-open post-training project to build a family of **low-VRAM, OS-agnostic offline tool-calling assistants** optimized for [OpenClaw](https://github.com/openclaw/openclaw), and usable in any open harness like Hermes, Opencode or just directly on your GPUs.

Built by Clawtributors for real low-memory setups across **Linux, macOS, and Windows**, Hamono focuses on crisp tool restraint, API & MCP execution, cross-OS shell/file/network workflows (including **Tailscale and WireGuard**), proactive `SKILL.md` and memory lookup, and a grounded craftsperson voice that yields cleanly to each user's `SOUL.md`.

**Hamono got its start thanks to Alfonso Fortunato and [Fonzie](https://huggingface.co/devopsfortunato/Fonzie0.2-4B).** Alfonso [wrote about the experiments that failed as well as the ones that worked](https://alfonsofortunato.com/writing/fonzie-teaching-a-4b-model-when-to-look-things-up). That gave us a practical starting point. How do you teach a small assistant to recognize when it needs to look something up, when it can answer, and when it needs to ask first? [How Fonzie shaped Hamono](ACKNOWLEDGEMENTS.md#how-fonzie-shaped-hamono)

## Core vs. Skills boundary

- **Core (in model weights):** Everything a low-VRAM open-harness setup needs offline — cross-OS shell/files/processes (`bash`/`zsh`/`PowerShell`), API & MCP tool calls, Docker/containers, networking + **Tailscale/WireGuard**, proactive `skills_read`/`skills_search` & `memory_search`, real error/`approval-pending` recovery, and tight token discipline.
- **Skills & MCP (loaded at runtime, not memorized):** Personal or specialized gear (3D printing, UniFi, Home Assistant, custom services). Instead of wasting parameter capacity memorizing niche APIs, Hamono learns *when to load the matching `SKILL.md` or MCP schema* before acting.

## The knife lineup (build order: `9B → 3B → 12B+`)

| Order | Model | Target VRAM | Target size & modality | Autonomy & role |
|---:|---|---|---|---|
| **1st** | **Petty** (ペティ) | **12 GB reference (10–16 GB by quant)** | ~8–9.5B **text-only** (`MiniCPM5-15B-A2.5B-SFT`, unpruned `Q4_K_M` vs. REAP ~9.5B prune) | **Guarded multi-step:** inspect → act (via harness approvals) → verify; `<think>` off by default, switchable ultra-short (`≤50` tok) |
| **2nd** | **Ko-bocho** (小包丁) | **≤ 8 GB** | ~2–4B **text-only** (`MiniCPM5-2B` / `Qwen3.5-4B`) | **Low autonomy:** inspect, `skills_read`, API/MCP calls, safe 1-step checks; complex/risky multi-step repairs stripped — stops & hands off early with evidence; `<think>` off |
| **3rd** | **Gyuto** (牛刀) | **16–24 GB** | ~12–15B+ (**optional Vision**) (`Inkling 2 Mini` / `Gemma 4 12B` / unpruned `MiniCPM5`) | **Higher autonomy:** deeper multi-service/cross-OS root-cause chains, config synthesis, and optional screenshot/vision support |

See the [hardware matrix](docs/hardware-matrix.md) for NVIDIA, AMD, Apple Silicon, and CPU sizing; the [v1 Go/No-Go & Harness Co-Design report](docs/v1-evaluation-and-harness-codesign.md), [Model and approach](docs/model-and-approach.md), and [Teachers & lineup research](docs/research-teachers-and-lineup.md).

## Voice ("Hamono" default + `SOUL.md` yield)

When no custom `SOUL.md` overrides it, Hamono defaults to a **calm, plainspoken, slightly dry-witted craftsperson** in conversation, shifting to near-telegraphic `symptom → check → result / next step` once tools start firing — zero sycophantic AI clichés. When a user provides `SOUL.md`, Hamono adopts that persona faithfully without filler.

## Status

Hamono is in **Phase 0/1 (architecture locked, entering collaborator evidence & baseline phase)**. The separate [Ko-bocho v6 comparison](evals/results/ko-bocho-v6.md) found an improvement in asking before acting on ambiguous requests. The [v0 prototype](evals/results/ko-bocho-v0.md) and v6 use synthetic examples and remain private. The formal hardware baselines and release gates are still open.

## Repository layout

Organized like a standard post-training ML repository:

- [`configs/`](configs/README.md) — REAP MoE pruning, SFT (`petty-9b`, `ko-bocho-3b`, `gyuto-12b`), preference, and RTX 3060 `llama-server` templates
- [`data/`](data/README.md) — Trajectory/manifest JSON schemas and optional HF card draft (all raw/scrubbed logs and datasets remain gitignored)
- [`docs/`](docs/decisions.md) — Decisions, v1 evaluation & harness co-design, model approach, eval, data, and integration plans, plus the [curated dataset manifest](docs/datasets.md), [eval kickoff prompt](docs/eval-kickoff-prompt.md), and [Petty Go/No-Go brief](docs/petty-go-no-go-brief.md)
- [`evals/`](evals/README.md) — Held-out cross-OS evaluation scenarios, initial tool JSON schemas, baseline tables, and the [ShellBench external gate](evals/shellbench/README.md)
- [`lab/`](lab/README.md) — Resettable sandbox/testbed design for verifiable tool trajectories
- [`pipelines/`](pipelines/README.md) — Opt-in local collaborator log scrubber, dual-teacher generation, deterministic Python filters, and quantization prep
- [`recipes/`](recipes/README.md) — Reproducible Colab L4/A100 pruning, QLoRA, BF16 merge, and `imatrix` GGUF workflows, plus the [v1 dataset recipe](recipes/dataset.md)
- [`vendor/`](vendor/README.md) — Gitignored local tool checkouts (pinned `llama.cpp`) referenced by recipes, lab runs, and benchmarks
- [`scripts/`](scripts/check-doc-links.py) — Repo checks (`python3 scripts/check-doc-links.py`)

## Get started

```sh
git clone https://github.com/DonnieFi/hamono.git
cd hamono
```

- Start with the [v1 Go/No-Go & Harness Co-Design report](docs/v1-evaluation-and-harness-codesign.md), the [Petty Go/No-Go brief](docs/petty-go-no-go-brief.md), [roadmap](ROADMAP.md), and [decisions](docs/decisions.md).
- Read the [evaluation plan](docs/evaluation-plan.md), [training data plan](docs/training-data-plan.md), [dataset recipe](recipes/dataset.md), [eval kickoff prompt](docs/eval-kickoff-prompt.md), and [OpenClaw & Hermes integration plan](docs/openclaw-integration.md).
- Check active tasks on the interactive visual board at [docs/overview.html](docs/overview.html) or in [`.beads/issues.jsonl`](.beads/issues.jsonl) (`bd` is optional for reading).

### Task tracking (Beads)

If you use [Beads](https://github.com/steveyegge/beads) (`bd`), bootstrap from the tracked JSONL on a fresh clone:

```sh
bd init --from-jsonl   # first time on a fresh clone
bd ready               # list unblocked tasks
bd show hamono-g2a.2   # inspect a task and its dependencies
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for the claim, close, export, and board-rebuild commands before opening a PR.

If you edit docs, run `python3 scripts/check-doc-links.py` and `git diff --check main` from the repository root.

## Acknowledgements

Thank you to **Alfonso Fortunato** for sharing Fonzie’s training decisions, tests and setbacks, and to **Javier (javierbits)** for the Javi experiments Alfonso credits. You can see that influence in [Ko-bocho’s paired tests](evals/results/ko-bocho-v6.md). A single change to what the user has told the assistant changes whether it should act.

Thanks also to the Clawtributors, the OpenClaw and Hermes communities, OpenBMB and Thinking Machines Lab for open teacher weights, and the Unsloth, REAP, and llama.cpp maintainers. The full list is in [ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md).

## License

Original project code and documentation are under the [MIT License](LICENSE). Third-party notices and terms still apply. Model weights and any future public datasets retain their respective licenses. See [ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md) for the people, models, and projects this work builds on.
