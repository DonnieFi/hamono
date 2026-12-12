"""Run the three matched seeds in one foreground Colab L4 session with a shared budget."""

import argparse
import json
import math
from pathlib import Path
import re
import secrets
import signal
import subprocess
import time

if __package__:
    from .ko_matched import package
    from .ko_matched_report import read_events, summarize
else:
    from ko_matched import package
    from ko_matched_report import read_events, summarize


def parse_meter(message):
    values = re.search(
        r"Current balance: ([0-9.]+) compute units\s+Usage rate: ([0-9.]+)/hr\s+Active assignments: (\d+)",
        message,
    )
    if not values:
        raise ValueError("Unrecognized Colab budget meter")
    return float(values[1]), float(values[2]), int(values[3])


def meter():
    return parse_meter(
        subprocess.check_output(["colab", "usage"], text=True, timeout=15)
    )


def estimate(before, balance, peak, seconds):
    # Account-wide consumption can also include unrelated jobs. Stop conservatively.
    return max(before - balance, peak * seconds / 3600)


def within_limit(units, spent, peak):
    # Reserve time for the next meter poll, network delays and teardown.
    return spent + max(peak, 25) * 100 / 3600 < units


def stop(name, process):
    if process.poll() is None:
        try:
            subprocess.run(
                ["colab", "stop", "-s", name], timeout=25, capture_output=True
            )
        finally:
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.terminate()
                process.wait(timeout=10)
    sessions = subprocess.check_output(["colab", "sessions"], text=True, timeout=20)
    if name in sessions:
        subprocess.run(["colab", "stop", "-s", name], check=True, timeout=25)


def launch(bundle, stack, minutes, units):
    if not math.isfinite(units) or units <= 0 or minutes < 2:
        raise ValueError(
            "Specify a finite positive unit limit and at least two minutes"
        )
    start = time.monotonic()
    name = "ko-" + stack + "-" + secrets.token_hex(6)
    root = Path("runs") / name
    root.mkdir(exist_ok=False, parents=True)
    job = root / "experiment.py"
    job.write_text(package(bundle, stack), encoding="utf8")
    log = root / "console.log"
    before, peak, count = meter()
    print(name, "preflight", before, peak, count, flush=True)
    if before < units or not within_limit(units, 0, peak):
        raise RuntimeError("Insufficient budget for launch and teardown")
    with log.open("x") as stream:
        proc = subprocess.Popen(
            [
                "colab",
                "run",
                "-s",
                name,
                "--gpu",
                "L4",
                "--timeout",
                "290",
                str(job),
                "42,17,89",
            ],
            stdout=stream,
            stderr=subprocess.STDOUT,
        )
        try:
            while proc.poll() is None:
                remaining = minutes * 60 - (time.monotonic() - start)
                if remaining <= 75:
                    raise TimeoutError("Wall limit approaching")
                try:
                    proc.wait(timeout=min(25, remaining - 75))
                    break
                except subprocess.TimeoutExpired:
                    pass
                balance, rate, count = meter()
                peak = max(peak, rate)
                elapsed = time.monotonic() - start
                spent = estimate(before, balance, peak, elapsed)
                print(
                    "meter",
                    round(elapsed),
                    balance,
                    rate,
                    count,
                    round(spent, 3),
                    flush=True,
                )
                if not within_limit(units, spent, peak) or (elapsed > 240 and peak < 1):
                    raise RuntimeError(
                        "Usage limit approaching or missing GPU readings"
                    )
        finally:
            stop(name, proc)
            print(
                "after", meter(), "elapsed", round(time.monotonic() - start), flush=True
            )
    if proc.returncode:
        raise RuntimeError(f"Colab failed. Check the private log at {log}")
    results = summarize(read_events([log]))
    dest = root / "summary.json"
    dest.write_text(json.dumps(results, indent=2) + "\n", encoding="utf8")
    print("Matched results", dest)


def interrupted(signum, frame):
    raise InterruptedError("Interrupted")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--stack", choices=("current", "reference"), default="current")
    parser.add_argument("--minutes", required=True, type=int)
    parser.add_argument("--units", required=True, type=float)
    args = parser.parse_args()
    signal.signal(signal.SIGTERM, interrupted)
    launch(args.bundle, args.stack, args.minutes, args.units)
