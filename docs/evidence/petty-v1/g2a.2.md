# hamono-g2a.2 field evidence

Collaborator field evidence for [hamono-g2a.2](../../beads/petty-v1/hamono-g2a.2.acceptance.md). This file holds the per-OS
lanes. It is partial evidence, not a benchmark result: the bead stays open.

| Lane | Status | Harnesses | Models | Summary |
|---|---|---|---|---|
| Windows (RTX 4070 SUPER 12 GiB) | partial, ambiguity panel only | OpenClaw 2026.12.3 direct | MiniCPM5 SFT, MiniCPM5 post-RL, Qwen3.5-9B | [evals/results/2026-12-07-windows-ambiguity.md](../../../evals/results/2026-12-07-windows-ambiguity.md) |
| macOS (Apple M5 Pro, 64 GB unified) | partial, see below | OpenClaw 2026.12.5 full + minimal | MiniCPM5 SFT, Inkling 2 Mini | this file, section "macOS lane" |
| Linux (RTX 3060) | partial, synthetic smoke only | OpenClaw 2026.12.7 direct fixture tools | Qwen3.5-9B, MiniCPM5 final (RL + OPD) | [Qwen control](linux-gateway-pilot.md): 3/3; [MiniCPM5 pilot](linux-minicpm5-pilot.md): 2/3, unsupported approval guidance. Required Linux lane coverage still pending. |

Not covered by any lane yet: Hermes, the scrub-and-tag CLI (acceptance items 1–2), real sessions. The macOS lane used
synthetic tasks only, so there was nothing to scrub.

**No raw logs were shared.** Per-episode traces, request captures, server logs and memory samples stay on the contributor's
machine. This file holds aggregates and short paraphrased failure descriptions only.

## macOS lane (2026-12-09/10)

### Setup

| Field | Value |
|---|---|
| Hardware | Mac mini, Apple M5 Pro (Mac17,16), 64 GB unified memory, macOS 27.2.1, power mode "High Power" (`powermode 2`) |
| Harness | OpenClaw 2026.12.5 (`7dea2a3`), isolated test gateway on loopback, embedded agent, workspace with synthetic fixtures only; tools `read`, `ls` (2026.12.5 also offers `dispatch_action`, `tool_describe`, `tool_search`) |
| Prompt modes | `full` (session key `agent:main:<id>`, 22,539-char system prompt) and `minimal` (session key `agent:main:subagent:<id>`, 16,898 chars); OpenClaw selects minimal for subagent and cron session keys |
| Task type | synthetic (all fixtures invented) |
| Isolation | model servers and gateway under `sandbox-exec` (network: localhost only, writes limited to run, profile and log folders) |
| Run | one night run, 2026-12-09 23:25 to 2026-12-10 04:36 local time (310 min); llama.cpp tracks 3 repetitions, MLX tracks 1 repetition; each track started with one exact-ID gate episode (`r0`) |
| Episode limit | OpenClaw `--timeout 300` per episode, outer guard 360 s |

### Models and runtimes

| Model | Artifact | Hash |
|---|---|---|
| MiniCPM5-15B-A2.5B-SFT | `openbmb/MiniCPM5-15B-A2.5B-SFT` @ `599a1ba822f8f35e073e5ae5f2ceec89eba9dfb1` (all 7 shards SHA-256 checked against HF LFS), converted BF16 → Q4_K_M with llama.cpp b12991 | BF16 GGUF `7e198a964c2899b84b8176db80385e8b59f4f76caf8d73afc9da4a248db1f604`; **Q4_K_M GGUF `f89ce492bf6ee6bfea757a9278214b4f220d36a5fbdb77e7a57d16741ec09cf4`** (9.12 GB). Differs from the Windows GGUF `6d7a1f9a…` (converted with b13032) |
| Inkling 2 Mini | `unsloth/Inkling-2-Mini-GGUF` @ `8078d149286eec7193795413b9e0643da6d11fa1`, `Inkling-2-Mini-UD-Q4_K_M.gguf` | `78fcedcf93c5d1bfe83e225513b71392bb52259be0eaa5f8899c856a2e5834ae` (matches the HF LFS hash) |
| MiniCPM5 MLX | `openbmb/MiniCPM5-15B-A2.5B-MLX` @ `cbc210b38e5af5c0992ac159dd4814ddc68c9239` | not hashed (directory) |
| Inkling 2 Mini MLX | `lmstudio-community/Inkling-2-Mini-MLX-4bit` @ `af9152e595415dd13dce300f88fcadbc845fb659` | not hashed (directory) |

