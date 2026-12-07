# HF artifact buckets (private staging) — proposal

> **Status: proposal, 2026-12-07. No Hugging Face bucket, dataset, model, or collection has been created.**
> This document is the reviewable setup plan for Petty v1 storage. It does not change the deferred public-release decision in [`hf-dataset-plan.md`](hf-dataset-plan.md). Access rules: [`hf-access-matrix.md`](hf-access-matrix.md). Cards: [`data/hf/cards/`](../data/hf/cards/README.md). Manifest contract: [`data/hf/manifest-contract.md`](../data/hf/manifest-contract.md). Prep script: [`scripts/hf_prepare.py`](../scripts/hf_prepare.py).

## 1. Live HF audit (2026-12-07)

Commands used:

```sh
hf auth whoami
hf auth list
hf buckets list
hf repos list
curl -sS -H "Authorization: Bearer $HF_TOKEN" https://huggingface.co/api/whoami-v2
```

Results:

| Check | Result |
|---|---|
| Authenticated user | `donniefi` |
| Organizations visible | `build-small-hackathon` |
| Role in `build-small-hackathon` | **read** — cannot create or write org repos/buckets |
| Current `HF_TOKEN` role | **write** (broad token; not fine-grained) |
| Stored CLI tokens | none; `HF_TOKEN` is supplied by the environment |
| Existing buckets (`donniefi`) | `donniefi/jobs-artifacts` — private, 18 files, 113,933 bytes, created 2026-10-23 |
| Existing Hamono repos | **none** |
| Org buckets/repos | visible, but read-only with the current membership; not usable for creation |

The token value was never printed. The role and org permission checks are the only auth facts used here.

## 2. Ownership decision

**Owner: `donniefi` (personal namespace) for v1.**

- The current token can write in `donniefi` but only read in `build-small-hackathon`.
- Org ownership would need an org admin to raise the account to at least `write` (or `contributor` for scoped repos) and, for Team/Enterprise token policies, approve a fine-grained token. That is unnecessary for private v1 staging.
- If the project later needs shared org access, HF supports moving repos/buckets; treat that as a deliberate migration, not an implicit part of v1.
- Do **not** reuse `donniefi/jobs-artifacts`: it is Jobs scratch, not project evidence. Do **not** mix Hamono artifacts into `build-small-hackathon/jobs-artifacts`.

## 3. Exact asset names, visibility, ownership

| Asset | Type | Exact name | Visibility | Owner | URL |
|---|---|---|---|---|---|
| Artifact bucket | bucket | `donniefi/hamono-petty-v1-artifacts` | private | `donniefi` | `https://huggingface.co/buckets/donniefi/hamono-petty-v1-artifacts` |
| Evidence repo | dataset | `donniefi/hamono-petty-v1-evidence-private` | private | `donniefi` | `https://huggingface.co/datasets/donniefi/hamono-petty-v1-evidence-private` |
| Data repo | dataset | `donniefi/hamono-petty-v1-data-private` | private | `donniefi` | `https://huggingface.co/datasets/donniefi/hamono-petty-v1-data-private` |
| Model repo | model | `donniefi/hamono-petty-v1-private` | private | `donniefi` | `https://huggingface.co/donniefi/hamono-petty-v1-private` |
| Collection | collection | title `Hamono Petty v1 project`; expected slug `donniefi/hamono-petty-v1-project` (HF may append a suffix) | private | `donniefi` | returned by `hf collections create` |

Future public assets, created only after the release gates pass:

| Asset | Exact name | Visibility | Owner |
|---|---|---|---|
| Public model | `donniefi/hamono-petty-v1` | public or gated (manual) | `donniefi` |
| Public dataset | `donniefi/hamono-petty-v1-data` | public or gated (manual) | `donniefi` |

The `-private` suffixes stay private even after a public release; they are the audit trail, not the release artifact.

## 4. What goes where

