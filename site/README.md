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

Hamono is a community project building small, offline backup assistants for OpenClaw on Linux, macOS and Windows. The two test builds are private. Gyuto is still in design.

| Model | Current build | Target GPU memory |
| --- | --- | --- |
| **Ko-bocho v6** 小包丁 | 2.52B parameters · 1.56 GB file | 8 GB or less |
| **Petty 99/24** ペティ | 9.82B total · about 3.18B active · 5.97 GB file | 12 GB |
| **Gyuto** 牛刀 | Planned for longer investigations across services | 16–24 GB |

**Ko-bocho** handles a short check or asks for a missing detail. In [48 simulated travel and museum tasks](https://github.com/DonnieFi/hamono/blob/main/evals/results/ko-bocho-v6.md), it passed 43 and the same-size MiniCPM5 passed 30. It sometimes tries a lookup when the answer is already in the question.

**Petty** picks 24 of 99 experts in each mixture-of-experts layer. In a separate test with a 250-token reply limit, it passed 180 of 300 tool decisions. Its MiniCPM5 parent passed 167. Petty still proposed a read too early on all six ambiguous file requests in another check. Keep live actions behind approval.

These are different tests. The scores do not rank the two models against each other. File size excludes the extra memory needed to run a conversation.

## How Hamono got started

Thank you to **Alfonso Fortunato** for [Fonzie](https://huggingface.co/devopsfortunato/Fonzie0.2-4B). Your [account of teaching a small model when to look something up](https://alfonsofortunato.com/writing/fonzie-teaching-a-4b-model-when-to-look-things-up) shaped how we test asking, answering and acting. Thanks to [Javier](https://huggingface.co/javierbits) for the Javi experiments, OpenBMB for MiniCPM5 and the Clawtributors for helping us choose everyday tasks.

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

**How much memory does Petty need?** All 9.82 billion parameters occupy space. Allow for the 5.97 GB file plus the context cache, runtime buffers and desktop. On a Mac, the GPU shares memory with the rest of the system.

[Full hardware matrix and measurement checklist →](https://github.com/DonnieFi/hamono/blob/main/docs/hardware-matrix.md)