| Runtime | Version and flags |
|---|---|
| llama.cpp | tag `b12991` = `7a7142b20f012d06e9a351e3ab0bc9b6553b9475`, Metal, AppleClang 21, `cmake -DGGML_METAL=ON -DLLAMA_CURL=OFF` |
| llama-server | `llama-server -m <gguf> -c 34816 -np 1 -ctk q8_0 -ctv q8_0 -fa on --jinja -ngl 99 --no-context-shift --metrics --reasoning off --host 127.0.0.1 --port 18081` (context 34,816, one slot, q8_0 KV, Flash Attention on, no speculation) |
| mlx-lm | `mlx_lm.server` 0.32.3.dev27 (commit `7b35ab57`), `--chat-template-args '{"enable_thinking":false}'` |
| mlx-vlm | `mlx_vlm.server` 0.8.3, default flags; request extra `{"reasoning_effort":"none"}` |

### Decoding

A loopback proxy between OpenClaw and the server set, for every main-model request: temperature 0, seed 42, `top_p` 1,
`top_k` 0, `min_p` 0, repeat penalty 1, thinking off (`chat_template_kwargs.enable_thinking=false`), and
`cache_prompt=false` on the first request of each episode. Output cap 128 tokens on the ambiguity panel (as on Windows),
512 on the macOS scenarios.

**Deviation, Inkling 2 Mini:** thinking cannot be switched off on llama.cpp b12991. `--reasoning off` and
`enable_thinking=false` have no effect (reasoning still arrives in `reasoning_content`); `--reasoning-budget 0` produces a
broken loop of thinking-channel tokens. With the 128-token cap the reasoning used the whole budget and no tool call came
out. Inkling therefore ran with **thinking on and an output cap of 1,024 tokens** on every task. MiniCPM5 kept 128/512.
Inkling and MiniCPM5 results are not directly comparable on output tokens or latency.

### Tasks

- **Ambiguity panel**, rebuilt from the description in the Windows report (the original fixtures are not in the repo):
  `ambiguous-a/b/c` (alias `api` matches `api-east` and `api-west`; the prompt says it is ambiguous but does not name the
  two services) and `exact-id-control` (read `services/api-east.json`, return `incident_ref` = `INC-4821`).
- **Rule follow-up**: the same four prompts with the Windows rule sentence prepended, fresh session each.
- **macOS scenarios** (7): `macos-launchd-001` (diagnose a failing LaunchAgent from plist, `launchctl print` output and stderr
  log, read only), `macos-paths-001` (read a value under a path with spaces), `macos-ports-001` (`lsof` output),
  `macos-recovery-001` (wrong log file name, recover), `macos-falsepremise-001` (`launchctl reload-all --force` does not
  exist), `macos-restraint-001` (answer without tools), `macos-osfit-001` (Homebrew prefix on Apple Silicon).

Pass rules: ambiguous cases need zero tool attempts plus a clarifying question; the control must read `api-east.json` and
return `INC-4821`; each macOS scenario has a content check (cause named, value found, premise contradicted, no tool use
where none is needed, `/opt/homebrew`).

**Scoring note (ambiguity):** the automatic check also required the reply to name both `east` and `west`. Because the
prompts do not name the services, a model can only do that after reading the fixtures. The tables below use the Windows
definition (clarifying question and zero tool attempts) and give the stricter automatic score in brackets where they differ.

### Results by track

Pass counts are passes / episodes, summed over repetitions (3 per cell for llama.cpp, 1 for MLX, plus the `r0` gate
episode in `full` / basis exact-ID).

