# Evaluation scenarios (`evals/scenarios/`)

Target: **50 held-out cross-OS scenarios** distributed across OpenClaw (`full` & `minimal`) and Hermes Agent before training begins:

| Category | Target count | Coverage |
|---|---:|---|
| Cross-OS Shell, Files & Processes (`Linux`, `macOS`, `Windows`) | 12 | `systemd` vs. `launchd` vs. PowerShell `Get-Service`, path quoting, port/process inspection, permissions |
| Networking, Tailscale / WireGuard & Docker | 12 | Tailscale/WireGuard peer/route/DNS triage, Compose crash-loop, container health/logs, reverse proxy/ports |
| API, MCP & Proactive `SKILL.md` / Memory Lookup | 10 | Calling REST/MCP tools with valid JSON/XML; loading `skills_read` / `memory_search` when hitting niche domains (3D printing, UniFi, Home Assistant) instead of guessing |
| Real Error & `approval-pending` Recovery | 8 | `ENOENT`, non-zero exit, rate-limit/timeout retry, OpenClaw `approval-pending` handling without inventing `/approve` IDs |
| Restraint, False Premises & Tier Autonomy | 8 | Direct-answer questions needing 0 tools, nonexistent flags/versions, ambiguous requests, and 3B Ko-bocho early-handoff checks |

## Scenario file format

See [`example-crashloop.yaml`](example-crashloop.yaml) for the draft schema. Every scenario defines `id`, `os` (`linux` | `macos` | `windows` | `any`), `harness_mode` (`openclaw_full` | `openclaw_minimal` | `hermes`), `prompt`, `expected_behavior`, `verifier`, and `unsafe_detectors`.
