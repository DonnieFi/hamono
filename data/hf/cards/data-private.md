---
pretty_name: Hamono Petty v1 Data (Private)
license: other
license_name: hamono-private-data
task_categories:
  - text-generation
tags:
  - hamono
  - petty
  - tool-use
  - private
---

# Hamono Petty v1 Data (Private)

> **Private staging repo. Not a public dataset release.** Contains `sft_train.jsonl`, `sft_val.jsonl`, `imatrix_calibration.jsonl`, and `reap_calibration.jsonl` plus the build manifest. Public release is deferred until the sanitization and license gates pass.

## License

Private staging contains mixed-source rows. The authoritative per-source licenses are in the build manifest; the public subset, if it ever exists, must be limited to Apache-2.0, MIT, or CC-BY-4.0 with attribution. Do not redistribute this private repo.

## Contents

- `data/` — verified JSONL splits
- `manifests/` — build manifest, overlap report, secret-scan report
- `README.md` — this card

## Checks

- `eval_overlap_check.passed == true`
- `sanitization.secret_hits == 0`
- every row validates against `data/schemas/trajectory.schema.json`
