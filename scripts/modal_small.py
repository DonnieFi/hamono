"""Synthetic Ko-bocho screen. Run with uv run --with modal==1.7.0 modal run scripts/modal_small.py"""

import hashlib
import json
import subprocess
import time
import urllib.request
from pathlib import Path

import modal

if __package__:
    from .ko_cases import TOOLS, cases, check
else:
    from ko_cases import TOOLS, cases, check

app = modal.App("hamono-small-screen")
image = modal.Image.from_registry(
    "ghcr.io/ggml-org/llama.cpp@sha256:41e284cc3866874a9913a10c073c6e7071ea81f64e90daf7393cdabe9b382da3",
    add_python="3.12",
).entrypoint([])
MODELS = [
    (
        "openbmb/MiniCPM5-2B-GGUF",
        "8ad02b786ab81e33d465e1c80562640c55ab2877",
        "ec2d5801640099e97d8d7e8003ad4d81f336e757811f03a26173dddf386602fd",
    ),
    (
        "unsloth/Qwen3.5-4B-GGUF",
        "e87f176479d0855a907a41277aca2f8ee7a09523",
        "00fe7986ff5f6b463e62455821146049db6f9313603938a70800d1fb69ef11a4",
    ),
]


def chat(messages):
    body = dict(
        messages=messages,
        tools=TOOLS,
        temperature=0,
        seed=42,
        max_tokens=128,
        chat_template_kwargs={"enable_thinking": False},
    )
    with urllib.request.urlopen(
        "http://127.0.0.1:8080/v1/chat/completions",
        json.dumps(body).encode(),
        timeout=45,
    ) as response:
        return json.load(response)["choices"][0]["message"]


@app.function(
    image=image.add_local_python_source("ko_cases"),
    gpu="L4",
    timeout=900,
    max_containers=1,
    scaledown_window=2,
)
def screen():
    import shutil

    binary = shutil.which("llama-server") or "/app/llama-server"
    print(
        subprocess.check_output(
            [binary, "--version"], stderr=subprocess.STDOUT
        ).decode()
    )
    for repo, revision, digest in MODELS:
        filename = repo.split("/")[1].removesuffix("-GGUF") + "-Q4_K_M.gguf"
        path = Path("/tmp") / filename
        proc = None
        try:
            print("Fetching", filename)
            urllib.request.urlretrieve(
                f"https://huggingface.co/{repo}/resolve/{revision}/{filename}", path
            )
            with path.open("rb") as weights:
                if hashlib.file_digest(weights, "sha256").hexdigest() != digest:
                    raise ValueError("checksum mismatch")
            proc = subprocess.Popen(
                [
                    binary,
                    "-m",
                    str(path),
                    "-ngl",
                    "all",
                    "-c",
                    "16384",
                    "-np",
                    "1",
                    "--jinja",
                    "--reasoning",
                    "off",
                    "--host",
                    "127.0.0.1",
                ]
            )
            for _ in range(90):
                if proc.poll() is not None:
                    raise RuntimeError("server exited")
                try:
                    with urllib.request.urlopen(
                        "http://127.0.0.1:8080/health", timeout=1
                    ):
                        break
                except OSError:
                    time.sleep(1)
            else:
                raise TimeoutError("server startup")
            for i, case in enumerate(cases()):
                start = time.monotonic()
                result = check(*case, chat)
                yield dict(
                    model=filename,
                    case=i,
                    prompt=case[0],
                    seconds=time.monotonic() - start,
                    **result,
                )
        except Exception as exc:
            yield dict(model=filename, error=str(exc))
        finally:
            if proc is not None:
                proc.terminate()
                proc.wait(timeout=15)
            path.unlink(missing_ok=True)


@app.local_entrypoint()
def main():
    output = Path("runs") / f"small-{time.time_ns()}.jsonl"
    output.parent.mkdir(exist_ok=True)
    print(output)
    with output.open("x") as log:
        for row in screen.remote_gen():
            print({k: v for k, v in row.items() if k not in ("trace", "prompt")})
            print(json.dumps(row), file=log, flush=True)
