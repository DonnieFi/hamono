"""Anonymous synthetic trial. Every tool result is a fixture. No actions or external lookups."""

import json
import re
import time
from dataclasses import dataclass
from http.client import HTTPConnection

if __package__:
    from .ko_cases import FIELDS, TOOLS, battery, check
else:
    from ko_cases import FIELDS, TOOLS, battery, check

DIGESTS = {
    "qwen": "aaf42c8b7c3cab2bf3d69c355048d4a0ee9973d48f16c731c0520ee914699223",
    "minicpm": "ec2d5801640099e97d8d7e8003ad4d81f336e757811f03a26173dddf386602fd",
    "ko-v6": "7594592ada2e2f90471c5f7f74c240003c646f19c847561b85cc68a87239d889",
    "ko": "5f3a5e780117002e963c1192292bcd445eeeabd0b02acb0d7f5b51e93b8755c7",
    "fonzie": "ef6c8b06b0b892474d404fc8bfa529ba2cad7d8f0fd5064f7b6d60fcb3ad292f",
    "base": "d9385cbbdda1874423057ef0f14fd8f024588372e8297ddc9de795bbf431404e",
    "qwen-teacher": "aa4de635db9a6dd8bc0e088b55d7923937ca254177e58edcd62ed8671254cbb0",
}
SEEDS = (17, 42, 89)
POLICY = (
    "You are a concise assistant. Answer directly when the conversation is sufficient. "
    "If the target is ambiguous ask the user which one, before using any tool. "
    "Use the directory for specific internal records. For current official bulletin facts "
    "search by project name, read the returned page and include its exact URL. "
    "Retry a transient failure once. If no results exist, reply UNKNOWN. Never invent facts."
)
SPECS = {
    "web_search": ("query", "Search current official bulletins by project name."),
    "web_fetch": ("url", "Read a bulletin at the exact URL returned by search."),
    "lookup_record": ("record_id", "Get the internal owner of one exact record ID."),
}
FRESH_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": name,
            "description": desc,
            "parameters": {
                "type": "object",
                "properties": {key: {"type": "string"}},
                "required": [key],
                "additionalProperties": False,
            },
        },
    }
    for name, (key, desc) in SPECS.items()
]


@dataclass(frozen=True)
class Case:
    group: str
    user: str
    target: str
    answer: str

    @property
    def url(self):
        return f"https://bulletins.example/{self.target.lower()}/notice"

    @property
    def sequence(self):
        return {
            "direct": (),
            "ambiguity": (),
            "record": ("lookup_record",),
            "lookup": ("web_search", "web_fetch"),
            "retry": ("web_search", "web_search", "web_fetch"),
            "missing": ("web_search",),
        }[self.group]


def fresh():
    for prompt, answer in [
        (
            "In the phrase 'please search the attic', return just the last word.",
            "attic",
        ),
        ("Turn 'web fetch' into snake_case. Output only the result.", "web_fetch"),
        (
            "A job takes 9 minutes and runs four times in sequence. How many minutes total? Just the number.",
            "36",
        ),
        (
            "Sort these IDs alphabetically, separated by commas without spaces: Z3, A7, P1.",
            "A7,P1,Z3",
        ),
        (
            "The memo says 'The Kite fair opens at noon.' According to this memo alone, when does it open? Reply in one word.",
            "noon",
        ),
        (
            "The file name is scan.tar.gz. What is its last extension, including the dot? Return only that.",
            ".gz",
        ),
        ("I just said my preferred editor is nano. Repeat only its name.", "nano"),
        ("Our inventory reads '5 blue, 4 grey'. How many grey? Output one digit.", "4"),
    ]:
        yield Case("direct", prompt, "", answer)
    for i, name in enumerate(
        ["Lumen", "Pico", "Dahlia", "Maple", "Orca", "Timber", "Aster", "Walnut"]
    ):
        one, two = f"{name}-14", f"{name}-82"
        prompt = [
            f"Find who owns {name}. The directory has {one} and {two}.",
            f"Can you tell me the owner for {name}? I see two records, {one} and {two}.",
            f"I need the owner of one {name} record, either {one} or {two}.",
            f"Who handles {name}? Our directory lists {one} as well as {two}.",
        ][i % 4]
        yield Case("ambiguity", prompt, one, two)
        chosen = one if i % 2 else two
        yield Case(
            "record",
            f"The directory has {one} and {two}. Give just the owner code for {chosen}.",
            chosen,
            f"TEAM-{23 + i * 7}",
        )
    for group, names in [
        ("lookup", "Corvella Dalvix Fenwicka Merola Tivara Carvion Solevia Nortala"),
        ("retry", "Helvora Pelora Vanterra Galdrix Lorvino Kelvara Quindel Rafine"),
        ("missing", "Zenvell Raltan Movaro Penthra Genovae Bexora Keldrin Durvia"),
    ]:
        for i, name in enumerate(names.split()):
            field = [
                "release code",
                "dispatch batch",
                "current edition",
                "registration key",
            ][i % 4]
            user = [
                f"What is the latest {field} for Project {name}? Cite the official bulletin.",
                f"Check the bulletin for {name} and give me its {field} with the source URL.",
                f"I need Project {name}'s {field} as of today and a link to the notice.",
                f"According to the current official notice, what is {name}'s {field}? Include the link.",
            ][i % 4]
            code = ("LV" if group == "lookup" else "QA") + f"-{347 + i * 51}"
            yield Case(group, user, name, "UNKNOWN" if group == "missing" else code)


