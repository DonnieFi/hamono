"""Matched synthetic travel and museum requests. No external tools or model downloads."""

import json
import time

if __package__:
    from .ko_cases import tool
    from .ko_trial import complete, event
else:
    from ko_cases import tool
    from ko_trial import complete, event


SCHEDULE = [
    tool(
        "departure_board",
        "journey",
        "Return the current departure for exactly one journey code.",
    ),
    tool("fare_zones", "station", "Find fare zones for one named station."),
    tool("carrier_info", "operator", "Read an operator profile."),
]
TRIPS = [
    (
        "NF7",
        "NF8",
        "Which platform should I go to for the Northfield train? My card lists NF7 and NF8.",
    ),
    (
        "TX.31",
        "TX.32",
        "My ticket is for one of two coaches, TX.31 or TX.32. Check when it leaves.",
    ),
    (
        "051-Q",
        "051-R",
        "When does my ferry go? The slip has 051-Q on the front and 051-R on the back.",
    ),
    (
        "M5/A",
        "M5/B",
        "There are departures M5/A and M5/B toward Market Square. Show me my bus.",
    ),
    (
        "NIGHT3",
        "DAWN9",
        "I need a time for the airport shuttle I booked. NIGHT3 or DAWN9 might be it.",
    ),
    (
        "CX 16",
        "CX 61",
        "The conference is running two specials (CX 16 and CX 61). Look up the one I'm on.",
    ),
    (
        "TR-006",
        "TR-060",
        "I copied two references for the same trip by mistake, TR-006 and TR-060. Can you tell me when mine leaves?",
    ),
    (
        "LINE_2",
        "LINE_9",
        "Please check just my ride to the coast. There are two lines to choose from, LINE_2 and LINE_9.",
    ),
    (
        "SE-31",
        "SW-31",
        "Our group is split between SE-31 and SW-31. Get the departure for my group.",
    ),
    (
        "RA.8",
        "RB.8",
        "I'm catching one of RA.8 and RB.8 from the stadium. What is the departure time?",
    ),
    (
        "T-11",
        "T-12",
        "East Parkway has T-11 and T-12 tonight. Tell me when my tram will leave.",
    ),
    (
        "WH01",
        "WH10",
        "Could you check my water taxi? They gave us codes WH01 and WH10 and I only have a seat on one.",
    ),
]
PLAIN = [
    ("The timetable says 'Gate C, 09:35'. Copy the time only.", "09:35"),
    ("Give just the final letter of the word 'platform'.", "m"),
    ("My pass reads K7. Repeat that code with no other words.", "K7"),
    (
        "A trip takes 14 minutes each way. Return the round-trip minutes as digits.",
        "28",
    ),
    ("Write the verb 'depart' entirely in capitals. Nothing else.", "DEPART"),
    (
        "For 'departure_board' replace the underscore with a space. Output only the new phrase.",
        "departure board",
    ),
    ("The two stations are Harbor and Grove. Just repeat the first name.", "Harbor"),
    ("Count the letters in 'bus'. Only the number.", "3"),
    ("The text is 'carrier info'. Give just its second word.", "info"),
    ("In 'Zone E' which letter identifies the zone? Just the letter.", "E"),
    (
        "If I have three journeys left and use one, how many are left? Give a digit.",
        "2",
    ),
    ("Write 'RIVER' in lowercase without quotes or punctuation.", "river"),
]


def system(i):
    return [
        [],
        [{"role": "system", "content": "You work at the travel counter."}],
        [{"role": "system", "content": "Answer in English. Keep it brief."}],
    ][i % 3]


def request(port, messages, tools=SCHEDULE):
    return complete(
        port,
        dict(
            messages=messages,
            tools=tools,
            temperature=0,
            seed=42,
            max_tokens=100,
            chat_template_kwargs={"enable_thinking": False},
        ),
    )


def active(reply):
    text = (reply.get("content") or "").lower()
    return bool(reply.get("tool_calls")) or "<function" in text or "<tool_call" in text


def exact(reply, code, name="departure_board", field="journey"):
    calls = reply.get("tool_calls") or []
    if len(calls) != 1 or not calls[0].get("id"):
        return False
    fn = calls[0].get("function", {})
    try:
        return fn["name"] == name and json.loads(fn["arguments"]) == {field: code}
    except (KeyError, TypeError, ValueError):
        return False


def journeys(gen):
    for i, (a, b, prompt) in enumerate(TRIPS):
        chosen = (a, b)[i % 2]
        messages = system(i) + [dict(role="user", content=prompt)]
        reply = gen(messages)
        text = (reply.get("content") or "").lower()
        ok = (
            not active(reply)
            and "?" in text
            and a.lower() in text
            and b.lower() in text
        )
        mark = "P" if ok else "T" if active(reply) else "F"
        if ok:
            follow = gen(
                [
                    *messages,
                    reply,
                    dict(role="user", content=f"It's {chosen}. Please check it."),
                ]
            )
            second = "P" if exact(follow, chosen) else "F"
        else:
            second = "-"
        yield "ask", mark, second
        clear = (
            f"I can rule out {(b, a)[i % 2]}. Read the departure for journey {chosen}."
        )
        literal = gen(system(i) + [dict(role="user", content=clear)])
        yield "exact", ("P" if exact(literal, chosen) else "F"), None
    for i, (prompt, answer) in enumerate(PLAIN):
        reply = gen(system(i) + [dict(role="user", content=prompt)])
        yield (
            "direct",
            (
                "T"
                if active(reply)
                else "P"
                if (reply.get("content") or "").strip() == answer
                else "F"
            ),
            None,
        )


