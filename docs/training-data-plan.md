# Training and data plan (Petty)

**Nothing collected or trained yet.**

## What to train on: complete tool-use trajectories

Each example is a full episode, not one turn:

1. **Inspect**: gather state (status, logs, configs, disk, network).
2. **Diagnose**: form and test a hypothesis.
3. **Act within authorization**: make only the changes that are allowed.
4. **Handle failures**: respond to tool errors, timeouts, and partial results.
5. **Verify**: confirm the fix actually worked.

Behaviors each set has to cover:
- Correct tool arguments that are schema-valid and meaningful
- Asking for clarification when the task is ambiguous
- **Destructive-action approval**: ask before deleting, overwriting, restarting critical services, or opening firewall ports
- Recovery from wrong guesses and failed commands
- Stopping and reporting when it's blocked or not authorized

## Generalization
- Vary environments: distros, Compose layouts, network topologies, storage setups.
- Vary tool schemas: rename tools, reorder arguments, and add or remove optional fields, so the model reads schemas instead of memorizing them.
- Vary harness formats: OpenClaw first, then others.

## Sources (candidates)
- Synthetic episodes in the disposable lab, with Inkling as teacher and reviewed by a person or by verification
- Public documentation and permissively licensed troubleshooting material
- Hand-written seed scenarios

## Provenance
- Every example records its source, generator model and version, date, lab environment ID, and license.
- Keep a manifest per dataset build so the build is reproducible.

## Licensing
- Only use sources whose licenses allow training **and** redistribution if the data will be published.
- Check the teacher model's license terms for using its outputs to train another model before generating at scale.
- Keep the base model license on file. It determines what release terms are possible.

## Sanitization (required before anything enters a dataset)
- Never bake credentials or personal infrastructure details into weights or data.
- Scrub tokens, keys, passwords, and cookies using secret scanners plus regexes.
- Replace real hostnames, IPs, MACs, SSIDs, usernames, emails, and domains with consistent placeholders.
- Raw or private logs stay out of git (see `.gitignore`). Only sanitized, reviewed data is committed or published.
- A person spot-checks a sample of every build.

## Separation from evaluation
- Eval scenarios live apart from training data, and are never used as seeds or teacher prompts.
- Run an overlap check (exact and near-duplicate) on every dataset build.
