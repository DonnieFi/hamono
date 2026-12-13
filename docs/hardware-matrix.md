# Hardware matrix — model size to GPU / Mac / CPU

> **Status: planning estimates, 2026-12-07.** These are sizing guides, not benchmark results. Measure with `llama-server` logs and `nvidia-smi`/`rocm-smi` before locking a configuration. The RTX 3060 12 GB is the reference target, not the only target.

## Private test files

| Build | Q4_K_M file only | Target GPU memory |
| --- | ---: | ---: |
| Ko-bocho v6 | 1.56 GB (1.45 GiB) | 8 GB or less |
| Petty 99/24 | 5.97 GB (5.56 GiB) | 12 GB |

Petty keeps 9.82B parameters in storage even though only about 3.18B are active per token. The targets are still under test. [Try recorded replies](https://hamono-readme.static.hf.space/review.html) without running either file.

## Quick sizing rule

For a first-pass lookup:

| Precision | Rough weight size | Notes |
|---|---:|---|
| `Q4_K_M` | **~0.6 GB per 1B total params** | MoE uses **total** params for weights; active params drive speed |
| `Q8_0` | **~1.1 GB per 1B total params** | Better fidelity, roughly double Q4 |
| `BF16` | **~2.0 GB per 1B total params** | Training/merge precision |

Then add:

- **KV cache:** `2 × layers × KV heads × head_dim × context × bytes`. Use `q8_0` K/V where supported. GQA models with few KV heads (MiniCPM5 has 2) are much cheaper than the parameter count suggests.
- **Runtime overhead:** ~0.8–1.5 GiB for `llama-server`, CUDA/ROCm/Metal buffers, and the OS compositor.
- **Desktop margin:** 1–2 GiB on a display GPU. A “12 GB” card is not a 12 GiB budget.
- **Context:** 8K is the safe default on 8–12 GB; 16K on 12–16 GB; 32K only when measured under the ceiling. Long context is a separate cost from weights.

## Model-size anchors (estimates)

| Model | Total / active | Q4 weights | Q8 weights | BF16 | Practical note |
|---|---:|---:|---:|---:|---|
| Ko-bocho 3B class | 3B | ~1.8–2.2 GB | ~3.3–3.8 GB | ~6–7 GB | 6–8 GB GPU is enough |
| Qwen3.5-9B | 9B | ~5.4–6.0 GB | ~9.5–10.5 GB | ~18 GB | 12 GB card comfortable at 16K Q4 |
| MiniCPM5-15B-A2.5B | 15B / 2.5B | ~9.0–10.0 GB | ~15–17 GB | ~30 GB | 12 GB tight; 16 GB comfortable; field run 11.15 GiB at 32K incl. desktop |
| Petty REAP ~9.5B | 9.5B / 2.5B | ~5.5–6.5 GB | ~9.5–11 GB | ~19 GB | 12 GB card with headroom |
| Gemma 4 12B | 12B | ~7.0–7.8 GB | ~12–14 GB | ~24 GB | 12 GB tight at 16K; 16 GB better |
| Ministral 3 8B | 8B | ~4.6–5.2 GB | ~8.5–9.5 GB | ~17 GB | 12 GB comfortable |
| Ministral 3 14B | 14B | ~7.8–8.8 GB | ~14–16 GB | ~27 GB | 12 GB tight; 24 GB comfortable |
| Gyuto 12–15B class | 12–15B | ~7–9 GB | ~13–16 GB | ~24–30 GB | 16 GB is the comfortable floor for Q4 |
| Inkling 2 Mini | 26.4B / 3.4B | ~15–16 GB (repo estimate) | ~26–28 GB | ~52 GB | 24 GB minimum for Q4; 32 GB better |
| Future 27B long-knife | ~27B | ~15–17 GB | ~27–30 GB | ~54 GB | 24 GB tight; 32 GB comfortable |

All weights are estimates. In the [Windows field panel](../evals/results/2026-12-07-windows-ambiguity.md) at 34,816 context on an RTX 4070 SUPER, peak board readings including desktop were **11,474 MiB (MiniCPM5 SFT)**, **11,513 MiB (post-RL)**, and **7,961 MiB (Qwen3.5-9B)**. Only Qwen was below the memory ceiling; none passed the ambiguity cases.

## Discrete GPU lookup (NVIDIA and AMD)

| Total VRAM | Example cards | 3–4B | Petty 9B Q4 | MiniCPM5 15B-A2.5B Q4 | Gyuto/Inkling |
|---:|---|---:|---:|---:|---:|
| **6–8 GB** | RTX 3050 8 GB, RTX 4060 8 GB, RTX 3060 Ti 8 GB, RX 6600 8 GB | ✓ 8K | ◐ 4K only; not recommended | ✗ | ✗ |
| **10–12 GB** | RTX 3060 12 GB, RTX 4070 12 GB, RX 6700 XT 12 GB | ✓ 16K | ✓ 16K | ◐ 8–16K; measure; 32K over 10 GiB | ✗ / 12B Q4 8K tight |
| **16 GB** | RTX 4060 Ti 16 GB, RTX 5060 Ti 16 GB, RTX 5070 Ti 16 GB, RTX 4080 16 GB, RX 9060 XT / 9070 XT 16 GB | ✓ 32K | ✓ 32K | ✓ 16K; 32K only if measured under ceiling | ◐ 12B Q4 16K; Inkling Q4 not comfortable |
| **24 GB** | RTX 3090, RTX 4090, RX 7900 XTX 24 GB | ✓ | ✓ | ✓ Q6/Q8; 32K+ | ✓ 12B Q8; Inkling Q4 16K |
| **32 GB** | RTX 5090 32 GB, Radeon AI PRO R9700 32 GB | ✓ | ✓ | ✓ BF16/Q8 | ✓ Inkling Q5/Q6; 27B Q4 |
| **48 GB** | RTX 6000 Ada, RTX A6000 48 GB | ✓ | ✓ | ✓ BF16 | ✓ 27B Q8; 35B Q4 |
| **80–96 GB** | A100 80 GB, H100 80 GB, RTX PRO 6000 96 GB | ✓ | ✓ | ✓ BF16 + long context | ✓ 35B Q8; 70B Q4 |

Notes:

- `✓` means likely comfortable at the stated precision/context; `◐` means measure, it is close; `✗` means do not target it.
- 8 GB cards can run a 9B Q4 at a few K context, but not Petty’s guarded multi-step workload or 16K context.
- 12 GB is the reference Petty target, but **10 GiB total** is the ship gate. A 12 GB card with 11 GiB used fails the gate.
- Newer cards need matching CUDA kernels (`sm_120` on RTX 50-series/Blackwell, `sm_89`/`sm_86` on RTX 40/30). Use a current `llama.cpp` build and verify the kernel path before reporting numbers.
- AMD support depends on ROCm version and card generation; Vulkan is the fallback. Record the ROCm/Vulkan version and measure per card rather than assuming.

## Apple Silicon (unified memory)

Macs share memory between CPU and GPU. Reserve 4–8 GB for macOS and apps; the usable GPU budget is roughly 60–75% of total unified memory, not the full number.

| Unified memory | Likely fit | Petty 9B Q4 | MiniCPM5 Q4 | Gyuto/Inkling |
|---:|---|---:|---:|---:|
| **16 GB** | M1/M2/M3/M4 base | ✓ 8–16K | ◐ 8K, tight | ◐ 12B Q4 8K; Inkling ✗ |
| **24 GB** | M2/M3/M4 Pro 24 GB | ✓ 16K | ✓ 16K | ◐ 12B Q6; Inkling Q4 8K tight |
| **32 GB** | M2/M3/M4 Pro/Max 32 GB | ✓ 32K | ✓ 32K | ✓ 12B Q8; Inkling Q4 16K |
| **64 GB** | M2/M3/M4 Max 64 GB | ✓ | ✓ | ✓ Inkling Q6/Q8; 27B Q4/Q5 |
| **128 GB** | M3/M4 Max/Ultra 128 GB | ✓ | ✓ | ✓ 35B BF16/Q8; 70B Q4 |

Notes:

- Use Metal-backed `llama.cpp`; check `recommendedMaxWorkingSetSize` and keep room for the OS.
- Unified memory bandwidth is below a discrete 24–48 GB GPU; capacity fits, speed may not.
- 16 GB Macs are not a Petty “comfortable” target for MiniCPM5; they are fine for Qwen3.5-9B Q4 at modest context.

## CPU-only

| System RAM | Practical model | Note |
|---:|---|---|
| 8 GB | 3B Q4 at short context | Expect slow decode; not a Petty target |
| 16 GB | 3–4B Q4/Q5 | Usable for tests, not multi-step ops |
| 32 GB+ | 9B Q4 at short context | Decode is CPU-bound; measure before promising |

CPU-only is out of scope for Petty v1’s guarded multi-step target. It remains a fallback for Ko-bocho-class models.

## Training vs serving

The 10 GiB ceiling is **serving only**. Training and preparation may exceed it:

| Hardware | Training role |
|---|---|
| RTX 3060 12 GB | 9B QLoRA at 8K; 12B QLoRA at 4K; no full MiniCPM5 15B training |
| RTX 4090/3090 24 GB | 9B QLoRA at 16K; 12B QLoRA at 8K; serve-only for 15B MoE |
| L4 24 GB | 9B/12B QLoRA; 500-row smoke; 15B MoE QLoRA with care |
| A100 40/80 GB | MiniCPM5 15B QLoRA, BF16 merge, REAP prune, larger teacher jobs |
| RTX PRO 6000 96 GB / H100 | BF16 teacher generation, full-precision checks, long-context evaluation |

Always record the exact GPU, driver, runtime commit, quant, context, KV type, and peak memory. “It fits” without those fields is an anecdote.

## What to measure for a new card

```sh
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader
nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -lms 100
# AMD
rocm-smi --showmeminfo vram
# macOS
system_profiler SPHardwareDataType SPDisplaysDataType
```

Then run the same model/quant/context with `llama-server` and record:

- peak VRAM/RAM in MiB, including desktop baseline
- prompt/output tokens
- cold/warm TTFT
- prefill and decode tok/s separately
- whether the configuration stays under the 10 GiB serving gate

See [`evaluation-plan.md`](evaluation-plan.md#measurement-standard-field-reports-and-benchmarks) for the reporting standard.
