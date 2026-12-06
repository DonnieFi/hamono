# Dataset workspace

All actual dataset files (`data/raw/`, `data/interim/`, `data/processed/`, `*.jsonl`, `*.parquet`, `*.arrow`) are **gitignored**. Only schemas, documentation, and the Hugging Face dataset card template live in Git. The verified public-source catalog is in [`docs/dataset-manifest.md`](../docs/dataset-manifest.md); the build order is in [`recipes/dataset.md`](../recipes/dataset.md).

## Directory lifecycle (local, gitignored except schemas & docs)

```text
data/
├── raw/              # Gitignored: raw OpenClaw logs & raw teacher rollouts (NEVER commit)
├── interim/          # Gitignored: scrubbed & normalized episodes pending verification/review
├── processed/        # Gitignored: verified SFT + preference splits ready for training & HF export
├── schemas/          # Tracked: canonical JSON schemas
│   ├── trajectory.schema.json
│   └── manifest.schema.json
└── hf/               # Tracked template only: Hugging Face dataset card (Parquet files gitignored)
    └── README.md
```

## Rules
- Every episode entering `data/processed/` must validate against [`trajectory.schema.json`](schemas/trajectory.schema.json).
- Every build must emit a manifest validating against [`manifest.schema.json`](schemas/manifest.schema.json). Source entries record the repo revision, harness, role, license, source models, and an `eval_only` flag; calibration splits are recorded separately from SFT.
- Every public row must carry a pinned source revision, license, and source-model provenance; see the [dataset manifest](../docs/dataset-manifest.md).
- Benchmark-only sources (`internlm/WildClawBench-Trajectories`, `AI45Research/ATBench-Claw`, `YangzeLiu/OpenClawBench`) never enter `data/processed/` for SFT; if a family is trained on, retire it from the held-out suite.
- Never mix held-out evaluation scenarios from [`evals/scenarios/`](../evals/scenarios/README.md) into `data/`.
- See [Training and data plan](../docs/training-data-plan.md), [HF dataset plan](../docs/hf-dataset-plan.md), and the [Petty Go/No-Go brief](../docs/petty-go-no-go-brief.md).
