---
# Draft Optional Hugging Face Dataset Card Template — UNCOMMITTED / DEFERRED — NOT PUBLIC-READY
language:
  - en
license: other
license_name: hamono-public-release-deferred
task_categories:
  - text-generation
tags:
  - openclaw
  - hermes
  - tool-use
  - mcp
  - multi-os
  - low-vram
  - agent-trajectories
pretty_name: Hamono Open-Harness Tool-Use Trajectories (Draft / Optional)
---

# Hamono Open-Harness Trajectories (Optional Future Template)

> **Status: OPTIONAL / UNCOMMITTED TEMPLATE — NOT PUBLIC-READY.** No public HF dataset upload is scheduled for v1. `license: other` / `hamono-public-release-deferred` is deliberate: a final Apache-2.0 or other license is only chosen after the per-source audit, sanitization gates, and explicit contributor release. Collaborator logs remain strictly private; see [hf-dataset-plan.md](../../docs/hf-dataset-plan.md) and [hf-access-matrix.md](../../docs/hf-access-matrix.md). Any future public build must also satisfy the source registry and license notes in the [dataset manifest](../../docs/datasets.md).

## Summary (if published in a later phase)

Synthetic, code-verified multi-turn tool-use episodes across **Linux, macOS, and Windows** formatted for **OpenClaw** (`full` & `minimal`) and **Hermes Agent**, covering:
- Cross-OS shell/file/process diagnostics, Docker, and **Tailscale/WireGuard**
- API & MCP calls + proactive `SKILL.md` (`skills_read`) and `memory_search` loading
- Real error & `approval-pending` recovery, false-premise catches, and tier-scaled autonomy (`Petty 9B`, `Ko-bocho 3B`, `Gyuto 12B+`)
- Concise **Hamono craftsperson** default voice with clean `SOUL.md` adaptation
