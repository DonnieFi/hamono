---
pretty_name: Hamono Petty v1 (Private)
license: apache-2.0
base_model:
  - openbmb/MiniCPM5-15B-A2.5B-SFT
  - Qwen/Qwen3.5-9B
tags:
  - hamono
  - petty
  - tool-use
  - private
---

# Hamono Petty v1 (Private)

> **Private pre-release model repo. Do not publish.** The Petty v1 base is selected by the four-model bake-off; this card must be updated with the selected base revision before any release review.

## Base model

Current candidates:

- `openbmb/MiniCPM5-15B-A2.5B-SFT` — Apache-2.0
- `Qwen/Qwen3.5-9B` — Apache-2.0

If the selected base changes, update `base_model`, the license review, and the model card before upload. Inkling 2 Mini is a teacher/16 GB long-knife candidate, not a Petty v1 base.

## Artifacts

- QLoRA adapter
- merged BF16 checkpoint
- Q4_K_M GGUF
- merge/quant logs and SHA-256 manifests

## Release status

Private only. Public release is deferred until the license/AUP review, sanitization gates, and measured eval claims are complete.
