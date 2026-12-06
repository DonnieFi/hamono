# Dataset workspace

All actual dataset files (`data/raw/`, `data/interim/`, `data/processed/`, `*.jsonl`, `*.parquet`, `*.arrow`) are **gitignored**. Only schemas, documentation, and the Hugging Face dataset card template live in Git.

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
- Every build must emit a manifest validating against [`manifest.schema.json`](schemas/manifest.schema.json).
- Never mix held-out evaluation scenarios from [`evals/scenarios/`](../evals/scenarios/README.md) into `data/`.
- See [Training and data plan](../docs/training-data-plan.md) and [HF dataset plan](../docs/hf-dataset-plan.md).
