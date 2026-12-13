"""Receive a gated local test build in verified parts over the authenticated Colab CLI."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import time

if __package__:
    from .ko_candidate_data import TRAINING
    from .ko_candidate_eval import panel_summary, probe_marks, qualifies
    from .ko_candidate_export import model_name, sha
    from .ko_candidate_job import DATA_HASHES
    from .ko_candidate_train import score
    from .ko_compare_report import PANELS, recheck
    from .ko_matched import holdout, packages
    from .ko_report import verify_adapter_layout
else:
    from ko_candidate_data import TRAINING
    from ko_candidate_eval import panel_summary, probe_marks, qualifies
    from ko_candidate_export import model_name, sha
    from ko_candidate_job import DATA_HASHES
    from ko_candidate_train import score
    from ko_compare_report import PANELS, recheck
    from ko_matched import holdout, packages
    from ko_report import verify_adapter_layout


FILES = (
    "model.json",
    "fit.json",
    "report.json",
    "adapter_config.json",
    "adapter_model.safetensors",
)


def read_manifest(root, expected, run="v1"):
    file = root / "manifest.json"
    if sha(file) != expected:
        raise ValueError("Unrecognized build manifest")
    manifest = json.loads(file.read_text())
    if set(manifest) != set(FILES) | {model_name(run)}:
        raise ValueError("Unexpected file set")
    for name, entry in manifest.items():
        if (
            not 0
            < entry["bytes"]
            <= (1800000000 if name == model_name(run) else 16000000)
        ):
            raise ValueError("Unexpected file size")
        total = 0
        for i, (item, num, digest) in enumerate(entry["parts"]):
            if (
                item != name + f".part{i:03d}"
                or not 0 < num <= 12 * 1024 * 1024
                or not re.fullmatch("[a-f0-9]{64}", digest)
            ):
                raise ValueError("Invalid part")
            total += num
        if total != entry["bytes"] or not re.fullmatch("[a-f0-9]{64}", entry["sha256"]):
            raise ValueError("Invalid file record")
    return manifest


def receive(root, expected, session, run, model_batch=None):
    """Optional synchronous sink for a separate disk. Verify on that disk afterwards."""
    if not re.fullmatch(r"[a-zA-Z0-9-]{1,64}", session) or not re.fullmatch(
        r"v[1-9][0-9]*", run
    ):
        raise ValueError("Unexpected session or run name")
    root.mkdir(exist_ok=True, parents=True)
    work = root / ".transfer"
    work.mkdir(exist_ok=True)

    def get(filename, target, digest):
        if target.exists():
            if sha(target) == digest:
                return
            raise ValueError("Refusing to overwrite: " + target.name)
        tmp = work / (target.name + ".partial")
        for attempt in range(4):
            try:
                proc = subprocess.run(
                    [
                        "colab",
                        "download",
                        "-s",
                        session,
                        f"/content/ko/{run}/{filename}",
                        str(tmp),
                    ],
                    timeout=105,
                    capture_output=True,
                )
                if proc.returncode == 0 and sha(tmp) == digest:
                    tmp.replace(target)
                    return
            except subprocess.TimeoutExpired:
                pass
            time.sleep(2**attempt)
        raise RuntimeError("Download or checksum failed: " + filename)

    get("manifest.json", root / "manifest.json", expected)
    manifest = read_manifest(root, expected, run)
    for filename in (*FILES, model_name(run)):
        target = root / filename
        entry = manifest[filename]
        if target.exists():
            if sha(target) != entry["sha256"]:
                raise ValueError("Existing file differs: " + filename)
            continue

        def part(item):
            name, n, d = item
            p = work / name
            get("parts/" + name, p, d)
            if p.stat().st_size != n:
                raise ValueError("Part length")
            return p

        if filename == model_name(run) and model_batch is not None:
            # Bound local staging to three parts, even if network storage is slower.
            digest = hashlib.sha256()
            parts = entry["parts"]
            with ThreadPoolExecutor(max_workers=3) as workers:
                for start in range(0, len(parts), 3):
                    batch = list(workers.map(part, parts[start : start + 3]))
                    for path in batch:
                        digest.update(path.read_bytes())
                    model_batch(batch)
                    for path in batch:
                        path.unlink()
                    print(filename, start + len(batch), "/", len(parts), flush=True)
            if digest.hexdigest() != entry["sha256"]:
                raise ValueError("Stream checksum mismatch")
            continue

        tmp = work / (filename + ".joined")
        with tmp.open("wb") as stream, ThreadPoolExecutor(max_workers=3) as workers:
            for i, path in enumerate(workers.map(part, entry["parts"]), 1):
                with path.open("rb") as data:
                    shutil.copyfileobj(data, stream, 1024 * 1024)
                if i % 10 == 0:
                    print(filename, i, "/", len(entry["parts"]), flush=True)
        if sha(tmp) != entry["sha256"]:
            raise ValueError("Reassembly failed")
        tmp.rename(target)
        print("Verified", filename, entry["bytes"], flush=True)
        for name, _, _ in entry["parts"]:
            (work / name).unlink()


def check_fit(fit, config, run):
    history = fit["epochs"]
    if (
        fit["base"] != "openbmb/MiniCPM5-2B"
        or fit["revision"] != "42433e90dad95123ab87729fd7011e7110629556"
        or fit["base"] != config["base_model_name_or_path"]
        or fit["revision"] != config["revision"]
        or fit["row_digest"] != DATA_HASHES[run]
        or (fit["rows"], fit.get("lr", 8e-5)) != TRAINING[run]
        or fit["seed"] != 42
        or fit["packages"] != packages("current")
        or [h["epoch"] for h in history] != [1, 2, 3]
        or any(list(score(h["scores"])) != h["order"] for h in history)
        or fit["best"] != max(history, key=lambda h: h["order"])["epoch"]
        or config["r"] != 8
        or config["lora_alpha"] != 16
        or set(config["target_modules"]) != {"q_proj", "v_proj"}
    ):
        raise ValueError("Adapter provenance or checkpoint selection")


def verify(root, expected, run="v1"):
    manifest = read_manifest(root, expected, run)
    for name, info in manifest.items():
        if (root / name).stat().st_size != info["bytes"] or sha(root / name) != info[
            "sha256"
        ]:
            raise ValueError("Checksum mismatch: " + name)
    with (root / model_name(run)).open("rb") as f:
        if struct.unpack("<4sIQ", f.read(16)) != (b"GGUF", 3, 381):
            raise ValueError("Bad GGUF header or tensor count")
    fit = json.loads((root / "fit.json").read_text())
    config = json.loads((root / "adapter_config.json").read_text())
    check_fit(fit, config, run)
    verify_adapter_layout(root, fit["base"], fit["revision"])
    report = json.loads((root / "report.json").read_text())
    model = json.loads((root / "model.json").read_text())
    if (
        model != report["model"]
        or model["name"] != model_name(run)
        or model["sha256"] != manifest[model_name(run)]["sha256"]
        or model["bytes"] != manifest[model_name(run)]["bytes"]
    ):
        raise ValueError("Manifest does not identify the evaluated model")
    marks = probe_marks({"holdout": list(holdout())}, report["probes"])
    panels = {}
    for (panel, seed), cases in PANELS.items():
        key = panel if seed is None else str(seed)
        events = report["traces"][key]
        for i, ((row, trace), case) in enumerate(zip(events, cases, strict=True)):
            if row["case"] != i:
                raise ValueError("Case order")
            recheck(row, case, trace, panel)
        panels[key] = panel_summary([r for r, _ in events])
    if (
        marks != report["marks"]
        or panels != report["panels"]
        or not report["qualifies"]
        or not qualifies(marks, panels)
    ):
        raise ValueError("Qualification failed on local replay")
    print("Verified", model)
    print(json.dumps(dict(marks=marks, panels=panels), indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("manifest_sha256")
    parser.add_argument("--session")
    parser.add_argument("--run", default="v1")
    args = parser.parse_args()
    if args.session:
        receive(args.directory, args.manifest_sha256, args.session, args.run)
    verify(args.directory, args.manifest_sha256, args.run)
