# Hamono decisions

| Date | Decision | Why |
|------|----------|-----|
| 2026-12-04 | OpenClaw is the primary harness; Hermes and other open harnesses are co-targets | Built by Clawtributors for open local agent setups |
| 2026-12-04 | RTX 3060 12 GB is the primary inference/benchmark target; Google Colab (L4/A100) is for training | Matches available local and cloud hardware |
| 2026-12-04 | Never put credentials or personal infrastructure details in datasets, configs, or weights | Non-negotiable safety and privacy boundary |
| 2026-12-04 | Run baselines and held-out evaluations before spending training credits | Prove the real behavioral gap first |
| 2026-12-06 | **Mission & OS-agnostic scope:** Build a low-VRAM offline tool-calling assistant across **Linux, macOS, and Windows** (not a narrow Linux-only or single-app utility bot) | OpenClaw/Hermes users run across Macs, Windows nodes, and Linux boxes |
| 2026-12-06 | **Core vs. Skills boundary:** Core weights cover cross-OS shell/files/processes, API & MCP calls, Docker, networking + **Tailscale/WireGuard**, and proactive `skills_read`/`memory_search`. Niche/personal integrations (3D printing, UniFi, Home Assistant) stay in **Skills/MCP** | Keeps low-VRAM weights sharp while letting `SKILL.md` extend to arbitrary personal hardware |
| 2026-12-06 | **Harness-agnostic out of the box:** Rely on standard harness mechanics (tool execution, `/approve` / `approval-pending`, `SOUL.md`, `SKILL.md`) without requiring upstream OpenClaw/Hermes code changes | Guarantees Hamono works immediately for anyone in a low-VRAM setup regardless of upstream adoption |
| 2026-12-06 | **Build order & modalities (`9B → 3B → 12B+`):** Build **#1 Petty** (~9B, 12 GB, **text-only**) first, **#2 Ko-bocho** (~3B, ≤8 GB, **text-only**) second, and **#3 Gyuto** (~12B+, 16–24 GB, **optional Vision**) third | Proves the primary 3060 target first while saving ~1 GB of vision-projector VRAM on 8–12 GB cards |
| 2026-12-06 | **Tier-scaled autonomy:** Strip complex/risky multi-step mutations out of **3B Ko-bocho** (~15% of dataset replaced with inspect + early handoff/escalation); **9B Petty** runs guarded multi-step loops; **12B+ Gyuto** handles deeper multi-service chains | Prevents small 3B models from guessing past their depth while keeping each tier reliable |
| 2026-12-06 | **Voice ("Hamono" default + `SOUL.md` yield):** Default to a calm, plainspoken, slightly dry-witted craftsperson in chat and crisp `symptom → check → result / next step` during tool runs (zero AI clichés), yielding cleanly whenever `SOUL.md` overrides it | Preserves warm assistant feel without wasting low-VRAM tokens on filler |
| 2026-12-06 | **Thinking policy:** `<think>` always **off** on 3B Ko-bocho; **off by default** on 9B Petty & 12B Gyuto with switchable ultra-short (`≤50` tok) reasoning for hard debugging | Eliminates pre-tool latency and KV bloat during routine turns |
| 2026-12-06 | **3-Collaborator Evidence Phase first:** Provide an **opt-in local scrub-and-tag CLI** so ~3 Clawtributors test `MiniCPM5` and `Inkling 2 Mini` across real OS/GPU setups and scrub traces locally on their own machines before sharing | Real multi-collaborator friction beats guessing failure modes in a vacuum |
| 2026-12-06 | **Two-tier privacy, no premature HF dataset commitment:** Keep scrubbed collaborator logs private; focus on strict sanitization first and defer any public Hugging Face dataset decision until later | Protects collaborator setups while keeping models and recipes community-open |
| 2026-12-06 | **v1 Petty technical path:** Target `openbmb/MiniCPM5-15B-A2.5B-SFT` (baseline unpruned `Q4_K_M` with `-ctk q8_0 -ctv q8_0` first, then QLoRA-only vs. REAP 40% expert prune `~9.5B/A2.5B`); target `lm_head.weight[id]` (not `embed_tokens`) if using `Javi0.4` surgical scaling | Verified against `MiniCPM5` (`tie_word_embeddings: false`, 2 KV heads) and local `llama.cpp-b12991` ([report](v1-evaluation-and-harness-codesign.md)) |

## Open empirical questions (to answer in Phase 1)
- Does unpruned `MiniCPM5-15B-A2.5B` (`Q4_K_M`) hold ≥24k–32k real OpenClaw context comfortably inside 12 GB VRAM on the RTX 3060, or do we trigger the REAP 40% prune (`~9.5B`) immediately for v1.0?
- Does `llama-server` (`b12991 --jinja`) cleanly round-trip `MiniCPM5`'s XML per-parameter tool calls across OpenClaw (`full`/`minimal`) and Hermes without a parser shim?
- What top failure patterns surface across the ~3 collaborators' Linux, macOS, and Windows trials?
- For #2 **Ko-bocho (≤8 GB)**, does `MiniCPM5-2B` (~1.56 GB Q4) or `Qwen3.5-4B` (~2.8 GB Q4 with MTP-2) win on cross-OS tool accuracy?
