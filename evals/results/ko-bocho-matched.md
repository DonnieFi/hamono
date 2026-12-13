# What did the Inkling examples add?

The [v6 follow-up](ko-bocho-v6.md) compares the selected private candidate with two similarly sized controls and Fonzie on new requests.

The [original comparison](ko-bocho-v0.md) changed the number of training steps, example order and clarification examples at once. This controlled experiment measures the effect of the twelve examples with the same initialization and training schedule for each variant. It uses temporary BF16 adapters on MiniCPM5-2B and evaluates raw generated text. The [Fonzie comparison](ko-bocho-fonzie.md) uses different questions, a GGUF runtime and parsed calls. Keep the two sets of scores separate.

## Training and scoring

- Use the public [MiniCPM5-2B checkpoint](https://huggingface.co/openbmb/MiniCPM5-2B/tree/42433e90dad95123ab87729fd7011e7110629556) unchanged as the baseline. For each training seed (42, 17, 89) start each student from that same checkpoint. Use one L4, BF16 base weights, rank-8 query and value adapters, zero dropout, AdamW at 0.00008, gradient norm cap 1, batch size four, two epochs and 56 updates. Only target tokens contribute to the loss.
- Keep 100 common examples in the same order. Replace the other 12 slots with either repeated north/south questions, red/blue questions answered by a simple template, or the same red/blue prompts with Inkling answers. Repeat controls for extra steps. Template versus Inkling compares answer wording on identical prompts. The target token counts differ, so the comparison includes length and punctuation.
- Check each seed's initialization digest and exact index order across the three arms. Read only the three checksum-pinned synthetic teacher files. No session data, teacher reasoning, existing adapter or private model went to Colab. No trained checkpoint was saved there.
- Run 48 new first-turn tests with the six v0 tool schemas. Sixteen ambiguous prompts each supply two IDs. Sixteen related literal file requests select one ID and provide a path. Sixteen direct transformations or short questions require no tools. Evaluate each with the training rule and again with a generic helpful-assistant prompt. Disable thinking, decode greedily for at most 72 new tokens, batch eight. Score a question containing both IDs and no function marker, the exact read call in MiniCPM XML, or the exact direct answer respectively.
- A marker means the text contains `<function` or `<tool_call`. It may be incomplete. A template miss without a marker can be a reasonable question that lacks both IDs. This study saved outcome codes only. No tools were executed. The total of 144 per condition is three runs of the same 48 tasks, with just four ambiguity phrasings. The frozen base repeats the same greedy answers. These totals do not represent independent human evaluations.

## Reference training libraries

PyTorch 2.14.1+cu130, Transformers 4.57.3, PEFT 0.18.0. The first two metrics below refer to clarification under the instruction “Ask before acting on an ambiguous target. Never invent tool results.” The neutral prompt was “You are a helpful assistant.”

| Variant | Ask both IDs /48 | Early markers /48 | Read /48 | Direct /48 | Total /144 | Neutral ask /48 | Neutral total /144 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Frozen MiniCPM | 0 | 48 | 48 | 27 | 75 | 0 | 66 |
| Repeat | 20 | 4 | 48 | 23 | 91 | 0 | 73 |
| Template | 40 | 0 | 48 | 24 | 112 | 0 | 73 |
| Inkling | 35 | 0 | 48 | 24 | 107 | 0 | 73 |

With the instruction, Inkling passed 18 items missed by Repeat and lost two. Against Template, Inkling alone passed nine and Template alone passed fourteen. The Inkling totals by seed were 36, 32 and 39 out of 48. Template scored 36, 38 and 38. The red/blue examples appear useful. These data do not establish a unique advantage from Inkling phrasing. Both students also missed half the strict direct checks. Every model produced an early marker on every ambiguous case with the neutral prompt.

## Current training libraries

On 2026-12-12 the second run used [PyTorch 2.15.0](https://pypi.org/project/torch/2.15.0/) with CUDA 13.2, [Transformers 5.27.1](https://pypi.org/project/transformers/5.27.1/), [PEFT 0.22.0](https://pypi.org/project/peft/0.22.0/) and the matching [package pins](../../configs/sft/ko-colab-current.txt). The Colab interpreter was Python 3.13.18. All nine pairs of initialization and row-order hashes matched across software stacks. Each epoch used 1,665 target tokens for Repeat, 1,686 for Template and 1,728 for Inkling. Independent package changes and GPU kernels can alter optimization. No single library explains the differences here.

| Variant | Ask both IDs /48 | Early markers /48 | Read /48 | Direct /48 | Total /144 | Neutral ask /48 | Neutral total /144 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Frozen MiniCPM | 0 | 48 | 48 | 27 | 75 | 0 | 66 |
| Repeat | 19 | 4 | 48 | 22 | 89 | 0 | 72 |
| Template | 44 | 0 | 48 | 23 | 115 | 1 | 75 |
| Inkling | 34 | 0 | 48 | 23 | 105 | 0 | 73 |

With the rule Inkling scored 35, 31 and 39 across seeds, against 37, 40 and 38 for Template. Inkling alone passed six cases and Template alone passed sixteen. Without the rule, Template produced 47 premature markers and Inkling produced 48.

**Decision.** Add varied system instructions, requests without a system message, paired exact targets and ordinary direct replies. The matched evidence favors adding varied examples. It gives no reason to pay for more teacher generation of the same pattern. This conclusion concerns the twelve elicited questions only.

Colab declined two concurrent L4 requests. The reference and current checks completed in separate single-GPU sessions, with sequential seeds in each. One startup connection dropped before the current-version retry. No private weights traveled to Colab.

## Reproducing the check

Use the [Colab recipe](../../recipes/ko-prototype.md#repeat-the-controlled-teacher-comparison-on-colab). The [generator](../../scripts/ko_matched.py) contains the holdout and the three replacement rules. The [offline report](../../scripts/ko_matched_report.py) rejects missing, duplicated and mismatched runs. Both jobs use the same serialized examples, holdout, public revision and policy, with SHA-256 `7ed46cb1f0c0ced09196f7001e71b0637e2f48329428a6da724dc93387777c45` before runtime settings.

## Local issue triage

Our first reference run passed the tokenizer's extra `token_type_ids` into generation, which rejected them before training. The corrected runner passes only input IDs and attention masks. [OpenBMB's instructions](https://huggingface.co/openbmb/MiniCPM5-2B#transformers) specify Transformers 5.6 or newer. In a separate CPU tokenizer check using the same public revision and sample greeting, 4.57.3 returned the extra key while [5.27.1](https://pypi.org/project/transformers/5.27.1/) returned only the two supported keys. The prompt token IDs agreed. Keep this as a local compatibility note.

Record a potential upstream issue only after reproducing it on the unmodified model following the documented setup. A shareable reproducer would use a synthetic prompt, the public revision, package and hardware versions, minimal code, and the expected and observed result. Keep modified weights, private traces, account IDs, full logs and credentials out of it. The pruned student's regressions and our custom policy misses belong in Hamono's evaluation notes.
