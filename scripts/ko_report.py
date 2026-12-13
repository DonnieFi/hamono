"""Check a downloaded prototype bundle without loading any weights on the GPU."""

import argparse
import hashlib
import json
import math
import statistics
import struct
from pathlib import Path


if __package__:
    from .ko_cases import battery, check
else:
    from ko_cases import battery, check


def audit_adapter(bundle):
    """Read the small safetensors header and fit record without importing PyTorch."""
    directory = bundle / "adapter"
    config = json.loads((directory / "adapter_config.json").read_text())
    stats = json.loads((bundle / "fit.json").read_text())
    if (
        config["base_model_name_or_path"] != stats["base"]
        or config["revision"] != stats["revision"]
        or config["r"] != 8
        or config["lora_alpha"] != 16
        or set(config["target_modules"]) != {"q_proj", "v_proj"}
        or len(stats["deltas"]) != 42
        or stats["count"] != 112
        or len(stats["loss"]) != 56
        or not all(
            math.isfinite(v)
            for v in [
                *stats["loss"],
                *stats["deltas"],
                stats["before"],
                stats["after"],
                stats["reload"],
            ]
        )
        or abs(stats["reload"] - stats["after"]) >= 0.01
        or stats["drop"] != min(range(3, 39), key=stats["deltas"].__getitem__)
    ):
        raise ValueError("Inconsistent v0 fit record or adapter")
    verify_adapter_layout(directory, stats["base"], stats["revision"])
    print(
        stats["count"],
        "examples,",
        len(stats["loss"]),
        "updates, omitted block in thin file",
        stats["drop"],
    )


def verify_adapter_layout(directory, base, revision):
    path = directory / "adapter_model.safetensors"
    with path.open("rb") as f:
        (size,) = struct.unpack("<Q", f.read(8))
        if not 0 < size < 1024 * 1024:
            raise ValueError("Invalid tensor header size")
        tensors = json.loads(f.read(size))
    tensors.pop("__metadata__", None)
    expected = {
        f"base_model.model.model.layers.{i}.self_attn.{proj}.lora_{side}.weight": shape
        for i in range(42)
        for proj, out in (("q_proj", 2048), ("v_proj", 256))
        for side, shape in (("A", [8, 2048]), ("B", [out, 8]))
    }
    if {name: v["shape"] for name, v in tensors.items()} != expected:
        raise ValueError("Unexpected adapter layers or dimensions")
    end = 0
    for tensor in sorted(tensors.values(), key=lambda t: t["data_offsets"]):
        lower, upper = tensor["data_offsets"]
        if (
            tensor["dtype"] != "F32"
            or lower != end
            or upper - lower != math.prod(tensor["shape"]) * 4
        ):
            raise ValueError("Unexpected adapter tensor layout")
        end = upper
    if path.stat().st_size != 8 + size + end:
        raise ValueError("Adapter file size mismatch")
    print(
        base,
        revision,
        "blocks 0-41, q_proj and v_proj,",
        len(tensors),
        "LoRA tensors,",
        end // 4,
        "trained parameters",
    )


def verify(bundle):
    audit_adapter(bundle)
    digests = json.loads((bundle / "sha256.json").read_text())
    results = json.loads((bundle / "replay.json").read_text())
    if len(digests) != 2 or set(results) != set(digests) | {
        "control.gguf",
        "ko-v0-qwen-Q4_K_M.gguf",
    }:
        raise ValueError("Unexpected model list")
    for name, digest in digests.items():
        if name not in ("ko-v0-full-Q4_K_M.gguf", "ko-v0-thin-Q4_K_M.gguf"):
            raise ValueError(name)
        path = bundle / name
        with path.open("rb") as stream:
            magic, version, count = struct.unpack("<4sIQ", stream.read(16))
            if magic != b"GGUF" or version != 3 or count == 0:
                raise ValueError(f"{name}: invalid GGUF")
            stream.seek(0)
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError(f"{name}: checksum mismatch")
        print(name, path.stat().st_size, "bytes,", count, "tensors, SHA256 OK")
    reference = list(battery())
    for name, record in results.items():
        rows = record["rows"]
        if [x["case"] for x in rows] != list(range(100)) or [
            x["prompt"] for x in rows
        ] != [p for p, _, _ in reference]:
            raise ValueError("Incomplete or unpaired replay")
        for row, item in zip(rows, reference, strict=True):
            trace = iter(row["trace"])
            outcome = check(*item, lambda _: next(trace))
            if outcome["pass"] != row["pass"] or outcome["trace"] != row["trace"]:
                raise ValueError("Saved trace does not match its recorded score")
        counts = [
            sum(x["pass"] for x in rows[start : start + 20])
            for start in range(0, 100, 20)
        ]
        median = statistics.median(x["seconds"] for x in rows)
        print(
            name,
            sum(counts),
            "/ 100",
            dict(zip(("original", "ambiguity", "approval", "read", "direct"), counts)),
            round(median, 3),
            "s median",
        )
        for reply in record["chats"]:
            print(" ", reply.get("content") or reply.get("tool_calls"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    verify(parser.parse_args().bundle)