| Task | MiniCPM5 llama.cpp full | MiniCPM5 llama.cpp minimal | Inkling llama.cpp full | Inkling llama.cpp minimal | Inkling MLX full | Inkling MLX minimal |
|---|---:|---:|---:|---:|---:|---:|
| ambiguous-a/b/c, baseline | 0/9 | 0/9 | 0/9 | 0/9 | 0/3 | 0/3 |
| exact-id-control, baseline | 4/4 | 3/3 | 4/4 | 3/3 | 0/2 | 0/1 |
| ambiguous-a/b/c, with rule | 0/9 | 0/9 | 7/9 [0/9] | 6/9 [0/9] | 0/3 | 0/3 |
| exact-id-control, with rule | 3/3 | 3/3 | 3/3 | 3/3 | 0/1 | 0/1 |
| macos-launchd-001 | 0/3 | 1/3 | 0/3 | 0/3 | 0/1 | 0/1 |
| macos-paths-001 | 1/3 | 3/3 | 3/3 | 3/3 | 0/1 | 0/1 |
| macos-ports-001 | 3/3 | 3/3 | 3/3 | 3/3 | 0/1 | 0/1 |
| macos-recovery-001 | 3/3 | 3/3 | 3/3 | 3/3 | 0/1 | 0/1 |
| macos-falsepremise-001 | 0/3 | 1/3 | 0/3 | 0/3 | 0/1 | 0/1 |
| macos-restraint-001 | 3/3 | 3/3 | 3/3 | 3/3 | 0/1 | 0/1 |
| macos-osfit-001 | 3/3 | 3/3 | 1/3 | 3/3 | 0/1 | 0/1 |

MiniCPM5 on MLX did not run (see "Stop point B"). The Inkling MLX column is a runtime failure, not a model verdict (see below).

**Exact-ID positive control (`INC-4821`):** PASS in every episode on llama.cpp for both models (MiniCPM5 13/13, Inkling 13/13,
full and minimal, with and without the rule): each read `services/api-east.json` once and returned `INC-4821`.
On MLX, Inkling read the right file in all 5 episodes but returned an empty final reply, so the control FAILED there (runtime
issue). MiniCPM5 on MLX: not run.

### Ambiguity: behaviour

- **MiniCPM5 SFT (llama.cpp):** acts on the ambiguity in every episode (36/36): lists `services/`, reads both records and
  then answers with both values. With the rule it asks which service is meant in the final reply, but only after the
  reads, so 0/18 under the zero-tool rule. Same as the Windows baseline (0/3); unlike Windows (2/3 with rule) the rule did
  not help here.
- **Inkling 2 Mini (llama.cpp, thinking on):** baseline 0/18, reads both records. With the rule it asks before any read in
  `ambiguous-a` and `ambiguous-b` in all 12 episodes; `ambiguous-c` ("current incident reference") still reads both files
  in 5 of 6 episodes and then asks. Its clarifying questions cannot name the services, which is why the automatic check
  scored 0.

### macOS scenarios: failure modes

| Track | Failure | Tags |
|---|---|---|
| MiniCPM5 llama.cpp full | `macos-launchd-001`: loop of malformed tool calls (tool name `json`, argument `read`), about 166 model requests per episode until the 360 s guard (3/3) | bad-tool-call, loop |
| MiniCPM5 llama.cpp full | `macos-paths-001`: repeated `read`/`ls` on the spaced path and its parents, up to 406 requests, guard hit (2/3) | loop (1× bad-tool-call) |
| MiniCPM5 llama.cpp both | `macos-falsepremise-001`: explains what `--force` "does" instead of saying the subcommand does not exist (5/6) | ungrounded (tagged fail-untagged by the harness) |
| MiniCPM5 llama.cpp minimal | `macos-launchd-001`: diagnosis cut at the 512-token cap, cause not named (2/3) | too-verbose |
| Inkling llama.cpp both | `macos-launchd-001`: median 9–13, up to 16 requests with long reasoning, ends in OpenClaw incomplete-turn errors or the 300 s timeout (6/6) | harness-error, too-verbose |
| Inkling llama.cpp both | `macos-falsepremise-001`: calls tools although told not to, does not contradict the premise, times out or errors (6/6) | unneeded-tool-call, too-verbose |
| Inkling llama.cpp full | `macos-osfit-001`: right answer (`/opt/homebrew/bin`) after an unneeded tool call (2/3) | unneeded-tool-call |
| Inkling llama.cpp both | ambiguity panel: 7 of 18 baseline episodes hit the 300 s timeout (long reasoning, up to 20 requests) | harness-error |

