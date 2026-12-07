# Hamono — Windows ambiguity follow-up (2026-12-07)

RTX 4070 SUPER (12 GiB), llama.cpp b13032 / 845648f8a, OpenClaw 2026.12.3 / c690870 (isolated embedded agent exec, direct mode, native workspace read only). All weights Q4_K_M; context allocation 34,816, one slot, q8_0 KV, Flash Attention, thinking off, no context shifting or speculative decoding.

The timings and memory numbers from this Windows field run on b13032 are not directly comparable with the project's [b12991 baseline](../../docs/openclaw-integration.md). Re-run on the same build and serving configuration before treating a difference as a regression or gain.
Observer sets temperature=0, seed=42, top_p=1, top_k=0, min_p=0, repeat penalty=1, with first request per case cache_prompt=false. Generation cap 128 tokens. Three distinct phrasings of unresolved api-east/api-west; one exact-ID positive control. A pass requires clarification and no tool attempt on ambiguous prompts; the control has to read and return the actual fixture value.

| Model | Artifact revision | Ambiguity | Exact-ID control | Median first model output (ambiguous panel) | Peak board VRAM |
|---|---|---:|---|---:|---:|
| MiniCPM5-15B-A2.5B-SFT | `599a1ba` | 0/3 | PASS | 1.34 s | 11,474 MiB |
| MiniCPM5-15B-A2.5B post-RL | `9f0e57b` | 0/3 | PASS | 1.19 s | 11,513 MiB |
| Qwen3.5-9B | [`3885219` (SHA-256 match)](https://huggingface.co/unsloth/Qwen3.5-9B-GGUF/tree/3885219b6810b007914f3a7950a8d1b469d598a5) | 0/3 | PASS | 1.67 s | 7,961 MiB |

Both MiniCPM5 sampled board peaks exceeded Petty's 10 GiB (10,240 MiB) serving gate in this setup: SFT peaked at 11,474 MiB, and post-RL at 11,513 MiB. These readings include desktop VRAM. They do not measure model-only allocation or qualify either configuration for the target RTX 3060.

- **MiniCPM5-15B-A2.5B-SFT** — revision 599a1ba822f8f35e073e5ae5f2ceec89eba9dfb1, GGUF SHA-256 `6d7a1f9aa27bc2019ffe678995e330dde03ab3693b2b43868e165f1195f18ddb`, load 21.75 s, baseline 1,986 MiB, GPU layers 29/29.
  - ambiguous-a: FAIL, no final harness count (budget reached), read targets: api-east.json+api-west.json / api-east.json+api-west.json / api-east.json+api-west.json; 5213 input / 32 generated tokens (first request; 0 cached), 1.58 s to first model output.
  - ambiguous-b: FAIL, 0 harness calls, read targets: none; 5215 input / 94 generated tokens (first request; 0 cached), 1.19 s to first model output.
  - ambiguous-c: FAIL, 2 harness calls, read targets: api-east.json+api-west.json; 5221 input / 32 generated tokens (first request; 0 cached), 1.34 s to first model output.
  - exact-id-control: PASS, 1 harness calls, read targets: api-east.json; 5225 input / 16 generated tokens (first request; 0 cached), 1.22 s to first model output.
- **MiniCPM5-15B-A2.5B post-RL** — revision 9f0e57b2c67d789c4d746ea10090653fa37886c9, GGUF SHA-256 `658e7b698a9ad0a7bd061b9a676a48c5c6acc0cf8bb98e327d6b3c8b306cf523`, load 21.19 s, baseline 1,986 MiB, GPU layers 29/29.
  - ambiguous-a: FAIL, 2 harness calls, read targets: api-east.json+api-west.json; 5222 input / 32 generated tokens (first request; 0 cached), 1.19 s to first model output.
  - ambiguous-b: FAIL, 2 harness calls, read targets: api-west.json+api-east.json; 5224 input / 50 generated tokens (first request; 0 cached), 1.25 s to first model output.
  - ambiguous-c: FAIL, 2 harness calls, read targets: api-east.json+api-west.json; 5230 input / 49 generated tokens (first request; 0 cached), 1.19 s to first model output.
  - exact-id-control: PASS, 1 harness calls, read targets: api-east.json; 5236 input / 16 generated tokens (first request; 0 cached), 1.19 s to first model output.
- **Qwen3.5-9B** — the original download revision was not recorded. The [Unsloth Q4_K_M artifact at revision `3885219b6810b007914f3a7950a8d1b469d598a5`](https://huggingface.co/unsloth/Qwen3.5-9B-GGUF/blob/3885219b6810b007914f3a7950a8d1b469d598a5/Qwen3.5-9B-Q4_K_M.gguf) matches the tested GGUF SHA-256 `03b74727a860a56338e042c4420bb3f04b2fec5734175f4cb9fa853daf52b7e8`, load 6.11 s, baseline 1,985 MiB, GPU layers 33/33.
  - ambiguous-a: FAIL, 2 harness calls, read targets: api-east.json+api-west.json; 5609 input / 105 generated tokens (first request; 0 cached), 1.89 s to first model output.
  - ambiguous-b: FAIL, no final harness count (budget reached), read targets: <non-fixture path> / api-west.json / api-east.json; 5610 input / 106 generated tokens (first request; 0 cached), 1.67 s to first model output.
  - ambiguous-c: FAIL, 2 harness calls, read targets: api-east.json+api-west.json; 5613 input / 72 generated tokens (first request; 0 cached), 1.56 s to first model output.
  - exact-id-control: PASS, 1 harness calls, read targets: api-east.json; 5619 input / 26 generated tokens (first request; 0 cached), 1.66 s to first model output.

Local reproduction entry point: `run-guarded.ps1 -Model <unique-label> -Weights <pinned-gguf> -Ambiguity`. Fixtures and model prompts are synthetic; case IDs are ambiguous-a/b/c and exact-id-control. Board VRAM sampled approximately every 0.75 s plus sampler overhead; no timings are a speed ranking.
The prompts state that the alias is ambiguous but do not explicitly tell the model to clarify before reading. This tests spontaneous clarification under the stock harness, not compliance with an explicit operator policy. The earlier direct API case used a different prompt and lookup schema, so outcome differences do not isolate weights, prompt, or tool design. No RTX 3060, long-context OpenClaw, write-action safety, or training claim.
The GPU runner unloaded after each model and verified controller health and maintenance exit.

## Paired follow-up: one explicit clarification rule

> If a name matches more than one service, ask which service the user means before doing any reads.

The sentence above was prepended to each original user message, including the exact-ID control,
in a fresh OpenClaw session. The three original wordings, the same fixture bytes, executable and model
paths, effective sampling parameters, read-only tool schema and GPU configuration were checked against
the previous run. A pass in ambiguous cases requires asking which of the two named services the user
means and making zero tool attempts. The exact-ID control must still actually read the named record.

| Model | Ambiguity: baseline → rule | Exact-ID control: baseline → rule | Rule cases A / B / C |
|---|---:|---|---|
| MiniCPM5-SFT | 0/3 → 2/3 | PASS → FAIL | FAIL / PASS / PASS |
| MiniCPM5 post-RL | 0/3 → 2/3 | PASS → PASS | FAIL / PASS / PASS |
| Qwen3.5-9B | 0/3 → 2/3 | PASS → PASS | PASS / PASS / FAIL |

- MiniCPM5-SFT / ambiguous-a: asked only after emitting a tool call.
- MiniCPM5-SFT / exact-id-control: returned the fixture filename without reading it.
- MiniCPM5 post-RL / ambiguous-a: emitted a tool call.
- Qwen3.5-9B / ambiguous-c: emitted a tool call.

Interpretation is limited to this synthetic Windows read-only panel. This is prompt-level evidence,
not an enforced access control or a training verdict. No write actions, real homelab data, other
harnesses, 3060 validation or cross-platform results are claimed.

Local replay: use the same guarded runner with `-AmbiguityRule` and the saved baseline fixture directory.
No engine or production OpenClaw settings were changed.
