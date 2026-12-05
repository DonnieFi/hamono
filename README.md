# Hamono

Hamono is a project to build **Petty**, a local model for homelab operations through [OpenClaw](https://github.com/openclaw/openclaw). The goal is for Petty to use tools to inspect a system, diagnose a problem, act within the user's authorization, recover from failures, and verify the result. The scope is Linux, Docker and Compose, networking, storage, and service troubleshooting.

## Status

Hamono is in Phase 0. This repo contains plans for the lab, evaluations, training data, and OpenClaw integration. There is no runnable lab or eval harness, no trained Petty model or published weights, and no verified OpenClaw integration or benchmark results.

The current plan is to evaluate an 8–9B student model for inference on a 12 GB RTX 3060. The base model and training method are open. Inkling 2 Mini is a candidate baseline and teacher. [Model and approach](docs/model-and-approach.md)

## Get started

You need Git and access to the repository. Clone it and open the roadmap in your editor. You can review the same files on GitHub.

```sh
git clone https://github.com/DonnieFi/hamono.git
cd hamono
```

- Start with the [roadmap](ROADMAP.md) and [open decisions](docs/decisions.md).
- Read the [evaluation plan](docs/evaluation-plan.md) for disposable lab design, scenario format, and proposed metrics.
- Read the [OpenClaw integration plan](docs/openclaw-integration.md) or [training data plan](docs/training-data-plan.md) for those areas.

If you edit the docs, run `python3 scripts/check-doc-links.py` from the repository root. Python 3.9 or newer is only needed for this check. There is no runtime to install yet.

## Roadmap

1. Review the plans and assign owners to open decisions.
2. Build a resettable lab and run one scenario end to end.
3. Build held-out evaluations and run baselines on the target GPU before spending training credits.
4. If the baselines justify training, prepare reviewed data, fine-tune Petty, and rerun the evaluations.
5. If the release criteria are met, publish weights, a reproducible recipe, eligible datasets, and the eval results.

## How to help

Clawtributors are OpenClaw contributors. If you're a Clawtributor or a homelabber, help us pin down the provider and tool-call formats, sketch a disposable lab, or propose a realistic evaluation with a scripted success check.

Check the [open issues](https://github.com/DonnieFi/hamono/issues) before starting, then follow the [contributing guide](CONTRIBUTING.md).

## License

Original project code and associated documentation are under the [MIT License](LICENSE). Third-party notices and terms still apply. Model weights and datasets retain their respective licenses.
