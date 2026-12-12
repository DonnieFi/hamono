# Acknowledgements

## How Fonzie shaped Hamono

**Alfonso, thank you for helping me get Hamono started.** Reading [your account of building Fonzie](https://alfonsofortunato.com/writing/fonzie-teaching-a-4b-model-when-to-look-things-up) gave me a way to turn a question about small models into an experiment I could run. You showed the mistakes, what you changed in the training examples, and how you checked whether the next version actually helped.

One place that shows up in Hamono is [Ko-bocho’s train ticket test](scripts/ko_journeys.py). A ticket lists NF7 and NF8. The assistant should ask which train the passenger means. When the passenger rules out NF8, the assistant should look up NF7. When all the passenger wants is a code repeated, the assistant should leave the timetable alone. Our model still gets that last decision wrong on one case. An overall score would be easy to celebrate and easy to misread.

**Alfonso Fortunato** created [Fonzie0.2-4B](https://huggingface.co/devopsfortunato/Fonzie0.2-4B). His work shaped how we balance the decisions in a training set, check examples with code, track data licenses and compare models on paired requests. In [Fonzie’s own credits](https://huggingface.co/devopsfortunato/Fonzie0.2-4B#credits), Alfonso points back to **Javier (javierbits)** and the Javi0.2 and Javi0.3 experiments. Thank you, Javier, for sharing that process too.

We ran [Fonzie’s published GGUF](https://huggingface.co/devopsfortunato/Fonzie0.2-4B-GGUF) as an independent comparison. Fonzie passed [all 36 tasks outside ambiguity](evals/results/ko-bocho-v6.md) on our travel and museum panel. No Fonzie weights, datasets or model outputs went into Ko-bocho’s training. The tests and conclusions here are Hamono’s own.

## Ko-bocho v6

OpenBMB’s [MiniCPM5-2B](https://huggingface.co/openbmb/MiniCPM5-2B) supplied the model and tokenizer. We checked 24 synthetic calls against [Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B) and used 12 clarification questions from Thinking Machines Lab’s [Inkling 2 Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini). Thanks to the teams behind those models, Unsloth for the GGUF builds, and the llama.cpp and wllama maintainers for making local testing possible. The [training recipe](recipes/ko-candidate.md) describes the remaining 780 examples and the checks on the resulting model.

## Clawtributors and collaborators

- **The Clawtributors** — the community that shaped the project's scope, reviewed the plan, and is donating opt-in, locally scrubbed traces across Linux, macOS, and Windows low-VRAM setups.
- **Donnie (DonnieFi)** — project lead, maintainer, and the person keeping the scope honest.
- Every early reviewer who pushed back on the plan before a single GPU-hour was spent.

## Harnesses and runtime

- **[OpenClaw](https://github.com/openclaw/openclaw)** — the primary harness and the source of the tool, approval, `SOUL.md`, `SKILL.md`, and memory semantics Hamono targets.
- **Hermes Agent** — the second harness surface, whose stable/context/volatile prompt structure informed the 40/30/30 harness split.
- **[llama.cpp / ggml](https://github.com/ggml-org/llama.cpp)** and its `llama-server` — the local inference path, `--jinja` tool calling, KV-cache quantization, and `imatrix` workflow used for GGUF export and benchmarking.

## Teacher and student models

- **OpenBMB** — [`MiniCPM5-15B-A2.5B`](https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B), including the `-SFT` checkpoint used as Petty's base and primary teacher. Apache 2.0.
- **Thinking Machines Lab** — [`Inkling 2 Mini`](https://huggingface.co/thinkingmachines/Inkling-2-Mini), the second teacher for planning and cross-OS diversity. Apache 2.0 plus the Thinking Machines Model Acceptable Use Policy.
- **Qwen**, **Google DeepMind (Gemma)**, and **Mistral AI (Ministral)** — candidate student bases evaluated for the Ko-bocho, Petty, and Gyuto tiers.

## Training, pruning, and quantization

- **[Unsloth](https://github.com/unslothai/unsloth)** — QLoRA training, `train_on_responses_only`, and the practical Colab workflow that makes low-VRAM post-training affordable.
- **[CerebrasResearch/reap](https://github.com/CerebrasResearch/reap)** — Router-weighted Expert Activation Pruning, the basis for the optional `15B → ~9.5B` Petty path.
- **[Hugging Face](https://huggingface.co)** — model hosting, private dataset/model staging, and the `transformers` ecosystem.
- **[mlabonne/llm-course](https://github.com/mlabonne/llm-course)** — reproducible post-training and quantization recipes.
- **[peremartra/Large-Language-Model-Notebooks-Course](https://github.com/peremartra/Large-Language-Model-Notebooks-Course)** and **[qualcomm-ai-research/llm-surgeon](https://github.com/qualcomm-ai-research/llm-surgeon)** — structured pruning references.
- **[Beads](https://github.com/steveyegge/beads)** — the issue tracker and dependency graph behind the visual task board.

## Field notes and prior art

- **Javier ([@javierbits](https://javierbits.com))** — [`Javi0.4-4B`](https://huggingface.co/javierbits/Javi0.4-4B), the 90/10 context-distillation split, completion-only loss, BF16 merge discipline, and the surgical token-scaling caution.
- **Ash Hart** — local sparse-MoE runtime and memory benchmarking notes at [ashhart.com](https://ashhart.com).

## Public harness datasets

These permissively licensed datasets make a Petty-class tool-use corpus possible without scraping private sessions. See the [dataset manifest](docs/datasets.md) for verified sizes, licenses, and filter rules.

- **DJLougen** — [`hermes-agent-traces-filtered`](https://huggingface.co/datasets/DJLougen/hermes-agent-traces-filtered), a quality-filtered Hermes reasoning/tool-use set. Apache-2.0.
- **Valen Team** — [`Roller-WildClawBench-Trajectories`](https://huggingface.co/datasets/Valen-Team/Roller-WildClawBench-Trajectories), graded OpenClaw/OpenCode/Codex/Claude Code/DeepSeek runs collected with [Roller](https://github.com/Valen-Team/Roller). MIT.
- **InternLM** — [`WildClawBench-Trajectories`](https://huggingface.co/datasets/internlm/WildClawBench-Trajectories), 720 OpenClaw runs from 12 frontier models. MIT.
- **AI45Research** — [`ATBench-Claw`](https://huggingface.co/datasets/AI45Research/ATBench-Claw), an OpenClaw-oriented trajectory safety benchmark. Apache-2.0; eval-only per its card.
- **NVIDIA** — [`Nemotron-SFT-OpenCode-v1`](https://huggingface.co/datasets/nvidia/Nemotron-SFT-OpenCode-v1), synthetic OpenCode agentic SFT data. CC-BY-4.0.
- **DrVon** — [`hermes-tool-selector`](https://huggingface.co/datasets/DrVon/hermes-tool-selector), real Hermes sessions for first-turn tool routing. Apache-2.0.
- **vcruz305** — [`hermes-agentic-tool-sft`](https://huggingface.co/datasets/vcruz305/hermes-agentic-tool-sft), synthetic Hermes stop/no-retry/recovery rows. Apache-2.0.
- **Sergio Paniego** — [`smoldataenvs-opencode-traces`](https://huggingface.co/datasets/sergiopaniego/smoldataenvs-opencode-traces), verified OpenCode rollouts built with TRL's SFT agent-traces example. MIT.
- **Plans11** — [`hermes-flight-recorder-self-improving-agent-trajectories`](https://huggingface.co/datasets/Plans11/hermes-flight-recorder-self-improving-agent-trajectories), governed Hermes tool-use and approval-gating rows. Apache-2.0.
- **Yangze Liu** — [`OpenClawBench`](https://huggingface.co/datasets/YangzeLiu/OpenClawBench), process-side anomaly labels for agent trajectories. CC-BY-4.0.
- **OpenClaw Foundation and ShellBench collaborators** — [`ShellBench`](https://huggingface.co/datasets/OpenClaw/ShellBench) public shell tasks, used as an evaluation reference only; the card assigns no license. See the [launch post](https://openclaw.ai/blog/shellbench) and [paper](https://arxiv.org/abs/2611.32946).

## Recipes and evaluation inputs

- **[TRL](https://github.com/huggingface/trl)** — SFT, DPO, and ORPO trainers, plus the `sft_agent_traces` example that produced the SmolDataEnvs OpenCode rows.
- **[OpenEnv](https://github.com/huggingface/openenv)** and **Harbor** — sandboxed rollout collection and verifier format behind the SmolDataEnvs and WildClawBench traces.
- **[Axolotl](https://github.com/axolotl-ai-cloud/axolotl)** — alternative QLoRA/DPO/ORPO recipe surface for contributors who prefer YAML-first training.
- **[Liger Kernel](https://github.com/linkedin/Liger-Kernel)**, **[bitsandbytes](https://github.com/bitsandbytes-foundation/bitsandbytes)**, and **[PEFT](https://github.com/huggingface/peft)** — memory savers, 4-bit loading, and adapter tooling used in the 12 GB recipe.
- **[Mia's AI Lab](https://mia-ai.net/)** — lean single-GPU serving notes and the contributor-attribution playbook that informed the [evaluation brief](docs/petty-go-no-go-brief.md)'s one-page recipe format.
- **[Roller](https://github.com/Valen-Team/Roller)** — the harness/benchmark runner that collected the Valen WildClawBench trajectories.
- **[AgentDoG / ATBench](https://github.com/AI45Lab/AgentDoG)** — the safety taxonomy and guardrail framing behind ATBench-Claw.

## Data sources

- **[Cohere Aya](https://huggingface.co/datasets/Cohere/aya_dataset)** and **[OpenAssistant OASST2](https://huggingface.co/datasets/OpenAssistant/oasst2)** — permissively licensed general-chat slices used only to keep plain conversation natural.
- Every contributor who ran the local scrubber and shared a sanitized trace. Your logs stay private; the lessons do not.

## Notes

Hamono's original code and documentation are MIT-licensed (see [`LICENSE`](LICENSE)). Third-party models, datasets, tools, and trademarks remain under their own licenses and terms; this page is attribution, not a claim of endorsement or relicensing. If you believe an attribution is missing or inaccurate, please open an issue.
