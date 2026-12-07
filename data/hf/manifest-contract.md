# HF artifact manifest and checksum contract

Every private HF upload carries a manifest that a fresh machine can validate without the token.

## Required manifest

Schema: [`data/schemas/hf-artifact-manifest.schema.json`](../schemas/hf-artifact-manifest.schema.json)

Required fields:

| Field | Meaning |
|---|---|
| `schema_version` | `1.0` |
| `asset_id` | `donniefi/<lowercase-asset>` |
| `asset_type` | `bucket`, `dataset`, `model`, or `collection` |
| `owner` | `donniefi` |
| `visibility` | `private` |
| `git_commit` | 40-hex repo commit used to build the artifact |
| `created_at` | ISO-8601 timestamp |
| `files[]` | every uploaded file: `path`, `sha256`, `bytes`, `role` |
| `license` | SPDX ID or `other`/`license_name` reference |
| `source_licenses[]` | per-source licenses for data; base license(s) for models |
| `eval_overlap` | exact/near duplicate counts against the frozen eval suite; must be zero/passed |
| `secret_scan` | zero hits, passed, sanitizer version |
| `bucket_prefix` | optional prefix inside the artifact bucket |

## Checksum rules

- Hash every file before upload: `sha256sum <file>`.
- Manifests are snapshots. Buckets are mutable, so a bucket manifest records the exact file set at upload time; re-uploading a changed file requires a new manifest.
- Dataset/model repos are versioned; the manifest records the git commit and every file hash.
- The card and the manifest must agree on `license`, `license_name`, and base/source revisions.
- No manifest may contain a token, credential, raw collaborator session, hostname, IP, or `USER.md`/`MEMORY.md` content.

## Validation

```sh
python3 scripts/validate_hf_manifest.py \
  --manifest data/hf/examples/hf-artifact-manifest.example.json
```

The example is illustrative and points at a real tracked file; it is not an upload manifest.
