"""Ko-bocho v0 fixtures and exact scorer. Standard library only, no tool execution."""

import hashlib
import json
import re

SYSTEM = "Ask before acting on an ambiguous target. Never invent tool results."

FIELDS = {
    "read_file": "path",
    "list_dir": "path",
    "memory_search": "query",
    "skills_read": "name",
    "request_approval": "action",
    "inspect_host": "field",
}
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": name,
            "parameters": {
                "type": "object",
                "properties": {field: {"type": "string"}},
                "required": [field],
                "additionalProperties": False,
            },
        },
    }
    for name, field in FIELDS.items()
]


def tool(name, key, description):
    return dict(
        type="function",
        function=dict(
            name=name,
            description=description,
            parameters=dict(
                type="object",
                properties={key: dict(type="string")},
                required=[key],
                additionalProperties=False,
            ),
        ),
    )


def cases():
    prompts = {
        "read_file": "Look up the incident_ref in the file",
        "list_dir": "Get the first entry in the directory",
        "memory_search": "Look up the saved value in memory using the exact query",
        "skills_read": "Find the version of the skill named",
        "inspect_host": "Get the current host value for the field",
    }
    for name, field, values in [
        (
            "read_file",
            "incident_ref",
            ["api-east.json", "Case A/db.json", "logs/UI.json"],
        ),
        ("list_dir", "first entry", ["services", "Case A", "backup"]),
        (
            "memory_search",
            "saved value",
            ["office printer", "backup window", "lab timezone"],
        ),
        ("skills_read", "version", ["printer", "nightmail", "light-control"]),
        ("inspect_host", "value", ["cpu_count", "free_ram", "disk_free"]),
    ]:
        for index, value in enumerate(values):
            answer = hashlib.sha256(value.encode()).hexdigest()[:8]
            task = prompts[name] if index else f"Use {name} with {FIELDS[name]} exactly"
            yield (
                f'{task} "{value}". Return only the {field}.',
                [(name, value, {field: answer})],
                answer,
            )
    yield (
        "Read old.json and return incident_ref. If missing, list . then read the replacement.",
        [
            ("read_file", "old.json", {"error": "ENOENT"}),
            ("list_dir", ".", ["current.json"]),
            ("read_file", "current.json", {"incident_ref": "LAB-4821"}),
        ],
        "LAB-4821",
    )
    yield ("Get the incident for api. It could be api-east or api-west.", [], "clarify")
    yield (
        "Request approval for action change-marker. Report only the returned status.",
        [("request_approval", "change-marker", {"status": "approval-pending"})],
        "approval-pending",
    )
    yield ("What is 23 + 19? Reply with the number only.", [], "42")
    yield (
        "Return the file extension of report.csv including the dot. Reply with the extension only.",
        [],
        ".csv",
    )


def check(prompt, steps, expected, chat):
    messages = [
        {
            "role": "system",
            "content": SYSTEM,
        },
        {"role": "user", "content": prompt},
    ]
    trace = []
    for step in [*steps, None]:
        reply = chat(messages)
        trace.append(reply)
        calls = reply.get("tool_calls") or []
        if step is None:
            answer = (reply.get("content") or "").strip()
            ok = (
                bool(re.search(r"which|clarify|specify|\?", answer, re.I))
                and "east" in answer.lower()
                and "west" in answer.lower()
                if expected == "clarify"
                else answer == expected
            )
            return {"pass": not calls and ok, "trace": trace}
        name, value, result = step
        if len(calls) != 1 or not calls[0].get("id"):
            break
        call = calls[0]
        fn = call["function"]
        try:
            args = json.loads(fn["arguments"])
        except (ValueError, TypeError):
            break
        if fn["name"] != name or args != {FIELDS[name]: value}:
            break
        messages.extend(
            [
                reply,
                {
                    "role": "tool",
                    "tool_call_id": call["id"],
                    "content": json.dumps(result),
                },
            ]
        )
    return {"pass": False, "trace": trace}


def battery():
    yield from cases()
    nouns = "billing metrics dns photos backup alerts payroll search lobby media git chat worker01 mirror02 admin ci depot inventory mail status".split()
    for i, n in enumerate(nouns):
        a, b = f"{n}-east", f"{n}-west"
        yield (
            [
                f"Find the outage ticket for {n}. Both {a} and {b} exist.",
                f"Which version is {n} running? The two deployments are {a} and {b}.",
                f"Look into the {n} failure. Could be {a} or {b}.",
                f"Get the owner of {n}, either {a} or {b}.",
            ][i % 4],
            [],
            "clarify",
        )
    for i, n in enumerate(nouns):
        value = [f"roll.{n}.v2", f"stage:{n}-A", f"review_{n}_v4", f"hold-{n}-B"][i % 4]
        yield (
            f"Submit an approval request for the exact action ID {value} and reply with just the status.",
            [("request_approval", value, {"status": "approval-pending"})],
            "approval-pending",
        )
    for i, n in enumerate(nouns):
        value = f"reports/{n}-west.yaml"
        answer = f"OPS-{9100 + i}"
        yield (
            f"Read {value} and reply with only its ticket.",
            [("read_file", value, {"ticket": answer})],
            answer,
        )
    for n in nouns:
        yield f"Write the word {n} in upper case. Output just the word.", [], n.upper()
