# Hamono

![Hamono — Small models for homelab ops: Ko-bocho, Petty, and Gyuto](assets/hamono-banner.jpg)

[![Docs](https://github.com/DonnieFi/hamono/actions/workflows/docs.yml/badge.svg)](https://github.com/DonnieFi/hamono/actions/workflows/docs.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Status · Private testing](https://img.shields.io/badge/status-private%20testing-blue)](ROADMAP.md)
[![OpenClaw](https://img.shields.io/badge/agent-OpenClaw-green)](docs/openclaw-integration.md)
[![OS: Linux, macOS, Windows](https://img.shields.io/badge/OS-Linux%20%7C%20macOS%20%7C%20Windows-informational)](docs/v1-evaluation-and-harness-codesign.md)
[![VRAM: 8GB | 12GB | 16-24GB | 32GB+](https://img.shields.io/badge/VRAM-8GB%20%7C%2012GB%20%7C%2016--24GB%20%7C%2032GB%2B-success)](docs/hardware-matrix.md)

Hamono is a family of small, local backup assistants for [OpenClaw](https://github.com/openclaw/openclaw). We’re testing when to look something up, when to answer directly and when to ask first. Clawtributors help us check those decisions on Linux, macOS and Windows.

**[Try four recorded examples](https://hamono-readme.static.hf.space/review.html)** · [Meet the models on Hugging Face](https://huggingface.co/hamono) · [Help test Hamono](#help-test-hamono)

You choose the first step, then see what the model did. The requests are fictional, the replies are recorded and no tools run. Anyone can take part without an account or a GPU. The weights and live tester Space remain private.

**Hamono got its start thanks to Alfonso Fortunato and [Fonzie](https://huggingface.co/devopsfortunato/Fonzie0.2-4B).** Alfonso [wrote about the experiments that failed as well as the ones that worked](https://alfonsofortunato.com/writing/fonzie-teaching-a-4b-model-when-to-look-things-up). That gave us a practical starting point. How do you teach a small assistant to recognize when it needs to look something up, when it can answer, and when it needs to ask first? [How Fonzie shaped Hamono](ACKNOWLEDGEMENTS.md#how-fonzie-shaped-hamono)

## Core vs. Skills boundary

- **Core (in model weights):** Everything a low-VRAM open-harness setup needs offline — cross-OS shell/files/processes (`bash`/`zsh`/`PowerShell`), API & MCP tool calls, Docker/containers, networking + **Tailscale/WireGuard**, proactive `skills_read`/`skills_search` & `memory_search`, real error/`approval-pending` recovery, and tight token discipline.
- **Skills & MCP (loaded at runtime, not memorized):** Personal or specialized gear (3D printing, UniFi, Home Assistant, custom services). Instead of wasting parameter capacity memorizing niche APIs, Hamono learns *when to load the matching `SKILL.md` or MCP schema* before acting.

## Current models

| Model | Test build | Target GPU memory | What to watch for |
| --- | --- | --- | --- |
| Ko-bocho v6 小包丁 | 2.52B parameters · 1.56 GB file | Up to 8 GB | Can it ask for the right detail, then make one lookup? |
| Petty 99/24 ペティ | 9.82B total · about 3.18B active · 5.97 GB file | 12 GB | Can it follow a fallback plan and wait for permission? |
| Gyuto 牛刀 | In design | 16–24 GB | Can it investigate across services and stop when evidence is missing? |

[Ko-bocho v6](evals/results/ko-bocho-v6.md) passed 43 of 48 simulated travel and museum tasks. Its same-size MiniCPM5 control passed 30. Petty selects 24 of 99 experts per mixture-of-experts layer. On a **different** set of 300 tool decisions with a 250-token reply limit, Petty passed 180 and its MiniCPM5 parent passed 167. In a separate file test, Petty proposed a read before asking in all six ambiguous cases. Keep tools simulated and enforce approvals outside the model.

These file sizes are for Q4_K_M weights. Runtime memory also depends on the context, cache and desktop.

See the [hardware matrix](docs/hardware-matrix.md) for NVIDIA, AMD, Apple Silicon, and CPU sizing; the [v1 Go/No-Go & Harness Co-Design report](docs/v1-evaluation-and-harness-codesign.md), [Model and approach](docs/model-and-approach.md), and [Teachers & lineup research](docs/research-teachers-and-lineup.md).

## Voice ("Hamono" default + `SOUL.md` yield)

When no custom `SOUL.md` overrides it, Hamono defaults to a **calm, plainspoken, slightly dry-witted craftsperson** in conversation, shifting to near-telegraphic `symptom → check → result / next step` once tools start firing — zero sycophantic AI clichés. When a user provides `SOUL.md`, Hamono adopts that persona faithfully without filler.

## Help test Hamono

- **No setup** · [Choose what the assistant should do](https://hamono-readme.static.hf.space/review.html) in four scenarios. Copy the result to the person who invited you. Nothing is submitted automatically.
- **No GPU** · Write paired examples (`hamono-zuf`) or check how Gyuto should handle missing evidence (`hamono-p91`).
- **Hardware** · With approved access, compare active expert counts on Petty (`hamono-zw7`) or check the earlier e136 launcher (`hamono-xnu`). A separate 16 GB test uses a public model (`hamono-gb0`).

Check the [Beads board](docs/overview.html) and [current assignments](.beads/issues.jsonl) before claiming work. Share counts and settings only. Keep real logs and weights private. The hardware and field evidence gates on the [roadmap](ROADMAP.md) are still open.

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
