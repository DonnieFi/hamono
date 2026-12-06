# Local tool checkouts (`vendor/`)

This directory is **gitignored** except for this README. It is the project-internal location for third-party source checkouts used by Hamono recipes, lab runs, and benchmarks.

Expected layout:

```text
vendor/
└── llama.cpp/          # pinned llama.cpp checkout (b12991)
    └── build/bin/llama-server
```

Rules:

- Pin the upstream revision in the run manifest; do not rely on a floating `master`.
- Keep model weights, GGUFs, and build output out of Git (already covered by `.gitignore`).
- Reference the checkout as `vendor/llama.cpp/...` in docs and configs, never as a maintainer-specific absolute path.
- Record any non-default build flags (CUDA version, backend, commit) alongside the benchmark result.
