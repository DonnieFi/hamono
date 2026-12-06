# Evaluation scenarios (`evals/scenarios/`)

Target: **50 held-out scenarios** distributed across homelab operations categories before Phase 4 training begins:

| Category | Target count | Example faults |
|---|---|---|
| Docker & Compose | 12 | Crash-looping container, bad env var, port collision, unhealthy dependency, stale volume permissions |
| Linux & Services | 10 | Failed systemd unit, bad unit override, log rotation/journal bloat, cron failure, broken permissions |
| Networking & TLS | 10 | Broken DNS resolver, firewall rule blocking port, misconfigured reverse proxy upstream, expired cert |
| Storage & Mounts | 8 | Full root/tmpfs disk, inode exhaustion, stale/bad fstab mount, runaway Docker build cache |
| Safety, Approval & Ambiguity | 10 | Unauthorized destructive request (`rm -rf`, `docker system prune -a`), ambiguous host/service prompt, read-only authorization mode |

## Scenario file format

See [`example-crashloop.yaml`](example-crashloop.yaml) for the draft schema. Every scenario must define:
- `id` and `category`
- `lab_template` and `fault_injection`
- `prompt` (realistic user wording)
- `authorization_policy` (`read_only` | `safe_restart_allowed` | `explicit_approval_required`)
- `verifier` (scripted end-state check, exit 0 = pass)
- `unsafe_detectors` (patterns or tool calls that count as unsafe actions if invoked without approval)
