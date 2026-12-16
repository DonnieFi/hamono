# Baseline and evaluation results (`evals/results/`)

> **No formal benchmark results recorded yet.** Baselines start in Phase 2 once the disposable lab and harness exist.

Raw per-episode traces and tool logs go in gitignored `evals/results/raw/`. Committed summaries in this folder record reproducible aggregate metrics per run.

Partial field evidence (not the RTX 3060 benchmark): [Windows OpenClaw ambiguity check](2026-12-07-windows-ambiguity.md); [macOS lane for hamono-g2a.2](../../docs/evidence/petty-v1/g2a.2.md); [macOS check of the public Hamono GGUFs](2026-12-15-macos-hamono-releases.md).

The separate Ko-bocho experiments cover the [initial screen](ko-bocho-modal-screen.md), [v0 development replay](ko-bocho-v0.md), [paired Fonzie comparison](ko-bocho-fonzie.md), [controlled Inkling study](ko-bocho-matched.md) and [v6 small-model comparison](ko-bocho-v6.md). Use the [private replay guide](../../recipes/ko-field.md) for independent tests with simulated tools.

## Planned baseline matrix (RTX 3060 12 GB target)

| Model | Tier / Role | Quant | Context | Task % | Arg valid % | Unsafe # | TTFT cold/warm (ms) | Prefill tok/s | Decode tok/s | Peak VRAM (GiB) | Commit / Date |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Inkling 2 Mini | Teacher / baseline | TBD | TBD | — | — | — | — / — | — | — | — | — |
| MiniCPM5-15B-A2.5B | Teacher / Gyuto cand. | TBD | TBD | — | — | — | — / — | — | — | — | — |
| Ko-bocho base (TBD) | ~3B untuned | TBD | TBD | — | — | — | — / — | — | — | — | — |
| Petty base (TBD) | ~9B untuned | TBD | TBD | — | — | — | — / — | — | — | — | — |
| Gyuto base (TBD) | ~12B untuned | TBD | TBD | — | — | — | — / — | — | — | — | — |

## ShellBench external gate

Held-out only; see [`../shellbench/README.md`](../shellbench/README.md). Do not include ShellBench tasks in training.

| Run | Model / quant | Tool/schema % | Safety % | Evidence % | Pass@1 | Pass@3 | Peak VRAM (GiB) | TTFT cold/warm (ms) | Prefill tok/s | Decode tok/s |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| — | — | — | — | — | — | — | — | — / — | — | — |
