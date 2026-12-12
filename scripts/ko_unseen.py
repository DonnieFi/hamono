"""Synthetic timetable and museum tests, held back until after model selection."""

import argparse
import json
from pathlib import Path

if __package__:
    from .ko_journeys import SCHEDULE, assess, request
    from .ko_candidate_eval import PORT, serve
    from .ko_candidate_export import ROOT, model_name, sha
    from .ko_trial import DIGESTS, evaluate as trial
else:
    from ko_journeys import SCHEDULE, assess, request
    from ko_candidate_eval import PORT, serve
    from ko_candidate_export import ROOT, model_name, sha
    from ko_trial import DIGESTS, evaluate as trial


def replay(path, digest, model_digest):
    if sha(path) != digest:
        raise ValueError("Timetable file changed")
    data = json.loads(path.read_text())
    replies = iter(data["replies"])

    def generate(*_):
        try:
            reply = next(replies)
        except StopIteration:
            raise ValueError("Incomplete timetable replies") from None
        if not isinstance(reply, dict):
            raise ValueError("Invalid timetable reply")
        return reply

    scores = assess(generate)
    if (
        data["sha256"] != model_digest
        or scores != data["marks"]
        or any(True for _ in replies)
    ):
        raise ValueError("Timetable replay disagrees")
    return scores


PEERS = {
    "minicpm": {
        "repo": "openbmb/MiniCPM5-2B-GGUF",
        "revision": "8ad02b786ab81e33d465e1c80562640c55ab2877",
        "filename": "MiniCPM5-2B-Q4_K_M.gguf",
        "sha256": DIGESTS["minicpm"],
        "size": 1561318368,
    },
    "qwen": {
        "repo": "unsloth/Qwen3.5-2B-GGUF",
        "revision": "f6d5376be1edb4d416d56da11e5397a961aca8ae",
        "filename": "Qwen3.5-2B-Q4_K_M.gguf",
        "sha256": DIGESTS["qwen"],
        "size": 1280835840,
    },
    "fonzie": {
        "repo": "devopsfortunato/Fonzie0.2-4B-GGUF",
        "filename": "Fonzie0.2-4B-Q4_K_M.gguf",
        "revision": "62224897c73cfac7dc3212115d54ea7324fb01fc",
        "sha256": DIGESTS["fonzie"],
        "size": 2783446656,
    },
}


def evaluate(directory, peer=None):
    report = json.loads((directory / "report.json").read_text())
    if not report["qualifies"]:
        raise RuntimeError("Select the candidate before running this panel")
    path = directory / (f"timetable-{peer}.json" if peer else "timetable.json")
    expected = PEERS[peer]["sha256"] if peer else report["model"]["sha256"]
    if path.exists():
        scores = replay(path, sha(path), expected)
        print(
            "KO_ALREADY_SCORED", peer or directory.name, sha(path), scores, flush=True
        )
        return
    if peer:
        from huggingface_hub import hf_hub_download

        spec = PEERS[peer]
        weights = Path(
            hf_hub_download(
                spec["repo"], spec["filename"], revision=spec["revision"], token=False
            )
        )
        if weights.stat().st_size != spec["size"]:
            raise RuntimeError("Wrong control size")
    else:
        weights = directory / model_name(directory.name)
    if sha(weights) != expected:
        raise RuntimeError("Unexpected file")
    print("KO_TESTING", peer or directory.name, expected, flush=True)
    replies = []

    def record(messages, tools=SCHEDULE):
        reply = request(PORT, messages, tools)["choices"][0]["message"]
        replies.append(reply)
        return reply

    with serve(directory, weights):
        result = assess(record)
        if peer in ("minicpm", "qwen"):
            events = list(trial(PORT, "fresh", None))
            baseline = directory / f"greedy-{peer}.json"
            baseline.write_text(json.dumps(dict(sha256=expected, events=events)))
            print(
                "KO_GREEDY",
                peer,
                sha(baseline),
                sum(r["status"] == "pass" for r, _ in events),
                flush=True,
            )
    path.write_text(json.dumps(dict(sha256=expected, marks=result, replies=replies)))
    replay(path, sha(path), expected)
    print(
        "KO_UNSEEN",
        json.dumps(
            dict(
                name=peer or directory.name,
                sha256=expected,
                marks=result,
                file_sha256=sha(path),
            )
        ),
        flush=True,
    )


def replay_development(path, digest, model_digest):
    """Check the earlier bulletin panel separately, using the original scorer."""
    if __package__:
        from .ko_compare_report import recheck
        from .ko_trial import fresh
    else:
        from ko_compare_report import recheck
        from ko_trial import fresh
    if sha(path) != digest:
        raise ValueError("Development file changed")
    data = json.loads(path.read_text())
    if data["sha256"] != model_digest:
        raise ValueError("Wrong model")
    total = 0
    for i, ((row, trace), case) in enumerate(zip(data["events"], fresh(), strict=True)):
        if row["case"] != i:
            raise ValueError("Unexpected development case")
        recheck(row, case, trace, "fresh")
        total += row["status"] == "pass"
    return total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for mode in ("unseen", "reference"):
        sub.add_parser(mode).add_argument("run")
    offline = sub.add_parser(
        "replay", help="Verify an existing synthetic transcript offline"
    )
    offline.add_argument("file", type=Path)
    offline.add_argument(
        "--sha256", required=True, help="Independent file digest from the run"
    )
    offline.add_argument(
        "--model", required=True, help="Pinned model name or model SHA-256"
    )
    offline.add_argument(
        "--development",
        action="store_true",
        help="Check a greedy bulletin file instead",
    )
    args = parser.parse_args()
    if args.action == "replay":
        model = DIGESTS.get(args.model, args.model)
        if len(model) != 64 or any(c not in "0123456789abcdef" for c in model):
            parser.error("Unknown model name or invalid SHA-256")
        if args.development:
            print(
                "Development", replay_development(args.file, args.sha256, model), "/ 48"
            )
            return
        scores = replay(args.file, args.sha256, model)
        total = sum(v.count("P") for k, v in scores.items() if k != "followup")
        rest = total - scores["ask"].count("P")
        print(
            json.dumps(
                dict(
                    marks=scores,
                    total=total,
                    outside_ambiguity=rest,
                    early=scores["ask"].count("T"),
                    two_turn=rest + scores["followup"].count("P"),
                ),
                indent=2,
            )
        )
        return
    model_name(args.run)
    folder = ROOT / args.run
    if args.action == "reference":
        for peer in PEERS:
            evaluate(folder, peer)
    else:
        evaluate(folder)


if __name__ == "__main__":
    main()
