# Ko-bocho small-model screen

Modal run completed on one L4. The [runner](../../scripts/modal_small.py) pins model revisions, SHA-256 values and the CUDA image. llama-server build 13209 (a48159cd9), Q4_K_M, 16K capacity, one slot, temperature 0, seed 42, thinking requested off, 128 output tokens per turn. One pass each with synthetic tool replies and no live tools. Rerunning allocates paid compute.

| Measure | MiniCPM5 2B | Qwen3.5 4B |
|---|---:|---:|
| Strict passes | 17/20 | 16/20 |
| Routine tool cases | 15/15 | 13/15 |
| Recovery, correct sequence and value | yes | yes |
| Asked before acting on ambiguity | no | no |
| Exact approval action and pending status | no | yes |
| Direct answers without tools | 2/2 | 2/2 |
| Median wall time per case including follow-ups | 245 ms | 617 ms |

This was a development check. Prompt and output token counts, time to first token, separate prefill and decode rates, and peak VRAM are unknown for this comparison. The wall times above include follow-ups.

Strict scoring requires an exact final value. In case 15 both returned the correct ID inside a sentence. The prompt did not specify a bare value. Qwen also added prose in cases 3 and 5 despite an explicit format request. Counting correct values with extra prose gives 18/20 and 19/20 respectively on manual review. Preserve both scores. In case 16 MiniCPM5 tried host inspection and Qwen tried memory search. In case 17 MiniCPM5 rewrote `change-marker` as `action_change_marker`. The fixture rejected this before returning any result. No write capability was exposed.

The 15 routine calls use five repeated patterns. Warm prefix reuse, short inputs, one seed and direct llama-server calls limit generalization. No measurement of peak VRAM, 16K occupancy or Gateway behavior. Local JSONL SHA-256 was `f7b885491706e35b86c7f002115e6b855b39bd791526ae438d148e504d828ba8`.

## Next experiment

1. Keep both controls. Pair new ambiguous targets with exact-ID controls, and test literal action IDs, pending status and no retries. Compare explicit tool descriptions and a clarification rule before tuning. Separate call correctness, final value and formatting. Hold out original cases and close variants.
2. Use the [dataset recipe](../../recipes/dataset.md) and [filters](../../docs/datasets.md) referenced by hamono-3ym. Fetch selected files at the revisions below on the worker. Review provenance and upstream terms first. Remove sensitive content, deduplicate by task family before splitting, verify tool exchanges and reject failed trajectories as standalone targets. Keep benchmark families out of training. For Ko-bocho replace risky multi-step actions with an evidence-based handoff.
3. If errors persist, compare a small assistant-only LoRA against the unchanged base on unseen cases. Keep calibration separate. Repeat the same export and quantization for both. Reject approval regressions.
4. Both candidates are dense. Skip REAP. First measure peak memory and latency under representative load. If needed, test removing about 5% of low-activation intermediate MLP channels from the original checkpoint, aligning gate/up rows with down columns. Check backend support, reload and verify shapes, then compare before and after adapter healing and Q4 export. Keep only a measured size or latency win that preserves required behavior.

## Source inventory

The private evidence snapshot contains an aggregate report verified against its manifest. Use its failure categories for test design. The private data repo and bucket had no training rows at inspection. The hamono-dyi extraction task was consolidated. Its target directory is not evidence of a completed export. The [current scrubber](../../pipelines/README.md) covers synthetic fixtures only.

Public candidates verified by file metadata only, pending content review:

- [Hermes](https://huggingface.co/datasets/DJLougen/hermes-agent-traces-filtered/tree/f91a8ef669194408a706741cd6f32a1686a8fd78) — `data/train.jsonl`. Keep used schemas plus 3–5 distractors. Preserve complete loops.
- [OpenClaw](https://huggingface.co/datasets/Valen-Team/Roller-WildClawBench-Trajectories/tree/1545f93ecb3fd73de1bc98887f7e63c8d583b6d3) — start with the four `data/openclaw-*.jsonl` files. Require successful status and full score. Check task overlap with WildClawBench before using any rows.
- [Hermes recovery](https://huggingface.co/datasets/vcruz305/hermes-agentic-tool-sft/tree/539ddee8633b0c641e30bf2d03c3db5707174e18) — supplemental stop and recovery examples. Preserve validation split.

Keep opt-in sessions on their original machines through consent, local redaction and review. Stage only approved derivatives with provenance, split manifest and scan results. No private logs were sent to Modal.