| Asset | Allowed contents | Never contains |
|---|---|---|
| `hamono-petty-v1-artifacts` bucket | mutable run logs, eval raw traces, Colab checkpoints, intermediate JSONL/Parquet, scratch exports, queue/status files | credentials, raw collaborator sessions, `USER.md`/`MEMORY.md`, real hostnames/IPs, public-release artifacts |
| `hamono-petty-v1-evidence-private` dataset | versioned sanitized evidence reports, run manifests, field summaries, hashes, methodology notes | raw logs, secrets, private chat, unscrubbed traces |
| `hamono-petty-v1-data-private` dataset | `sft_train.jsonl`, `sft_val.jsonl`, `imatrix_calibration.jsonl`, `reap_calibration.jsonl`, build manifest, overlap/secret reports | eval scenarios, ShellBench task content, raw collaborator logs |
| `hamono-petty-v1-private` model | QLoRA adapters, merged BF16, GGUF exports, merge/quant logs, model card draft | datasets, evidence logs, public claims before release review |
| Collection | links to the two private datasets, the private model, and the artifact bucket | public links or a public claim |

Bucket layout:

```text
hamono-petty-v1-artifacts/
  logs/                 # per-run logs, stdout/stderr, sampler logs
  eval-raw/             # gitignored raw traces from eval runners
  checkpoints/          # Colab/L4/A100 checkpoints, resumable state
  intermediate/         # pre-filter JSONL/Parquet, joins, dedup shards
  field-runs/           # sanitized field-run artifacts; no raw sessions
  manifests/            # small checksum/index files for quick inspection
```

Bucket files are mutable and non-versioned. Anything that must be auditable goes into a dataset/model repo, not only the bucket.

## 5. Token plan

Do not use the broad `orion` token for ongoing project work.

Create one **fine-grained write token** in the HF UI:

1. Open `https://huggingface.co/settings/tokens`.
2. **New token** → name `hamono-petty-v1-write` → **Fine-grained**.
3. Grant write access only to the four assets above; grant read access to any gated base model you need to pull (for example Inkling 2 Mini if its terms require accepting access).
4. Set a short expiry (90 days or less), store it in the password manager/secret store, and set it only as `HF_TOKEN` for the setup/upload shell. Do not commit it, paste it into a PR, or print it.
5. After creation, verify least privilege with a write probe to `hamono-petty-v1-artifacts` and a denied write probe to an unrelated asset such as `donniefi/jobs-artifacts`. Record the result, not the token.

If the assets do not exist yet, the fine-grained UI may only allow repository-wide or account-wide selection until they do. In that case create the assets with the narrowest available scope, then immediately re-scope the token to the four explicit asset IDs. Do not leave an account-wide write token active.

Org-owned assets would require a `build-small-hackathon` admin to raise the membership above `read` and, on Team/Enterprise plans, approve the org-scoped fine-grained token. That is deferred.

## 6. Access model: private vs public vs gated

| Mode | Who can read | What is exposed | Use for |
|---|---|---|---|
| Private | Owner and explicitly added org members/collaborators | Nothing to non-members; URL returns 404/401 | Evidence, raw logs, checkpoints, SFT data, pre-release weights |
| Public | Everyone | Files and card metadata | Final model/dataset only after release gates |
| Gated (auto/manual) | Users who request access; authors approve or auto-approve | Public repo page and card, plus request flow and user info | Early-access model/dataset release; not a substitute for private staging |

Key points from the Hub docs:

- Private repos disappear from search and return `404 - Repo not found` to other users.
- Gated access is granted to individual users, not organizations; automatic approval shares the requester's profile data with the authors, while manual approval lets the author review requests.
- Buckets support private/public visibility, are mutable/non-versioned, and are intended for logs, checkpoints, and intermediate artifacts. Repos are Git-based and versioned; use them for data and weights.
- Organization roles are `no_access`, `read`, `contributor`, `write`, `admin`. `read` can view, `contributor` can write repos it created, `write` can modify all org repos, `admin` also manages members/tokens.
- On Team/Enterprise orgs, fine-grained tokens may require admin approval and can be denied or revoked; an org admin's own fine-grained token is auto-approved.

## 7. License and card metadata

| Asset | Card/license metadata | Rationale |
|---|---|---|
| Bucket | plain `README.md` only; no license metadata | Not a distribution artifact; private mutable storage |
| Evidence dataset | `license: other`, `license_name: hamono-private-evidence`; include a `LICENSE` file saying private, no redistribution, contributor consent required | Collaborator evidence is not MIT-licensed project code |
| Data dataset | per-source licenses in the manifest; card uses `license: other` if mixed/private, or the compatible SPDX IDs once a public subset is cleared | Private staging can be mixed, but every source and filter is recorded |
| Model repo | base-model license(s): MiniCPM5/Petty base Apache-2.0; Qwen/Gemma/Ministral candidates Apache-2.0; Inkling Apache-2.0 + Model AUP if used | Adapter/merged weights inherit base terms |
| Future public model/dataset | explicit SPDX license, base-model notices, dataset source notices, `license_name`/`LICENSE` text for `other` | Public cards must not overclaim rights |

