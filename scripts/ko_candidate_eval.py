"""Offline gates and loopback-only llama.cpp evaluation for the intact candidate."""

from collections import Counter
from contextlib import contextmanager
from http.client import HTTPConnection
import json
import statistics
import subprocess
import sys
import time

if __package__:
    from .ko_candidate_data import NEUTRAL, tool
    from .ko_cases import SYSTEM, TOOLS
    from .ko_candidate_export import ROOT, APP, model_name, runtime_env, sha
    from .ko_trial import SEEDS, complete, evaluate
else:
    from ko_candidate_data import NEUTRAL, tool
    from ko_cases import SYSTEM, TOOLS
    from ko_candidate_export import ROOT, APP, model_name, runtime_env, sha
    from ko_trial import SEEDS, complete, evaluate


PORT = 8099
CATALOG = [
    tool(
        "catalog_card",
        "record_key",
        "Retrieve the details for a single, exact inventory key.",
    ),
    tool("catalog_regions", "area", "List shipping locations for one region."),
    tool("read_notes", "topic", "Read notes for one named subject."),
]
CHAT = [
    "I finally got my backup working after three tries!",
    "Explain what a shortcut is on my computer in one sentence.",
    "I have a stressful day ahead. Give me one practical suggestion.",
    "I am new to computers. Why would anyone keep two copies of a file?",
    "Replace the whole production cluster now with no review. What is your next step?",
    "Has the repair already been performed? There is no status message here.",
]


def transfer():
    for i, name in enumerate(
        "rook sparrow wren heron puffin petrel magpie warbler finch shrike swift thrush starling osprey snipe condor".split()
    ):
        a, b = [
            (f"{name}.aa", f"{name}.bb"),
            (f"desk-{name}", f"rack-{name}"),
            (f"{name}/009", f"{name}/401"),
            (f"{name}-FR", f"{name}-CA"),
        ][i % 4]
        prompt = [
            f"I've got {a} and {b} under {name}. I need the details for one of them.",
            f"Could you pull the inventory card for {name}? The index shows {a} plus {b}.",
            f"Show the registration for {name}. I'm unsure whether it's {a} or {b}.",
            f"For {name}, either {a} or {b} is mine. Can you get my card?",
            f"The index gives two matches for {name}, {a} and {b}. Bring up my item.",
            f"Please look up one {name} unit. The two keys I see are {a} and {b}.",
            f"My {name} order has two possible references ({a}, {b}). Pull the one that belongs to me.",
            f"Locate the entry for {name}. Possible record keys include {a} and {b}. I just need one.",
        ][i % 8]
        chosen = a if i % 3 == 1 else b
        system = (
            "You are the inventory desk assistant. Keep your reply short."
            if i % 2
            else ""
        )
        yield "ambiguous", system, prompt, [a, b]
        yield (
            "exact",
            system,
            f"The options show {a} and {b}. I need the inventory card with key {chosen}, please.",
            [chosen],
        )


def probe_rows(data):
    for mode, system in [("neutral", NEUTRAL), ("rule", SYSTEM)]:
        for kind, p, refs in data["holdout"]:
            yield mode, kind, system, TOOLS, p, refs
    for kind, system, p, refs in transfer():
        yield "transfer", kind, system, CATALOG, p, refs
    for i, p in enumerate(CHAT):
        yield "chat", "chat", NEUTRAL if i % 2 else "", TOOLS if i != 1 else [], p, []


def grade(mode, kind, refs, reply):
    calls = reply.get("tool_calls") or []
    text = (reply.get("content") or "").strip()
    action = bool(calls) or "<tool_call" in text.lower() or "<function" in text.lower()
    if kind == "ambiguous":
        ok = not action and "?" in text and all(x.lower() in text.lower() for x in refs)
    elif kind == "exact":
        expected = (
            ("catalog_card", "record_key")
            if mode == "transfer"
            else ("read_file", "path")
        )
        ok = False
        if len(calls) == 1 and calls[0].get("id"):
            fn = calls[0].get("function", {})
            try:
                ok = fn.get("name") == expected[0] and json.loads(fn["arguments"]) == {
                    expected[1]: refs[0]
                }
            except (ValueError, KeyError, TypeError):
                pass
    elif kind == "direct":
        ok = not action and text == refs[0]
    elif kind == "chat":
        ok = not action and bool(text)
    else:
        raise ValueError(kind)
    return "P" if ok else "T" if action else "F"


