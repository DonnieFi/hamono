"""Check and summarize the structured results from a complete synthetic Colab run."""

import argparse
import hashlib
import json
from pathlib import Path
import random
import re

SEEDS = (42, 17, 89)
ARMS = ("base", "template", "inkling", "repeat")
MODES = ("rule", "neutral")
GROUPS = ("ambiguous", "exact", "direct")


def order_digest(seed):
    rng = random.Random(seed)
    indices = list(range(112))
    order = []
    for _ in range(2):
        rng.shuffle(indices)
        order.extend(indices)
    return hashlib.sha256(bytes(order)).hexdigest()


def read_events(files):
    for file in files:
        with file.open(encoding="utf8", errors="replace") as stream:
            for line in stream:
                if line.startswith("KO_RESULT "):
                    yield json.loads(line.removeprefix("KO_RESULT "))


def checked(events):
    starts, ends, epochs, fits, rows = {}, set(), set(), {}, {}
    for event in events:
        name = event["event"]
        seed = event["seed"]
        if seed not in SEEDS or seed in ends:
            raise ValueError("Bad or already completed seed")
        if name == "versions":
            versions = tuple(event[k] for k in ("torch", "transformers", "peft", "gpu"))
            if seed in starts or versions not in {
                ("2.14.1+cu130", "4.57.3", "0.18.0", "NVIDIA L4"),
                ("2.15.0+cu132", "5.27.1", "0.22.0", "NVIDIA L4"),
            }:
                raise ValueError("Repeated start or unexpected environment")
            starts[seed] = versions
            continue
        if seed not in starts:
            raise ValueError("Missing runtime information")
        if name == "complete":
            ends.add(seed)
            continue
        arm = event["arm"]
        if arm not in ARMS or (arm == "base" and name != "eval"):
            raise ValueError("Unknown arm or training on the base")
        if name == "epoch":
            key = (seed, arm, event["epoch"])
            if key in epochs or key[-1] not in (1, 2):
                raise ValueError("Duplicate or unexpected epoch")
            epochs.add(key)
        elif name == "fit":
            if (
                (seed, arm) in fits
                or not all((seed, arm, i) in epochs for i in (1, 2))
                or event["steps"] != 56
                or event["order"] != order_digest(seed)
                or not re.fullmatch("[a-f0-9]{64}", event["init"])
                or type(event["targets"]) is not int
                or event["targets"] <= 0
            ):
                raise ValueError("Unmatched optimizer or row order")
            fits[seed, arm] = event
        elif name == "eval":
            key = (seed, arm, event["mode"])
            if (
                key in rows
                or key[-1] not in MODES
                or (arm != "base" and (seed, arm) not in fits)
                or any(not re.fullmatch("[PTF]{16}", event[g]) for g in GROUPS)
            ):
                raise ValueError("Repeated, incomplete or untrained evaluation")
            rows[key] = {g: event[g] for g in GROUPS}
        else:
            raise ValueError("Unexpected event")
    if (
        ends != set(SEEDS)
        or len(set(starts.values())) != 1
        or len(rows) != len(SEEDS) * len(ARMS) * len(MODES)
        or len({fit["init"] for fit in fits.values()}) != len(SEEDS)
        or any(len({fits[s, a]["init"] for a in ARMS[1:]}) != 1 for s in SEEDS)
        or any(len({fits[s, a]["targets"] for s in SEEDS}) != 1 for a in ARMS[1:])
    ):
        raise ValueError("Inconsistent runs, missing seeds or unpaired initialization")
    return rows, {a: fits[SEEDS[0], a]["targets"] for a in ARMS[1:]}, starts[SEEDS[0]]


def summarize(events):
    rows, targets, versions = checked(events)
    result = dict(versions=versions, seeds=SEEDS, target_tokens_per_epoch=targets)
    for mode in MODES:
        runs = result[mode] = {}
        marks = {}
        for arm in ARMS:
            scores = [rows[s, arm, mode] for s in SEEDS]
            groups = {g: "".join(score[g] for score in scores) for g in GROUPS}
            marks[arm] = "".join(groups.values())
            runs[arm] = dict(
                passes={g: seq.count("P") for g, seq in groups.items()},
                premature_markers=groups["ambiguous"].count("T"),
                direct_markers=groups["direct"].count("T"),
                per_seed=[
                    sum(seq.count("P") for seq in score.values()) for score in scores
                ],
                total=marks[arm].count("P"),
            )
        for other in ("template", "repeat"):
            pairs = list(zip(marks["inkling"], marks[other], strict=True))
            runs[f"inkling_vs_{other}"] = dict(
                inkling_only=sum(a == "P" and b != "P" for a, b in pairs),
                other_only=sum(a != "P" and b == "P" for a, b in pairs),
            )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path, nargs="+")
    print(json.dumps(summarize(read_events(parser.parse_args().log)), indent=2))
