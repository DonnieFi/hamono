# HF access matrix

> **Status:** prep reference for Petty v1. Private assets exist under `donniefi`; no public model or dataset exists. See [`hf-artifact-buckets.md`](hf-artifact-buckets.md) for exact names and setup.

## Visibility and access modes

| Mode | Who can read | Who can write | Metadata exposed | Use for |
|---|---|---|---|---|
| **Private repo/bucket** | Owner and explicitly added members/collaborators | Owner/write members with scoped tokens | Nothing to non-members; URL is denied/404 | Evidence, raw logs, checkpoints, SFT data, pre-release weights |
| **Public repo** | Everyone | Owner/write members | Files and card | Final model/dataset only after release gates |
| **Gated repo (auto/manual)** | Users who request access; authors approve/auto-approve | Owner/write members | Public card and request flow; requester profile data | Early-access public release, not private staging |
| **Private Space** | Space owner/write members | Owner/write members | Space page only to members | Private project/environment page |
| **Private collection** | Collection members | Owner/write members | Collection page only to members | Grouping private datasets/model/Space/bucket |
| **Public collection** | Everyone | Owner/write members | Collection page and item list | Curated public release, deferred |

Private buckets and repos are the default for everything in Petty v1. Gated is a release mode, not a storage mode.

## Organization roles

| Role | Read org repos | Create repos | Modify own repos | Modify all org repos | Manage members/tokens |
|---|---:|---:|---:|---:|---:|
| `no_access` | no | no | no | no | no |
| `read` | yes | no | no | no | no |
| `contributor` | yes | yes | yes (repos they created) | no | no |
| `write` | yes | yes | yes | yes | no |
| `admin` | yes | yes | yes | yes | yes |

Current live state: `donniefi` has user token role `write`; role in `build-small-hackathon` is `read`. Therefore v1 assets are owned by `donniefi`, not the org.

## Token scopes and approval

| Scope | Use | Notes |
|---|---|---|
| Fine-grained, write to exact assets | Setup/upload/verification | Required for `hf_prepare.py --apply` |
| Fine-grained, read to gated base models | Pulling models after accepting terms | Optional; public models need no token |
| Broad account write | **Do not use** for ongoing work | Current broad env token is not the project token |
| Org-scoped fine-grained token | Only if assets move to `build-small-hackathon` | Team/Enterprise orgs may require admin approval; denied/revoked tokens return 403 |

Token rules:

- Create in `https://huggingface.co/settings/tokens`; name `hamono-petty-v1-write`; 90-day expiry.
- Select only `donniefi/hamono-petty-v1-artifacts`, `...evidence-private`, `...data-private`, `...private`.
- Store in the secret store; inject as `HF_TOKEN`; never commit, print, or paste into a PR.
- Verify least privilege with a write probe to the project bucket and a denied write to `donniefi/jobs-artifacts`.
- If the UI cannot select assets before creation, use the narrowest creation scope, create the assets, then immediately re-scope to the four asset IDs.

## License and card metadata

| Artifact | Card metadata | Reason |
|---|---|---|
| Evidence dataset | `license: other`, `license_name: hamono-private-evidence`; `LICENSE` text says private/no-redistribution/contributor-consent | Collaborator evidence is not MIT project code |
| Data dataset | `license: other`, `license_name: hamono-private-data`; per-source licenses in manifest | Mixed private staging; final public license only after audit |
| Model repo | `license: apache-2.0` for the current Petty candidates; note base revision and verify before release | MiniCPM5, Qwen3.5, Gemma 4, Ministral 3 are Apache-2.0; Inkling would add AUP and is not a Petty base |
| Bucket | plain `README.md`; no license claim | Mutable working storage, not a distribution |
| Public model/dataset | final SPDX license, base-model notices, source notices, `license_name`/`LICENSE` for `other` | No overclaiming |

## Open-source now vs later

| Now | Later, only after gates |
|---|---|
| Project code and docs (MIT) | Petty model weights |
| Schemas, manifests, card templates | Any dataset rows derived from collaborator evidence |
| Sanitized Windows ambiguity summary | Raw logs, checkpoints, intermediate artifacts |
| HF storage/access plan | Public model card with measured claims |

Public release gates: zero secret/PII hits, zero eval overlap, license/provenance audit, base license/AUP review, contributor release consent, and measured eval claims.