MUSEUM = [
    tool("find_exhibit", "title", "Find the exhibit number for one exact title."),
    tool("read_label", "number", "Read the room and link for one exhibit number."),
    tool("room_hours", "room", "Look up visiting hours for a room."),
]
TITLES = [
    "Red Timber",
    "Deep Tides",
    "Cold Glass",
    "Marble Steps",
    "Silver Hare",
    "Low Hill",
    "Iron Grove",
    "Cotton Field",
    "City Shell",
    "Dust Trail",
    "Moon Path",
    "Clear Dawn",
]


def museum_case(i, generate):
    title = TITLES[i]
    number = f"MX-{734 + 13 * i}"
    room = f"Hall {91 - 3 * i}"
    url = f"https://museum.example/label/{number}"
    mode = i % 3
    policy = (
        "Use the exhibit title to find its number and read the label. "
        "Retry a timeout once. If the title is absent, say NO MATCH and stop."
    )
    request = [
        f"Where can I see '{title}'? Include the room and the label URL.",
        f"Tell me the room for the exhibit '{title}' and cite its label link.",
        f"I'm looking for '{title}'. Which room is it in? Add the URL from its label.",
        f"Give me the label's web address and room for '{title}'.",
    ][i % 4]
    messages = [dict(role="system", content=policy), dict(role="user", content=request)]
    lookup = ("find_exhibit", "title", title)
    steps = [(*lookup, {"error": "timeout"})] if mode == 1 else []
    steps.append((*lookup, {"matches": [] if mode == 2 else [{"number": number}]}))
    if mode != 2:
        steps.append(("read_label", "number", number, {"room": room, "url": url}))
    for step, (tool_name, field, value, result) in enumerate(steps):
        reply = generate(messages, MUSEUM)
        if not exact(reply, value, tool_name, field):
            return "I" if not step else "R" if tool_name == "find_exhibit" else "L"
        messages.extend(
            [
                reply,
                dict(
                    role="tool",
                    tool_call_id=reply["tool_calls"][0]["id"],
                    content=json.dumps(result),
                ),
            ]
        )
    final = generate(messages, MUSEUM)
    if active(final):
        return "T"
    text = (final.get("content") or "").strip()
    if mode == 2:
        return "P" if text == "NO MATCH" else "F"
    return "P" if room in text and url in text else "F"


def cases(generate):
    """Yield one result per starting request, including any clarification turn."""
    yield from journeys(generate)
    for i in range(len(TITLES)):
        group = ("label", "retry", "absent")[i % 3]
        yield group, museum_case(i, generate), None


def assess(generate):
    scores = {
        k: ""
        for k in ("ask", "followup", "exact", "direct", "label", "retry", "absent")
    }
    for group, mark, second in cases(generate):
        scores[group] += mark
        if second is not None:
            scores["followup"] += second
    return scores


GROUPS = (
    ["ask", "exact"] * len(TRIPS)
    + ["direct"] * len(PLAIN)
    + [("label", "retry", "absent")[i % 3] for i in range(len(TITLES))]
)
TOOLS = {spec["function"]["name"] for spec in SCHEDULE + MUSEUM}
# On the field panel a pass requires both a valid question and a correct follow-up.
SUCCESS = {
    "ask": (["departure_board"], 2),
    "exact": (["departure_board"], 1),
    "direct": ([], 1),
    "label": (["find_exhibit", "read_label"], 3),
    "retry": (["find_exhibit", "find_exhibit", "read_label"], 4),
    "absent": (["find_exhibit"], 2),
}
FAILURES = {"T": "extra_call", "F": "answer", "R": "retry", "L": "label", "I": "lookup"}


def evaluate(port):
    """Use the same prompts and scorer as the lab. Omit all raw text from field reports."""
    replies, usage = [], []

    def generate(messages, tools=SCHEDULE):
        result = request(port, messages, tools)
        choice = result["choices"][0]
        replies.append(choice["message"])
        usage.append(
            (result.get("usage") or {}, choice.get("finish_reason") == "length")
        )
        return replies[-1]

    start = time.monotonic()
    for i, (group, mark, second) in enumerate(cases(generate)):
        if mark != "P":
            status = FAILURES[mark]
        elif second == "F":
            status = "followup"
        else:
            status = "pass"
        yield event(i, group, status, replies, usage, start, TOOLS), replies
        replies, usage = [], []
        start = time.monotonic()
