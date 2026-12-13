# Data, scrubbing, and distillation pipelines (`pipelines/`)

> **Status: Phase 1/2 (opt-in collaborator scrubber is first up).**

Offline tooling for opt-in local collaborator log scrubbing, public harness dataset ingestion, dual-teacher synthetic rollout verification, deterministic Python filtering, and tier-specific dataset packaging (`#1 Petty 9B → #2 Ko-bocho 3B → #3 Gyuto 12B+`). Verified public sources and licenses live in the [dataset manifest](../docs/datasets.md); the build order is in the [dataset recipe](../recipes/dataset.md).

## Offline scrubber: read-only plan and consent proof (partial)

This slice of [hamono-g2a.2](../docs/beads/petty-v1/hamono-g2a.2.acceptance.md) runs locally with
Python 3.11+ and no extra packages. **Use synthetic inputs only; do not share real sessions on the strength of this check.**
There is no upload path.

- `discover --harness openclaw --since YYYY-MM-DD --sessions-dir DIR` counts non-hidden, regular
  `.jsonl` files directly inside the supplied directory, modified since midnight UTC on that date.
  It skips links and prints only the candidate count. It never opens transcripts or establishes consent.
- For `plan` and `export`, use one UTF-8 JSON object per line (2 MiB total maximum) with a string
  `role` (`user`, `assistant` or `tool`) and string `content`. Other fields are discarded.
  Convert only synthetic examples to this normalized test format. Native session import remains open.
- The scrubber drops the entire message body for matches including credential and key patterns, email,
  common home and mount paths, selected network addresses and local hostnames, and mentions of
  `USER.md` or `MEMORY.md`. A harmless mention can trigger a match. Unmatched bodies stay intact.
  The verifier scans the resulting JSONL separately for residual patterns.
- `plan --input` applies the same preparation and residual scan in memory. It prints only record, dropped-field,
  redacted-body and total counts. It creates no export, makes no consent claim, and may report zero redactions. A
  residual hit fails without printing the input.
- The output directory must not exist. A successful export writes only `sessions.jsonl` and `scrub-report.json`; the latter
  has a consent flag and counts (records, dropped fields, redacted bodies and their total). The verifier reads both files,
  checks the schema and counts, and scans the JSONL again. It requires at least one redaction for this proof.

From the repository root, against the **same** synthetic input and initially absent output directory:

```sh
python3 -B -m pipelines.scrub plan --input fixture.jsonl
# Prints only counts; no export written.
python3 -m pipelines.scrub export --input fixture.jsonl --output-dir scratch/export
# Exit 2; no output directory or files. Use an existing parent for the next command.
python3 -m pipelines.scrub export --input fixture.jsonl --output-dir scratch/export --i-consent
python3 -m pipelines.scrub verify --input scratch/export/sessions.jsonl --report scratch/export/scrub-report.json
python3 -B -m unittest discover -s tests -p 'test_scrub.py' -v
```

The end-to-end test confirms that denial and `plan` leave no output files or changes to the source. The four records
and five planned redactions match the subsequent consented report, which verifies with zero residual hits. It separately
checks that all six seeded values are absent from the preview and export and that safe text survived in the export.
Negative controls confirm that `plan` refuses unhandled content and `verify` detects a planted residual.
No raw logs or fixture files are committed.

The synthetic tests cover selected network identifiers, mount paths, labeled workspace blocks and
candidate discovery. A result of `secret_hits=0` means the scanner found no matching residuals.
It cannot establish human consent or artifact integrity. Encoded or unlabeled values, nonstandard
paths and hostnames and content split across records may escape detection. Entropy and cross-field
checks, native import, `tag` and collaborator testing remain open. Keep real logs private.

## Planned stages

```text
0. Opt-In Local Collaborator Scrub-and-Tag CLI (runs on contributor's own machine)
        │
        ├──► Select specific ~/.openclaw or ~/.hermes sessions (never bulk-upload blind)
        ├──► Strip secrets, keys, Tailscale/WG nodes, IPs, hostnames, paths, USER.md/MEMORY.md
        └──► Tag friction (`prompt-bloat`, `bad-tool-call`, `os-mismatch`, `missed-skill`, `too-verbose`)
                │
                ▼ (Private collaborator evidence pool — informs evals & synthetic templates)
1. Curated Public Harness Dataset Ingestion (pinned HF revisions)
        │
        ├──► License/provenance gate (Apache-2.0, MIT, CC-BY-4.0 + attribution)
        ├──► Keep eval-only sources out of SFT (WildClawBench, ATBench-Claw, OpenClawBench)
        └──► Re-run schema, scrub, loop, truncation, approval, and dedup gates
                │
                ▼
2. Dual-Teacher Rollouts (MiniCPM5-15B-A2.5B + Inkling 2 Mini across Linux/macOS/Windows templates)
        │
        ├──► Scripted verifier + OS/schema check
        ▼
3. Deterministic Code Filters & Formatting (before any calibrated LLM judge)
        ├──► Enforce 38% direct/clarify / 52% tool-success / 10%+ real error & approval-pending recovery
        ├──► Enforce 40% OpenClaw full / 30% OpenClaw minimal / 30% Hermes + 90/10 context distillation
        ├──► Enforce Hamono craftsperson voice + SOUL.md yield (zero filler clichés, ≤5-answer sentence cap)
        ├──► Loop killer, no mid-loop truncation, approval-gate correctness, cross-source dedup
        ├──► Zero secret hits + zero overlap vs. evals/scenarios/
        └──► Emit sanitized calibration corpora for REAP MoE pruning & llama.cpp imatrix
        ▼
4. Tier Adaptation (`9B -> 3B -> 12B+`)
        ├──► Petty (9B): full guarded multi-step core (text-only)
        ├──► Ko-bocho (3B): rewrite ~15% complex multi-step mutations into inspect + early handoff (`thinking` off)
        └──► Gyuto (12B+): deeper multi-service chains + optional screenshot/vision verify-then-act slice
```

## Non-negotiable guardrails
- Raw logs never leave a contributor's machine; scrubbed collaborator logs remain in the private tier.
- No row enters `data/processed/` unless `secret_scan_clean` and deterministic Python checks pass.
- Public rows keep their pinned revision, license, and source-model provenance; benchmark-only sources stay eval-only.
