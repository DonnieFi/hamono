# Hugging Face dataset plan (Deferred / Optional)

> **Status: DEFERRED — NO COMMITMENT YET.**
>
> Hamono prioritizes **local sanitization and private collaborator staging first**. **No public Apache-2.0 dataset exists or is ready.** Whether to publish a public Hugging Face dataset will be decided later, only after sanitization tooling is battle-tested, the per-source license audit passes, and collaborators explicitly decide what (if anything) to release publicly. Using permissively licensed public datasets as **training inputs** is separate from releasing a Hamono dataset; the Tier 2 release remains deferred.

## Artifact storage (private staging)

Private Petty v1 assets are live under `donniefi`: a mutable artifact bucket, separate versioned evidence and training datasets, a model repository, and a static Space, grouped in a private collection. No raw collaborator logs enter any bucket. No public dataset exists. See [artifact storage](hf-artifact-buckets.md) and the [access matrix](hf-access-matrix.md).

## Two-tier data boundary

1. **Tier 1 — Private Collaborator & Working Staging (Active for v1):**
   - Opt-in traces from ~3 Clawtributors are scrubbed *locally on each contributor's machine* before sharing and remain strictly **private** (never uploaded to a public dataset).
   - Working training JSONL splits and Colab checkpoints use **Private HF Dataset/Model repos** (or private storage) solely so Colab L4/A100 sessions can stream data and survive disconnects.
2. **Tier 2 — Optional Future Public Dataset (Phase 5+, Uncommitted):**
   - If the group chooses to publish a community dataset later, it will contain **only** permissively licensed trajectories — Apache-2.0, MIT, or CC-BY-4.0 with attribution — plus any rows with explicit written contributor release, formatted as Parquet matching [`data/hf/README.md`](../data/hf/README.md) and accompanied by a build manifest ([`manifest.schema.json`](../data/schemas/manifest.schema.json)).
   - The verified source registry and per-source filters live in the [dataset manifest](datasets.md). Third-party rows keep their upstream notices; CC-BY rows require attribution in the dataset card and any redistributed notices.
   - Held-out evaluation scenarios in [`evals/scenarios/`](../evals/scenarios/README.md) are **never** included in training splits.

## Mandatory sanitization & release gates (even for private staging)

1. **Local pre-share scrubbing:** Automated secret scanners + deterministic placeholder redaction for API keys, tokens, WireGuard/Tailscale keys & MagicDNS names, IPs, MACs, SSIDs, SSH hostnames, usernames, emails, file mounts, and personal `USER.md`/`MEMORY.md` content.
2. **Human spot-check:** Contributor reviews their own scrubbed export before sharing; maintainer spot-checks every combined build.
3. **Eval contamination check:** Zero exact or near-duplicate overlap against `evals/scenarios/`.
4. **License & notice audit:** Strict permissive compatibility (Apache-2.0, MIT, CC-BY-4.0 with attribution; no `no_robots`, NC, ND, SA, or unclear terms), preserving upstream Inkling 2 Mini Model AUP, MiniCPM5 Apache-2.0, and every public harness dataset's notice.
5. **Benchmark contamination check:** WildClawBench, ATBench-Claw, and OpenClawBench families are evaluation surfaces. If a family enters training, retire it from the held-out suite and record the decision in the build manifest. See the [Petty Go/No-Go brief](petty-go-no-go-brief.md).
