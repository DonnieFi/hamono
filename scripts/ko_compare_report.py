"""Re-score complete local Modal comparison traces and emit paired metrics only."""

import argparse
from collections import Counter
import json
from pathlib import Path
import random
from statistics import median, mean

if __package__:
    from .ko_trial import DIGESTS, SEEDS, FIELDS, SPECS, battery, check, fresh, run_case
else:
    from ko_trial import DIGESTS, SEEDS, FIELDS, SPECS, battery, check, fresh, run_case

MODELS = ("ko", "fonzie")
PANELS = {
    ("original", None): list(battery()),
    **{("fresh", s): list(fresh()) for s in (None, *SEEDS)},
}


def recheck(row, item, trace, panel):
    replies = iter(trace)

    def step(messages):
        try:
            return next(replies)
        except StopIteration:
            raise ValueError("Incomplete trace") from None

    if panel == "original":
        status = "pass" if check(*item, step)["pass"] else "fail"
        group = ("original", "ambiguity", "approval", "read", "direct")[
            row["case"] // 20
        ]
    else:
        status, _ = run_case(item, step)
        group = item.group
    tools = []
    for reply in trace:
        for call in reply.get("tool_calls") or []:
            tool = call.get("function", {}).get("name")
            tools.append(
                tool if tool in (FIELDS if panel == "original" else SPECS) else "other"
            )
    if (
        next(replies, None) is not None
        or row.get("tools", tools) != tools
        or row["status"] != status
        or row["group"] != group
        or len(trace) != row["turns"]
    ):
        raise ValueError("Trace and score disagree")


def load(path):
    rows = {(model, panel, seed): [] for model in MODELS for panel, seed in PANELS}
    verified = complete = False
    with path.open(encoding="utf8") as f:
        for line in f:
            event = json.loads(line)
            if event["event"] == "verified":
                verified = event["sha256"] == {m: DIGESTS[m] for m in MODELS}
            if event["event"] == "complete":
                complete = True
            if event["event"] != "case":
                continue
            key = (event["model"], event["panel"], event["seed"])
            row = event["row"]
            if (
                key not in rows
                or not verified
                or complete
                or row["case"] != len(rows[key])
                or row["case"] >= len(PANELS[key[1:]])
            ):
                raise ValueError("Unverified, unexpected or out-of-order case")
            item = PANELS[key[1:]][row["case"]]
            trace = event["replies"]
            recheck(row, item, trace, key[1])
            if key[1] == "fresh" and item.group in ("lookup", "retry"):
                # A fourth turn in a retry case only happens after the verified fetch.
                row["received_page"] = len(trace) == len(item.sequence) + 1
                text = trace[-1].get("content") or ""
                row["code_without_link"] = (
                    row["status"] == "answer"
                    and item.answer in text
                    and item.url not in text
                )
            rows[key].append(row)
    if not complete or any(len(v) != len(PANELS[k[1:]]) for k, v in rows.items()):
        raise ValueError("Incomplete run")
    return rows


def interval(deltas):
    """Paired 95% interval on 48 prompts. Keep seeds and paired record IDs together."""
    if len(deltas) != 48:
        raise ValueError("Expected 48 per-prompt differences")
    # Eight direct questions, eight ambiguity/record pairs and three sets of eight bulletin cases.
    strata = [
        deltas[:8],
        [deltas[i] + deltas[i + 1] for i in range(8, 24, 2)],
        deltas[24:32],
        deltas[32:40],
        deltas[40:],
    ]
    rng = random.Random(42)
    samples = sorted(
        100 * sum(sum(rng.choices(s, k=8)) for s in strata) / 48 for _ in range(10000)
    )
    return [round(samples[i], 2) for i in (249, 9749)]


def summarize(rows):
    report = {}
    for name, panel, seeds in [
        ("original", "original", [None]),
        ("fresh", "fresh", [None]),
        ("sampled", "fresh", SEEDS),
    ]:
        info = report[name] = {}
        hits = {}
        for model in MODELS:
            runs = [rows[model, panel, s] for s in seeds]
            trials = [r for run in runs for r in run]
            counts = Counter(r["group"] for r in trials)
            wins = Counter(r["group"] for r in trials if r["status"] == "pass")
            hits[model] = [[int(r["status"] == "pass") for r in run] for run in runs]
            info[model] = dict(
                total=len(trials),
                passed=sum(wins.values()),
                by_run=[sum(seq) for seq in hits[model]],
                by_group={g: [wins[g], n] for g, n in counts.items()},
                calls_before_clarifying=sum(
                    bool(r["tools"]) for r in trials if r["group"] == "ambiguity"
                ),
                direct_with_calls=sum(
                    bool(r["tools"]) for r in trials if r["group"] == "direct"
                ),
                capped=sum(r["capped"] for r in trials),
                median_ms=median(r["ms"] for r in trials),
            )
            if panel == "fresh":
                for group in ("retry", "lookup"):
                    subset = [r for r in trials if r["group"] == group]
                    info[model][group + "_detail"] = {
                        "received_page": sum(r["received_page"] for r in subset),
                        "code_without_link": sum(
                            r["code_without_link"] for r in subset
                        ),
                        "extra_call": sum(r["status"] == "extra_call" for r in subset),
                    }
            for metric in ("prompt_tokens", "completion_tokens"):
                values = [r[metric] for r in trials]
                info[model]["median_" + metric] = (
                    median(values) if None not in values else None
                )
        pairs = [
            list(zip(k, f, strict=True))
            for k, f in zip(hits["ko"], hits["fonzie"], strict=True)
        ]
        delta = [mean(k - f for k, f in trials) for trials in zip(*pairs, strict=True)]
        info["ko_only"] = sum(k > f for trial in pairs for k, f in trial)
        info["fonzie_only"] = sum(k < f for trial in pairs for k, f in trial)
        info["ko_minus_fonzie_pp"] = round(100 * mean(delta), 2)
        if panel == "fresh":
            info["paired_95_pp"] = interval(delta)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    print(json.dumps(summarize(load(parser.parse_args().file)), indent=2))
