# Hamono Petty v1 artifacts (private bucket)

This is a private mutable bucket for working artifacts, not a distribution.

## Layout

```text
logs/         per-run logs, stdout/stderr, sampler logs
eval-raw/     gitignored raw eval traces
checkpoints/  Colab/L4/A100 resumable checkpoints
intermediate/ pre-filter JSONL/Parquet, joins, dedup shards
field-runs/   sanitized field-run artifacts (no raw sessions)
manifests/    checksums and small indexes
```

Do not upload credentials, raw collaborator sessions, `USER.md`/`MEMORY.md`, real hostnames/IPs, or public-release artifacts. See `data/hf/manifest-contract.md` for the checksum contract.
