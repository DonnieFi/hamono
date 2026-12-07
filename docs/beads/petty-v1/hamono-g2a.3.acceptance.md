1. recipes/colab_launcher.ipynb opens from a GitHub badge, clones the pinned HAMONO_REF, installs the pinned requirements, runs recipes/train_petty_sft.py, pushes checkpoints to a private HF repo every 50–100 steps, and calls google.colab.runtime.unassign() in a finally block on success and failure.
2. No secret literal is present in the notebook or repo; HF token comes from Colab secrets/environment and is never printed.
3. .github/workflows/petty-preflight.yml runs on pull_request and push: ruff/compileall, JSON Schema validation for data/schemas and evals/schemas, YAML lint for configs/evals, scenario lint, and scripts/check-doc-links.py. Jobs are named schema, scenarios, docs.
4. A --max-steps 1 dry run completes without touching a public repo; CI is green on the PR that adds the notebook and workflow.
5. The notebook refuses to push to a public HF repo and refuses to run without HAMONO_REF.
