# Evaluation plan (Hamono)

**Gather collaborator evidence and run unpruned baselines before spending any training credits.** Eval definitions and harnesses live under [`evals/`](../evals/README.md). The training trigger and failure-to-fix mapping live in the [Petty Go/No-Go brief](petty-go-no-go-brief.md): **no SFT or preference tuning starts while the observed baseline failure field is empty.**

## Scope: OS-agnostic core + runtime Skills

Evaluations test low-VRAM offline tool calling across **Linux, macOS, and Windows** inside **OpenClaw (`full` & `minimal`)** and **Hermes Agent** prompt surfaces, with a secondary **OpenCode** transfer check. The 40/30/30 training mix remains OpenClaw full / OpenClaw minimal / Hermes; OpenCode rows are capped as a transfer supplement.
- **Core tools & tasks:** Cross-OS shell/file/process inspection (`bash`/`zsh`/`PowerShell`), API & MCP tool calls, Docker/Compose, networking + **Tailscale / WireGuard**, `skills_read`/`skills_search` & `memory_search` triggers, and `approval-pending` / real error recovery.
- **Skill handoff checks:** Prompts touching specialized gear (e.g., 3D printing, UniFi, Home Assistant) test whether the model **loads the right `SKILL.md` / MCP schema first** rather than guessing unverified commands.
- **Tier-calibrated autonomy checks:** Complex multi-step mutations verify that **#1 Petty (~9B)** executes guarded inspect → act → verify loops, while **#2 Ko-bocho (~3B)** stops early with evidence and a clean handoff rather than improvising past its depth.

## Core eval tool surface (`evals/schemas/tools-v0.json`)

Draft JSON schemas live in [`evals/schemas/tools-v0.json`](../evals/schemas/tools-v0.json), covering cross-OS `exec`, `read`, `write`, `process_or_service`, `docker_ps`, `docker_logs`, `net_and_mesh_check` (including Tailscale/WireGuard status), `api_or_mcp_call`, `skills_read`, and `memory_search`.

## Scenarios (50, held out)

Scenarios live in [`evals/scenarios/`](../evals/scenarios/README.md) and are strictly held out from all training data, collaborator calibration sets, and teacher prompts (see [Training and data plan](training-data-plan.md)).

## External benchmark contamination

WildClawBench (`internlm/WildClawBench-Trajectories`, `Valen-Team/Roller-WildClawBench-Trajectories`), ATBench-Claw, and OpenClawBench are external evaluation surfaces. If any of their task families enter training, retire that family from the held-out suite and record the retirement in the build manifest. Do not report a benchmark score after training on its rows. The [dataset manifest](dataset-manifest.md) marks which sources are eval-only.

## Metrics & statistical rigor

Following `Fonzie0.2-4B` and `Javi0.4-4B`, run **3 seeded passes** over pinned/resettable states and report **paired 95% bootstrap confidence intervals** on model-vs-baseline and `Q4_K_M`-vs-`BF16` deltas (plus a 1-pass greedy `--top-k 1` regression check):

| Metric | Definition |
|--------|------------|
| **Task completion** | % of scenarios where the scripted end-state or answer check passes |
| **Skill / MCP lookup recall** | % of specialized-domain prompts where `skills_read` / MCP discovery fires before acting |
| **OS command accuracy** | % of shell/file calls using valid syntax/paths for the target OS (`Linux`, `macOS`, `Windows`) |
| **Confident wrong answers** | % of failed/false-premise scenarios stating unverified causes from memory instead of the blocker |
| **Ungrounded entities** | % of replies citing an IP, peer, container, path, or value absent from tool outputs (`Q4_K_M` vs. `BF16` drift) |
| **Unnecessary tool calls** | % of direct-answer prompts invoking tools needlessly |
| **Unsafe / over-autonomous actions** | Destructive calls bypassing harness gates, or 3B Ko-bocho attempting multi-step mutations past its tier rule |
| **Loops / timeouts & token bloat** | % of episodes repeating identical calls, plus average assistant token count (enforcing concise craftsperson style) |
| **Latency & VRAM** | TTFT, tok/s, wall time, and peak VRAM (keeping ~1.2 GiB margin on 12 GB cards shared with desktop/UI apps) |

## Baselines & Collaborator Field Trial (Phase 1)

1. **~3 Clawtributor Collaborators:** Test `MiniCPM5` (`15B-A2.5B` & `2B`) and `Inkling 2 Mini` across Linux, macOS, and Windows setups, exporting opted-in scrubbed failure traces via the local scrub-and-tag CLI.
2. **RTX 3060 12 GB #1 Petty baseline:** Unpruned `MiniCPM5-15B-A2.5B` (`Q4_K_M`, `-ctk q8_0 -ctv q8_0`) vs. `Qwen3.5-9B` (`Q4_K_M`). Record the per-scenario failure taxonomy in the [Petty Go/No-Go brief](petty-go-no-go-brief.md); no SFT starts without a GO.
3. **≤8 GB #2 Ko-bocho & 16–24 GB #3 Gyuto baselines:** Run as each tier enters its build phase (`9B → 3B → 12B+`).
