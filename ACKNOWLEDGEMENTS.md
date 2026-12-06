# Acknowledgements

Hamono is a community-open project. It stands on a lot of public work, generous field notes, and collaborators who are willing to test small models inside real agent harnesses instead of a clean demo. Thank you to everyone below.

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

- **Alfonso Fortunato** — creator of [`Fonzie0.2-4B`](https://huggingface.co/devopsfortunato/Fonzie0.2-4B). His [write-up](https://alfonsofortunato.com/writing/fonzie-teaching-a-4b-model-when-to-look-things-up) supplied the decision mix, deterministic-filter discipline, license hygiene, and paired-confidence-interval evaluation pattern. Thank you, Alfonso.
- **Javier ([@javierbits](https://javierbits.com))** — [`Javi0.4-4B`](https://huggingface.co/javierbits/Javi0.4-4B), the 90/10 context-distillation split, completion-only loss, BF16 merge discipline, and the surgical token-scaling caution.
- **Ash Hart** — local sparse-MoE runtime and memory benchmarking notes at [ashhart.com](https://ashhart.com).

## Data sources

- **[Cohere Aya](https://huggingface.co/datasets/Cohere/aya_dataset)** and **[OpenAssistant OASST2](https://huggingface.co/datasets/OpenAssistant/oasst2)** — permissively licensed general-chat slices used only to keep plain conversation natural.
- Every contributor who ran the local scrubber and shared a sanitized trace. Your logs stay private; the lessons do not.

## Notes

Hamono's original code and documentation are MIT-licensed (see [`LICENSE`](LICENSE)). Third-party models, datasets, tools, and trademarks remain under their own licenses and terms; this page is attribution, not a claim of endorsement or relicensing. If you believe an attribution is missing or inaccurate, please open an issue.
