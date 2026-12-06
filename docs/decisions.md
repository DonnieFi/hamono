# Hamono decisions

| Date | Decision | Why |
|------|----------|-----|
| 2026-12-04 | Focus on homelab ops: Linux, Docker/Compose, networking, storage, logs and services. Not general chat or design | A narrow scope is achievable and testable |
| 2026-12-04 | OpenClaw is the first harness; others come later | It's the main use |
| 2026-12-04 | The RTX 3060 12 GB is the inference and release benchmark target; Colab A100 is for training | That's the hardware available |
| 2026-12-04 | ~~Specialize Inkling 2 Mini 26B with quants plus LoRA~~ **Changed same day:** prefer distilling from larger teachers into smaller students | Inkling's 10.8 GiB main model is tight on 12 GB once runtime overhead is added, and deep-pruning it needs about 1T tokens of healing |
| 2026-12-04 | Train on complete tool-use trajectories, varying environments and schemas | Reliability and generalization |
| 2026-12-04 | Never put credentials or personal infra details in data or weights | Safety and privacy |
| 2026-12-04 | Run 50 held-out eval scenarios and baselines before spending any credits | Prove the gap before training |
| 2026-12-04 | Naming: the project and repo are **Hamono**, and the ~8–9B student model is **Petty** | Clear separation between project, student, and teachers |
| 2026-12-04 | For now, only scaffold and document. No training, no credit spend, no publishing | Explicit instruction |
| 2026-12-06 | Expand student lineup to three sizes: **Ko-bocho** (~3B), **Petty** (~9B), and **Gyuto** (~12B), sharing one verified dataset and proving one vertical slice first | Covers edge/triage, RTX 3060 daily driver, and heavier workhorse from a single data/eval investment |
| 2026-12-06 | Combine **Inkling 2 Mini** and **MiniCPM5-15B-A2.5B** via **dual-teacher verified distillation** (not weight merging) | Incompatible MoE architectures/tokenizers cannot be weight-merged; running both teachers against scripted lab verifiers combines their strengths cleanly |
| 2026-12-06 | Source **real OpenClaw tool calls and session logs** (strictly sanitized) alongside synthetic lab trajectories, targeting an eventual **Hugging Face dataset** | Real harness logs anchor tool formatting, error modes, and prompt structure to production OpenClaw usage |
| 2026-12-06 | Adopt standard post-training ML repo layout (`configs/`, `data/`, `evals/`, `lab/`, `pipelines/`, `recipes/`) and track work in `beads` | Immediately legible to post-training contributors and keeps backlog versioned |

## Open questions
- Which specific Apache 2.0 base model(s) for **Ko-bocho (~3B)**, **Petty (~9B)**, and **Gyuto (~12B)** — and should all three share one tokenizer family to enable speculative decoding?
- Which student size runs as the first end-to-end vertical slice (**Ko-bocho 3B** for fast/cheap iteration vs. **Petty 9B** as the primary 3060 target)?
- Which training recipe: LoRA/QLoRA vs. full SFT, plus whether to add DPO or verifier-guided GRPO for approval gates and argument validity?
- Where will the teachers (**Inkling 2 Mini** + **MiniCPM5-15B-A2.5B**) run during Phase 3 trajectory generation (local overnight, Colab A100, or API)?
- Disposable lab tech: Docker-in-Docker, Incus/LXD, or lightweight VMs?
- What is the exact minimum context length and token overhead of real OpenClaw sessions (system prompt + skills + tool JSON schemas)?
