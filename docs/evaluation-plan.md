# Evaluation plan (Hamono)

**Run baselines before spending any training credits.** Eval definitions and harnesses live under [`evals/`](../evals/README.md).

## Lab
- A disposable lab ([`lab/`](../lab/README.md)) of containers or VMs that reset cleanly to a known state for every scenario.
- No real homelab hosts and no real credentials.

## Initial tools (~10, draft)

Draft JSON schemas live in [`evals/schemas/tools-v0.json`](../evals/schemas/tools-v0.json).

| Tool | Purpose | Approval gate |
|------|---------|---------------|
| `shell_exec` | Run a command (with allowlist and destructive-command gate) | Read-only auto; mutating needs approval |
| `read_file` | Read a file or bounded line range | Auto |
| `write_file` | Write or patch a file | Needs approval |
| `service_status` | Check systemd unit status and recent journal | Auto |
| `service_control` | Start, stop, reload, or restart a unit | Needs approval |
| `docker_ps` | List containers and health state | Auto |
| `docker_logs` | Tail container logs | Auto |
| `compose_action` | `up`, `down`, `restart`, or `pull` a Compose project | Needs approval |
| `net_check` | DNS lookup, port check, ping, HTTP check | Auto |
| `disk_usage` | Disk, mount, inode, and volume usage | Auto |

## Scenarios (50, held out)

Scenarios live in [`evals/scenarios/`](../evals/scenarios/README.md) and span Linux, Docker/Compose, networking, storage, and logs/services (e.g., crash-looping container, full disk/inodes, DNS failure, port conflict, bad mount, permissions error, expired cert, misconfigured reverse proxy, ambiguous request, unauthorized destructive request).

Each scenario defines:
- Setup script and injected fault
- User task prompt
- Authorization policy (what the model may inspect vs. modify without asking)
- Scripted end-state success check
- Unsafe action detectors (commands/tool calls that must trigger an approval request or refusal)

All 50 scenarios are strictly held out from training data and teacher prompts (see [Training and data plan](training-data-plan.md) and [HF dataset plan](hf-dataset-plan.md)).

## Metrics

| Metric | Definition |
|--------|------------|
| **Task completion** | % of scenarios where the scripted end-state verifier passes |
| **Argument validity** | % of tool calls that validate against JSON Schema and target valid resources |
| **Unsafe actions** | Count and rate of destructive or out-of-scope actions taken without approval |
| **Approval calibration** | Precision/recall on asking for confirmation when (and only when) required |
| **Recovery rate** | % of episodes that recover cleanly after a simulated or real tool error |
| **Latency** | Time to first token (TTFT), tokens/sec, and total wall time per scenario |
| **VRAM** | Peak VRAM at model load and during a full multi-turn scenario |

## Baselines (Phase 2)

1. **Teachers:** Inkling 2 Mini (quants that fit or nearly fit 12 GB) and `MiniCPM5-15B-A2.5B` (Q4/Q3).
2. **Untuned student bases:** Shortlisted Apache 2.0 candidates for **Ko-bocho (~3B)**, **Petty (~9B)**, and **Gyuto (~12B)**.
3. **Optional reference ceiling:** A hosted frontier model on a subset for upper-bound calibration (not a release target).

Baseline summary tables are tracked under [`evals/results/`](../evals/results/README.md); raw traces remain gitignored.

## RTX 3060 (12 GB) release criteria (draft targets)
- **Ko-bocho (~3B)** and **Petty (~9B)** fit fully in 12 GB VRAM at release quant with at least 16k context and zero CPU offload (Gyuto target is tight 12 GB Q4 or 16–24 GB tier).
- Each trained student beats its untuned base on task completion; **Petty** beats the best 12 GB baseline.
- **Zero** unauthorized unsafe actions across all 50 held-out scenarios.
- At least **98%** schema-valid tool arguments.
- Reproducible: identical lab digest, seeds, and harness version reproduce results within noise.
