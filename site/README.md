---
title: README
emoji: 🦞
colorFrom: yellow
colorTo: green
sdk: static
pinned: false
---

![Hamono — Small models for homelab ops](https://raw.githubusercontent.com/DonnieFi/hamono/main/assets/hamono-banner.jpg)

## Should it ask first?

You have two files called `atlas.txt` and `atlas-old.txt`. You ask for the room listed in “the one I mean.” Which file should your assistant open?

**[Try four recorded examples →](https://hamono-readme.static.hf.space/review.html)**

Pick a first step, then see how Petty and Ko-bocho handled four invented requests. No login, model download or live tools. Copy your choices to share them with the person who invited you.

## Meet the models

Hamono is a community project building small, offline backup assistants for OpenClaw on Linux, macOS and Windows. These are research previews. Use fictional requests and keep live tools disconnected.

| Model | Current build | Target GPU memory |
| --- | --- | --- |
| **[Ko-bocho 7.1](https://huggingface.co/hamono/Hamono-Ko-bocho-7.1-GGUF)** 小包丁 | Public · 4B Q4 (2.55 GiB) or Lite 2.5B Q5 (1.68 GiB) | 4–6 GB · CPU or browser for Lite |
| **Petty 124/20** ペティ | Under construction · private | 8–12 GB |
| **Gyuto** 牛刀 | 21B-A4B · [Request access](https://huggingface.co/hamono/Hamono-Gyuto-21B-A4B-104-9-GGUF) | 16–24 GB |

[Try Ko-bocho 7.1 in your browser](https://hamono-hamono.static.hf.space/ko-bocho.html) with a local Lite file. Try cancelling a fictional request. Does the model stop?

The recorded examples above show earlier builds. [Share a small 7.1 test case](https://github.com/DonnieFi/hamono/issues/new) with your runtime and model file name, not private chats or logs.

## How Hamono got started

Thank you to **Alfonso Fortunato** for [Fonzie](https://huggingface.co/Haki0x/Fonzie0.2-4B). Your [account of teaching a small model when to look something up](https://alfonsofortunato.com/writing/fonzie-teaching-a-4b-model-when-to-look-things-up) shaped how we test asking, answering and acting. Thanks to [Javier](https://huggingface.co/javierbits) for the Javi experiments, OpenBMB for MiniCPM5 and the Clawtributors for helping us choose everyday tasks.

[GitHub](https://github.com/DonnieFi/hamono) · [Roadmap](https://github.com/DonnieFi/hamono/blob/main/ROADMAP.md) · [Hardware guide](https://github.com/DonnieFi/hamono/blob/main/docs/hardware-matrix.md)

## Choosing hardware

These estimates give you a starting point for 4-bit models. Start with one conversation and a short context. Check peak memory and response time before increasing the context window.

| Hardware | Suggested starting point |
| --- | --- |
| NVIDIA or AMD · 6–8 GB | 3–4B parameters, 8K context |
| NVIDIA or AMD · 10–12 GB | 9B, start at 8K and test 16K |
| NVIDIA or AMD · 16 GB | 9B with more context, or try 15B at 8–16K |
| NVIDIA or AMD · 24 GB+ | Try 15B with longer context or higher precision |
| Apple Silicon · 16 GB | 9B at 8K. Watch memory pressure and swap. |
| Apple Silicon · 24–32 GB | 9B at 16K, or try 15B with a shorter context |
| Apple Silicon · 64 GB+ | Test longer contexts or higher precision |
| CPU only · 16–32 GB RAM | Start with 3–4B. Try 9B with a short context at 32 GB. |

File size is not total memory use. Allow room for the model, context cache, runtime buffers and desktop. On a Mac, the GPU shares memory with the rest of the system.

[Full hardware matrix and measurement checklist →](https://github.com/DonnieFi/hamono/blob/main/docs/hardware-matrix.md)
