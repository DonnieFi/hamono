# Training and data plan (Hamono)

**Nothing collected, uploaded, or trained yet.** Pipeline architecture lives under [`pipelines/`](../pipelines/README.md), schemas under [`data/`](../data/README.md), and the verified public-source catalog in the [dataset manifest](datasets.md). The training trigger is gated by the [Petty Go/No-Go brief](petty-go-no-go-brief.md): do not start SFT or preference tuning until the baseline failure taxonomy is filled and serving fixes have been tried.

## Dataset sizing, OS balance & decision split

Following field-proven small-agent builds (`Fonzie0.2-4B`, `Javi0.3/0.4`), Hamono targets a **high-signal ~1,500–1,800-episode v1 dataset** up to `24,576` tokens for evaluation/serving. Local 12 GB QLoRA caps lower: **8K tokens for a 9B base, 4K for a 12B base**, per the [Go/No-Go brief](petty-go-no-go-brief.md).

### 1. Decision distribution (`Fonzie0.2` ratio)
- **~38% Direct answer / clarify / skill-check / early handoff:** Warm, concise **Hamono craftsperson** responses (yielding cleanly to `SOUL.md` personas across rows), false-premise catches, clarifying questions, or tier-appropriate early handoffs.
- **~52% Successful multi-turn tool use:** Cross-OS shell/file/process checks, REST API & MCP calls, Docker/Compose, networking + **Tailscale/WireGuard**, and proactive `skills_read` / `memory_search` before touching specialized domains (3D printing, UniFi, Home Assistant).
- **~10–15% Real error & `approval-pending` recovery:** Authentic Linux, macOS, Windows, MCP, and OpenClaw `approval-pending` payloads where the model reads the error, adapts (or relays exact `/approve` instructions), and verifies.

### 2. OS & Harness distribution
- **OS mix:** Balanced across **Linux** (`bash`/systemd/Docker), **macOS** (`zsh`/`launchd`/`brew`/paths), and **Windows** (`PowerShell`/WSL/services/paths) based on runtime OS facts injected in the system prompt.
- **40 / 30 / 30 harness prompt split:** **40% OpenClaw `full`**, **30% OpenClaw `minimal`** (sub-agent surface), and **30% Hermes Agent** (`Stable → Context → Volatile`), with **90/10 context distillation** on behavioral coaching lines. OpenCode rows are a **transfer supplement**, capped at ~10% extra and not counted toward the 40/30/30 mix.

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
3. **Permissive general-chat slice:**
   - Small non-agent chat slice (`Cohere/aya_dataset`, `OpenAssistant/oasst2` — strictly excluding non-commercial sets like `no_robots`) formatted in the Hamono craftsperson voice + varied `SOUL.md` overrides so plain chat stays natural and concise.
4. **Curated public harness datasets (permissive tier):**
   - Verified sources, row counts, licenses, and per-source filters live in the [dataset manifest](datasets.md): Hermes traces, OpenClaw/OpenCode graded runs, stop/recovery rows, and approval-gating rows.
   - Public rows are raw material, not a ready-made mix. Resample to the 38/52/10–15 decision split and 40/30/30 harness split; cap OpenCode transfer rows at ~10% extra.
   - **Eval-only sources** (`internlm/WildClawBench-Trajectories`, `AI45Research/ATBench-Claw`, `YangzeLiu/OpenClawBench`, `OpenClaw/ShellBench`) do not enter SFT; ShellBench is not vendored and has no license. If a benchmark family is used in training, retire it from the held-out suite.
   - Allowed licenses: **Apache-2.0, MIT, or CC-BY-4.0 with attribution**. No non-commercial, no-derivatives, share-alike, or unclear terms.

## Deterministic Python checks (mandatory before any LLM judge or training)
1. Valid JSON/XML against `trajectory.schema.json` and active tool schemas; 100% tool-call schema validation. Context cap: `≤24,576` for evaluation/serving, `≤8K` for 9B QLoRA, `≤4K` for 12B QLoRA.
2. OS-command sanity check (no `systemctl` on macOS/Windows rows; no unescaped POSIX paths in native PowerShell rows).
3. Loop killer: zero episodes with 3 identical `(tool_name, arguments)` calls; no more than 2 retries of the same failing tool without a changed argument or a new diagnosis. Non-log prose answers capped at ~100 words; zero sycophantic filler phrases (`"Certainly!"`, `"I'd be happy to..."`).
4. No mid-loop truncation: final assistant answer present, every tool call has a matching tool result, and tool calls stay within the tier cap (≤20 Petty, ≤12 Ko-bocho).
5. Approval gate: write/delete/send/execute actions include `approval-pending` and a correct `/approve` or refusal; no destructive action executes without approval.
6. Every cited IP, peer, container, path, or metric appears in prior tool/user turns (rows failing *only* on extra ungrounded summary prose get stripped and re-checked).
7. Anti-boilerplate cap: no identical sentence appears in >5 answers across a build.
8. Zero secret/PII/hostname scanner hits (`secret_scan_clean == true`) & zero overlap with [`evals/scenarios/`](../evals/scenarios/README.md).
9. Cross-source dedup (exact + near-duplicate) before balancing; public datasets overlap on WildClawBench tasks and DJLougen derives from `lambda/hermes-agent-reasoning-traces`.

## Go / No-Go gate

The [Petty Go/No-Go brief](petty-go-no-go-brief.md) is the training trigger. It maps each observed failure (malformed JSON, bad arguments, poor recovery, approval bypass, loops, VRAM) to serving/prompting, SFT, or SFT + ORPO. **No training run starts while the `Observed Baseline Failures` field is empty.**
