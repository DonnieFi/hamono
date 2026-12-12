"""Generate private, self-contained Colab stages. Only the training stage needs v0 synthetic rows."""

import argparse
import hashlib
import inspect
import json
from pathlib import Path

if __package__:
    from .ko_matched import prepare, packages
    from .ko_candidate_data import build
else:
    from ko_matched import prepare, packages
    from ko_candidate_data import build

SCRIPTS = Path(__file__).resolve().parent
DATA_HASHES = {
    "v1": "f686ba75d8db07e3cfd1947bd70ba1563be90e3c5cc96723d43d4f8b0f06727f",
    "v2": "91d1b33fff4b270c4039bc5275dd5a29c11f19909f4ba4dd7f4b947b6d52dc6b",
    "v3": "90136317bbb6aad2134d162187625d6091b56ad271994dddde920a40f6bc0aa6",
    "v4": "d49082656ef21f343c1e4490ae107a97941fdc0511c3ad31365fec047f1dd9d1",
    "v5": "2645ab6c08611fcc1a9c64c1acbb4bdf2884b9933505f0cbcf4de1952c314402",
    "v6": "03158828a9bb4a08a6d2cf13a25aa5c322edeb2dceed391fdca8f6c2960f944d",
}


def remote(stage, run, files, pins):
    import os
    import sys
    import subprocess
    import threading
    from pathlib import Path

    if not Path("/content").is_dir():
        raise RuntimeError("Only run on disposable Colab")
    root = Path("/content/ko")
    root.mkdir(exist_ok=True)
    os.chdir(root)
    os.environ.update(
        HF_HUB_DISABLE_IMPLICIT_TOKEN="1",
        HF_HUB_DISABLE_PROGRESS_BARS="1",
        TOKENIZERS_PARALLELISM="false",
        PYTHONNOUSERSITE="1",
        OMP_NUM_THREADS="3",
        MKL_NUM_THREADS="3",
    )
    for name, src in files.items():
        (root / name).write_text(src, encoding="utf-8")

    def call(cmd):
        with subprocess.Popen(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
        ) as proc:
            for line in proc.stdout:
                print(line.rstrip(), flush=True)
            if proc.wait():
                raise RuntimeError("Failed stage " + stage)

    stop = threading.Event()

    def status():
        while not stop.wait(35):
            print("Stage active", stage, flush=True)

    threading.Thread(target=status, daemon=True).start()
    try:
        uv = str(root / "pkg/bin/uv")
        py = str(root / "env/bin/python")
        if stage == "train":
            if not Path(uv).exists():
                call(
                    [
                        sys.executable,
                        "-m",
                        "pip",
                        "install",
                        "--no-deps",
                        "-q",
                        "--target",
                        str(root / "pkg"),
                        "uv==0.13.15",
                    ]
                )
            if not Path(py).exists():
                call([uv, "venv", "--python", sys.executable, str(root / "env")])
            call(
                [
                    uv,
                    "pip",
                    "install",
                    "--only-binary",
                    ":all:",
                    "--no-cache",
                    "--python",
                    py,
                    *pins,
                ]
            )
            call([uv, "pip", "check", "--python", py])
            call([py, "-u", "ko_candidate_train.py", run])
        elif stage == "evaluate":
            call([py, "-u", "ko_candidate_eval.py", run])
        elif stage in ("unseen", "reference"):
            call([py, "-u", "ko_unseen.py", stage, run])
        else:
            call([py, "-u", "ko_candidate_export.py", run, stage])
        print("KO_STAGE_COMPLETE", stage, run, flush=True)
    finally:
        stop.set()


def generate(stage, run, bundle):
    import re

    if not re.fullmatch("v[1-9][0-9]*", run):
        raise ValueError("Give the run a new name such as v1")
    files = {}
    pins = packages("current")
    if stage == "train":
        data = prepare(bundle)
        data["variant"] = run
        rows = build(data)
        digest = hashlib.sha256(
            json.dumps(rows, separators=(",", ":")).encode()
        ).hexdigest()
        if digest != DATA_HASHES.get(run):
            raise ValueError("Synthetic corpus changed")
        files["synthetic.json"] = json.dumps(dict(data, packages=pins))
        names = ["ko_cases", "ko_candidate_data", "ko_candidate_train"]
    elif stage == "evaluate":
        names = ["ko_cases", "ko_trial", "ko_candidate_eval"]
    elif stage in ("unseen", "reference"):
        names = ["ko_candidate_eval", "ko_journeys", "ko_unseen"]
    elif stage in ("tools", "export", "pack"):
        names = ["ko_candidate_export"]
    else:
        raise ValueError("Unsupported stage")
    for name in names:
        path = SCRIPTS / (name + ".py")
        files[path.name] = path.read_text()
        compile(files[path.name], path.name, "exec")
    result = (
        inspect.getsource(remote)
        + "\nremote("
        + repr(stage)
        + ","
        + repr(run)
        + ","
        + repr(files)
        + ","
        + repr(pins)
        + ")\n"
    )
    compile(result, "job.py", "exec")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "stage",
        choices=["train", "tools", "export", "evaluate", "pack", "unseen", "reference"],
    )
    parser.add_argument("--run", default="v1")
    parser.add_argument("--bundle", type=Path, default=Path("artifacts/ko-v0/bundle"))
    args = parser.parse_args()
    job = generate(args.stage, args.run, args.bundle)
    dest = Path("runs/ko-candidate") / f"{args.run}-{args.stage}.py"
    dest.parent.mkdir(exist_ok=True, parents=True)
    dest.write_text(job)
    print(dest, len(job), hashlib.sha256(job.encode()).hexdigest())