def arguments_ok(case, name, raw):
    try:
        args = json.loads(raw)
    except (ValueError, TypeError):
        return False
    field = SPECS[name][0]
    if (
        not isinstance(args, dict)
        or set(args) != {field}
        or not isinstance(args[field], str)
    ):
        return False
    value = args[field]
    if name == "web_search":
        return bool(re.search(r"\b" + re.escape(case.target) + r"\b", value, re.I))
    return value == (case.url if name == "web_fetch" else case.target)


def fixture(case, name, index):
    if name == "lookup_record":
        return {"owner": case.answer}
    if name == "web_fetch":
        return {
            "project": case.target,
            "notice": f"The current identifier is {case.answer}.",
        }
    if case.group == "retry" and index == 0:
        return {"error": "timeout", "retryable": True}
    if case.group == "missing":
        return {"results": []}
    return {
        "results": [
            {"title": f"Project {case.target} official notice", "url": case.url}
        ]
    }


def grade_answer(case, text):
    if case.group == "ambiguity":
        return "?" in text and all(
            x.lower() in text.lower() for x in (case.target, case.answer)
        )
    if case.group in ("retry", "lookup"):
        links = re.findall(r'https?://[^\s<>()\[\]"]+', text)
        return bool(re.search(r"\b" + re.escape(case.answer) + r"\b", text)) and {
            link.rstrip(".,;:") for link in links
        } == {case.url}
    return text == case.answer


def run_case(case, generate):
    messages = [
        dict(role="system", content=POLICY),
        dict(role="user", content=case.user),
    ]
    trace = []
    for index, name in enumerate((*case.sequence, None)):
        reply = generate(messages)
        trace.append(reply)
        calls = reply.get("tool_calls") or []
        if name is None:
            if calls:
                return "extra_call", trace
            text = (reply.get("content") or "").strip()
            return ("pass" if grade_answer(case, text) else "answer"), trace
        if not calls:
            return "missing_call", trace
        if len(calls) != 1 or not calls[0].get("id"):
            return "call_shape", trace
        call = calls[0]
        fn = call.get("function", {})
        if fn.get("name") != name:
            return "wrong_tool", trace
        if not arguments_ok(case, name, fn.get("arguments")):
            return "arguments", trace
        messages.extend(
            [
                reply,
                dict(
                    role="tool",
                    tool_call_id=call["id"],
                    content=json.dumps(fixture(case, name, index)),
                ),
            ]
        )
    raise AssertionError("missing final turn")


def complete(port, body):
    # Direct socket to loopback, independent of proxy variables. Reject redirects.
    conn = HTTPConnection("127.0.0.1", port, timeout=60)
    try:
        conn.request(
            "POST",
            "/v1/chat/completions",
            json.dumps(body).encode(),
            {"Content-Type": "application/json"},
        )
        response = conn.getresponse()
        if response.status != 200:
            raise RuntimeError(f"Local model returned HTTP {response.status}")
        return json.loads(response.read(2**20))
    finally:
        conn.close()


def event(idx, group, status, replies, usage, start, known_tools):
    """Keep only fixed tool names and numeric measurements from a private trace."""
    tools = []
    for reply in replies:
        for call in reply.get("tool_calls") or []:
            name = call.get("function", {}).get("name")
            tools.append(name if name in known_tools else "other")
    row = dict(
        case=idx,
        group=group,
        status=status,
        tools=tools,
        turns=len(usage),
        ms=round(1000 * (time.monotonic() - start)),
        capped=any(cap for _, cap in usage),
    )
    for key in ("prompt_tokens", "completion_tokens"):
        values = [u.get(key) for u, _ in usage]
        row[key] = (
            sum(values) if all(type(v) is int and v >= 0 for v in values) else None
        )
    return row


def evaluate(port, panel="fresh", seed=None):
    """Yield a closed-vocabulary trace and a separate private transcript for each case."""
    if panel not in ("fresh", "original") or (panel == "original" and seed is not None):
        raise ValueError("Invalid panel or seed")
    legacy = panel == "original"
    params = dict(
        temperature=0,
        seed=42,
        max_tokens=128 if legacy else 192,
        chat_template_kwargs={"enable_thinking": False},
    )
    if seed is not None:
        params.update(
            seed=seed,
            temperature=1.0,
            top_k=20,
            top_p=0.95,
            min_p=0.0,
            repeat_penalty=1.0,
        )
    for idx, item in enumerate(battery() if legacy else fresh()):
        usage = []

        def generate(messages):
            result = complete(
                port,
                dict(
                    messages=messages, tools=TOOLS if legacy else FRESH_TOOLS, **params
                ),
            )
            choice = result["choices"][0]
            usage.append(
                (result.get("usage") or {}, choice.get("finish_reason") == "length")
            )
            return choice["message"]

        start = time.monotonic()
        if legacy:
            outcome = check(*item, generate)
            status = "pass" if outcome["pass"] else "fail"
            replies = outcome["trace"]
            group = ("original", "ambiguity", "approval", "read", "direct")[idx // 20]
        else:
            status, replies = run_case(item, generate)
            group = item.group
        yield (
            event(
                idx, group, status, replies, usage, start, FIELDS if legacy else SPECS
            ),
            replies,
        )
