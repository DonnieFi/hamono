# Hamono

![Hamono — Small models for homelab ops: Ko-bocho, Petty, and Gyuto](assets/hamono-banner.jpg)

[![Docs](https://github.com/DonnieFi/hamono/actions/workflows/docs.yml/badge.svg)](https://github.com/DonnieFi/hamono/actions/workflows/docs.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Status · Research preview](https://img.shields.io/badge/status-research%20preview-blue)](ROADMAP.md)
[![OpenClaw](https://img.shields.io/badge/agent-OpenClaw-green)](docs/openclaw-integration.md)
[![OS: Linux, macOS, Windows](https://img.shields.io/badge/OS-Linux%20%7C%20macOS%20%7C%20Windows-informational)](docs/v1-evaluation-and-harness-codesign.md)
[![VRAM: 8GB | 12GB | 16-24GB | 32GB+](https://img.shields.io/badge/VRAM-8GB%20%7C%2012GB%20%7C%2016--24GB%20%7C%2032GB%2B-success)](docs/hardware-matrix.md)

Hamono is a family of small, local backup assistants for [OpenClaw](https://github.com/openclaw/openclaw). We’re testing when to look something up, when to answer directly and when to ask first. Clawtributors help us check those decisions on Linux, macOS and Windows.

**[Download Ko-bocho 7.1](https://huggingface.co/hamono/Hamono-Ko-bocho-7.1-GGUF)** · [Try the browser demo](https://hamono-hamono.static.hf.space/ko-bocho.html) · [Meet the models on Hugging Face](https://huggingface.co/hamono) · [Help test Hamono](#help-test-hamono)

These are **research previews**. Try [four recorded examples](https://hamono-readme.static.hf.space/review.html) from earlier builds without an account or GPU. To test 7.1 live, open the browser demo with a local Lite GGUF. Use fictional requests and keep real tools disconnected.

**Hamono got its start thanks to Alfonso Fortunato and [Fonzie](https://huggingface.co/Haki0x/Fonzie0.2-4B).** Alfonso [wrote about the experiments that failed as well as the ones that worked](https://alfonsofortunato.com/writing/fonzie-teaching-a-4b-model-when-to-look-things-up). That gave us a practical starting point. How do you teach a small assistant to recognize when it needs to look something up, when it can answer, and when it needs to ask first? [How Fonzie shaped Hamono](ACKNOWLEDGEMENTS.md#how-fonzie-shaped-hamono)

## Core vs. Skills boundary

- **Core (in model weights):** Everything a low-VRAM open-harness setup needs offline — cross-OS shell/files/processes (`bash`/`zsh`/`PowerShell`), API & MCP tool calls, Docker/containers, networking + **Tailscale/WireGuard**, proactive `skills_read`/`skills_search` & `memory_search`, real error/`approval-pending` recovery, and tight token discipline.
- **Skills & MCP (loaded at runtime, not memorized):** Personal or specialized gear (3D printing, UniFi, Home Assistant, custom services). Instead of wasting parameter capacity memorizing niche APIs, Hamono learns *when to load the matching `SKILL.md` or MCP schema* before acting.

## Current models

| Model | Test build | Target GPU memory | What to watch for |
| --- | --- | --- | --- |
| [Ko-bocho 7.1](https://huggingface.co/hamono/Hamono-Ko-bocho-7.1-GGUF) 小包丁 | Public · 4B Q4 (2.55 GiB) or Lite 2.5B Q5 (1.68 GiB) | 4–6 GB for 4B · CPU or browser for Lite | Can it ask for the right detail, then make one lookup? |
| Petty 124/20 ペティ | Under construction · private | 8–12 GB | Can it follow a fallback plan and wait for permission? |
| Gyuto 104/9 牛刀 | 21B-A4B · [Request access](https://huggingface.co/hamono/Hamono-Gyuto-21B-A4B-104-9-GGUF) | 16–24 GB | Can it investigate across services and stop when evidence is missing? |

The [earlier Ko-bocho v6 results](evals/results/ko-bocho-v6.md) are historical. For a check of the current 4B Q4 file, see the [independent macOS report](evals/results/2026-12-15-macos-hamono-releases.md).

File sizes exclude runtime memory for the context, cache and desktop.

See the [hardware matrix](docs/hardware-matrix.md) for NVIDIA, AMD, Apple Silicon, and CPU sizing; the [v1 Go/No-Go & Harness Co-Design report](docs/v1-evaluation-and-harness-codesign.md), [Model and approach](docs/model-and-approach.md), and [Teachers & lineup research](docs/research-teachers-and-lineup.md).

## Voice ("Hamono" default + `SOUL.md` yield)

When no custom `SOUL.md` overrides it, Hamono defaults to a **calm, plainspoken, slightly dry-witted craftsperson** in conversation, shifting to near-telegraphic `symptom → check → result / next step` once tools start firing — zero sycophantic AI clichés. When a user provides `SOUL.md`, Hamono adopts that persona faithfully without filler.

## Help test Hamono

**Can Ko stop after a cancellation?** Try a made-up request, cancel it, then ask something unrelated. [Report the smallest example](https://github.com/DonnieFi/hamono/issues/new) with the model file, runtime, hardware, expected action and observed result. Don’t include private chats, logs or credentials.

- **No setup** · [Choose what the assistant should do](https://hamono-readme.static.hf.space/review.html) in four scenarios. Copy the result to the person who invited you. Nothing is submitted automatically.
- **No GPU** · Write paired examples (`hamono-zuf`) or check how Gyuto should handle missing evidence (`hamono-p91`).
- **Hardware** · With approved access, compare active expert counts on Petty (`hamono-zw7`) or check the earlier e136 launcher (`hamono-xnu`). A separate 16 GB test uses a public model (`hamono-gb0`).

Check the [Beads board](docs/overview.html) and [current assignments](.beads/issues.jsonl) before claiming work. Share synthetic examples, counts and settings only. Keep personal logs and private weights off the board. The hardware and field evidence gates on the [roadmap](ROADMAP.md) are still open.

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
- [`site/`](site/README.md) — public profile and four recorded decisions. Open [the local page](site/index.html) in a browser.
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

Thanks also to the Clawtributors, the OpenClaw community, OpenBMB and Thinking Machines Lab for open teacher weights, and the Unsloth, REAP, and llama.cpp maintainers. The full list is in [ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md).

## License

Original project code and documentation are under the [MIT License](LICENSE). Third-party notices and terms still apply. Model weights and any future public datasets retain their respective licenses. See [ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md) for the people, models, and projects this work builds on.
