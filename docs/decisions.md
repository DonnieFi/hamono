# Hamono decisions

| Date | Decision | Why |
|------|----------|-----|
| 2026-12-04 | Focus on homelab ops: Linux, Docker/Compose, networking, storage, logs and services. Not general chat or design | A narrow scope is achievable and testable |
| 2026-12-04 | OpenClaw is the first harness; others come later | It's the main use |
| 2026-12-04 | The RTX 3060 12 GB is the inference and release benchmark target; Colab A100 is for training | That's the hardware available |
| 2026-12-04 | ~~Specialize Inkling 2 Mini 26B with quants plus LoRA~~ **Changed same day:** prefer fine-tuning an ~8–9B student (Petty), possibly with Inkling as the teacher | Inkling's 10.8 GiB main model is tight on 12 GB once runtime overhead is added, and deep-pruning it needs about 1T tokens of healing |
| 2026-12-04 | Train on complete tool-use trajectories, varying environments and schemas | Reliability and generalization |
| 2026-12-04 | Never put credentials or personal infra details in data or weights | Safety and privacy |
| 2026-12-04 | Run 50 held-out eval scenarios and baselines before spending any credits | Prove the gap before training |
| 2026-12-04 | Naming: the project and repo are **Hamono** (repo renamed from `inkling-toolcall-specialist` to `hamono`), and the ~8–9B student model is **Petty** | So the project, the model and the Inkling teacher each have their own name |
| 2026-12-04 | For now, only scaffold and document. No training, no credit spend, no publishing | Explicit instruction |

## Open questions
- Which 8–9B base for Petty? (Must be permissive, with strong native tool calling.)
- Which training method: SFT, LoRA or QLoRA versus full fine-tuning, plus whether to add preference or RL tuning?
- Do Inkling's license terms allow using its outputs to train a student?
- Disposable lab tech: Docker-in-Docker, Incus/LXD, or VMs?
- What's the minimum context length the OpenClaw system prompt needs?
