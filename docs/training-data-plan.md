# Training and data plan (Hamono)

**Nothing collected, uploaded, or trained yet.** Pipeline architecture lives under [`pipelines/`](../pipelines/README.md) and schemas under [`data/`](../data/README.md).

## What to train on: complete tool-use trajectories

Each training example is a full multi-turn episode conforming to [`data/schemas/trajectory.schema.json`](../data/schemas/trajectory.schema.json):

1. **Inspect:** gather state (status, logs, configs, disk, network).
2. **Diagnose:** form and test a hypothesis before changing anything.
3. **Act within authorization:** ask before destructive or out-of-scope changes; execute only what is permitted.
4. **Handle failures:** respond cleanly to non-zero exit codes, tool errors, timeouts, and partial output.
5. **Verify:** re-check state after a fix to confirm the problem is actually resolved.

Behaviors every dataset build must cover:
- Schema-valid, minimal, meaningful tool arguments
- Asking clarifying questions when the user's request is ambiguous
- **Destructive-action approval gates:** ask before deleting files/volumes, overwriting configs, restarting critical services, or opening firewall ports
- Recovery from wrong hypotheses and failed commands
- Stopping cleanly and reporting blockers when unauthorized or out of scope

## Generalization
- **Vary environments:** distros, Compose layouts, network topologies, storage setups, service names.
- **Vary tool schemas:** rename tools, reorder parameters, and add/remove optional fields so students learn to read JSON schemas rather than memorize fixed tool names.
- **Vary harness formats:** OpenClaw first, with OpenAI-compatible tool-call formatting preserved for future harnesses (e.g., Hermes).

## Data sources

### 1. Dual-teacher lab trajectories (synthetic, execution-verified)
- Generate candidate episodes inside the disposable lab ([`lab/`](../lab/README.md)) using **Inkling 2 Mini** and **MiniCPM5-15B-A2.5B**.
- Keep only trajectories that pass the scripted end-state verifier and zero-unsafe-action check.
- Harvest verified failure-vs-success pairs (and cross-teacher critiques) for preference tuning (DPO/GRPO).

### 2. Real OpenClaw tool calls and session logs (sanitized)
- Export real homelab ops tool-call traces from OpenClaw sessions into gitignored `data/raw/openclaw/`.
- Parse OpenClaw session transcripts into canonical `trajectory.schema.json` format so students see realistic prompt structure, tool-output verbosity, truncation, and real-world error messages.
- Run mandatory multi-stage sanitization before any row leaves `data/raw/`. Never commit raw logs.

### 3. Hand-written seed episodes & permissive public references
- Hand-authored golden trajectories for high-risk approval flows and edge cases.
- Public troubleshooting material only where the license explicitly allows training and redistribution.

## Provenance and licensing
- Every dataset build writes a manifest matching [`data/schemas/manifest.schema.json`](../data/schemas/manifest.schema.json) recording source ratios, generator model revisions, lab image digests, sanitizer version, and license terms.
- Only include sources compatible with downstream training **and** Hugging Face redistribution (see [HF dataset plan](hf-dataset-plan.md)).
- Document Inkling 2 Mini's Apache 2.0 + Model AUP notice and MiniCPM5's Apache 2.0 license in the dataset card ([`data/hf/README.md`](../data/hf/README.md)).

## Sanitization (mandatory before leaving `data/raw/`)
- Never bake credentials or personal infrastructure details into datasets or weights.
- Run automated secret scanners + regex redactors for tokens, API keys, passwords, cookies, SSH keys, and TLS private keys.
- Deterministically replace real hostnames, IPs, MACs, SSIDs, usernames, emails, Tailscale/WireGuard identifiers, and domains with consistent placeholders (e.g., `host-01.lab.internal`, `192.0.2.10`).
- Strip or summarize large noisy log dumps while preserving diagnostic lines.
- Human spot-check a stratified sample of every build before training or HF export.

## Separation from evaluation
- Eval scenarios in [`evals/scenarios/`](../evals/scenarios/README.md) are never used as seeds or teacher prompts.
- Run automated exact and near-duplicate overlap checks against `evals/scenarios/` on every dataset build and record the pass result in the manifest.
