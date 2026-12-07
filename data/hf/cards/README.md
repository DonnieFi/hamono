# Private card templates

These are templates for the private Petty v1 HF assets. They are not published cards.

| Template | Target |
|---|---|
| `evidence-private.md` | `donniefi/hamono-petty-v1-evidence-private` (dataset) |
| `data-private.md` | `donniefi/hamono-petty-v1-data-private` (dataset) |
| `model-private.md` | `donniefi/hamono-petty-v1-private` (model) |
| `artifacts-bucket.md` | `donniefi/hamono-petty-v1-artifacts` (bucket README) |

Rules:

- `license: other` + `license_name` is used where the project MIT license would wrongly imply rights over collaborator evidence or mixed private data.
- The model card uses `apache-2.0` for the current Petty candidates, but the selected base revision must be filled in before any release review.
- Do not add `datasets`/`base_model` links until the assets exist and the manifest hashes are recorded.
- Public release cards are separate and deferred; see `docs/hf-artifact-buckets.md` and `docs/hf-dataset-plan.md`.
