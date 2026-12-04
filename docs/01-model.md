# The model

- SquidInk-Inkling-2-Mini-OpenUnc v0.1 is about 26.4B total parameters.
- It's a mixture-of-experts model with about 3.4B parameters active per token.
- Its middle layers are looped.

## Why not cut it to a true ~9B

- Getting to ~9B parameters means aggressive expert pruning, then heavy healing or distillation to win the quality back.
- The original team used about 1T tokens for training. Recovering properly after a deep prune would need a budget on that scale.
- 100 hours of Colab A100 is enough for a light specialist fine-tune, but not for high-fidelity recovery after a deep prune.