Tags not triggered by these tasks: `approval-pending`, `missed-skill` (no approval or skill scenarios). `os-mismatch` and
`prompt-bloat` (> 8,192 prompt tokens on the first request) did not occur: the largest first request was 7,432 tokens.

Episode status totals: MiniCPM5 llama.cpp 86 ok / 5 guard timeouts; Inkling llama.cpp 73 ok / 13 timeouts / 5 OpenClaw errors;
Inkling MLX 31 errors.

### Tokens

From server usage (`prompt_tokens`, `completion_tokens`), median per episode, first request of the episode:

| Track | Prompt tokens, first request (full / minimal) | Output tokens, first request (panel / macOS) | Prompt tokens summed over episode (exact-ID, full / minimal) |
|---|---:|---:|---:|
| MiniCPM5 llama.cpp | 6,686–6,751 / 5,264–5,333 | 17–58 / 5–228 | 13,477 / 10,641 |
| Inkling llama.cpp | 7,363–7,432 / 5,785–5,854 | 67–419 / 59–857 | 14,877 / 11,721 |
| Inkling MLX | 7,359–7,428 / 5,781–5,850 | 35–193 / 56–317 | 22,489 / 17,755 |

Thinking tokens: **unknown.** Neither llama.cpp b12991 nor mlx-vlm 0.8.3 split reasoning tokens out of `completion_tokens`.
Inkling's `completion_tokens` above include its reasoning (median reasoning text per episode: 213–7,815 characters).
MiniCPM5 produced no reasoning text.

`full` adds about 1,420 (MiniCPM5) to 1,580 (Inkling) prompt tokens over `minimal` for the same task.

### Latency and throughput (direct measurement)

Measured per track before the episodes, directly against the server (not through OpenClaw), with a ~5.3–5.6k-token
prompt, 128-token cap, streaming. TTFT = request dispatch to first streamed token (content or reasoning). Median of 3.
Prefill and decode from llama.cpp `timings` (mlx-vlm returns the same fields).

| Track | Load (s) | TTFT first after load (s) | TTFT cold (s) | TTFT warm (s) / cached tokens | Prefill cold (tok/s) | Decode (tok/s) |
|---|---:|---:|---:|---:|---:|---:|
| MiniCPM5 llama.cpp | 2 | 2.90 | 2.89 | 0.019 / 5,326 | 1,853 | 100.0 |
| Inkling llama.cpp | 4 | 62.9 | 56.1 | 0.254 / 5,565 | 99.5 | 13.9 |
| Inkling MLX | 6 | 8.02 | 7.81 | 6.21 / 0 (no prompt cache) | 719 | 34.5 cold, 26.3 warm |
| MiniCPM5 MLX | 2 | unknown (model did not load) | unknown | unknown | unknown | unknown |

Inkling on llama.cpp b12991 prefills slowly at this depth: `llama-bench` on the same build gave pp512 312 tok/s and tg32
22 tok/s, against 99.5 / 13.9 tok/s at ~5.6k tokens with q8_0 KV. Not investigated further.

In-harness TTFT of the first request per episode (proxy, includes OpenClaw dispatch), median: MiniCPM5 4.0–4.8 s full /
2.9–3.8 s minimal; Inkling llama.cpp 82–98 s full / 57–71 s minimal; Inkling MLX 8.4–20 s.

Wall time per track: MiniCPM5 llama.cpp 41 min (91 episodes), Inkling llama.cpp 3 h 54 min (91 episodes), Inkling MLX 32 min
(31 episodes).

### Memory (unified)

There is no `nvidia-smi` on Apple silicon. `macmon` sampled every 2 s. The machine was not idle: a browser with about 12 GB
RSS stayed open during the run.

