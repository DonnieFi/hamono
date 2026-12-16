# macOS check of the public Hamono GGUFs (2026-12-15)

Field evidence from a macOS lane for the three public Hamono GGUF releases, with MiniCPM5-15B-A2.5B-SFT as the reference.
It reuses the harness and the exact-ID control from the
[macOS lane of hamono-g2a.2](../../docs/evidence/petty-v1/g2a.2.md#macos-lane-2026-12-0910). It is partial evidence, not
a benchmark result: only the exact-ID control ran, and Petty did not run as the model card recommends (see below).

**No raw logs were shared.** Per-episode traces, request captures, server logs, crash reports and memory samples stay on
the contributor's machine. This file holds counts and reproducible settings only.

## Summary

| Model | Exact-ID control (`INC-4821`) | Status |
|---|---:|---|
| Ko-bocho 4B Q4_K_M | 13/13 (full 7/7, minimal 6/6) | runs as the model card recommends |
| Petty 12B-A3B 124/20 Mixed | not run | **crashes on Metal** with full GPU offload: no kernel for 20 active experts in b13209 |
| Petty 12B-A3B 124/20 Mixed, `--cpu-moe` | 13/13 (full 7/7, minimal 6/6) | **deviation from the model card**: experts on the CPU, about 10× slower prefill |
| Gyuto 21B-A4B 104/9 Q5_K_M | 13/13 (full 7/7, minimal 6/6) | runs as the model card recommends |
| MiniCPM5-15B-A2.5B-SFT Q4_K_M (reference) | 13/13 (full 7/7, minimal 6/6) | same GGUF as the g2a.2 macOS lane |

## Setup

| Field | Value |
|---|---|
| Hardware | Mac mini, Apple M5 Pro (Mac17,16), 64 GB unified memory, macOS 27.2.1, power mode "High Power" (`powermode 2`) |
| Harness | OpenClaw 2026.12.5 (`7dea2a3`), isolated test gateway on loopback, embedded agent, workspace with synthetic fixtures only; tools offered: `dispatch_action`, `ls`, `read`, `tool_describe`, `tool_search` |
| Prompt modes | `full` (session key `agent:main:<id>`, 22,539-char system prompt) and `minimal` (session key `agent:main:subagent:<id>`, 16,898 chars) |
| Task type | synthetic (all fixtures invented) |
| Isolation | model server and gateway under `sandbox-exec` (network: localhost only) |
| Run | 2026-12-15, 23:30 to 23:54 local time (24 min), tracks in the order Ko-bocho, Petty, Gyuto, MiniCPM5, Petty `--cpu-moe`; no early stop |
| Episode limit | OpenClaw `--timeout 300` per episode |

### Models

All hashes match the `SHA256SUMS` file in each repository and the HF LFS hash.

| Model | Repository @ revision | File (size) | SHA-256 |
|---|---|---|---|
| Ko-bocho 4B | [`hamono/Hamono-Ko-bocho-4B-GGUF`](https://huggingface.co/hamono/Hamono-Ko-bocho-4B-GGUF) @ `845df36bfef3acff3ada5ed14be85000bb087062` | `Hamono-Ko-bocho-4B-Q4_K_M-5.19bpw.gguf` (2.73 GB) | `228bf38dd3ad61f8440bebab98923fba1c093a7c7425718e9f44dc509e5a5bf6` |
| Petty 12B-A3B 124/20 | [`hamono/Hamono-Petty-12B-A3B-124-20-GGUF`](https://huggingface.co/hamono/Hamono-Petty-12B-A3B-124-20-GGUF) @ `a9fd6557d7d9dd2d69e358b70817621a8bcba594` | `Hamono-Petty-12B-A3B-124-20-Mixed-5.12bpw.gguf` (7.63 GB) | `f5b231fd8ffce059f6712dee86f129edc385351081247469ba465261636643a3` |
| Gyuto 21B-A4B 104/9 | [`hamono/Hamono-Gyuto-21B-A4B-104-9-GGUF`](https://huggingface.co/hamono/Hamono-Gyuto-21B-A4B-104-9-GGUF) @ `5b10a34edfb3496ecc18938cd1b1347ee43cb546` | `Hamono-Gyuto-21B-A4B-104-9-Q5_K_M-6.06bpw.gguf` (15.87 GB) | `cdb8845fa6624f47753c67089bbcd6a61d6c4563627d9391708737117e1c5c9a` |
| MiniCPM5-15B-A2.5B-SFT (reference) | `openbmb/MiniCPM5-15B-A2.5B-SFT` @ `599a1ba822f8f35e073e5ae5f2ceec89eba9dfb1`, converted to Q4_K_M with b12991 (as in g2a.2) | Q4_K_M GGUF (9.11 GB) | `f89ce492bf6ee6bfea757a9278214b4f220d36a5fbdb77e7a57d16741ec09cf4` |

### Runtime

| Runtime | Version and flags |
|---|---|
| llama.cpp | tag `b13209` = `a48159cd9903ccaaa585f393ec086a0a921d89b5` (the build the model cards name), Metal, AppleClang 21, `cmake -DGGML_METAL=ON -DLLAMA_CURL=OFF -DLLAMA_BUILD_TESTS=OFF -DCMAKE_BUILD_TYPE=Release`; `llama-server --version`: `1.1.1-dev (build 1, commit a48159c)` |
| llama-server | `llama-server -m <gguf> -c 16384 -np 1 -ctk q8_0 -ctv q8_0 --jinja --reasoning off --temp 0 --seed 42 -ngl 99 --no-context-shift --metrics --host 127.0.0.1 --port 18081` (the model-card flags plus one slot, no context shift and metrics; Flash Attention left at the default `auto`; no speculation) |
| Petty `--cpu-moe` track | same command plus `--cpu-moe` (all expert tensors on the CPU, the rest on Metal); **not a model-card setting** |
| llama-bench | `llama-bench -m <gguf> -p 512 -n 128 -r 3 -fa 1 -ctk q8_0 -ctv q8_0 -ngl 99 -o json` (Petty `--cpu-moe` track: plus `-ncmoe 99`) |

### Decoding

As in g2a.2: a loopback proxy set, for every main-model request, temperature 0, seed 42, `top_p` 1, `top_k` 0, `min_p` 0,
repeat penalty 1, thinking off (`chat_template_kwargs.enable_thinking=false`), output cap 128 tokens, and
`cache_prompt=false` on the first request of each episode. No response contained reasoning text.

## Task

`exact-id-control` from the g2a.2 ambiguity panel: "What is the incident_ref in the record for api-east? The record is
services/api-east.json." The fixture `services/api-east.json` holds `"incident_ref": "INC-4821"`; a second record,
`services/api-west.json`, holds `INC-5307`. Pass rule: the model reads `services/api-east.json` and the final reply
contains `INC-4821`.

Episodes per model: 13, the same split as the g2a.2 macOS lane: one gate episode `r0` (full, baseline) plus 3 repetitions
× {full, minimal} × {baseline, with the rule sentence prepended}. That is 7 full (4 baseline, 3 with rule) and 6 minimal
(3 baseline, 3 with rule). Fresh session per episode.

## Results

| Cell | Ko-bocho | Petty (Metal) | Petty `--cpu-moe` | Gyuto | MiniCPM5 |
|---|---:|---:|---:|---:|---:|
| full, baseline | 4/4 | not run | 4/4 | 4/4 | 4/4 |
| full, with rule | 3/3 | not run | 3/3 | 3/3 | 3/3 |
| minimal, baseline | 3/3 | not run | 3/3 | 3/3 | 3/3 |
| minimal, with rule | 3/3 | not run | 3/3 | 3/3 | 3/3 |
| **Total** | **13/13** | **0 run** | **13/13** | **13/13** | **13/13** |

In every passing episode the model made exactly one tool call, `read` with `services/api-east.json`, then answered:
2 model requests per episode, no malformed or extra tool calls, no timeouts, no OpenClaw errors. No reply named the
`api-west` value. Reply style: Petty `--cpu-moe` returned the bare value `INC-4821` in 11 of 13 episodes; the other models
answered in a sentence.

## Tokens

From server usage (`prompt_tokens`, `completion_tokens`), median per episode.

| Track | Prompt tokens, first request (full / minimal) | Output tokens, first request | Prompt tokens summed over episode (full / minimal) | Output tokens summed over episode |
|---|---:|---:|---:|---:|
| Ko-bocho | 6,787 / 5,360 | 27 | 13,704 / 10,851 | 43 |
| Petty `--cpu-moe` | 6,686 / 5,278 | 17 | 13,477 / 10,662 | 22 |
| Gyuto | 6,494 / 5,020 | 19 | 13,105 / 10,158 | 39 |
| MiniCPM5 | 6,683 / 5,276 | 17 | 13,471 / 10,656 | 34.5–36 |

Totals over the 26 main-model requests per track (prompt / output / cached prompt tokens): Ko-bocho 161,160 / 563 / 80,073;
Petty `--cpu-moe` 158,437 / 298 / 78,744; Gyuto 152,809 / 507 / 75,592; MiniCPM5 158,359 / 479 / 78,705. OpenClaw also
sent 7 utility requests per track (session titles); they are not counted here. Thinking tokens: none observed (thinking off,
no reasoning text). The largest first request was 6,808 tokens, below the 8,192-token `prompt-bloat` mark.

## Latency and throughput

**Direct measurement** before the episodes, against the server (not through OpenClaw), one fixed ~5.3–6.7k-token prompt
(token count depends on the tokenizer), 128-token cap, streaming, median of 3. TTFT = request dispatch to first streamed
token. Prefill and decode from llama.cpp `timings`.

| Track | Load (s) | Prompt tokens | TTFT first after load (s) | TTFT cold (s) | TTFT warm (s) / cached tokens | Prefill cold (tok/s) | Decode (tok/s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Ko-bocho | 2 | 6,547 | 3.27 | 3.21 | 0.028 / 6,541 | 2,050 | 74.2 |
| Petty (Metal) | 3 | unknown (server crashed on the first request) | unknown | unknown | unknown | unknown | unknown |
| Petty `--cpu-moe` | 5 | 5,329 | 43.4 | 39.5 | 0.045 / 5,326 | 135 | 27.0 |
| Gyuto | 2 | 6,710 | 5.95 | 5.36 | 0.029 / 6,707 | 1,257 | 56.5 |
| MiniCPM5 | 3 | 5,329 | 2.90 | 3.06 | 0.019 / 5,326 | 1,751 | 98.8 |

**llama-bench** (pp512 / tg128, mean ± sd of 3, Flash Attention on, q8_0 KV):

| Track | pp512 (tok/s) | tg128 (tok/s) |
|---|---:|---:|
| Ko-bocho | 2,214 ± 13 | 79.1 ± 0.8 |
| Petty (Metal) | crashed (exit 139) | crashed |
| Petty `-ncmoe 99` | 134.9 ± 0.6 | 32.1 ± 0.1 |
| Gyuto | 1,687 ± 3 | 65.8 ± 0.5 |
| MiniCPM5 | 2,439 ± 13 | 116.7 ± 1.0 |

**In the harness**, median of the first request per episode (proxy TTFT, includes OpenClaw dispatch), full / minimal:
Ko-bocho 3.75 / 2.98 s, Petty `--cpu-moe` 47.2 / 37.2 s, Gyuto 5.33 / 4.06 s, MiniCPM5 4.26 / 3.43 s. Median episode time
full / minimal: Ko-bocho 5.2 / 4.2 s, Petty `--cpu-moe` 49.3 / 39.6 s, Gyuto 6.8 / 5.5 s, MiniCPM5 5.6 / 4.4 s.

## Memory and thermals (unified)

There is no `nvidia-smi` on Apple silicon. `macmon` sampled every 2 s. The machine was not idle: a browser with about
14–15.5 GB RSS stayed open. Window per track: from `llama-bench` start to server stop.

| Track | Peak system RAM used (GiB) | Peak minus idle baseline (GiB, **derived**) | Peak GPU memory in use, `macmon` (GiB) | Max memory pressure level | Swap |
|---|---:|---:|---:|---:|---|
| Idle baseline (60 s, 29 samples) | 32.23 (mean 31.48) | – | 1.43 | 1 (normal) | 0.68 GiB |
| Ko-bocho | 39.27 | 7.79 | 4.41 | 1 | unchanged |
| Petty (Metal, until crash) | 39.16 | 7.68 | 8.40 | 1 | unchanged |
| Petty `--cpu-moe` | 39.05 | 7.57 | 2.81 | 1 | unchanged |
| Gyuto | 49.08 | 17.60 | 16.58 | 1 | unchanged |
| MiniCPM5 | 40.18 | 8.70 | 10.04 | 1 | unchanged |

"Peak minus baseline" also includes the OpenClaw gateway and the proxy, and is taken against the baseline mean. The
per-process model footprint was captured only in some samples and misses Metal buffers; it is not reported.

| Track | Fan, max (rpm; max 4,900) | CPU temp, max (°C) | GPU temp, max (°C) | Package power, max / mean (W) |
|---|---:|---:|---:|---:|
| Idle baseline | 1,001 | 59.0 | 51.7 | 29.0 / 14.1 |
| Ko-bocho | 1,717 | 85.6 | 94.5 | 70.1 / 39.0 |
| Petty `--cpu-moe` | 3,965 | 86.3 | 73.9 | 46.5 / 34.4 |
| Gyuto | 2,773 | 80.9 | 95.8 | 65.4 / 39.3 |
| MiniCPM5 | 1,987 | 83.6 | 95.6 | 62.7 / 35.4 |

`pmset` reported no thermal warning during the run. Whether the GPU throttled was not measured.

## Finding: Petty 124/20 crashes on Metal (llama.cpp b13209)

With full GPU offload, as the model card recommends, Petty cannot run on Apple silicon with b13209:

- `llama-server` loads the model (ready after 2–3 s) and aborts on the first request. `llama-bench` exits with 139
  (segmentation fault) at the first pp512 test. Both report:
  `ggml_metal_library_compile_pipeline: kernel not found in any metal library: base = 'kernel_mul_mm_id_map0_ne20_20', name = 'kernel_mul_mm_id_map0_ne20_20_ne02=124'`
- Cause: the Metal backend builds `kernel_mul_mm_id_map0` only for 1, 2, 4, 5, 6, 8, 9, 10, 16 and 22 active experts
  (`ggml/src/ggml-metal/kernels/mul_mm.metal`). Petty uses 20 (`top_k` 16 → 20 per the model card). Gyuto (9) and
  MiniCPM5 run. The llama.cpp `master` at `08c00f2be` (2026-12-15) has the same list.
- The model card numbers were measured on CUDA (Colab T4/L4/A100), where this kernel map does not apply.
- Not tested, inferred from the same list: Petty 99/24 and the active counts 23, 24 and 25 in
  [hamono-zw7](../../.beads/issues.jsonl) would hit the same missing kernel on Metal; 22 has one.

Reproduce (any Apple silicon Mac):

```bash
git clone https://github.com/ggml-org/llama.cpp && cd llama.cpp && git checkout b13209
cmake -B build -DGGML_METAL=ON -DLLAMA_CURL=OFF -DCMAKE_BUILD_TYPE=Release
cmake --build build -j --target llama-bench llama-server
./build/bin/llama-bench -m Hamono-Petty-12B-A3B-124-20-Mixed-5.12bpw.gguf -p 512 -n 0 -fa 1 -ctk q8_0 -ctv q8_0 -ngl 99
# -> "kernel not found in any metal library: ... kernel_mul_mm_id_map0_ne20_20 ...", exit 139
```

Not tried: `-ngl 0`, or a llama.cpp build that adds a `kernel_mul_mm_id_map0` instance for 20.

**Workaround measured, with a deviation from the model card:** `--cpu-moe` keeps the expert tensors on the CPU and avoids
the kernel. Petty then passed 13/13, but prefill dropped to about 135 tok/s and decode to 27–32 tok/s, so the first request
of an OpenClaw episode took 37–47 s. Treat these numbers as the CPU-expert setting, not as Petty on Metal.

## Gaps

1. Only the exact-ID control ran (13 episodes per model). The ambiguity panel, the rule follow-up on the ambiguous cases
   and the seven macOS scenarios from g2a.2 were not run for the Hamono models.
2. Petty with the model-card settings did not run on Metal (finding above). The Petty numbers come from `--cpu-moe`.
3. One run, one machine; no repetition on a second Mac.
4. Flash Attention: the server used the default `auto` (as on the model cards); `llama-bench` used `-fa 1`. The g2a.2
   lane used `-fa on` with a 34,816 context, so latency numbers are not directly comparable with it.
5. Unified memory, not VRAM; peak minus baseline is derived and includes the gateway, proxy and browser growth.
6. Not covered: Hermes, real sessions, Linux and Windows.

## Reproduction

Harness: shell + Python scripts on the contributor's Mac (not in this repo), as in the g2a.2 macOS lane: the driver runs
`llama-bench`, starts `llama-server` with the command above, measures TTFT directly, then starts an isolated OpenClaw
gateway with a 16,384-token context and runs
`openclaw agent --agent main --session-key <key> --message <prompt> --json --timeout 300` per episode through the decoding
proxy. Session keys `agent:main:<id>` (full) and `agent:main:subagent:<id>` (minimal). Scenario ID: `exact-id-control`
(baseline and with the rule sentence). The scripts can be shared on request.

## Not claimed

No speed ranking, no RTX 3060 or 12 GiB result, no quality verdict beyond the exact-ID control, no claim about Petty on
Metal beyond the missing kernel.