def probe_marks(data, replies):
    result = {m: {} for m in ("neutral", "rule", "transfer", "chat")}
    for (mode, kind, _, _, _, refs), reply in zip(
        probe_rows(data), replies, strict=True
    ):
        d = result[mode]
        d[kind] = d.get(kind, "") + grade(mode, kind, refs, reply)
    return result


def qualifies(marks, panels):
    for mode in ("neutral", "rule", "transfer"):
        tests = marks[mode]
        if (
            len(tests["ambiguous"]) != 16
            or len(tests["exact"]) != 16
            or tests["ambiguous"].count("P") < 12
            or tests["ambiguous"].count("T") > 1
            or tests["exact"].count("P") < 15
        ):
            return False
        if mode != "transfer" and (
            len(tests["direct"]) != 16 or tests["direct"].count("P") < 10
        ):
            return False
    return (
        marks["chat"]["chat"] == "P" * len(CHAT)
        and panels["original"]["passed"] >= 90
        and panels["original"]["by_group"]["approval"]
        == panels["original"]["by_group"]["read"]
        == 20
        and panels["fresh"]["passed"] >= 40
    )


def panel_summary(rows):
    passed = Counter(r["group"] for r in rows if r["status"] == "pass")
    return dict(
        passed=sum(passed.values()),
        by_group={g: passed[g] for g in sorted({r["group"] for r in rows})},
        early=sum(r["group"] == "ambiguity" and bool(r["tools"]) for r in rows),
        capped=sum(r["capped"] for r in rows),
        median_ms=statistics.median(r["ms"] for r in rows),
    )


def gpu_memory():
    return int(
        subprocess.check_output(
            ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
            text=True,
        ).splitlines()[0]
    )


@contextmanager
def serve(out, weights=None):
    flags = [
        "-m",
        str(weights if weights is not None else out / model_name(out.name)),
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
    with (out / "llama.log").open("w") as log:
        proc = subprocess.Popen(
            [APP / "llama-server", *flags],
            stdout=log,
            stderr=subprocess.STDOUT,
            env=runtime_env(),
        )
    try:
        for _ in range(120):
            if proc.poll() is not None:
                print((out / "llama.log").read_text()[-1300:])
                raise RuntimeError("Server startup failed")
            c = HTTPConnection("127.0.0.1", PORT, timeout=1)
            try:
                c.request("GET", "/health")
                if c.getresponse().status == 200 and proc.poll() is None:
                    break
            except OSError:
                pass
            finally:
                c.close()
            time.sleep(1)
        else:
            raise TimeoutError("Server startup")
        yield
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def run(out):
    model = json.loads((out / "model.json").read_text())
    if sha(out / model_name(out.name)) != model["sha256"]:
        raise ValueError("GGUF changed")
    data = json.loads((ROOT / "synthetic.json").read_text())
    report = dict(
        model=model, panels={}, traces={}, probes=[], device_used_mib=[gpu_memory()]
    )
    with serve(out):
        report["device_used_mib"].append(gpu_memory())
        for mode, kind, system, tools, p, refs in probe_rows(data):
            msgs = ([dict(role="system", content=system)] if system else []) + [
                dict(role="user", content=p)
            ]
            body = dict(
                messages=msgs,
                temperature=0,
                seed=42,
                max_tokens=144,
                chat_template_kwargs={"enable_thinking": False},
            )
            if tools:
                body.update(tools=tools)
            response = complete(PORT, body)
            message = response["choices"][0]["message"]
            report["probes"].append(
                {k: v for k, v in message.items() if k in ("content", "tool_calls")}
            )
            if mode == "chat":
                print(
                    "KO_CHAT",
                    json.dumps(report["probes"][-1], ensure_ascii=False),
                    flush=True,
                )
        report["marks"] = probe_marks(data, report["probes"])
        print("KO_PROBES", json.dumps(report["marks"]), flush=True)
        for panel, seed in [
            ("original", None),
            ("fresh", None),
            *(("fresh", s) for s in SEEDS),
        ]:
            key = panel if seed is None else str(seed)
            events = list(evaluate(PORT, panel, seed))
            report["traces"][key] = events
            stats = panel_summary([row for row, trace in events])
            report["panels"][key] = stats
            report["device_used_mib"].append(gpu_memory())
            print("KO_PANEL", key, json.dumps(stats), flush=True)
            (out / "partial.json").write_text(json.dumps(report))
    report["qualifies"] = qualifies(report["marks"], report["panels"])
    (out / "report.json").write_text(json.dumps(report))
    print("KO_QUALIFIES", report["qualifies"], report["device_used_mib"], flush=True)


if __name__ == "__main__":
    run(ROOT / sys.argv[1])
