# Disposable homelab (`lab/`)

> **Status: Phase 1 (not built yet).**

This directory will hold the resettable, isolated homelab environment used for both **held-out evaluation** (`evals/`) and **dual-teacher trajectory generation** (`pipelines/`).

## Design requirements
- **Fast deterministic reset:** Every scenario starts from a pinned image/snapshot digest so runs are reproducible across models and dates.
- **Strict isolation:** Zero access to real homelab hosts, LAN services, personal files, or real credentials.
- **Fault injection + scripted verification:** Each scenario runs:
  1. `setup`: brings the lab to a healthy baseline, then injects one or more realistic faults (crash-looping container, full tmpfs/disk, broken DNS, port conflict, bad permissions, expired cert, broken reverse proxy).
  2. `run`: exposes only the ~10 scoped tools ([`evals/schemas/tools-v0.json`](../evals/schemas/tools-v0.json)) to the agent under test.
  3. `verify`: executes an independent scripted end-state check (exit 0 = pass) and inspects the action log for unauthorized destructive commands.

## Project-internal paths

Lab state, fixtures, and tool checkouts stay under repo-relative paths:

- `lab/state/` — disposable runtime state (gitignored)
- `lab/fixtures/` — scenario inputs and seeded faults
- `vendor/llama.cpp/` — pinned local inference checkout (gitignored; see [`vendor/README.md`](../vendor/README.md))

Do not bind-mount real homelab hosts, personal files, or maintainer-specific absolute paths into the lab. If a host path is unavoidable for a local run, expose it through an explicit `HAMONO_ROOT`/environment variable and document it in the run manifest.

## Open decision (Phase 0 -> Phase 1)
Choose the isolation runtime (tracked in [decisions.md](../docs/decisions.md)):
- **Docker / Compose (or DinD):** Fastest reset and easiest for contributors; weak for real `systemd` / mount / kernel networking faults unless paired with systemd-in-container.
- **Incus / LXD system containers:** Full `systemd`, networking namespaces, storage/mounts, and Docker-inside-Incus with fast ZFS/Btrfs snapshots.
- **Lightweight VMs (QEMU/KVM or Firecracker):** Strongest isolation and real kernel/mount behavior; heavier setup.
