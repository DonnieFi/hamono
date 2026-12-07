1. A stratified 500-row subset of the Petty training mix is materialized with a manifest excerpt; no eval scenario or ShellBench row is included.
2. The selected base from docs/evidence/petty-v1/model-selection.md (MiniCPM5-15B-A2.5B-SFT or Qwen3.5-9B) runs one epoch QLoRA r=16, max_seq_length 8192, train_on_responses_only, using the matching OpenBMB train_unsloth.py + compat_model_code (MiniCPM5) or the Unsloth Qwen path, with finite loss and no NaN on Colab L4 or A100. If the 500-hour budget allows, smoke both bases and record the paired result; only the selected base advances.
3. The adapter is merged into BF16 with --no-load-in-4bit; the merged checkpoint SHA-256 and the Q4_K_M GGUF SHA-256 are recorded.
4. The GGUF loads in vendor/llama.cpp b12991 llama-server on the RTX 3060 with q8_0 K/V and answers 10 tool-call prompts with valid JSON and correct required arguments.
5. Peak VRAM is ≤10.0 GiB total including desktop apps (no headless exception in v1); no OOM. evals/results/petty-smoke500.md records the table and exact commands.
6. Artifacts live in a private HF repo; nothing is published publicly.
