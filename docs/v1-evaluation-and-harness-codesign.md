# v1 Technical Evaluation & Harness Co-Design Report (Go / No-Go)

> **Verdict: GO — Starting with a 3-Collaborator Evidence Phase + Unpruned `MiniCPM5-15B-A2.5B` Baseline for #1 Petty (12 GB RTX 3060).**
>
> **This is a GO for the evidence phase, not a GO to fine-tune.** The training trigger and failure-to-fix mapping live in the [Petty Go/No-Go brief](petty-go-no-go-brief.md); no SFT or preference tuning starts until the observed baseline failures are recorded and serving fixes have been tried.
>
> **Build Order:** **#1 Petty (~9B, 12 GB, text-only)** → **#2 Ko-bocho (~3B, ≤8 GB, text-only, low autonomy)** → **#3 Gyuto (~12B+, 16–24 GB, optional Vision)**.
>
> **Hardware scope:** the RTX 3060 12 GB is the reference target for Petty, not the only supported target. Sizing by model, quant, context, and memory type (NVIDIA, AMD, Apple Silicon, CPU) is in the [hardware matrix](hardware-matrix.md).

---

## 1. Mission, OS Scope & Core-vs-Skills Boundary

Hamono is an **OS-agnostic (Linux, macOS, Windows), low-VRAM offline tool-calling assistant** built for OpenClaw, Hermes, and open agent harnesses. It is **harness-agnostic out of the box** — relying on standard harness tool execution and approval gates without assuming upstream harness changes.

- **Core (in weights):** Cross-OS shell/files/processes (`bash`/`zsh` on Linux/macOS, `PowerShell`/WSL on Windows), API & MCP calls, Docker/containers, networking + **Tailscale / WireGuard**, proactive `skills_read`/`skills_search` & `memory_search`, real error/`approval-pending` recovery, and a **calm, dry-witted craftsperson default voice** (`symptom → check → result / next step` once tools fire) that yields cleanly to `SOUL.md`.
- **Skills / MCP (runtime, not memorized):** Niche or person-specific hardware/apps (3D printing, UniFi, Home Assistant, etc.). Training includes minimal trigger examples so the model loads `SKILL.md` / MCP schemas instead of guessing.

---

## 2. Lineup, Modalities, Thinking & Autonomy Ladder

| Order | Blade | VRAM Budget | Primary Pick | Modality & `<think>` | Autonomy Contract |
|---:|---|---|---|---|---|
| **#1** | **Petty** | **12 GB (RTX 3060)** | **`openbmb/MiniCPM5-15B-A2.5B-SFT`** (unpruned `Q4_K_M` vs. REAP ~9.5B prune; dense baseline: `Qwen3.5-9B`) | **Text-only**; `<think>` off by default (switchable `≤50` tok) | **Guarded multi-step:** inspect → act (via harness `/approve`) → verify; escalate after 2 failed attempts |
| **#2** | **Ko-bocho** | **≤ 8 GB** | `openbmb/MiniCPM5-2B` or `Qwen/Qwen3.5-4B` (vs. `gemma-4-e4b-it`) | **Text-only**; `<think>` **always off** | **Low autonomy:** ~15% complex/risky multi-step rows replaced with inspect + early handoff/question |
| **#3** | **Gyuto** | **16–24 GB** | `thinkingmachines/Inkling-2-Mini`, `google/gemma-4-12b-it`, or unpruned `MiniCPM5-15B` (`Q6_K`/`Q8_0`) | **Text + optional Vision**; switchable `<think>` | **Higher autonomy:** deeper multi-service/cross-OS root-cause chains & screenshot/vision diagnostics |

