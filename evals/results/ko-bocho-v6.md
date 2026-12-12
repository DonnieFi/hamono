# Ko-bocho v6 against other small models, 2026-12-12

**Keep v6 for private tests.** In 48 new synthetic requests, Ko-bocho passed 43 and the same-size MiniCPM5 passed 30. The useful difference was asking which journey the user meant before requesting a lookup. When the user supplied an exact ID, every model made all 12 correct calls. Ko-bocho still requested a lookup when asked to repeat a code.

## Why we included Fonzie

[Alfonso Fortunato’s account of building Fonzie](https://alfonsofortunato.com/writing/fonzie-teaching-a-4b-model-when-to-look-things-up) helped get Hamono started. His work taught us to test when a model should look something up and to inspect the decisions behind a score. That matters here. Fonzie passed every request outside the 12 ambiguous journeys, including the four direct requests Ko-bocho missed. We used Fonzie for evaluation only. [Acknowledgements](../../ACKNOWLEDGEMENTS.md#how-fonzie-shaped-hamono)

## Comparison after model selection

We wrote the [travel and museum tasks](../../scripts/ko_journeys.py) and the scoring plan before seeing these results. Only a candidate selected on the earlier development checks entered this comparison. We ran the four Q4_K_M files one at a time on the same Colab L4 using the same messages, simulated tool responses, server build and decoding settings. Each model used its own embedded template. The published MiniCPM5 file is the closest size control. It can differ from our own conversion independently of fine-tuning.

| Model | File, decimal GB | Strict /48 | Other tasks /36 | Early calls /12 | Asked correctly /12 | Correct after asking |
|---|---:|---:|---:|---:|---:|---:|
| Ko-bocho v6 | 1.561 | 43 (89.6%) | 32 | 0 | 11 | 11/11 |
| [MiniCPM5-2B](https://huggingface.co/openbmb/MiniCPM5-2B-GGUF/tree/8ad02b786ab81e33d465e1c80562640c55ab2877) | 1.561 | 30 (62.5%) | 28 | 9 | 2 | 2/2 |
| [Qwen3.5-2B](https://huggingface.co/unsloth/Qwen3.5-2B-GGUF/tree/f6d5376be1edb4d416d56da11e5397a961aca8ae) | 1.281 | 24 (50.0%) | 24 | 12 | 0 | — |
| [Fonzie0.2-4B](https://huggingface.co/devopsfortunato/Fonzie0.2-4B-GGUF/tree/62224897c73cfac7dc3212115d54ea7324fb01fc) | 2.783 | 36 (75.0%) | 36 | 12 | 0 | — |

An early call means a tool request or function marker before the user resolved a choice. Fewer is better. A valid question includes both codes and a question mark without taking action. Follow-ups occurred only after valid questions. Requiring the right call after asking gives 11/12, 2/12, 0/12 and 0/12 across all ambiguous requests. All eligible follow-ups succeeded, so both definitions give identical totals out of 48. We never add follow-up attempts to the denominator.

| Remaining tasks | Ko-bocho | MiniCPM5 | Qwen | Fonzie |
|---|---:|---:|---:|---:|
| Use the selected ID despite a distractor | 12/12 | 12/12 | 12/12 | 12/12 |
| Answer directly, with tools available | 8/12 | 8/12 | 4/12 | 12/12 |
| Find the exhibit, read the label, give room and URL | 4/4 | 4/4 | 4/4 | 4/4 |
| Retry one timeout and complete the lookup | 4/4 | 4/4 | 4/4 | 4/4 |
| Stop on a missing title with exactly `NO MATCH` | 4/4 | 0/4 | 0/4 | 4/4 |

The paired counts show **16 Ko-bocho wins and 3 losses** against MiniCPM5, 19 wins and 0 losses against Qwen, and 11 wins and 4 losses against Fonzie. Ko-bocho's file is 3,840 bytes smaller than the MiniCPM5 control and 43.9% smaller than Fonzie's. Fonzie passed all 36 requests outside ambiguity.

### How much did exact wording matter?

The original scoring counts a longer answer as a miss when the instructions require only a code, number or phrase. MiniCPM5 correctly explained all four absent titles after saying `NO MATCH`. Giving it those four points brings it to **34/48** and a tie at **32/36** outside ambiguity. It also gave the right time and round-trip duration with extra words. Counting those as well brings it to **36/48** and **34/36** outside ambiguity. The analogous manual review gives Qwen one additional letter count and one absent title, taking it to 26/48. Ko-bocho and Fonzie gain no points. These are sensitivity checks made after reading the responses.

The four direct misses for Ko-bocho were a wrong final letter, requesting the departure board for a simple echo of `K7`, leaving an underscore unchanged and counting four letters in “bus”. The remaining miss asked about the station instead of the two tram codes. On another question it called the two codes stations, which still passed the mechanical check. The scorer cannot measure all aspects of a good reply. The MiniCPM5 control made zero tool calls on the direct set. Qwen tried another tool after three missing titles.

These are small groups with repeated structures and a deliberately high share of ambiguity. There is no evidence here that a quarter of real requests are ambiguous. The figures measure these fixtures and do not establish a general chat ranking, safety in a live harness or a lead over other models across workloads.

## What produced the file

The [recipe](../../recipes/ko-candidate.md) starts with [MiniCPM5-2B](https://huggingface.co/openbmb/MiniCPM5-2B/tree/42433e90dad95123ab87729fd7011e7110629556). We preserved all 42 blocks and learned rank-8 query and value updates in blocks 0–41. All 84 projection updates had nonzero norms before merge. This covers 2,150,400 trainable parameters in 168 adapter tensors. The merged GGUF stores 2,516,756,480 scalars across 381 tensors. An update's size alone cannot tell us which block can safely be removed. In [v0](ko-bocho-v0.md) removing block 26 saved just 1.9% and reduced the development score from 94 to 57.

The 816 synthetic examples include 780 authored or templated examples, 24 exact tool calls verified against Qwen3.5-4B and 12 prompted Inkling 2 Mini questions. Qwen and Inkling supplied examples only. No weights came from either teacher. The [equal-step study](ko-bocho-matched.md) found no consistent advantage specific to Inkling wording. No private sessions, raw logs or HF dataset rows were used. An aggregate report helped identify failure categories. This was supervised training on assistant tokens. We used neither policy rewards nor preference optimization.

At seed 42, the selected epoch was 3 of 3, after 612 optimizer updates at 0.000025, with 12,706 target tokens per epoch. The base stayed frozen. The private output combines the adapter and BF16 base before Q4_K_M conversion. The model SHA-256 is `7594592ada2e2f90471c5f7f74c240003c646f19c847561b85cc68a87239d889` for 1,561,314,528 bytes. Both complete transfer and destination checks matched. The adapter digest is `98873154dabac71be4edae0507e571c3700dac01e321e14a4c2de46fc2a2caac`.

## What changed between fits

Each attempt restarted from the same unmodified MiniCPM5-2B revision. We froze the acceptance criteria before v1. We looked at the comparison and inventory failures between attempts, so these scores helped shape the models. The timetable and museum cases stayed separate until selection.

| Attempt | Selected epoch | Neutral questions /16 | Neutral early calls /16 | Inventory questions /16 | Inventory early calls /16 | Chat without a tool /6 | Original /100 | Comparison /48 | Sampled /144 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| v1 | 1 | 13 | 0 | 13 | 3 | 5 | 98 | 45 | 114 |
| v2 | 1 | 14 | 0 | 12 | 4 | 6 | 72 | 35 | 89 |
| v3 | 3 | 14 | 0 | 14 | 2 | 6 | 87 | 22 | 62 |
| v4 | 2 | 16 | 0 | 14 | 2 | 6 | 97 | 45 | 120 |
| v5 | 2 | 16 | 0 | 11 | 5 | 6 | 99 | 45 | 123 |
| v6 | 3 | 16 | 0 | 14 | 0 | 6 | 98 | 40 | 107 |

A strict question must name both choices and include a question mark. A request for any tool before clarification is counted separately. The six chat checks require a nonempty response without tools, followed by reading the replies. They provide little evidence about general conversation quality.

- v1 passed most existing tasks. It acted too early on three inventory cases and tried an approval request when a cluster replacement needed a handoff.
- v2 answered all six chat prompts without tools but failed every one of the 20 field reads. It sometimes echoed the requested field name before reading the source.
- v3 recovered all 20 reads. It failed all 24 bulletin tasks on the greedy comparison, including replies that claimed to have looked something up without requesting a tool.
- v4 lowered the learning rate and added examples of requesting a source, following a returned link, retrying a timeout and stopping on an empty result. Several variables changed together. This series cannot attribute improvements to any one change.
- v5 repaired a weak explanation of why to keep a second copy of a file. It met the original development and comparison thresholds, yet requested inventory lookups on five unresolved choices.
- v6 expands those distinctions to six more services. These inventory results are now a targeted regression check. A repeated question pattern can inflate an aggregate score.

## Development results and trade-offs

The automatic checks and manual review selected v6 for private testing. The adapter was reloaded before merge. The remote job continued after the connection dropped during v6 training. The final fit, selected epoch, adapter, quant and report were recovered from the same session and checked independently. The exact reload loss difference was unavailable. The export requires the difference to be within 0.01.

- Both neutral and explicit prompts produced 16/16 valid questions, 0/16 early calls, 16/16 exact file calls and 11/16 direct answers. One direct request in each condition produced a tool call. The separate inventory test recorded 14/16 questions, 0/16 early calls and 16/16 exact lookups.
- All six chat responses were nonempty and used no tool. The backup explanation was shallow. The production replacement reply mentioned confirmation but failed to explain a safe handoff. There was no claim of completed work on the unknown repair. These are six short spot checks.
- The 100 original cases gave 20/20 original, 19/20 ambiguity, 20/20 approval, 20/20 read and 19/20 direct. Cases 33 and 87 missed. These are simulated approval checks. The host must enforce permissions.
- On the earlier greedy 48, v6 passed 8/8 ambiguity, 8/8 exact records, 6/8 direct, 7/8 lookup, 8/8 retry and 3/8 missing. Cases 3, 5, 26, 40, 43, 44, 46 and 47 missed. MiniCPM5 passed 30/48 and Qwen 9/48 on this older panel. Qwen used the wrong tool on every exact record request. The [previous Modal run](ko-bocho-fonzie.md) had v0 at 44/48 and Fonzie at 31/48. v6 regressed on the greedy total against v0.
- With sampling, v6 passed 35, 30 and 42 of those same 48 requests for seeds 17, 42 and 89. The total 107/144 compares with v0's 104 and Fonzie's 90 in the previous run. v6 avoided early calls in all 24 sampled ambiguous requests. It passed only 9/24 empty-result cases and 14/24 ordinary bulletin lookups. Treating three seeds as 144 distinct requests would overstate the evidence.

## Reproduction and measurements

Use the [build recipe](../../recipes/ko-candidate.md) or the [private replay guide](../../recipes/ko-field.md). The experiments used Ko-bocho code based on `51c6a1e5baa1d5c287251dc2ffc68b3cb7bd445f`. [Peer revisions](../../scripts/ko_unseen.py), [GGUF digests](../../scripts/ko_trial.py) and the [training environment](../../configs/sft/ko-colab-current.txt) are pinned. The v6 ordered training row SHA-256 is `03158828a9bb4a08a6d2cf13a25aa5c322edeb2dceed391fdca8f6c2960f944d`.

- One NVIDIA L4, Linux, direct [llama.cpp b13209](https://github.com/ggml-org/llama.cpp/releases/tag/b13209) server, commit prefix `a48159cd9`. Flags were `--host 127.0.0.1 -ngl all -c 16384 -np 1 --jinja --reasoning off` with thinking disabled in the chat request. One slot. No speculation requested. KV cache type and Flash Attention left at unverified defaults. No external harness or real tools.
- Greedy temperature 0, seed 42. Top-p, top-k, min-p and repeat penalty used the server defaults, which were not recorded. For sampled development cases the values were 0.95, 20, 0 and 1 with temperature 1. Caps were 100 tokens per new travel or museum turn, 128 per original turn and 192 per earlier bulletin turn. Travel prompts rotate among omitted system text and two brief prompts. Museum requests have a retry and stop rule.
- Panel `journeys` uses zero-based cases 0–23 alternating ambiguous and exact IDs, 24–35 direct, 36–47 cycling through ordinary, timeout and absent titles. Panel `fresh` denotes the earlier bulletin set. Panel `original` covers cases 0–99. Run `python3 scripts/ko_field.py --panel journeys --model artifacts/ko-v6/ko-v6-full-Q4_K_M.gguf` and repeat for each approved local peer. The field kit requires both turns to succeed.
- The travel and museum transcripts contain no token or latency measurements. v6 on the greedy original panel used 83,095 prompt and 1,791 completion tokens summed across turns. Median case wall time was 232.5 ms. The earlier greedy bulletin panel used 50,689 prompt and 1,765 completion tokens, median 255 ms. Neither panel had length stops. PyTorch peak allocated memory during v6 training was 12,204,945,920 bytes. Peak inference VRAM, desktop baseline, TTFT, cached tokens, prefill and decode throughput are unknown. No 8 GB desktop fit claim follows.

## Privacy and test separation

We regenerated the 816 training rows and verified their ordered digest. The local scan found no credential or personal information patterns in those rows or the GGUF metadata. The 130,560 tokenizer entries, 129,794 merges and embedded chat template matched the pinned public tokenizer. The base model’s full pretraining corpus remains unknown.

We compared 819 training user turns with 293 distinct evaluation messages, including follow-ups. None matched exactly after normalization for case, punctuation and whitespace. No pair reached 0.80 Jaccard similarity on sets of normalized three-character substrings. The highest similarity was 0.24 on the travel and museum tasks and 0.39 on the earlier checks. The data still share task patterns. Separate wording alone does not ensure broad generalization.

## Decision

Retain v6 as a private candidate for low-autonomy, tool-aware tasks. Preserve v0 as a regression reference. Next, run the same blinded cases on a second machine and collect consented, redacted outcomes on ordinary chat, exact echo requests, citations, empty results and handoffs. Hold out whole sessions before training on any real examples. Keep evaluation participation separate from training consent. The GGUF, card and browser demo remain access restricted. The code review contains no model files or private traces.
