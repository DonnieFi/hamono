# Held-out evaluation suite (`evals/`)

> **Status: Phase 1/2 scaffold.** No benchmark runs have been recorded yet.

Everything under `evals/` is **strictly held out** from training data, teacher generation prompts, and few-shot examples. See the full [evaluation plan](../docs/evaluation-plan.md) and the [Petty Go/No-Go brief](../docs/petty-go-no-go-brief.md) for the training trigger and acceptance thresholds.

## Layout
- [`schemas/tools-v0.json`](schemas/tools-v0.json) — Draft OpenAI/OpenClaw-compatible JSON schemas for the ~10 initial homelab ops tools.
- [`scenarios/`](scenarios/README.md) — Held-out scenario definitions (target: 50 scenarios across Linux, Docker/Compose, networking, storage, services/logs, approval safety, and ambiguity).
- [`results/`](results/README.md) — Tracked summary tables comparing teachers, untuned bases, and trained Hamono students on the RTX 3060 12 GB (raw per-run traces go in gitignored `evals/results/raw/`).
- [`shellbench/`](shellbench/README.md) — Held-out OpenClaw/ShellBench integration: 6-task core slice, Harbor/Docker runner, criterion-level pass rates, Pass@1/Pass^3, and licensing caveats.

## Results reporting

Every table under `evals/results/` follows the [measurement standard](../docs/evaluation-plan.md#measurement-standard-field-reports-and-benchmarks): model revision/quant, llama.cpp commit and flags, harness/version, prompt/output tokens, cold/warm TTFT, prefill and decode throughput separately, peak VRAM with sampling method, and scenario IDs. A partial field run belongs in the bead notes, not in a benchmark table.

## Contamination rule
Any scenario placed in `evals/scenarios/` must NEVER be used as a training seed or teacher rollout target. The dataset pipeline ([`pipelines/README.md`](../pipelines/README.md)) must run an overlap check against `evals/scenarios/` before every build.

## External benchmark rule
WildClawBench (`internlm/WildClawBench-Trajectories`, `Valen-Team/Roller-WildClawBench-Trajectories`), ATBench-Claw, OpenClawBench, and ShellBench are external evaluation surfaces. If a task family from any of them enters training, retire that family from the held-out suite and record the retirement in the build manifest. The [dataset manifest](../docs/datasets.md) marks which sources are eval-only; ShellBench has no license and is never vendored.
