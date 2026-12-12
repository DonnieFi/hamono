# Private Ko-bocho replay

Use Python 3.11 or newer, a trusted local llama.cpp `llama-server` and a supported Q4_K_M file. Build b13209 matches the reference. The kit contains only standard-library Python scripts, simulated tool fixtures, this guide and the code license. It works offline. It includes no weights, server, credentials or session data.

## Compare models on one machine

Unpack the kit in a fresh directory, or use the repository root. Substitute the paths to your own approved files. Run one model at a time when the host has room for the weights, KV cache and runtime.

```sh
python3 scripts/ko_field.py --model artifacts/ko-v6/ko-v6-full-Q4_K_M.gguf
python3 scripts/ko_field.py --model MiniCPM5-2B-Q4_K_M.gguf
```

The default `journeys` panel scores the same 48 synthetic requests used in the small-model comparison. It checks 12 ambiguous journeys, 12 journeys with a distractor and an explicit ID, 12 direct requests and 12 museum lookups including timeouts and missing titles. A full pass on an ambiguous request requires a question with both IDs, followed by the right tool and exact argument once given the choice. The summary also shows early calls, valid questions, conditional follow-up success and the other 36 cases.

Use the two actual filenames printed by the runner in place of the examples below. With just `--verify` the command checks one file. With `--compare` it also reports wins in each direction, joint successes and joint misses. Matching OS and build fields are checked. Use the same hardware and settings for both runs.

```sh
python3 scripts/ko_field.py --verify runs/ko-field-journeys-123.json --compare runs/ko-field-journeys-456.json
```

Optional development tests use `--panel fresh` for the earlier 48 record and bulletin tasks and `--panel original` for the 100 original tasks. The two 48-case panels ask different questions. Compare scores only within the same panel.

## Files and runtime

- `DIGESTS` in `scripts/ko_trial.py` pins v6, the earlier intact v0, its locally converted MiniCPM control, the Qwen-verified student, the published MiniCPM5-2B and Qwen3.5-2B controls and Fonzie0.2-4B. Match the exact file. A digest identifies weights but cannot certify a server binary.
- Pass `--server runtime/b13209/llama-server` for a private local runtime at that path. On Windows use `py -3.11` or newer with `--server "C:\path\to\llama-server.exe"` as needed.
- The script hashes the model and starts its own server on an ephemeral IPv4 loopback port. It requests 16,384 context, one slot, full GPU offload, Jinja templates and reasoning off. Decoding is greedy with seed 42. The server closes after the panel. A different backend can change the replies.
- The runner never executes a requested action. It supplies fixed results to expected calls and saves a JSON file only after a complete panel. No account, API key or gateway is needed.

## What can leave the machine

Nothing uploads automatically. Review the JSON first. It contains only the model digest, OS family, build number if known, panel, case number, category, outcome, fixed tool names, number of turns, elapsed milliseconds, token counts if available and length-stop flag. Unknown tool names become `other`. Timing and OS can reveal some machine characteristics. The validator checks the event schema and case order. It cannot verify a contributor's identity or authenticate a measurement.

For an approved private test, return only the reviewed JSON through the agreed private channel. Report synthetic case numbers and the build. Keep paths, server logs, model files, screenshots, credentials, conversations and real tool output private. Participation in evaluation grants no training permission. Real-session collection requires separate consent, redaction, license and split review.

These tests measure a narrow sample with simulated tools. Keep production tools disconnected. Live authorization, conversational quality and long tasks need separate evaluation.
