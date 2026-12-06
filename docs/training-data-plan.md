# Training and data plan (Hamono)

**Nothing collected, uploaded, or trained yet.** Pipeline architecture lives under [`pipelines/`](../pipelines/README.md) and schemas under [`data/`](../data/README.md).

## Dataset sizing, OS balance & decision split

Following field-proven small-agent builds (`Fonzie0.2-4B`, `Javi0.3/0.4`), Hamono targets a **high-signal ~1,500–1,800-episode v1 dataset** up to `24,576` tokens (1–2 epochs, LoRA `r=16`, `train_on_responses_only`).

### 1. Decision distribution (`Fonzie0.2` ratio)
- **~38% Direct answer / clarify / skill-check / early handoff:** Warm, concise **Hamono craftsperson** responses (yielding cleanly to `SOUL.md` personas across rows), false-premise catches, clarifying questions, or tier-appropriate early handoffs.
- **~52% Successful multi-turn tool use:** Cross-OS shell/file/process checks, REST API & MCP calls, Docker/Compose, networking + **Tailscale/WireGuard**, and proactive `skills_read` / `memory_search` before touching specialized domains (3D printing, UniFi, Home Assistant).
- **~10–15% Real error & `approval-pending` recovery:** Authentic Linux, macOS, Windows, MCP, and OpenClaw `approval-pending` payloads where the model reads the error, adapts (or relays exact `/approve` instructions), and verifies.

### 2. OS & Harness distribution
- **OS mix:** Balanced across **Linux** (`bash`/systemd/Docker), **macOS** (`zsh`/`launchd`/`brew`/paths), and **Windows** (`PowerShell`/WSL/services/paths) based on runtime OS facts injected in the system prompt.
- **40 / 30 / 30 harness prompt split:** **40% OpenClaw `full`**, **30% OpenClaw `minimal`** (sub-agent surface), and **30% Hermes Agent** (`Stable → Context → Volatile`), with **90/10 context distillation** on behavioral coaching lines.

### 3. Tier-scaled dataset adaptation (`9B → 3B → 12B+`)
- **#1 Petty (~9B, text-only):** Trains on the full core guarded multi-step dataset (`<think>` off by default; ~15% rows include ultra-short `≤50`-token `<think>` for complex multi-step diagnosis).
- **#2 Ko-bocho (~3B, text-only, `<think>` strictly off):** Shares ~85% of the dataset; the ~15% complex/risky multi-step mutation episodes are rewritten into **inspect + evidence summary + clean handoff/escalation** so 3B never guesses step 4.
- **#3 Gyuto (~12B+, optional Vision):** Adds deeper multi-service root-cause episodes plus an optional screenshot/photo verify-then-act slice (`Fonzie0.2` pattern).

## Data sources & two-tier collaborator privacy

1. **Opt-in Collaborator Scrubbed Traces (~3 Clawtributors — Private Tier):**
   - Collaborators run a local scrub-and-tag CLI *on their own machine* that strips secrets, API keys, tokens, IPs, MACs, Tailscale/WireGuard keys & node names, SSH hostnames, usernames, emails, mounts, and personal `USER.md`/`MEMORY.md` blocks before sharing selected sessions.
   - Collaborator logs remain **private** (used to surface real cross-OS failure modes, calibrate `imatrix`/REAP, or inform synthetic scenarios; never published raw or without explicit sign-off).
2. **Dual-teacher verified synthetic trajectories (`MiniCPM5-15B-A2.5B` + `Inkling 2 Mini`):**
   - Generated against scenario templates modeled on collaborator findings and verified by scripted checks.
3. **Permissive general-chat slice (Apache 2.0 only):**
   - Small non-agent chat slice (`Cohere/aya_dataset`, `OpenAssistant/oasst2` — strictly excluding non-commercial sets like `no_robots`) formatted in the Hamono craftsperson voice + varied `SOUL.md` overrides so plain chat stays natural and concise.

## Deterministic Python checks (mandatory before any LLM judge or training)
1. Valid JSON/XML against `trajectory.schema.json` and active tool schemas (`≤24,576` tokens).
2. OS-command sanity check (no `systemctl` on macOS/Windows rows; no unescaped POSIX paths in native PowerShell rows).
3. Zero repeated identical `(tool_name, arguments)` loops; non-log prose answers capped at ~100 words; zero sycophantic filler phrases (`"Certainly!"`, `"I'd be happy to..."`).
4. Every cited IP, peer, container, path, or metric appears in prior tool/user turns (rows failing *only* on extra ungrounded summary prose get stripped and re-checked).
5. Anti-boilerplate cap: no identical sentence appears in >5 answers across a build.
6. Zero secret/PII/hostname scanner hits (`secret_scan_clean == true`) & zero overlap with [`evals/scenarios/`](../evals/scenarios/README.md).
