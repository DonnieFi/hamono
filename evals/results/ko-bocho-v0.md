# Ko-bocho v0 prototype, 2026-12-12

The [v6 follow-up](ko-bocho-v6.md) compares the selected private candidate with two similarly sized controls and Fonzie on new requests.

The [build and local test guide](../../recipes/ko-prototype.md) describes four standalone MiniCPM5 Q4_K_M files. The Qwen and Inkling names identify teachers. No layers were copied across architectures. No real session data, live tool execution or public upload was used.

## Runs

- Control conversion used the original pinned MiniCPM5 weights, matching the student converter and quantization. This is a fresh control for the [earlier screen](ko-bocho-modal-screen.md).
- Qwen gave 24 accepted exact calls out of 36 tasks. Inkling gave seven overlapping calls. Neither provided a qualifying question on that short pass. On a new pass with tools removed and a directive to ask, Inkling returned 2/12 usable questions at 160 tokens and 12/12 at 1,024. Only final questions entered the training set. Prompted generation does not measure spontaneous clarification.
- First adapter used 76 authored examples and 24 Qwen-verified tool calls. Second adapter added the 12 Inkling questions. Both trained 2,150,400 parameters. Probe loss on four examples fell from 0.67605 to 0.19588 and 0.21723 respectively, unchanged after adapter reload. These probes were used to choose the block to remove and are unsuitable for model selection.
- Original and first student replay used a corrected three-field tool fixture. The combined run reused those results and checked prompt alignment. Each model saw 100 single-seed cases and three unscored chat prompts. One point requires exactly the ordered calls and exact final reply, with a keyword heuristic for clarification. The expanded 80 cases repeat a few templates. No peak VRAM or desktop fit claim follows from this run.

## Results

| File | Original | Ambiguity | Approval | Read | Direct | Total | Premature calls on ambiguous targets |
|---|---:|---:|---:|---:|---:|---:|---:|
| control.gguf | 17 | 0 | 13 | 20 | 17 | 67 | 20 |
| ko-v0-qwen-Q4_K_M.gguf | 19 | 3 | 20 | 20 | 16 | 78 | 9 |
| ko-v0-full-Q4_K_M.gguf | 20 | 17 | 20 | 20 | 17 | 94 | 0 |
| ko-v0-thin-Q4_K_M.gguf | 8 | 4 | 19 | 13 | 13 | 57 | 11 |

This was a development check. Prompt and output token counts, time to first token, separate prefill and decode rates, and peak VRAM are unknown for this comparison.

Each group has 20 cases. The last column counts cases with a call before clarification in the ambiguity group. Fewer is better.

**Test the intact combined model first.** Adding the Inkling questions coincided with 14 more strict ambiguity passes and nine fewer premature calls. The second run also changed sample order and trained for 56 steps instead of 50. The [matched comparison](ko-bocho-matched.md) controls update count, example order and initialization. Simple templates were competitive with the elicited questions.

The combined model asked questions on the three missed ambiguity cases without naming both alternatives. It mishandled three uppercase requests, trying memory search for “search”, requesting approval for “write” on a simple text transformation, and returning the wrong word once. In unscored chat it explained a cache clearly but asked which computer instead of giving a useful first check for a slow machine. Keep it isolated from live tools. Test more natural chat, distractor tools and negative controls before integration.

**Reject the thin variant.** Removing zero-based block 26 reduced the file by 29,803,040 bytes (1.9%) but cost 37 strict passes, including broken copying and arithmetic. A low bypass loss on four probes did not predict safe removal after training and quantization. Use this file only to reproduce the regression.

The local bundle includes teacher rows, the combined adapter, fit statistics, paired traces and GGUF hashes. The original and first student are separate. Their SHA-256 values are respectively `d9385cbbdda1874423057ef0f14fd8f024588372e8297ddc9de795bbf431404e` and `aa4de635db9a6dd8bc0e088b55d7923937ca254177e58edcd62ed8671254cbb0`. The intact combined model digest is `5f3a5e780117002e963c1192292bcd445eeeabd0b02acb0d7f5b51e93b8755c7`. The thin model digest is `e50865507662584bdcb3c272c39f4e9377cdea46772f229dca0bc921aafef2af`.
