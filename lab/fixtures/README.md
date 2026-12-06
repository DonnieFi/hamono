# Lab fixtures (`lab/fixtures/`)

Scenario inputs, seeded faults, and verifier scripts for the disposable lab. Keep fixtures small, deterministic, and free of real hostnames, credentials, or personal paths.

Layout:

```text
lab/fixtures/
├── scenarios/       # task definitions and expected end states
├── faults/          # reusable fault injectors
└── verifiers/       # scripted end-state checks (exit 0 = pass)
```

Runtime state belongs in `lab/state/` (gitignored), never in this directory. See the [lab design](../README.md) and the [evaluation plan](../../docs/evaluation-plan.md).
