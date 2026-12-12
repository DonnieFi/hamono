"""Bounded private L4 comparison. No volume writes or external model API."""

import hashlib
import os
import json
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path
from http.client import HTTPConnection

import modal
from ko_trial import DIGESTS, SEEDS, evaluate

app = modal.App("hamono-ko-fonzie-screen")
source = modal.Volume.from_name(os.getenv("HAMONO_KO_VOLUME", "hamono-ko-v0"))
image = (
    modal.Image.from_registry(
        "ghcr.io/ggml-org/llama.cpp@sha256:41e284cc3866874a9913a10c073c6e7071ea81f64e90daf7393cdabe9b382da3",
        add_python="3.12",
    )
    .entrypoint([])
    .pip_install("huggingface_hub==0.36.0", "hf-xet==1.8.2")
    .add_local_python_source("ko_cases", "ko_trial")
)
PORT = 8080
LLAMA = "/app/llama-server"
FLAGS = [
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
    "--port",
    str(PORT),
]
REV = "62224897c73cfac7dc3212115d54ea7324fb01fc"


@contextmanager
def server(path):
    log = Path("/tmp/ko-server.log")
    with log.open("wb") as err:
        proc = subprocess.Popen(
            [LLAMA, "-m", str(path), *FLAGS], stdout=err, stderr=err
        )
        try:
            for _ in range(90):
                if proc.poll() is not None:
                    raise RuntimeError(log.read_text(errors="replace")[-1800:])
                conn = HTTPConnection("127.0.0.1", PORT, timeout=1)
                try:
                    conn.request("GET", "/health")
                    if conn.getresponse().status == 200:
                        break
                except OSError:
                    pass
                finally:
                    conn.close()
                time.sleep(1)
            else:
                raise TimeoutError("server failed to become healthy")
            yield
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=12)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


@app.function(
    image=image,
    gpu="L4",
    volumes={"/vol": source.with_mount_options(read_only=True)},
    timeout=1100,
    startup_timeout=85,
    max_containers=1,
    scaledown_window=2,
)
def compare():
    from huggingface_hub import hf_hub_download

    start = time.monotonic()
    version = (
        subprocess.check_output([LLAMA, "--version"], stderr=subprocess.STDOUT)
        .decode()
        .strip()
    )
    yield dict(event="start", version=version, flags=FLAGS, revision=REV)
    files = {
        "ko": Path("/vol/bundle/ko-v0-full-Q4_K_M.gguf"),
        "fonzie": Path(
            hf_hub_download(
                "devopsfortunato/Fonzie0.2-4B-GGUF",
                "Fonzie0.2-4B-Q4_K_M.gguf",
                revision=REV,
                token=False,
            )
        ),
    }
    for label, path in files.items():
        with path.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != DIGESTS[label]:
                raise ValueError("Unexpected weights for " + label)
    yield dict(
        event="verified",
        sha256={k: DIGESTS[k] for k in files},
        elapsed=time.monotonic() - start,
    )
    # Get both greedy panels first. Alternate which model goes first on sampled trials.
    for seeds, order in [
        ([("original", None), ("fresh", None)], ["ko", "fonzie"]),
        ([("fresh", seed) for seed in SEEDS], ["fonzie", "ko"]),
    ]:
        for label in order:
            if time.monotonic() - start > 1010:
                return
            t = time.monotonic()
            with server(files[label]):
                yield dict(event="loaded", model=label, seconds=time.monotonic() - t)
                for panel, seed in seeds:
                    for row, trace in evaluate(PORT, panel, seed):
                        yield dict(
                            event="case",
                            model=label,
                            panel=panel,
                            seed=seed,
                            row=row,
                            replies=[
                                {
                                    k: v
                                    for k, v in r.items()
                                    if k in ("content", "tool_calls")
                                }
                                for r in trace
                            ],
                        )
                        if time.monotonic() - start > 1050:
                            yield dict(event="time_limit")
                            return
                    yield dict(
                        event="panel_done",
                        model=label,
                        panel=panel,
                        seed=seed,
                        elapsed=time.monotonic() - start,
                    )
    yield dict(event="complete", elapsed=time.monotonic() - start)


@app.local_entrypoint()
def main():
    folder = Path("runs") / f"ko-compare-{time.time_ns()}"
    folder.mkdir(parents=True)
    print(folder, flush=True)
    counts = {}
    with (folder / "private.jsonl").open("x") as log:
        for event in compare.remote_gen():
            print(json.dumps(event), file=log, flush=True)
            if event["event"] != "case":
                print(event, flush=True)
                continue
            key = (event["model"], event["panel"], event["seed"])
            counts.setdefault(key, []).append(event["row"]["status"] == "pass")
            if len(counts[key]) % 20 == 0 or len(counts[key]) == 48:
                print(key, sum(counts[key]), "/", len(counts[key]), flush=True)
    if len(counts) != 10 or sum(map(len, counts.values())) != 584:
        raise RuntimeError(
            "Incomplete comparison. Preserve partial results separately."
        )
