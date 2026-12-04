# Size reduction

To get files down to ~9 GB, use the quants that already exist. That problem is solved.

- Unsloth dynamic quants such as `UD-Q2_K_XL` already land near that size.
- For homelab VRAM, a quant is better than shrinking the architecture. It's cheap, it's reversible, and the model keeps its MoE strengths.

TODO: compare quant levels for tool-call accuracy against VRAM on the homelab GPUs.
