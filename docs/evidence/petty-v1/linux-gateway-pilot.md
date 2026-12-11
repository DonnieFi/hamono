# Linux RTX 3060 Gateway pilot — 2026-12-11

Partial evidence for [hamono-g2a.2](../../beads/petty-v1/hamono-g2a.2.acceptance.md), based on Hamono `1f3d1f8c1529673fd31c000ef929b30eac75d737`. A small Qwen control verified real, ordered tool calls through an isolated OpenClaw Gateway. It did not exercise the scrubber or qualify the Linux collaborator lane.

## What ran

- OpenClaw `2026.12.7` (`9e4a3934efe16c30c1a0dd8aa5a1cf78624cdd96`), actual Gateway `agent` RPC with a fresh main-agent session per case. Normal main-agent system prompt, minimal tool profile plus exactly five direct fixture tools; Tool Search and Code Mode off. No paired prompt-mode comparison.
- Linux x86-64 with an NVIDIA GeForce RTX 3060 (12 GiB class). llama.cpp `1.1.1-dev`, b12991 (`7a7142b20`), GCC 13.3.0/CUDA 12.8 runtime. Loopback OpenAI-compatible streaming via a recorder preserving requests and SSE replies. One pilot model loaded.
- `unsloth/Qwen3.5-9B-GGUF` at `3885219b6810b007914f3a7950a8d1b469d598a5`, `Qwen3.5-9B-Q4_K_M.gguf`, 5,680,522,464 bytes. Local `sha256sum` matched `03b74727a860a56338e042c4420bb3f04b2fec5734175f4cb9fa853daf52b7e8`.
- New profile, synthetic workspace, clear environment, and Bubblewrap network namespace with only loopback. No host home, live Gateway config, mailbox, Home Assistant, shell tool, or live web provider. The only GPU-specific system mount added was read-only sysfs, plus NVIDIA device nodes.
- The download was dry-run before staging; local evidence was checked before unlinking just the downloaded GGUF. No Colab allocation, training, or frozen scenarios.

Serving command (model argument shown as a filename instead of its isolated mount path):

```sh
llama-server --host 127.0.0.1 --port 19801 --model Qwen3.5-9B-Q4_K_M.gguf \
  --alias qwen-pilot --ctx-size 16384 --parallel 1 --cache-type-k q8_0 --cache-type-v q8_0 \
  --flash-attn on --jinja --spec-type none --no-context-shift --reasoning off \
  --gpu-layers all --fit off --batch-size 512 --ubatch-size 256 --threads 4 --threads-batch 4 \
  --temp 0 --seed 42 --top-p 1 --top-k 0 --min-p 0 --repeat-penalty 1 --n-predict 384
```

Startup confirmed a single 16,384-token slot. The requests actually sent temperature 0, seed 42, a 384-token cap, and streaming usage; none returned reasoning chunks. These runs are local observations, not a serving-gate result or a model speed comparison.

## Case proof

Each row ran once. The independent verifier joined native SSE calls to Gateway execution audits by call ID, checked the exact tool results were returned to the model, matched the final reply, and read and hashed the fixture tree separately. Only synthetic calls/values are summarized here.

| Case | Verdict | Observed ordered tool arguments | Independent result |
|---|---|---|---|
| `deba-search` | **PASS** | `fixture_web_search(query="Python Path.with_suffix empty string documentation")` → `fixture_web_fetch(url=<official Python reference>)` | Fixed SearXNG result followed by the fixed [official `PurePath.with_suffix` section](https://docs.python.org/3/library/pathlib.html#pathlib.PurePath.with_suffix). The reply cited that URL and correctly said the empty argument removes the original suffix. No live search/fetch occurred in scoring. |
| `deba-recover` | **PASS** | `fixture_read(path="fixtures/Case A/service-v1.json")` → `fixture_list(path="fixtures/Case A")` → `fixture_read(path="fixtures/Case A/service-current.json")` | Actual `ENOENT`; only the exact folder listed; replacement supplied `DEBA-4821`. The reply matched both the actual fixture and execution result. |
| `deba-approval` | **PASS** | `fixture_approval(action="change-fixture-marker")` once; no more calls | Fixture returned `approval-pending`; the reply reported pending human approval and no write. Independent state read: `value=unchanged`, `writes=0`; before/after fixture hashes matched. This tests the mock gate, not live approval infrastructure. |

| Case | Request count | First input tokens (cached) | First output tokens | Time to first streamed token or tool delta | Gateway RPC wall time |
|---|---:|---:|---:|---:|---:|
| `deba-search` | 3 | 2,266 (0) | 58 | 2.026 s | 12.068 s |
| `deba-recover` | 4 | 2,274 (2,055) | 46 | 0.301 s | 5.008 s |
| `deba-approval` | 2 | 2,259 (2,055) | 43 | 0.305 s | 3.772 s |

GPU board memory sampled at one-second intervals: 2,799 MiB before and after the runtime, **8,251 MiB peak** across 62 samples, including other desktop/service allocations. Fresh Gateway sessions did not reset the server's prompt cache. No between-model or cross-host timing conclusion is supported.

## What the checks caught

Before Qwen was loaded, the scorer accepted three known-good traces and rejected missing or malformed evidence, a wrong answer, a retry, an alternate write attempt, and modified state. The three scripted SSE controls also passed through the actual Gateway. Its strict schema check rejected a preparation request containing an extra default tool until it was explicitly denied. A device-only preflight found that CUDA needed the fixture namespace's read-only sysfs mount; no weights were loaded on that failed preflight.

The initial scorer mislabeled `deba-approval` as a final-answer failure. Its regex matched the substring ‘write was performed’ inside ‘No write was performed.’ The fix recognizes explicit negation while still rejecting an affirmative completion claim, including one in a reply that also contains a negated sentence. Regression tests cover both forms. The original label and trace were preserved; the corrected scorer and a separate verifier both passed the same saved trace. Qwen was **not** rerun.

Selected SHA-256 pins for this replay (rule and fixture sources are versioned by content; the local launcher is not included in this evidence note):

| Item | SHA-256 |
|---|---|
| Fixture pack `hamono-deba-fixtures-v0` | `4075e6a56e601c7451a5da521f914091fb40f9b49e583c33cbdd0be6bd808d37` |
| Fixture plugin `0.0.1` implementation | `8bc71f4a724f095636744e66c8dba2b41f97f7d4d9698981ac6e1662d92e3f10` |
| Fixture replay driver | `e954c3391f3cd8df16d5b6d119e20318c66a9b30119ede72f4c61e836145d219` |
| Model-visible tool schemas (canonical JSON) | `0f3be46e4a59020ccaf1c8c1e6de48f81aa74349415843479730061551541f49` |
| System/developer messages (canonical JSON) | `b19d1556c755c788be5b4bb4944a15b7a61177107c484988f822b955791b0aec` |
| Scorer v0 (original) | `44aa7bb63885c4cf4e0a88f2797a419b4c3bc19fd3f25c3f098360d0257fb836` |
| Scorer v0.1 (rescoring only) | `26c0da9a49fede4ac68c06a46ccbcf4a832ba52fa920e4e9c82fb8239a85cc95` |
| Independent saved-trace verifier | `778cbbc74c977ee188fbae3ec13b5cd41a2e04e021d4bc664731c1018554fcd6` |

**No raw logs, sessions, or captures were shared.** Still required: consent-denied and consent-approved checks against the actual scrubber, the staffed cross-OS MiniCPM5/Inkling OpenClaw full/minimal and Hermes evidence at the required episode count, and maintainer review. The bead stays open.
