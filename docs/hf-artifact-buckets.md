# HF artifact buckets (private staging)

> **Status: proposal — no Hugging Face repositories have been created.**
> This is the storage map for Petty v1 evidence, data, and model artifacts. It does not change the public-dataset decision in [`hf-dataset-plan.md`](hf-dataset-plan.md).

## Why separate buckets

The project has four different artifact classes with different access, retention, and contamination rules. Putting them in one bucket makes a private log look like training data and makes an eval trace look publishable. Keep them separate:

| Bucket | Contents | Visibility | Never contains |
|---|---|---|---|
| `hamono-petty-v1-evidence-private` | Scrubbed collaborator evidence, eval raw traces, run logs, field reports | Private; maintainer + named contributor | Raw/unscrubbed sessions, credentials, real hostnames/IPs, `USER.md`/`MEMORY.md` |
| `hamono-petty-v1-data-private` | `sft_train.jsonl`, `sft_val.jsonl`, `imatrix_calibration.jsonl`, `reap_calibration.jsonl`, manifests, overlap/secret reports | Private; maintainer + training operator | Eval scenarios, ShellBench tasks, raw collaborator logs |
| `hamono-petty-v1-models-private` | QLoRA adapters, merged BF16 checkpoints, GGUF exports, merge/quant logs | Private; maintainer + training operator | Public model card claims before release approval |
| `hamono-petty-v1-public` (future, optional) | Only permissively licensed, explicitly released rows and a model/dataset card | Public | Anything from the private buckets without written release |

## Data separation rules

1. **Eval is not train.** `evals/scenarios/` and ShellBench task content never enter `data/processed/` or any HF training bucket. The dataset manifest records `eval_overlap_check.passed=true`.
2. **Raw is not processed.** `data/raw/` and `data/interim/` stay local/gitignored. Only scrubbed, reviewed rows go to `hamono-petty-v1-data-private`.
3. **Evidence is not training data.** Scrubbed collaborator evidence and eval traces go to the evidence bucket; they inform scenario design and filter calibration, not SFT rows.
4. **Models are not datasets.** Checkpoints/GGUF exports go to the model bucket; they never share a repo with logs or SFT rows.
5. **Public release is a separate gate.** The public bucket is created only after the sanitization, license, and explicit-release checks in [`hf-dataset-plan.md`](hf-dataset-plan.md).

## Per-bucket controls

- Private repos only; no public links in PRs or docs.
- `HF_TOKEN` comes from the environment or Colab secrets; never committed or printed.
- Every upload includes a `manifest.json` with git commit, dataset build ID, file hashes, row counts, license, and `secret_scan_clean=true`.
- Access is rechecked before each upload; removing a contributor removes their evidence access.
- Retention: raw/local traces are deleted after the agreed review window; scrubbed evidence follows the contributor's consent terms.
- The evidence bucket is never used as a model-training source without a separate, documented release decision.

## Current state

- No HF bucket has been created.
- No raw logs are committed in the repo. The only committed evidence is the sanitized summary at [`evals/results/2026-12-07-windows-ambiguity.md`](../evals/results/2026-12-07-windows-ambiguity.md).
- The proposed names are placeholders until the owner confirms the Hugging Face account/org and private-repo policy.
