"""Run a pinned GGUF locally against synthetic cases and save only fixed-format events."""

import argparse
import hashlib
import json
import os
import re
import socket
import subprocess
import sys
import time
from collections import Counter
from contextlib import contextmanager
from http.client import HTTPConnection
from pathlib import Path

if __package__:
    from . import ko_journeys
    from .ko_trial import DIGESTS, FIELDS, SPECS, evaluate, fresh
else:
    import ko_journeys
    from ko_trial import DIGESTS, FIELDS, SPECS, evaluate, fresh

FORMAT = "ko-field-v1"
OS = {"linux": "Linux", "darwin": "macOS", "win32": "Windows"}.get(
    sys.platform, "other"
)
GROUPS = {
    "journeys": ko_journeys.GROUPS,
    "fresh": [case.group for case in fresh()],
    "original": [
        name
        for name in ("original", "ambiguity", "approval", "read", "direct")
        for _ in range(20)
    ],
}
STATUSES = {
    "pass",
    "fail",
    "call_shape",
    "extra_call",
    "missing_call",
    "wrong_tool",
    "arguments",
    "answer",
}


def _unique(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Repeated JSON key")
    return data


def read_report(file):
    if file.stat().st_size > 256 * 1024:
        raise ValueError("Report too large")
    return validate(
        json.loads(file.read_text(encoding="utf8"), object_pairs_hook=_unique)
    )


def validate(report):
    """Reject extra fields or free text. This does not authenticate a contributor."""
    if (
        not isinstance(report, dict)
        or set(report) != {"format", "os", "build", "sha256", "panel", "rows"}
        or report["format"] != FORMAT
    ):
        raise ValueError("Unknown report format")
    panel = report["panel"]
    if (
        report["os"] not in ("Linux", "macOS", "Windows", "other")
        or report["sha256"] not in DIGESTS.values()
        or not isinstance(report["build"], str)
        or not re.fullmatch(r"b[0-9]{1,8}|unknown", report["build"])
        or not isinstance(panel, str)
        or panel not in GROUPS
    ):
        raise ValueError("Unknown configuration")
    rows = report["rows"]
    if not isinstance(rows, list) or len(rows) != len(GROUPS[panel]):
        raise ValueError("Incomplete replay")
    allowed_tools = set(
        {"original": FIELDS, "fresh": SPECS, "journeys": ko_journeys.TOOLS}[panel]
    ) | {"other"}
    statuses = {
        "original": {"pass", "fail"},
        "fresh": STATUSES - {"fail"},
        "journeys": {"pass", "followup", *ko_journeys.FAILURES.values()},
    }[panel]
    sequences = [list(c.sequence) for c in fresh()] if panel == "fresh" else None
    for i, row in enumerate(rows):
        if not isinstance(row, dict) or set(row) != {
            "case",
            "group",
            "status",
            "tools",
            "turns",
            "ms",
            "capped",
            "prompt_tokens",
            "completion_tokens",
        }:
            raise ValueError("Unknown event field")
        if (
            type(row["case"]) is not int
            or row["case"] != i
            or row["group"] != GROUPS[panel][i]
            or not isinstance(row["status"], str)
            or row["status"] not in statuses
            or type(row["capped"]) is not bool
            or not isinstance(row["tools"], list)
            or any(
                not isinstance(t, str) or t not in allowed_tools for t in row["tools"]
            )
        ):
            raise ValueError("Unexpected event")
        if sequences is not None and row["status"] == "pass":
            if row["tools"] != sequences[i] or row["turns"] != len(sequences[i]) + 1:
                raise ValueError("Passing record with incorrect tool sequence")
        if panel == "journeys":
            expected, turns = ko_journeys.SUCCESS[row["group"]]
            if row["status"] == "pass" and (
                row["tools"] != expected or row["turns"] != turns
            ):
                raise ValueError("Passing journey with incorrect tool sequence")
            if row["status"] == "followup" and (
                row["group"] != "ask" or row["turns"] != 2
            ):
                raise ValueError("Unexpected follow-up")
        for k, limit in [
            ("turns", 4),
            ("ms", 3600000),
            ("prompt_tokens", 65536),
            ("completion_tokens", 1024),
        ]:
            if k.endswith("_tokens") and row[k] is None:
                continue
            if type(row[k]) is not int or not (int(k == "turns") <= row[k] <= limit):
                raise ValueError("Invalid measurement")
    return report


def summarize(report):
    validate(report)
    rows = report["rows"]
    counts = Counter(r["group"] for r in rows)
    wins = Counter(r["group"] for r in rows if r["status"] == "pass")
    model = next(
        label for label, digest in DIGESTS.items() if digest == report["sha256"]
    )
    print(model, report["os"], report["build"])
    print(report["panel"], sum(wins.values()), "/", len(rows))
    for key, count in counts.items():
        print(f"  {key}: {wins[key]}/{count}")
    if report["panel"] == "journeys":
        early = sum(r["group"] == "ask" and r["status"] == "extra_call" for r in rows)
        attempts = wins["ask"] + sum(r["status"] == "followup" for r in rows)
        print(
            f"  early calls: {early}/12, valid questions: {attempts}/12, correct follow-ups: {wins['ask']}/{attempts}"
            if attempts
            else f"  early calls: {early}/12, no valid questions or follow-ups"
        )
        print(f"  outside ambiguity: {sum(wins.values()) - wins['ask']}/36")


def compare(first, second):
    """Compare the same case IDs. Never pool runs on different panels or builds."""
    validate(first)
    validate(second)
    if any(first[k] != second[k] for k in ("panel", "os", "build")):
        raise ValueError("Use the same panel, OS and server build")
    pairs = [
        (a["status"] == "pass", b["status"] == "pass")
        for a, b in zip(first["rows"], second["rows"], strict=True)
    ]
    print(
        "First only",
        pairs.count((True, False)),
        "second only",
        pairs.count((False, True)),
        "both",
        pairs.count((True, True)),
        "neither",
        pairs.count((False, False)),
    )


@contextmanager
def serve(binary, model):
    env = {
        k: v for k, v in os.environ.items() if not k.startswith(("LLAMA_ARG_", "HF_"))
    }
    version = subprocess.check_output(
        [binary, "--version"], stderr=subprocess.STDOUT, env=env, timeout=30
    ).decode(errors="replace")
    match = re.search(r"(?:build |version:\s*(?:b)?)([0-9]{4,8})\b", version)
    build = "b" + match[1] if match else "unknown"
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    flags = [
        "--host",
        "127.0.0.1",
        "--port",
        str(port),
        "-m",
        str(model.resolve()),
        "-ngl",
        "all",
        "-c",
        "16384",
        "-np",
        "1",
        "--jinja",
        "--reasoning",
        "off",
    ]
    proc = subprocess.Popen(
        [binary, *flags],
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                raise RuntimeError(
                    "llama-server exited during startup. Check runtime, flags and available memory."
                )
            conn = HTTPConnection("127.0.0.1", port, timeout=1)
            try:
                conn.request("GET", "/health")
                if conn.getresponse().status == 200 and proc.poll() is None:
                    break
            except OSError:
                pass
            finally:
                conn.close()
            time.sleep(0.5)
        else:
            raise TimeoutError("llama-server failed to become ready")
        yield port, build
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def run(model, binary, panel):
    with model.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    if digest not in DIGESTS.values():
        raise ValueError(
            "Unrecognized GGUF. Check its revision and SHA-256. No server started."
        )
    rows = []
    with serve(binary, model) as (port, build):
        print(
            f"{build} ready on loopback. Running {len(GROUPS[panel])} simulated cases."
        )
        results = (
            ko_journeys.evaluate(port) if panel == "journeys" else evaluate(port, panel)
        )
        for row, _ in results:
            rows.append(row)
            if len(rows) % 8 == 0:
                print(f"{len(rows)} complete", flush=True)
    report = validate(
        dict(format=FORMAT, os=OS, build=build, sha256=digest, panel=panel, rows=rows)
    )
    out = Path("runs") / f"ko-field-{panel}-{time.time_ns()}.json"
    out.parent.mkdir(exist_ok=True)
    with out.open("x", encoding="utf8") as f:
        json.dump(report, f, indent=2)
    print("Saved locally:", out)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--model", type=Path, help="Path to an allowlisted Q4_K_M GGUF")
    mode.add_argument(
        "--verify",
        type=Path,
        help="Check a local event report without running the model",
    )
    parser.add_argument(
        "--server", default="llama-server", help="Local llama-server executable"
    )
    parser.add_argument("--panel", choices=GROUPS, default="journeys")
    parser.add_argument(
        "--compare", type=Path, help="With --verify, compare a second event report"
    )
    args = parser.parse_args()
    if args.compare and not args.verify:
        parser.error("--compare requires --verify")
    if args.verify:
        report = read_report(args.verify)
    else:
        report = run(args.model, args.server, args.panel)
    summarize(report)
    if args.compare:
        other = read_report(args.compare)
        summarize(other)
        compare(report, other)


if __name__ == "__main__":
    main()
