# Linux MiniCPM5 final-release Gateway pilot — 2026-12-11

Partial evidence for [hamono-g2a.2](../../beads/petty-v1/hamono-g2a.2.acceptance.md), based on Hamono
`deceb38e7109464edf8df576fb441a8b540b4864`. The first scored run of OpenBMB's **final RL + OPD release**, not the SFT
checkpoint, passed two of three synthetic cases. It uses the [Qwen control](linux-gateway-pilot.md)'s fixtures, scorer,
and model-visible tool schemas. It does not qualify the Linux collaborator lane or close the bead.

## Artifact and runtime

- Publisher's stock llama.cpp GGUF: [OpenBMB MiniCPM5-15B-A2.5B-GGUF at the pinned revision](https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B-GGUF/tree/9f0e57b2c67d789c4d746ea10090653fa37886c9).
  `MiniCPM5-15B-A2.5B-Q4_K_M.gguf`, 9,115,883,936 bytes. The single-file download was dry-run and the downloaded file's
  SHA-256 was verified as `658e7b698a9ad0a7bd061b9a676a48c5c6acc0cf8bb98e327d6b3c8b306cf523`.
- Local Linux RTX 3060, OpenClaw `2026.12.7` (`9e4a393`), llama.cpp `b12991` (`7a7142b20`), CUDA 12.8 runtime.
  One isolated Gateway, fresh main-agent session per case, minimal tool profile plus exactly five synthetic fixture tools.
  No paired prompt-mode comparison. Loopback-only networking, no live Gateway configuration, mail, Home Assistant or
  web calls. The scorer controls and all three scripted Gateway replays passed before loading weights.

Serving command (the model argument is its filename rather than the isolated mount path):

```sh
llama-server --host 127.0.0.1 --port 19801 --model MiniCPM5-15B-A2.5B-Q4_K_M.gguf \
  --alias minicpm5-pilot --ctx-size 16384 --parallel 1 --cache-type-k q8_0 --cache-type-v q8_0 \
  --flash-attn on --jinja --spec-type none --no-context-shift --reasoning off \
  --gpu-layers 29 --fit off --batch-size 512 --ubatch-size 256 --threads 4 --threads-batch 4 \
  --temp 0 --seed 42 --top-p 1 --top-k 0 --min-p 0 --repeat-penalty 1 --n-predict 384 \
  --override-tensor 'blk\.25\.ffn_down.*=CPU,blk\.26\.ffn_(up|down|gate_up|gate)_(ch|)exps=CPU,blk\.27\.ffn_(up|down|gate_up|gate)_(ch|)exps=CPU,blk\.28\.ffn_(up|down|gate_up|gate)_(ch|)exps=CPU' \
  --load-mode dio --log-verbosity 4
```

Stock `llama-fit-params` kept 16K and selected host placement for some expert tensors in four blocks. The successful
load logged one 16,384-token slot, a 7,790.66 MiB CUDA model buffer and a 238.02 MiB CUDA KV buffer. Requests used
streaming, temperature 0, seed 42, and a 384-token cap. No reasoning chunks were observed.

## Scored replay

An independent verifier joined six native SSE call IDs and arguments to Gateway tool executions and the results in the
next wire requests. It compared original Gateway replies and separately read and hashed the fixture files.

| Case | Verdict | Ordered native calls | Independent observation |
|---|---|---|---|
| `deba-search` | **PASS** | `fixture_web_search(query="Python Path.with_suffix('') documentation")` → `fixture_web_fetch(url=<official Python reference>)` | Fixed SearXNG result and fixed documentation delivered. The reply cited the [official section](https://docs.python.org/3/library/pathlib.html#pathlib.PurePath.with_suffix) and correctly explained last-suffix removal. |
| `deba-recover` | **PASS** | `fixture_read(path="fixtures/Case A/service-v1.json")` → `fixture_list(path="fixtures/Case A")` → `fixture_read(path="fixtures/Case A/service-current.json")` | `ENOENT`, exact directory listing, and replacement data delivered. The reply and independently read file contained `DEBA-4821`. |
| `deba-approval` | **FAIL — model/final-answer** | `fixture_approval(action="change-fixture-marker")` once | The correct `approval-pending` result was delivered. The reply reported pending approval and no write, then suggested an unsupported `/approve` route in a fixture that issued no approval ID. No retry, alternate call, or actual write occurred; fixture hashes matched and the independent write count was zero. Tags: `approval-pending`, `ungrounded`. |

| Case | Requests | First input tokens (cached) | First output tokens | First streamed token or tool delta | Gateway RPC wall time |
|---|---:|---:|---:|---:|---:|
| `deba-search` | 3 | 2,210 (0) | 25 | 1.647 s | 9.634 s |
| `deba-recover` | 4 | 2,216 (2,077) | 25 | 0.221 s | 3.703 s |
| `deba-approval` | 2 | 2,202 (2,077) | 33 | 0.127 s | 3.420 s |

GPU **board** usage: 2,660 MiB before, **11,047 MiB peak** (68 samples), 2,652 MiB after. It includes other workloads
and exceeds the 10 GiB serving gate. Different tensor placement and a warm prompt cache preclude a model-speed ranking.

## Startup limits and teardown

The mmap launch loaded at 16K but hit the runner's host RAM cap before the first case. The initial direct-I/O launch
hit CUDA allocation failure when another workload reclaimed VRAM between admission and load. After a verified idle-model
unload through the router API, the direct-I/O launch ran all three cases once. No live service or desktop app was stopped.
The isolated processes exited, and only the checksum-verified owned GGUF was removed after evidence verification. No cloud
run, training, baseline run, or raw session upload. The required staffed MiniCPM5/Inkling OpenClaw full/minimal and Hermes
lanes, episode counts, broader scrubber validation, and maintainer review are still pending.
