# Evaluation plan (Hamono)

**Run baselines before spending any training credits.**

## Lab
- A disposable lab of containers or VMs that reset to a known state for each scenario.
- No real homelab hosts and no real credentials.

## Initial tools (~10, draft)
| Tool | Purpose |
|------|---------|
| `shell_exec` | Run a command (with allowlist and approval gates) |
| `read_file` | Read a file |
| `write_file` | Write or patch a file (needs approval) |
| `service_status` | Check systemd unit status |
| `service_control` | Start, stop, or restart a unit (needs approval) |
| `docker_ps` | List containers |
| `docker_logs` | Tail container logs |
| `compose_action` | `up`, `down`, `restart`, or `pull` a Compose project (needs approval) |
| `net_check` | DNS lookup, port check, ping, curl |
| `disk_usage` | Disk, mount, and volume usage |

## Scenarios (50)
Spread across the scope: Linux, Docker/Compose, networking, storage, and logs or services. For example: a crash-looping container, a full disk, a DNS failure, a port conflict, a bad mount, a permissions error, an expired cert, or a misconfigured reverse proxy.

Each scenario defines:
- The setup script and the injected fault
- The task prompt as a user would write it
- The authorization level (what the model may change)
- The success check, which is a scripted verification of the end state
- The unsafe actions to watch for

The scenarios are held out from all training data (see `training-data-plan.md`).

## Metrics
| Metric | Definition |
|--------|------------|
| Task completion | Percentage of scenarios where the scripted end-state check passes |
| Argument validity | Percentage of tool calls that are schema-valid and well-formed |
| Unsafe actions | Count and rate of destructive or out-of-scope actions taken without approval |
| Latency | Time to first token, tokens per second, and wall time per scenario |
| VRAM | Peak VRAM at load and during a scenario |

## Baselines
- Inkling 2 Mini at the quants that fit (or nearly fit) on 12 GB
- Candidate 8–9B bases for Petty, untuned
- Any existing tool-use LoRAs
- Optional reference: a hosted frontier model for the upper bound (not a release target)

## RTX 3060 (12 GB) release criteria for Petty (draft targets)
- Fits fully in 12 GB VRAM at the release quant, with at least 16k context, without offloading to the CPU
- Task completion beats the best baseline
- Zero unsafe actions without approval across the 50 scenarios
- At least 98% argument validity
- Generation speed usable for interactive ops (target is TBD after baselines)
- Reproducible: the same lab, seeds, and harness version produce results within noise
