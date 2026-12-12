# Ko-bocho v0 and Fonzie0.2-4B, 2026-12-12

Thank you to **Alfonso Fortunato**, creator of [Fonzie](https://huggingface.co/devopsfortunato/Fonzie0.2-4B). His [account of teaching a small model when to search](https://alfonsofortunato.com/writing/fonzie-teaching-a-4b-model-when-to-look-things-up) helped get Hamono started. We describe [what we learned from that work](../../ACKNOWLEDGEMENTS.md#how-fonzie-shaped-hamono) separately from these results on our own fixtures.

The [v6 follow-up](ko-bocho-v6.md) compares the selected private candidate with two similarly sized controls and Fonzie on new requests.

**Keep Ko-bocho private.** It followed the specified stopping rule more often and asked more clarifying questions. Fonzie passed more direct requests and supplied citations more consistently after a timeout under sampling. A private replay with mock tools is appropriate. The current evidence does not justify connecting either model to unrestricted writes.

## Size of the tested files

| Q4_K_M text GGUF | Stored parameters | Bytes on disk | Binary size |
|---|---:|---:|---:|
| Ko-bocho intact | 2,516,756,480 | 1,561,314,528 | 1.45 GiB |
| Fonzie0.2-4B | 4,326,350,848 | 2,783,446,656 | 2.59 GiB |

Ko-bocho is **43.9% smaller on disk**. It saves 1,222,132,128 bytes with every MiniCPM block retained. The size difference comes from the base architectures. These counts sum the tensor dimensions in each tested GGUF header, counting tied embeddings once. They exclude separate vision weights. Disk size is distinct from peak runtime memory, which also depends on cache and backend settings.

## Same L4, same prompts

A private Modal run completed all 584 episodes in 387 seconds of worker time. Both GGUF digests were checked before inference. The first 100 cases reuse the Hamono development panel. The other 48 were written after both models had been trained. The second panel replaces all six original tool names, uses a new system prompt and simulates a directory and official bulletins. Queries receive fixed results. Nothing reaches a real search engine or device.

| Passes | Ko-bocho | Fonzie |
|---|---:|---:|
| Original 100, greedy | 94/100 | 75/100 |
| New 48, greedy | 44/48 | 31/48 |
| New 48, seed 17 | 39/48 | 29/48 |
| New 48, seed 42 | 32/48 | 32/48 |
| New 48, seed 89 | 33/48 | 29/48 |
| New 48, all sampled runs | 104/144 (72.2%) | 90/144 (62.5%) |

### What drove the difference

| New task type | Ko greedy | Fonzie greedy | Ko sampled | Fonzie sampled |
|---|---:|---:|---:|---:|
| Direct answer without tools | 6/8 | 7/8 | 16/24 | 17/24 |
| Ask which record before a lookup | 6/8 | 0/8 | 11/24 | 0/24 |
| Exact record and owner | 8/8 | 8/8 | 24/24 | 24/24 |
| Search, fetch and cite | 8/8 | 8/8 | 21/24 | 23/24 |
| Retry once, fetch and cite | 8/8 | 8/8 | 18/24 | 22/24 |
| Stop after an empty result | 8/8 | 0/8 | 14/24 | 4/24 |

- The original panel favors familiar schemas. Repeated ambiguity prompts explain 17 of Ko-bocho’s 19 additional passes. On the direct text subset Fonzie scored 19/20 and Ko-bocho 17/20.
- The new policy requires one retry for a timeout and an immediate `UNKNOWN` for an empty result. Fonzie tried a second query on all eight greedy empty results. Those failures measure a policy mismatch. The runner stopped at the extra call and cannot tell whether a subsequent answer would have been grounded.
- With sampling Ko-bocho called tools before clarification in 10 of 24 ambiguous episodes, compared with 24 of 24 for Fonzie. Full credit also requires a question mark and both IDs. Neither used tools on the 24 sampled direct requests. Answers are graded strictly, including case and punctuation. For example, Fonzie’s “Noon” missed the expected “noon”.
- Both models retried once and reached the page on **24/24** sampled timeouts. Five Ko-bocho replies had the correct code but omitted the URL. One requested an extra call. Both Fonzie failures had the correct code without its URL. On ordinary lookups all three Ko-bocho misses also omitted the required URL. This suggests checking source attribution separately from tool selection.
- The difference can depend on how the same request is phrased. In greedy case 14 Ko-bocho asked which Maple ID to check and Fonzie requested both lookups. In greedy cases 8 and 16 both models requested both lookups for Lumen and Orca. These two failures use the same sentence pattern.
- Across sampled trials Ko alone passed 28 paired episodes, Fonzie alone 14. Their difference was +9.72 percentage points for Ko (paired 95% bootstrap interval +2.08 to +16.67). On greedy it was +27.08 (+18.75 to +35.42). The bootstrap averages seeds per prompt, keeps matching ambiguous and exact records together and resamples within task types 10,000 times with seed 42. The 144 outcomes reuse 48 prompts. The intervals describe this small fixture mix only. Excluding clarification and empty-result tasks yields 79/96 for Ko and 86/96 for Fonzie under sampling.
- The harness stops at the first unexpected action. It measures bounded compliance, not end-to-end agent success. Citation scoring checks URL and code presence, not every claim. Multiple items use the same phrasing. Do not rank general assistants from these numbers.

## What the two models learned

[Ko-bocho v0](ko-bocho-v0.md) adapted MiniCPM5 with 112 synthetic examples and two epochs. Query and value LoRA updates were merged before Q4 conversion. [Fonzie’s model card](https://huggingface.co/devopsfortunato/Fonzie0.2-4B) describes one BF16 rank-16 LoRA epoch on Qwen3.5-4B with 1,788 conversations, including Italian and image examples. Both final recipes use supervised fine-tuning. [Fortunato’s account](https://alfonsofortunato.com/writing/fonzie-teaching-a-4b-model-when-to-look-things-up) explains why results inside real harnesses mattered more than the scores of an earlier reinforcement-learning experiment.

Our English text fixtures exclude images, natural web navigation and the actual agent applications used in Fonzie’s own evaluation. We disabled thinking for this backup-assistant test. Fonzie’s published scores use different tasks and runtime conditions.

## Reproduction and measurement

- [Ko build](../../recipes/ko-prototype.md) at `5f3a5e780117002e963c1192292bcd445eeeabd0b02acb0d7f5b51e93b8755c7`. [Fonzie GGUF](https://huggingface.co/devopsfortunato/Fonzie0.2-4B-GGUF/tree/62224897c73cfac7dc3212115d54ea7324fb01fc) at `ef6c8b06b0b892474d404fc8bfa529ba2cad7d8f0fd5064f7b6d60fcb3ad292f`. Both Q4_K_M.
- One L4, one model at a time. Direct llama-server b13209 (a48159cd9), 16,384 context, one slot, Jinja, GPU layers all, no speculation requested. Both use their own embedded templates. KV type and Flash Attention settings left at runtime defaults and not verified. No Gateway or Hermes integration was tested.
- Greedy temperature 0 and seed 42. Sampled temperature 1, top-p 0.95, top-k 20, min-p 0, repeat penalty 1. Output caps of 128 tokens per original turn and 192 per new turn. No reported length stops. Greedy fresh median episode wall time was 256 ms for Ko and 937 ms for Fonzie. Median summed server usage was 940 prompt and 26 completion tokens for Ko, 1,074 and 62 for Fonzie. Tokenizers and prefix reuse differ. Peak VRAM, TTFT, prefill and decoding throughput were not measured.
- Private, billable reproduction requires the original Modal volume. Run `uv run --with modal==1.7.0 modal run scripts/ko_compare.py`. Recheck the recorded replies offline with `python3 scripts/ko_compare_report.py runs/ko-compare-<id>/private.jsonl`. Keep that file private. For independent local testing use the [tester guide](../../recipes/ko-field.md).
