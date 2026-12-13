# Ko-bocho local prototype

This guide covers v0. For the current private candidate see the [v6 comparison](../evals/results/ko-bocho-v6.md) and [build recipe](ko-candidate.md).

Use the self-contained Q4_K_M GGUFs for an initial test. The three tuned files already include their adapters. All four files share a tokenizer and a text-only MiniCPM5 backbone. Start with the intact combined model. The [private replay guide](ko-field.md) provides a scored test with simulated tools.

## Try it when the host has headroom

From the repository root, use llama.cpp b13209 or a compatible build. Start one file at a time on loopback. The run below uses the full 42-block tuned variant. Replace the filename with `ko-v0-thin-Q4_K_M.gguf` for the pruned candidate or use `artifacts/ko-v0/control.gguf` for the original checkpoint.

```sh
llama-server -m artifacts/ko-v0/bundle/ko-v0-full-Q4_K_M.gguf \
  --host 127.0.0.1 --port 8099 -c 16384 -np 1 --jinja --reasoning off
```

In another terminal, test plain chat without connecting real tools.

```sh
curl --fail-with-body http://127.0.0.1:8099/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"What is a backup snapshot? Give me one short sentence."}],"temperature":0,"max_tokens":128,"chat_template_kwargs":{"enable_thinking":false}}'
```

Keep writes and real credentials disconnected. This experiment checks simulated actions. A model asking for permission cannot enforce it. Keep authorization in the host application.

## Reproduce on Modal

These stages allocate billable resources. Set `HAMONO_KO_VOLUME` to a new private volume name for a separate experiment. Existing paths on a reused volume can be overwritten. The public model downloads happen inside Modal. Keep `ko_build.py`, `modal_small.py` and `ko_cases.py` together in `scripts/`. Export the same value for the build, fetch and comparison commands. The default is `hamono-ko-v0`. No HF write token or local logs are required.

```sh
export HAMONO_KO_VOLUME="hamono-ko-$(date +%s)"
for stage in prepare control ink qwen clarify qfit build; do
  uv run --with modal==1.7.0 modal run scripts/ko_build.py --stage "$stage" || break
done
```

The qfit stage trains and exports the MiniCPM comparison with Qwen as its only outside teacher. The last stage runs `fit`, `export` and `replay` in sequence. Rerun just the failed stage if necessary. CPU conversion uses the same llama.cpp image for the control and both variants. The private volume contains the original HF snapshot, adapter, merged checkpoint, control GGUF and output bundle. Download into an empty directory.

```sh
mkdir -p artifacts/ko-v0
uv run --with modal==1.7.0 modal volume get "$HAMONO_KO_VOLUME" /control.gguf artifacts/ko-v0/control.gguf
uv run --with modal==1.7.0 python scripts/ko_fetch.py
python3 scripts/ko_report.py artifacts/ko-v0/bundle
```

## Method

- Generate 36 first-turn prompts per teacher. Accept exact structured calls or short clarification questions naming both options. Prefer Qwen calls and explicitly elicited Inkling questions. The second Inkling pass asks for a question and exposes no tools. The filter is syntactic. Check teacher outputs before reuse.
- The 112 examples consist of eight authored chat and handoff replies, 48 templated first turns, 20 follow-ups using fake tool results, 24 canonical calls whose function and arguments Qwen matched exactly, and 12 explicitly prompted Inkling questions. Seven Inkling calls overlapped with the Qwen examples and were deduplicated. No teacher reasoning traces were used. Hugging Face supplied public checkpoints. No HF dataset or real session entered training.
- Bypass each of the 42 original blocks in turn. Measure the change in mean target-token loss on four probes. Among interior blocks, choose the lowest delta for a single experimental removal. This small set cannot identify a dedicated chat layer.
- Keep all 42 MiniCPM5 blocks, numbered 0–41, and freeze the original parameters. Fit rank-8 LoRA (alpha 16) on each attention query and value projection, for 168 A/B tensors and 2,150,400 trainable parameters. There is no layer transfer from Qwen or Inkling. Use assistant-target cross-entropy and AdamW for two epochs, learning rate 0.00008, batch size four, seed 42. The 56 updates are supervised. Evaluator scores supply no gradients or rewards. Check finite gradients and probe loss after reloading, merge into BF16, then export intact and one-block-pruned Q4_K_M models. No additional healing after pruning.
- Replay 20 original cases plus four groups of 20 related synthetic variations and inspect three chat responses. Count exact matches. These are development checks with repeated patterns and one seed. They cannot establish deployment safety, general chat quality, or a particular teacher's causal effect.

## Comparison files

The Qwen label identifies a teacher. All files run independently on the same MiniCPM5 backbone. The original and Qwen-only files from the initial run are stored beside the bundle. To fetch the Qwen-only variant separately, run the following from the repo root.

```sh
uv run --with modal==1.7.0 modal volume get "$HAMONO_KO_VOLUME" /qonly/ko-v0-qwen-Q4_K_M.gguf artifacts/ko-v0/ko-v0-qwen-Q4_K_M.gguf
```

The original run used `initial` to score the first two models before the longer Inkling pass completed. The `finish` stage trained and exported the second adapter and appended results for the two new GGUFs after checking the prompt list against the saved replay. For a fresh build use `build`, which reruns all four files.

## Repeat the controlled teacher comparison on Colab

This is a separate BF16 experiment. It trains temporary adapters on a public MiniCPM checkpoint. Each invocation uses one disposable L4 for all three training seeds, then releases it. The generated job contains only the fixed synthetic examples, evaluation fixtures and public checkpoint ID. The job reads no local checkpoint weights, saves no adapter and sends no reports to Hugging Face. Keep its generated script and console log private.

Use Python 3.12, the Modal SDK 1.7.0 to import the original sample builder, and an authenticated Google Colab CLI 0.8.1 on the local path. No Modal function runs here. The archived teacher JSON files must match their recorded hashes exactly. Verify the generated payload locally before any paid run.

```sh
uv run --with modal==1.7.0 python scripts/ko_matched.py artifacts/ko-v0/bundle runs/ko-preview.py
```

The following example **uses credits**. Set minutes and compute units to the approved remaining allowance. The runner polls account-wide usage including any unrelated sessions. The budget check uses the larger of balance loss and peak observed hourly rate multiplied by elapsed time. It sets aside time for cleanup. Colab reporting can lag. This is a local guard, with no provider-side billing guarantee. Each invocation gets a new budget so adjust the limits for retries.

```sh
uv run --with modal==1.7.0 python scripts/ko_colab.py artifacts/ko-v0/bundle --minutes 25 --units 7
python3 scripts/ko_matched_report.py runs/ko-current-EXPERIMENT_ID/console.log
```

Substitute the actual directory name in the second command. The [current package pins](../configs/sft/ko-colab-current.txt) install into a disposable virtual environment. For the older training libraries add `--stack reference` to the preview or runner. That mode uses Colab's bundled PyTorch. Report validation requires a recorded runtime combination, all three seeds, two epochs and 56 updates per fitted arm, identical initialization and sample order within each seed and complete evaluation groups. Replays on newer Colab images may require recording a new runtime combination.

The Modal commands above retain the historical training and conversion versions to reproduce v0. Do not replace the original bundle when testing a different software stack. Recheck adapter reload, the merged checkpoint, quantized file and identical fixtures before treating a new export as a release candidate.
