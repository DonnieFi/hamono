# OpenClaw & Hermes integration plan

> **Status: Prompt surfaces verified against local OpenClaw source; live `MiniCPM5` tool round-trip pending Task 1 baseline.**
> See the full [v1 Evaluation & Harness Co-Design Report](v1-evaluation-and-harness-codesign.md).

## Target harnesses (40 / 30 / 30 co-design)
Hamono trains across three real harness prompt surfaces so a single model works as a main agent, a scoped sub-agent, and across external harnesses:
- **40% OpenClaw `full` mode** (`promptMode: "full"` in `src/agents/system-prompt.ts`)
- **30% OpenClaw `minimal` mode** (`promptMode: "minimal"` used by sub-agents/workers where `Execution Bias`, `Memory`, `Docs`, `Owner`, and `Model Aliases` sections are omitted)
- **30% Hermes Agent** (`NousResearch/hermes-agent` `Stable → Context → Volatile` prompt layout + `SKILL.md` + `§`-delimited `MEMORY.md`)

## Serving on RTX 3060 12 GB
- A local `vendor/llama.cpp` checkout (CUDA 12.8, pinned `b12991`) already includes compiled `llama_model_minicpm5_moe` support.
- Serve with matching KV cache quantization (`-ctk q8_0 -ctv q8_0` — required because `minicpm5_moe` enforces equal K and V head byte sizes), `--jinja`, `flash_attn`, and `enable_thinking: false` by default (`temp: 0.2`, `top_p: 0.8`, `top_k: 20`).
- Local OpenClaw already defines `llamacpp` / `llama-cpp` provider slots in `openclaw.json`.

## Harness responsibilities (skip in weights) vs. model habits (train into weights)
- **Skip in weights (enforced by harness code):** Permission/sandbox enforcement (`tools.profile`, `fsWorkspaceOnly`), pre-emptive approval prompts (OpenClaw expects direct tool submission for task-authorized work and gates risk via `approval-pending` responses), static `AGENTS.md`/`SOUL.md`/`USER.md`/`MEMORY.md` contents, `Runtime Context` injection, compaction/truncation, and sub-agent lifecycle events.
- **Train into weights:** Tool restraint (~38% no-tool), inspect-before-mutate config edits, real error & `approval-pending` recovery (never inventing `/approve` IDs), proactive `skills_read` / `skills_search` / `memory_search` before guessing unfamiliar workflows, silent low-risk tool calls, zero filler, and never busy-polling `subagents list` / `sessions_list`.

## Phase 1 verification checklist
- [ ] Run unpruned `MiniCPM5-15B-A2.5B` (`Q4_K_M`) through `llama-server` (`b12991 --jinja`) against OpenClaw's `llamacpp` provider and verify XML-to-OpenAI `tool_calls` round-trip parsing.
- [ ] Measure exact token counts of OpenClaw `full` vs. `minimal` prompts on real homelab turns.
- [ ] Verify `approval-pending` round-trip behavior on a mutating command inside the disposable lab.