The project code and docs remain MIT (`LICENSE`). Model weights and datasets retain their own terms; the MIT license does not relicense them.

## 8. Public release gates (deferred)

Do not create public model/dataset repos or flip visibility until all of these pass:

1. Secret/PII scan returns zero hits, with human spot-check.
2. Exact and near-duplicate eval-overlap check returns zero.
3. License/provenance audit confirms only Apache-2.0, MIT, or CC-BY-4.0 with attribution; no NC/ND/SA/unclear terms.
4. Base-model licenses/AUPs permit redistribution of the merged/quantized artifact; model card names the base revision.
5. Contributor consent explicitly covers the public release, if any collaborator-derived rows are included.
6. Evaluation claims are measured, not projected; cards separate measured results from planned work.

Open-source now: project code, docs, schemas, the optional dataset card template, and the sanitized Windows ambiguity summary. Keep private: raw logs, collaborator evidence, SFT data, checkpoints, and weights.

## 9. Creation and proof plan (not executed)

After approval, run with the fine-grained token only:

```sh
# 1. Create private assets
hf buckets create donniefi/hamono-petty-v1-artifacts --private
hf repos create donniefi/hamono-petty-v1-evidence-private --type dataset --private
hf repos create donniefi/hamono-petty-v1-data-private --type dataset --private
hf repos create donniefi/hamono-petty-v1-private --type model --private
hf collections create "Hamono Petty v1 project" --namespace donniefi --private \
  --description "Private Petty v1 evidence, data, and model artifacts"

# 2. Verify the assets
hf buckets info donniefi/hamono-petty-v1-artifacts
hf repos list --namespace donniefi
hf collections info <slug-from-create>

# 3. Group the assets (collection slug may need to be read from create output)
hf collections add-item <slug-from-create> donniefi/hamono-petty-v1-artifacts bucket
hf collections add-item <slug-from-create> donniefi/hamono-petty-v1-evidence-private dataset
hf collections add-item <slug-from-create> donniefi/hamono-petty-v1-data-private dataset
hf collections add-item <slug-from-create> donniefi/hamono-petty-v1-private model

# 4. SHA-256 round-trip through the bucket
printf '{"project":"hamono-petty-v1","check":"roundtrip"}\n' > /mnt/adata/tmp/hf-roundtrip.json
sha256sum /mnt/adata/tmp/hf-roundtrip.json
hf buckets cp /mnt/adata/tmp/hf-roundtrip.json hf://buckets/donniefi/hamono-petty-v1-artifacts/manifests/hf-roundtrip.json
hf buckets cp hf://buckets/donniefi/hamono-petty-v1-artifacts/manifests/hf-roundtrip.json /mnt/adata/tmp/hf-roundtrip.downloaded.json
sha256sum /mnt/adata/tmp/hf-roundtrip.downloaded.json
cmp /mnt/adata/tmp/hf-roundtrip.json /mnt/adata/tmp/hf-roundtrip.downloaded.json

# 5. Non-member/private check (unauthenticated; a second HF account is better)
curl -s -o /dev/null -w '%{http_code}\n' https://huggingface.co/buckets/donniefi/hamono-petty-v1-artifacts
curl -s -o /dev/null -w '%{http_code}\n' https://huggingface.co/datasets/donniefi/hamono-petty-v1-evidence-private
```

Expected proof: `hf buckets info` returns `"private": true`; `hf repos list` shows the three repos with `private` visibility; the two SHA-256 lines match; the unauthenticated requests return `401` or `404` (not `200`). A true non-member check requires a second HF account/token; unauthenticated access is the minimum proxy.

## 10. Open decisions

1. Approve `donniefi` ownership or ask a `build-small-hackathon` admin to grant write and approve an org token.
2. Approve the exact names above.
3. Confirm the 90-day fine-grained token and the four-asset scope.
4. Confirm that public model/dataset release stays deferred.
