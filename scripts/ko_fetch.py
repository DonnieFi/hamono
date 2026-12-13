"""Download the private experimental bundle with the Modal SDK."""

from pathlib import Path
import hashlib
import os
import json
import modal
from ko_report import verify


def main():
    volume = modal.Volume.from_name(os.getenv("HAMONO_KO_VOLUME", "hamono-ko-v0"))
    output = Path("artifacts/ko-v0/bundle")
    for name in [
        "sha256.json",
        "replay.json",
        "fit.json",
        "ink.json",
        "qwen.json",
        "clarify.json",
        "adapter/adapter_config.json",
        "adapter/adapter_model.safetensors",
        "ko-v0-full-Q4_K_M.gguf",
        "ko-v0-thin-Q4_K_M.gguf",
    ]:
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            continue
        temp = path.with_suffix(path.suffix + ".part")
        digest = hashlib.sha256()
        with temp.open("wb") as f:
            for block in volume.read_file("bundle/" + name):
                f.write(block)
                digest.update(block)
        if (
            name.endswith("gguf")
            and json.loads((output / "sha256.json").read_text())[name]
            != digest.hexdigest()
        ):
            raise ValueError(name)
        temp.rename(path)
        print(name, path.stat().st_size, flush=True)
    verify(output)


if __name__ == "__main__":
    main()