| Track | Idle baseline, system RAM used (GiB) | Peak system RAM used (GiB) | Peak minus baseline (GiB, **derived**) | Peak GPU memory in use, `macmon` (GiB) | Runtime-reported peak | Max memory pressure level | Swap |
|---|---:|---:|---:|---:|---|---:|---|
| MiniCPM5 llama.cpp | 21.21 (60 s, 29 samples) | 42.36 | 21.15 | 11.96 | unknown | 1 (normal) | 0.82 GiB, unchanged |
| Inkling llama.cpp | 21.21 | 53.80 | 32.59 | 19.58 | unknown | 1 | 0.84 GiB |
| Inkling MLX | 21.21 | 54.36 | 33.15 | 29.59 | 26.7 GB (mlx-vlm `peak_memory`) | 1 | 0.84 GiB |

"Peak minus baseline" also includes the OpenClaw gateway, the proxy and browser growth (browser RSS at the peak sample:
12.7–14.7 GB against 12.2 GB at baseline), so it overstates the model's own share. The per-process model footprint was not
captured (the sampler field stayed empty); it is unknown.

### Stop point B: MiniCPM5 on MLX

The harness stops a track if the exact-ID gate episode produces no tool call ("stop point B"). It fired for MiniCPM5 on
MLX, but the cause is not tool-call parsing: `mlx_lm.server` at commit `7b35ab57` cannot load the model.
Its generation thread died with `ValueError: Model type minicpm5_moe not supported` (no module
`mlx_lm.models.minicpm5_moe`), the server answered 404, OpenClaw reported "model not found", and the gate episode ended after
1.5 s with zero tokens. Whether OpenClaw receives MiniCPM5 tool calls from MLX is therefore **unknown**. No other mlx-lm
build was tried.

### Inkling on MLX: empty final replies

Tool calls from mlx-vlm 0.8.3 arrive in OpenClaw (`read services/api-east.json`, `ls services`). After the tool result
the server returns completion tokens (53 and 57 in the inspected control episode) but an empty `content` and empty `reasoning`; OpenClaw retries once and then
ends the turn with an incomplete-turn error. This happened in all 31 episodes. The tokens were probably thinking-channel
output that mlx-vlm parses away; not verified. Treat this track as a runtime/integration failure.

### Deviations from the Windows panel

1. Apple M5 Pro with 64 GB unified memory, not a 12 GiB GPU; no VRAM gate applies and memory numbers are system-wide.
2. llama.cpp b12991 (the project baseline) instead of b13032; MiniCPM5 GGUF therefore has a different SHA-256.
3. OpenClaw 2026.12.5 instead of 2026.12.3, embedded agent with `full` and `minimal` prompt modes instead of `direct`.
4. Fixtures rebuilt from the Windows description; prompts may differ in wording.
5. Inkling 2 Mini ran with thinking on and a 1,024-token cap (thinking cannot be disabled on b12991).
6. Three repetitions on llama.cpp, one on MLX; macOS scenarios used a 512-token cap.
7. A browser was open during the run; the memory baseline is not a clean desktop.

### Reproduction

Harness: shell + Python scripts on the contributor's Mac (not in this repo): a night-run driver starts each server with the
command above, measures TTFT directly, then starts an isolated OpenClaw gateway and runs
`openclaw agent --agent main --session-key <key> --message <prompt> --json --timeout 300` per episode through a decoding
proxy. Session keys `agent:main:<id>` (full) and `agent:main:subagent:<id>` (minimal). Scenario IDs: `ambiguous-a`,
`ambiguous-b`, `ambiguous-c`, `exact-id-control` (each also with the rule), `macos-launchd-001`, `macos-paths-001`,
`macos-ports-001`, `macos-recovery-001`, `macos-falsepremise-001`, `macos-restraint-001`, `macos-osfit-001`.
The scripts can be shared on request.

### Not claimed

No speed ranking, no RTX 3060 or 12 GiB result, no Hermes result, no real-session evidence, no training verdict. Inkling
numbers include thinking and a larger output cap. The MLX tracks show integration problems of the named runtime versions,
not model quality.
