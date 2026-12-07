---
pretty_name: Hamono Petty v1 Evidence (Private)
license: other
license_name: hamono-private-evidence
tags:
  - hamono
  - petty
  - evidence
  - private
---

# Hamono Petty v1 Evidence (Private)

> **Private working repo. Do not publish.** This repo holds sanitized evidence summaries, run manifests, and checksums only. Raw collaborator sessions and unsanitized logs never go here; they stay local or in the private artifacts bucket under an approved retention policy.

## Contents

- `runs/` — versioned field/eval run summaries
- `manifests/` — artifact manifests with SHA-256 checksums
- `method/` — measurement and sanitization notes

## Access

- Owner: `donniefi`
- Visibility: private
- Contributors: named maintainers only
- License: private evidence terms in `LICENSE`; no redistribution

## Sanitization

Every file must carry `secret_scan_clean: true`, a sanitizer version, and a human spot-check record before upload. See `data/hf/manifest-contract.md`.