### Why `MiniCPM5-15B-A2.5B-SFT` Leads for #1 Petty (12 GB RTX 3060)
- **2.5B active compute + 2 KV heads + text-only:** Fits `Q4_K_M` (~9–10.5 GB) inside 12 GB *before* pruning, saves ~0.7–1.5 GB by omitting a vision projector, and uses tiny KV cache memory.
- **Inkling 2 Mini role:** At 26.4B (already pruned 384→128 experts with 3× looped middle layers and NVFP4 weights unsupported natively on Ampere), `Q4_K_M` (~15–16 GB) overflows 12 GB. Inkling 2 Mini serves as **collaborator trial comparison, offline teacher, and #3 Gyuto candidate**.
- **Verified locally:** `vendor/llama.cpp` (pinned `b12991`) compiles `llama_model_minicpm5_moe` natively (note: requires matching K/V cache types, `-ctk q8_0 -ctv q8_0`). On Colab, use OpenBMB's `train_unsloth.py` + `compat_model_code` (`~20 GiB` 4-bit QLoRA on L4; `~40 GiB` BF16 on A100).
- **Pruning vs. QLoRA-only gate:** If unpruned `MiniCPM5-15B-A2.5B` `Q4_K_M` holds ≥24k–32k real OpenClaw context inside ~10.8 GiB (leaving X11/desktop headroom), ship Petty v1.0 via QLoRA-only; otherwise run **REAP (`CerebrasResearch/reap`)** on BF16 `-SFT` dropping 40% cold experts (`160 → 96` = **~9.5B/A2.5B**, ~6 GB `Q4_K_M`) → Unsloth QLoRA (`r=16`, 1–2 epochs, `train_on_responses_only`) → BF16 merge (`--no-load-in-4bit`) → `imatrix` GGUF.

---

## 3. Collaborator Evidence Phase & Two-Tier Data Privacy

1. **3-Collaborator Field Trial (`v1.0`):** ~3 Clawtributors (covering Linux, macOS, and Windows low-VRAM setups) test `MiniCPM5` and `Inkling 2 Mini` in real OpenClaw/Hermes workflows.
2. **Opt-in local scrub-and-tag CLI:** Contributors run a local scrubber on their own machine that strips API keys, tokens, IPs, MACs, local hostnames, emails, mounts, and personal `USER.md`/`MEMORY.md` blocks *before* exporting selected episodes tagged by failure mode (`prompt-bloat`, `bad-tool-call`, `os-mismatch`, `missed-skill`, `too-verbose`).
3. **Two-tier privacy & no premature HF dataset commitment:** Collaborator traces stay private; strict sanitization is mandatory even in private staging, and any public Hugging Face dataset is deferred until sanitization and explicit opt-in are proven.
4. **Dataset composition & surgical levers (`Fonzie0.2` + `Javi0.4`):**
   - **~1,500–1,800 episodes** up to `24,576` tokens for evaluation/serving (local 12 GB QLoRA caps at 8K for 9B / 4K for 12B): **38%** direct/clarify/handoff, **52%** tool success, **10%+** real error/`approval-pending`/false-premise recovery.
   - **Curated public harness sources** are cataloged in the [dataset manifest](datasets.md) with verified row counts, licenses, and per-source filters. Public rows are resampled to the target mix; WildClawBench, ATBench-Claw, and OpenClawBench are eval-only and cannot be trained on without retiring the benchmark family.
   - **Deterministic Python checks** before any calibrated LLM judge (valid schemas, zero identical call loops, grounded entities, ≤5-answer sentence-repeat cap, zero secret/eval leaks, approval-gate correctness).
   - **Post-QLoRA token surgery (`MiniCPM5`):** Because `MiniCPM5` sets `tie_word_embeddings: false` (`vocab_size: 130560`), scale **`lm_head.weight[token_id] *= 0.84`** (not `embed_tokens`) if a single stubborn tool reflex remains.

---

## 4. Harness Co-Design: Skip vs. Bake Into Weights

| Harness Enforces in Code (**SKIP in Weights**) | Target Habits (**BAKE Into Weights**) |
|---|---|
| Tool allowlists, sandboxing (`fsWorkspaceOnly`), and runtime `/approve` gating (do **not** train pre-emptive *"May I run X?"* prose before `approval-pending`) | **Tool restraint & OS awareness:** right shell/path syntax for Linux, macOS, and Windows; inspect configs before merging edits |
| Dynamic injection of `AGENTS.md`, `SOUL.md`, `USER.md`, `MEMORY.md`, and `Runtime Context` telemetry | **Voice + `SOUL.md` yield:** Hamono craftsperson voice by default, seamless adaptation when `SOUL.md` is injected, silent consumption of `Runtime Context` |
| Session compaction, output truncation, and sub-agent event wakeup | **Proactive `skills_read` / `memory_search`:** load specialized skills (UniFi, 3D printing, HA) or MCP docs instead of guessing; never loop-poll `subagents list` |
| Prompt layout differences across main agents, sub-agents, and harnesses | **40% OpenClaw `full` / 30% OpenClaw `minimal` / 30% Hermes** split + **90/10 context distillation** |
