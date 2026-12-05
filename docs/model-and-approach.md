# Model and approach: Petty

**Not finalized.** The base model and training method are both open.

## Where we started: compressing Inkling 2 Mini

[SquidInk-Inkling-2-Mini-OpenUnc v0.1 GGUF](https://huggingface.co/vincentkoc/SquidInk-Inkling-2-Mini-OpenUnc-v0.1-GGUF)

- About 26.4B total parameters: a mixture-of-experts model with about 3.4B active, and looped middle layers.
- Already quantized. The main model file is 10.8 GiB before runtime overhead, which leaves very little room for KV cache on a 12 GB RTX 3060.
- It's strong on agentic coding benchmarks (SWE-bench, DeepSWE, MCP Atlas).

### Why we're not deep-pruning it
- A true ~9B parameter count means aggressive expert pruning plus heavy healing or distillation. The original team trained on about 1T tokens.
- 100 hours of Colab A100 is enough for a light specialist fine-tune, but not for high-fidelity recovery after a deep prune.
- Lower quants (for example Unsloth `UD-Q2_K_XL`) shrink the file but not the compute or quality tradeoff. That's still worth baselining.

## Preferred direction: Petty, an 8–9B student

- Fine-tune **Petty**, a student of about 8–9B that fits the RTX 3060 comfortably, with room for context.
- Inkling 2 Mini is a candidate **teacher**: generate and score trajectories with it, then train Petty on the good ones.
- The method is still open: SFT on trajectories, LoRA or QLoRA versus a full fine-tune, and whether to add preference or RL tuning later.

## Candidate bases for Petty (to evaluate, not chosen)
- TBD. Look for 8–9B models with permissive licenses and strong native tool calling.
- Selection criteria: tool-call quality in the baselines, license, context length, VRAM at the target quant, and tokenizer and chat-template support in llama.cpp.

## Fallback
- If Petty can't beat it, serve an Inkling 2 Mini quant with existing LoRAs (Pi-adapted, Tess-style) and specialize lightly on top.
