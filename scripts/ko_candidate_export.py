"""Convert and verify a private Colab candidate using the official pinned b13209 build."""

import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import urllib.request

ROOT = Path("/content/ko")
APP = ROOT / "app"
# Linux amd64 app libraries and programs from the official full-cuda image.
REPO = "ggml-org/llama.cpp"
MANIFEST = "f5cf50b21f85bfa540185297affe8d21786c923c6a228583f93421109cdbcd58"
LAYERS = {
    "1b8169941588c93b33a667dfa8948d9aca4e552de83e78eb1320e2fa8add84ed": 226756539,
    "deadd0520d1d6d4458f5e5f8593a241c98f5e2c95296617b9c29d1090fba4b00": 242229766,
}


def model_name(run):
    if not re.fullmatch(r"v[1-9][0-9]*", run):
        raise ValueError("Invalid variant")
    return f"ko-{run}-full-Q4_K_M.gguf"


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def runtime_env():
    paths = [
        str(APP),
        *map(str, ROOT.glob("cu12/nvidia/*/lib")),
        "/usr/local/cuda-12.8/lib64",
        os.environ.get("LD_LIBRARY_PATH", ""),
    ]
    return {**os.environ, "LD_LIBRARY_PATH": ":".join(p for p in paths if p)}


def fetch_tools():
    token = json.load(
        urllib.request.urlopen(
            f"https://ghcr.io/token?service=ghcr.io&scope=repository:{REPO}:pull",
            timeout=30,
        )
    )["token"]

    def get(kind, digest):
        url = f"https://ghcr.io/v2/{REPO}/{kind}/sha256:{digest}"
        req = urllib.request.Request(
            url,
            headers={
                "Authorization": "Bearer " + token,
                "Accept": "application/vnd.oci.image.manifest.v1+json, application/vnd.docker.distribution.manifest.v2+json, */*",
            },
        )
        return urllib.request.urlopen(req, timeout=85)

    with get("manifests", MANIFEST) as manifest:
        raw = manifest.read()
        if hashlib.sha256(raw).hexdigest() != MANIFEST:
            raise ValueError("Unexpected image manifest")
        index = {r["digest"]: r["size"] for r in json.loads(raw)["layers"]}
    for digest, size in LAYERS.items():
        if index.get("sha256:" + digest) != size:
            raise ValueError("Unrecognized layer")
        archive = ROOT / (digest + ".tar.gz")
        if not archive.exists() or archive.stat().st_size != size:
            with get("blobs", digest) as src, archive.open("wb") as dst:
                shutil.copyfileobj(src, dst, length=1024 * 1024)
        if sha(archive) != digest:
            raise ValueError("Layer checksum mismatch")
        with tarfile.open(archive, "r:*") as tar:
            tar.extractall(
                ROOT,
                members=[m for m in tar if m.name.startswith("app/")],
                filter="data",
            )
        print("Verified tool layer", digest, flush=True)
    uv = str(ROOT / "pkg/bin/uv")
    subprocess.run(
        [
            uv,
            "pip",
            "install",
            "--python",
            sys.executable,
            "--only-binary",
            ":all:",
            "sentencepiece==0.2.3",
            "protobuf==7.37.0",
            "requests==2.34.2",
            "tiktoken==0.14.0",
        ],
        check=True,
    )
    missing = subprocess.run(
        ["ldd", str(APP / "libggml-cuda.so")],
        text=True,
        capture_output=True,
        env=runtime_env(),
    )
    if "not found" in missing.stdout or missing.returncode:
        print(
            "CUDA dependencies",
            [
                line.strip()
                for line in missing.stdout.splitlines()
                if "not found" in line
            ],
        )
        subprocess.run(
            [
                uv,
                "pip",
                "install",
                "--target",
                str(ROOT / "cu12"),
                "--no-cache",
                "nvidia-cublas-cu12==12.9.3.13",
                "nvidia-cuda-runtime-cu12==12.9.79",
            ],
            check=True,
        )
    version = subprocess.check_output(
        [APP / "llama-server", "--version"],
        stderr=subprocess.STDOUT,
        env=runtime_env(),
        text=True,
    )
    print(version, flush=True)
    if "13209" not in version or "a48159cd9" not in version:
        raise ValueError("Wrong runtime")
    subprocess.run(
        [sys.executable, APP / "convert_hf_to_gguf.py", "--help"],
        stdout=subprocess.DEVNULL,
        check=True,
    )


def export(out):
    raw = out / "merged.bf16.gguf"
    target = out / model_name(out.name)
    for stage, cmd in [
        (
            "convert",
            [
                sys.executable,
                APP / "convert_hf_to_gguf.py",
                out / "merged",
                "--outfile",
                raw,
                "--outtype",
                "bf16",
            ],
        ),
        ("quantize", [APP / "llama-quantize", raw, target, "Q4_K_M", "4"]),
    ]:
        with (out / (stage + ".log")).open("w") as writer:
            rc = subprocess.call(
                cmd, env=runtime_env(), stdout=writer, stderr=subprocess.STDOUT
            )
        if rc:
            print((out / (stage + ".log")).read_text()[-2300:])
            raise RuntimeError(stage)
        print("Completed", stage, flush=True)
    with target.open("rb") as f:
        if f.read(4) != b"GGUF" or not (1.4e9 < target.stat().st_size < 1.8e9):
            raise ValueError("Check Q4 file")
    result = dict(name=target.name, sha256=sha(target), bytes=target.stat().st_size)
    (out / "model.json").write_text(json.dumps(result, indent=2))
    print("KO_MODEL", json.dumps(result), flush=True)


def pack(out):
    report = json.loads((out / "report.json").read_text())
    if (
        not report["qualifies"]
        or sha(out / model_name(out.name)) != report["model"]["sha256"]
    ):
        raise ValueError("Export did not qualify or changed after evaluation")
    parts = out / "parts"
    parts.mkdir(exist_ok=True)
    best = json.loads((out / "fit.json").read_text())["best"]
    manifest = {}
    for item in (
        model_name(out.name),
        "fit.json",
        "model.json",
        "report.json",
        f"epoch{best}/adapter_config.json",
        f"epoch{best}/adapter_model.safetensors",
    ):
        path = out / item
        chunks = []
        with path.open("rb") as stream:
            while block := stream.read(12 * 1024 * 1024):
                name = path.name + f".part{len(chunks):03d}"
                (parts / name).write_bytes(block)
                chunks.append([name, len(block), hashlib.sha256(block).hexdigest()])
        manifest[path.name] = dict(
            bytes=path.stat().st_size, sha256=sha(path), parts=chunks
        )
    (out / "manifest.json").write_text(json.dumps(manifest))
    print(
        "KO_BUNDLE",
        sha(out / "manifest.json"),
        len(manifest[model_name(out.name)]["parts"]),
        flush=True,
    )


if __name__ == "__main__":
    out = ROOT / sys.argv[1]
    if sys.argv[2] == "tools":
        fetch_tools()
    elif sys.argv[2] == "export":
        export(out)
    elif sys.argv[2] == "pack":
        pack(out)
    else:
        raise ValueError("Unknown stage")
