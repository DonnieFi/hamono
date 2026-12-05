# Hamono

**Hamono** is the project. **Petty** is the model: a local ~8–9B model for homelabbers that reliably operates through [OpenClaw](https://github.com/openclaw/openclaw) first, with other harnesses (such as Hermes) supported later.

> **Status: scaffolding and planning only.** No training has run, no Colab credits have been spent, and nothing has been published. The base model and training method aren't finalized.

## Goal

Build a model that does homelab ops work end to end through tool calls. It should inspect, diagnose, act within its authorization, handle failures, and verify results. It needs to run on a single 12 GB consumer GPU.

## Scope

**In scope**
- Linux administration
- Docker and Docker Compose
- Networking (DNS, ports, firewalls, reverse proxies)
- Storage (disks, mounts, volumes, space)
- Logs and service troubleshooting (systemd, containers)

**Out of scope**
- General chat
- Design, creative writing, or broad coding work

## Hardware

| Role | Hardware |
|------|----------|
| Local inference and release benchmarks | NVIDIA RTX 3060, 12 GB |
| Training and experiments | Google Colab A100 credits |

## Current direction

- We first looked at compressing [SquidInk Inkling 2 Mini](https://huggingface.co/vincentkoc/SquidInk-Inkling-2-Mini-OpenUnc-v0.1-GGUF). It's about 26B parameters (MoE, about 3.4B active), already quantized, and its main model file is 10.8 GiB before runtime overhead. That's tight on a 12 GB card.
- The preferred direction now is to fine-tune **Petty**, a student of about 8–9B, possibly with Inkling as the teacher.
- The base model and training method are still open. See [docs/model-and-approach.md](docs/model-and-approach.md).

## Docs

- [ROADMAP.md](ROADMAP.md): phases and exit criteria
- [docs/model-and-approach.md](docs/model-and-approach.md): candidate bases, the teacher/student idea, and why we moved off compressing Inkling
- [docs/training-data-plan.md](docs/training-data-plan.md): trajectory format, provenance, licensing, sanitization
- [docs/evaluation-plan.md](docs/evaluation-plan.md): 50 scenarios, metrics, RTX 3060 benchmark criteria
- [docs/openclaw-integration.md](docs/openclaw-integration.md): serving and harness wiring (compatibility unverified)
- [docs/decisions.md](docs/decisions.md): decision log (including naming) and open questions

## Naming

- **Hamono** is the project and this repo.
- **Petty** is the ~8–9B student model being trained.
- **Inkling** (SquidInk Inkling 2 Mini) is the candidate teacher and baseline, not the product.
- The machine named `petty` is windevbox, Donnie's Windows development box. It is not the model. In docs, "Petty" always means the model, and the machine is called windevbox.

## Eventual release (not yet)

- Petty weights and GGUF quants
- A reproducible training recipe
- Datasets that are suitable to publish (sanitized and license-clean)
- The evaluation suite and its results
- Setup documentation

## Ground rules

- Credentials and personal infrastructure details never go into training data or weights.
- Evaluation scenarios are kept separate from training data.
- Don't spend credits, launch training, or publish anything until the baseline evals justify it.
