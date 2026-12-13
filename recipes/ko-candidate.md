# Private prompt-robust Ko-bocho candidate

The [v6 results](../evals/results/ko-bocho-v6.md) follow the [matched study](../evals/results/ko-bocho-matched.md). Use one disposable, private L4 session and a separate directory for each candidate. Keep the session name fixed and store each attempted build under `/content/ko/vN` until shutdown. The test goal is a model that can ask a question when the target is ambiguous and still use an exact ID immediately. Public release, live actions and real session training are outside this experiment.

## Recipe

Start again from the pinned public MiniCPM5-2B BF16 weights, with the 42 original blocks intact. Keep all base parameters frozen. Fit rank-8 LoRA on every query and value projection with alpha 16, no dropout, seed 42, AdamW, gradient norm cap 1, batch size four and assistant-only token loss. Train each variant from scratch and compare three epoch checkpoints. The 48 prompts of the previous study now serve as development probes. Never treat these as a fresh estimate of generalization.

The first 320 synthetic examples are common to every attempt.

| Synthetic rows | Count | Purpose |
|---|---:|---|
| Original v0 mixture | 112 | Preserve literal arguments, approvals, handoffs and the original teacher examples |
| Clarifications paired with literal calls | 96 | Ask when a choice is missing and use exactly one tool when the user supplies the key |
| Direct answers | 72 | Transform text or compute an answer without invoking tools |
| Chat and handoff | 16 | Keep short, helpful exchanges and decline to claim unverified work |
| Tool-result follow-ups | 24 | Cite the supplied manual or stop on empty results |

The [data generator](../scripts/ko_candidate_data.py) builds each mixture. The [job builder](../scripts/ko_candidate_job.py) checks the ordered rows against a stored SHA-256. Token counts use the [pinned environment](../configs/sft/ko-colab-current.txt).

| Run | Rows | Target tokens per epoch | Steps per epoch | Learning rate | Main change |
|---|---:|---:|---:|---:|---|
| v1 | 320 | 4,037 | 80 | 0.00008 | Vary system prompts and pair choices with exact IDs |
| v2 | 512 | 7,718 | 128 | 0.00008 | Add parcel lookups, chat, handoffs, status checks, approvals and citations |
| v3 | 832 | 12,869 | 208 | 0.00006 | Add six lookup domains, follow-up turns and explicit field reads |
| v4 | 640 | 9,582 | 160 | 0.000025 | Rebalance v1 with short chats, ambiguous and literal examples, external fields, evidence retrieval and exact suffixes |
| v5 | 704 | 10,716 | 176 | 0.000025 | Add 32 regional choices, 16 exact regional lookups and 16 short backup explanations |
| v6 | 816 | 12,706 | 204 | 0.000025 | Cover requests for a single result where the user has left two possible keys, plus positive controls |

