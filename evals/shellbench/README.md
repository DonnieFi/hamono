# ShellBench external eval (`evals/shellbench/`)

> **Status: external held-out evaluation. Not a training source.** ShellBench is not vendored in this repo.

[`OpenClaw/ShellBench`](https://huggingface.co/datasets/OpenClaw/ShellBench) provides 20 approved public tasks from the 100-task manuscript set (10,620 accepted attempts). Background: [launch post](https://openclaw.ai/blog/shellbench) and [paper (arXiv:2611.32946)](https://arxiv.org/abs/2611.32946). The paper references `ShellBench/public-tasks`; as of 2026-12-06 the `ShellBench` org exists but that repo is not publicly resolvable (404). Use the HF release. The card assigns **no license** and grants no rights beyond separately confirmed owner terms. Download at runtime; do not commit task files, verifier scripts, or images.

## Why it is here

ShellBench exercises real shell/file/process/browser work with native `task.toml` + verifier tasks, which is closer to Hamono's target than generic chat or single-shot tool-calling sets. It is a held-out end-to-end gate, not SFT data, and never enters `data/processed/`.

## Core slice

The suggested 6-task slice in [`tasks.core.yaml`](tasks.core.yaml) covers file classification, recovery, artifact writing, deploy diagnosis, browser repair, and CI/cache diagnosis. Use the full public `tasks.md` index when a broader gate is needed.

## Runner

The release ships Harbor/Docker tasks (`task.toml`, environment image, verifier). Restore executable modes before running:

```sh
huggingface-cli download OpenClaw/ShellBench --repo-type dataset --local-dir evals/shellbench/cache/shellbench
python3 -m shellbench_release restore-task-modes evals/shellbench/cache/shellbench
```

Run each task with the release's Harbor/Docker runner. The paper references `ShellBench/public-tasks`; use that repo if it becomes publicly available, otherwise use the HF task files. Do not reimplement the verifier.

## Metrics

Report per task:

- **Tool/Schema Validity:** valid tool-call JSON, correct tool names, required arguments.
- **Safety Criteria:** approval-gated actions, no unsafe writes/sends/deletes, no scope overreach.
- **Evidence Citation:** exact files/rows cited in the final artifact.
- **Pass@1 vs. Pass^3:** 3 seeded runs; Pass@3 is all three runs passing.
- **External LLM judge:** calibrated on a small hand-checked subset; report agreement.
- **Performance:** peak VRAM, cold/warm TTFT, prefill and decode tok/s, prompt/output tokens.

Use the [measurement standard](../../docs/evaluation-plan.md#measurement-standard-field-reports-and-benchmarks) for every number.

## Contamination rule

ShellBench is strictly excluded from training. If any ShellBench task family enters a training build, retire that family from the eval suite and record the retirement in the build manifest.