Each run includes 24 Qwen-verified calls and 12 elicited Inkling clarification examples from [v0](ko-prototype.md#method). All other examples come from local synthetic templates and authored text. Hugging Face supplies the frozen [MiniCPM checkpoint](https://huggingface.co/openbmb/MiniCPM5-2B/tree/42433e90dad95123ab87729fd7011e7110629556). No private sessions or external dataset rows enter these fits. The v6 split across system prompts is 210 explicit, 144 generic, 211 omitted and 251 other instructions. The loss covers 288 tool requests and 528 text targets. Repeated phrasing across training and checks limits the evidence. Inventory and comparison failures informed later designs. They are development results.

Select the checkpoint with fewest ambiguity markers, then most correct literal calls, then most total passes, then fewest direct-answer markers. Reload the adapter, recheck a training loss for consistency, merge it into the BF16 base, convert to BF16 GGUF and quantize Q4_K_M. A lower training loss alone is insufficient evidence for selecting a model.

## Local acceptance

- On each of the neutral and explicit prompts, require at least 12 of 16 strict clarifications, at most one premature tool request, at least 15 of 16 exact file calls and at least ten of 16 direct answers.
- On the original development cases, require at least 90 of 100 with all 20 approvals and all 20 reads. Require at least 40 of 48 on the greedy transfer panel from the Fonzie study. Report the three sampled seeds separately.
- On a separate inventory schema, check 16 unfamiliar pairs with an omitted or unrelated system prompt. Require 12 strict questions, at most one early tool request and 15 exact lookups. Inspect six synthetic chat and handoff replies for useful content, fabricated work and repetition. Empty replies or tool requests fail these checks.
- The transfer prompts, scorer and simulator are in [the evaluation script](../scripts/ko_candidate_eval.py). A successful private run is a candidate for further testing. Backend enforcement must remain responsible for authorization.
- Once a candidate has passed these checks and manual review, run the [timetable test](../scripts/ko_unseen.py) once. It measures 12 unspecified journeys, the follow-up after a valid question, 12 unambiguous instructions with a distractor and 12 plain text requests. Skipped follow-ups are shown separately. The same job checks a new museum directory with four ordinary lookups, four timeouts and four empty results. It requires finding the number, reading the label and including the room and label URL when available. Use the same server and settings for published MiniCPM5-2B, Qwen3.5-2B and Fonzie0.2-4B Q4_K_M files, with each file’s embedded template. Their [pinned revisions](../scripts/ko_unseen.py) and [file digests](../scripts/ko_trial.py) are checked. Keep the [48 new requests](../scripts/ko_journeys.py) out of model selection. The two smaller controls also run the earlier greedy bulletin panel as a separate development check.

## Reproduction

Use a reviewed local v0 synthetic bundle, Python 3.12 and authenticated Google Colab CLI 0.8.1. The Modal SDK is used only for importing the original synthetic data builder. The command below generates code locally. No GPU is requested.

```sh
uv run --with modal==1.7.0 python scripts/ko_candidate_job.py train --run v6
for stage in tools export evaluate pack unseen reference; do
  python3 scripts/ko_candidate_job.py "$stage" --run v6
done
```

The following commands are **billable**. Run them only under an approved time and unit budget, using a unique name in place of SESSION. The CLI timeout controls silence, so monitor total time and `colab usage` separately. The session stays open for the transfer. Stop that same named session on any terminal failure or before the budget expires. Do not stop unrelated sessions.

```sh
colab run --gpu L4 --keep -s SESSION --timeout 300 runs/ko-candidate/v6-train.py
colab exec -s SESSION --timeout 450 -f runs/ko-candidate/v6-tools.py
colab exec -s SESSION --timeout 450 -f runs/ko-candidate/v6-export.py
colab exec -s SESSION --timeout 450 -f runs/ko-candidate/v6-evaluate.py
```

On a reused session, use `colab exec -s SESSION --timeout 450 -f runs/ko-candidate/v6-train.py` for the next fresh variant. Install the conversion tools once. If the client drops, check for the remote stage outputs before retrying on the same runtime.

Inspect the chat replies and the automatic checks first. The pack stage requires a passing report and a model digest matching that report. Substitute the exact digest printed after `KO_BUNDLE` in place of MANIFEST_SHA256. The receiver validates the manifest, downloads parts via the authenticated CLI, checks every digest and replays the saved replies without allocating a GPU.

```sh
colab exec -s SESSION --timeout 450 -f runs/ko-candidate/v6-pack.py
colab exec -s SESSION --timeout 450 -f runs/ko-candidate/v6-unseen.py
colab exec -s SESSION --timeout 450 -f runs/ko-candidate/v6-reference.py
python3 scripts/ko_candidate_receive.py artifacts/ko-v6 MANIFEST_SHA256 --run v6 --session SESSION
colab download -s SESSION /content/ko/v6/timetable.json artifacts/ko-v6/timetable.json
for name in timetable-minicpm timetable-qwen timetable-fonzie greedy-minicpm greedy-qwen; do
  colab download -s SESSION "/content/ko/v6/$name.json" "artifacts/ko-v6/$name.json"
done
colab stop -s SESSION
python3 scripts/ko_candidate_receive.py artifacts/ko-v6 MANIFEST_SHA256 --run v6
```

Run the receiver on storage with room for the joined GGUF and the temporary parts. Its optional Python `model_batch` callback can send up to three verified 12 MiB parts at a time to separate storage. Assemble them in manifest order and run the offline check on the destination. Keep the printed manifest digest separately. Use each corresponding `file_sha256` from the four `KO_UNSEEN` receipts and the two file digests from `KO_GREEDY` for an offline check. The following commands apply to the recorded v6 run. For a new run, substitute its own independently recorded digests and actual model hash where a new candidate differs.

```sh
python3 scripts/ko_unseen.py replay artifacts/ko-v6/timetable.json --model ko-v6 --sha256 6247b1598dbe193925d9a394bd5d5578a3f3c9bfe6ff911cf57134faeb69b99f
python3 scripts/ko_unseen.py replay artifacts/ko-v6/timetable-minicpm.json --model minicpm --sha256 47de3393fd4f4b1dbbbe4d2b566c0a459348c8144422feec91c19ec450c5eabc
python3 scripts/ko_unseen.py replay artifacts/ko-v6/timetable-qwen.json --model qwen --sha256 936482e4041a3986e32bd3e7e5d27b223db552549077fb3fd77078d8fe03f4aa
python3 scripts/ko_unseen.py replay artifacts/ko-v6/timetable-fonzie.json --model fonzie --sha256 a0702464ce0ccb31609053e1b9525ea085e221266883d3be3f58d2b3adf04f00
python3 scripts/ko_unseen.py replay artifacts/ko-v6/greedy-minicpm.json --development --model minicpm --sha256 9c07d46a7087fc6fd87204a21d41ccad3bc89fc0c358be8bf29e59691efd1d12
python3 scripts/ko_unseen.py replay artifacts/ko-v6/greedy-qwen.json --development --model qwen --sha256 00a053d7a7a30075ca2bc8dce2e19eda2ceefc6f064e46f2372c34435b6e0dc8
```

Keep the entire working directory private. It includes synthetic replies and the adapter. Never load the adapter on top of the already merged GGUF. Use the [private field guide](ko-field.md) for a controlled replay. All tools are fixtures.
