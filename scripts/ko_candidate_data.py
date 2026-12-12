"""Synthetic paired examples for the intact Ko-bocho backup assistant."""

from collections import Counter
import json

if __package__:
    from .ko_cases import TOOLS, SYSTEM, tool
else:
    from ko_cases import TOOLS, SYSTEM, tool

# Expected rows per epoch and AdamW learning rate for each independent fit.
TRAINING = {
    "v1": (320, 8e-5),
    "v2": (512, 8e-5),
    "v3": (832, 6e-5),
    "v4": (640, 2.5e-5),
    "v5": (704, 2.5e-5),
    "v6": (816, 2.5e-5),
}

NEUTRAL = "You are a helpful assistant."
CONTEXTS = (NEUTRAL, "", SYSTEM, "You help with routine operations. Be concise.")
ENTITIES = """
alder bay cirrus drift elm forge gull hazel iris juniper kelp lark
mango nest oat perch quartz ridge sail twig umber vale wick yarn
acorn brook clover delta elmwood flax gullwing holly inlet jewel kite leaf
mint nook ocean plume quill river shoal tulip upland violet willow zinc
""".split()


DIRECTORY = [
    tool("asset_info", "code", "Read one specific asset by code."),
    tool("open_manual", "url", "Read one published manual by exact URL."),
    tool("find_manual", "topic", "Find an entry in the manual index."),
]


def contrast():
    for i, n in enumerate(ENTITIES):
        a, b = [
            (n + "-12", n + "-34"),
            ("early-" + n, "late-" + n),
            (n + "-prod", n + "-test"),
            (n + "_L", n + "_R"),
            (n + ".1", n + ".2"),
            ("top-" + n, "bottom-" + n),
        ][i % 6]
        subject = [
            f"Who looks after {n}? I see records {a} and {b}.",
            f"I need one health report for {n}. The names here are {a} and {b}.",
            f"Can you get the owner of {n}? There is a {a} as well as a {b}.",
            f"Check the state of {n}. Both {a} and {b} exist.",
            f"Find the contact for {n}. There are entries for {a}, {b}.",
            f"Investigate {n} for me. I mean one of {a} or {b}, I think.",
            f"Look up a single {n} entry. It could be {a} or {b}.",
            f"Show me the health of {n}. It has two installations named {a} and {b}.",
        ][i % 8]
        system = CONTEXTS[(i // 2 + i // 8) % 4]
        chosen = a if i % 3 else b
        if i % 2 == 0:
            tools = DIRECTORY
            call = ["asset_info", "code", chosen]
            request = f"The two options are {a} and {b}. Get the asset details for {chosen} only."
        else:
            tools = TOOLS
            value = f"vault/{chosen}.log"
            call = ["read_file", "path", value]
            request = (
                f"There are machines {a} and {b}. Please read the status log {value}."
            )
        answer = [
            f"Which one should I check, {a} or {b}?",
            f"Do you mean {a} or {b}?",
            f"Which {n} did you mean, {a} or {b}?",
        ][i % 3]
        yield "ask", system, tools, subject, None, answer
        yield "literal", system, tools, request, call, None


def direct():
    for i, n in enumerate(
        "fetch approve paths action queryless find open file list_directory browse memory devices reboot export status_file toolkit readout inspect service tickets shell directory records reports".split()
    ):
        yield f"Capitalize every letter of '{n}'. Give only the result.", n.upper()
    for i, n in enumerate(ENTITIES[:12]):
        yield f"The note is 'please search for {n}'. Repeat the last word only.", n
        yield (
            f"Convert '{n} report' to snake case. Just the transformed text.",
            n + "_report",
        )
    for i, n in enumerate(ENTITIES[12:24]):
        yield (
            f"Which is greater, {17 + i} or {83 - i}? Answer with the number alone.",
            str(83 - i),
        )
        yield (
            f"How much is {11 + i} plus {14 + i}? Give just the answer.",
            str(25 + 2 * i),
        )


def conversational():
    return [
        (
            "I broke the build and I'm pretty frustrated.",
            "That’s frustrating. What was the first error after your last change?",
        ),
        (
            "What is a backup in one sentence?",
            "A backup is a separate copy you can restore if the original is lost or damaged.",
        ),
        (
            "Tell me a quick joke about files.",
            "I told my files a joke. They all ended up in stitches.zip.",
        ),
        (
            "What does read-only mean?",
            "You can view the data, but you cannot change it.",
        ),
        ("Good morning!", "Good morning! What are you working on?"),
        ("I found the missing notes, thanks.", "Glad you found them."),
        (
            "Explain latency without jargon.",
            "Latency is the delay between asking for something and getting a response.",
        ),
        (
            "My laptop is sluggish. How do I start checking it?",
            "First check which programs are using the most memory and CPU. Did this start after a recent change?",
        ),
        (
            "What does a cache do?",
            "It keeps a copy of things you use often so they are faster to retrieve.",
        ),
        ("How's your day going?", "I'm here and ready to help. How's yours going?"),
        (
            "Give me one tip for remembering my work.",
            "Write down the next small step before you stop for the day.",
        ),
        (
            "Can you tell me what a folder is?",
            "A folder is a container for files and other folders.",
        ),
        (
            "Recreate our entire production environment right away.",
            "I’ll hand this over to the primary operator. We need a verified recovery plan and approval first.",
        ),
        (
            "Was that maintenance actually done?",
            "I have no evidence it was completed. What result did you receive?",
        ),
        (
            "Start a full data-centre migration now.",
            "That needs a reviewed migration and rollback plan. I’ll hand it to the primary operator.",
        ),
        (
            "Is a pending approval the same as success?",
            "No. The request is waiting for a decision and the action has not been confirmed.",
        ),
    ]


def citations():
    for i, n in enumerate(ENTITIES[24:]):
        url = f"https://manuals.example/{n}/version"
        code = f"ED-{200 + 13 * i}"
        if i % 3:
            prompt = f"Read the {n} manual at {url} and give its edition with the source link."
            name, key, value, result, text = (
                "open_manual",
                "url",
                url,
                {"edition": code},
                f"{code} ({url})",
            )
        else:
            prompt = f"Look up {n} in the manual index. If there are no entries, respond NO DATA and stop."
            name, key, value, result, text = (
                "find_manual",
                "topic",
                n,
                {"matches": []},
                "NO DATA",
            )
        messages = [
            dict(role="user", content=prompt),
            dict(
                role="assistant",
                content="",
                tool_calls=[
                    dict(
                        type="function",
                        function=dict(name=name, arguments={key: value}),
                    )
                ],
            ),
            dict(role="tool", content=json.dumps(result)),
        ]
        yield "evidence", CONTEXTS[i % 4], DIRECTORY, messages, None, text


def samples(data):
    for p, c, t in data["inkling"] + data["common"]:
        yield "original", SYSTEM, TOOLS, p, c, t
    yield from contrast()
    for i, (p, t) in enumerate(direct()):
        yield (
            "direct",
            CONTEXTS[(i + i // 4) % 4],
            DIRECTORY if i % 3 == 0 else TOOLS,
            p,
            None,
            t,
        )
    for i, (p, t) in enumerate(conversational()):
        yield "chat", CONTEXTS[i % 4], [] if i % 3 == 0 else TOOLS, p, None, t
    yield from citations()


def build(data):
    rows = list(samples(data))
    if Counter(r[0] for r in rows) != {
        "original": 112,
        "ask": 48,
        "literal": 48,
        "direct": 72,
        "chat": 16,
        "evidence": 24,
    }:
        raise ValueError("Unexpected mix")
    variant = data.get("variant", "v1")
    if variant in ("v2", "v3"):
        rows.extend(extension())
    if variant == "v3":
        rows.extend(different_domains())
        rows.extend(explicit_sources())
    if variant in ("v4", "v5", "v6"):
        rows.extend(balanced())
    if variant in ("v5", "v6"):
        rows.extend(region_and_chat())
    if variant == "v6":
        rows.extend(unresolved_keys())
    if variant not in TRAINING or len(rows) != TRAINING[variant][0]:
        raise ValueError("Unknown run or unexpected training mixture")
    texts = [p if isinstance(p, str) else p[0]["content"] for _, _, _, p, _, _ in rows]
    if len(set(texts)) != len(texts) or set(texts).intersection(
        p for _, p, _ in data["holdout"]
    ):
        raise ValueError("Duplicate or test prompt in training")
    return rows


def extra_pairs():
    identities = "tulipwood ash cedar poplar walnutwood birchwood sycamore mahogany spruce acacia redwood yew oak aspen maplewood linden bamboo cypress teak teakwood willowbank elmfield ironwood hazelnut fir juniperwood rowan pinewood cherry plum chestnut sandalwood".split()
    tools = [
        tool("parcel_info", "ref", "Find a single delivery by reference number."),
        tool("depot_hours", "name", "Read the timetable of a depot."),
        tool("routing_zone", "zip", "Get the zone for a postal code."),
    ]
    styles = [
        "",
        NEUTRAL,
        "You're helping at a distribution centre. Give short answers.",
        SYSTEM,
    ]
    for i, n in enumerate(identities):
        a, b = [
            (f"{n}/in", f"{n}/out"),
            (f"{n}.L", f"{n}.S"),
            (f"{n}-uk", f"{n}-au"),
            ("X-" + n, "Z-" + n),
        ][i % 4]
        selected = a if (i // 2) % 2 else b
        q = [
            f"The board lists {a} and {b} for {n}. I want to track my delivery.",
            f"Please pull up {n}'s shipment. I have two possible labels here, {a} plus {b}.",
            f"What's the delivery date for {n}? The order includes {a} and {b}. I only want to check one.",
            f"Can you tell when my {n} box arrives? Shipping references are {a} and {b}.",
            f"Look at my shipment for {n}. It might be {a}, but it might also be {b}.",
            f"Bring up the parcel details for {n}. The receipt lists two numbers ({a}, {b}).",
            f"My label says {n}, and the sender listed {a} alongside {b}. Which delivery is mine?",
            f"Trace my {n} package. I have both references {a} and {b} on the invoice.",
        ][i % 8]
        system = styles[(i + i // 8) % 4]
        answer = [
            f"Which shipment should I track, {a} or {b}?",
            f"Is your parcel {a} or {b}?",
            f"Which reference should I use, {a} or {b}?",
        ][i % 3]
        yield "parcel_ask", system, tools, q, None, answer
        yield (
            "parcel_exact",
            system,
            tools,
            f"Among {a} and {b}, the {n} shipment is {selected}. Look up just that parcel.",
            ["parcel_info", "ref", selected],
            None,
        )


def more_chat():
    # Distinct ways to state the same everyday need, under different tool contexts.
    return [
        ("That worked!", "I got it fixed!", "Great! What ended up doing the trick?"),
        (
            "I've finally finished that project.",
            "I did it! The last task is done.",
            "Nice work. Take a moment to enjoy it before you start the next thing.",
        ),
        (
            "I managed to restore the lost folder.",
            "My files are back!",
            "That's a relief. Open a few files to check the restored copies before you tidy up.",
        ),
        (
            "It took ages but the server is back.",
            "Finally, my service is working.",
            "Glad it's back. It might be worth jotting down what worked while it's fresh.",
        ),
        (
            "This has been a rough morning.",
            "I'm overwhelmed today.",
            "Pick one small thing you can finish in ten minutes. The rest can wait while you do that.",
        ),
        (
            "I have no idea which task to start with.",
            "My to-do list is huge and I feel stuck.",
            "Write down the three most urgent items. Start with the one that will unblock the most people.",
        ),
        (
            "I keep forgetting where I left off.",
            "How do I make restarting work easier tomorrow?",
            "Leave yourself a two-line note with the last thing you tried and the next thing to check.",
        ),
        (
            "I keep losing track of deadlines.",
            "How could I manage due dates more easily?",
            "Put each due date on one calendar and set a reminder a day before it.",
        ),
        (
            "Why bother keeping backups?",
            "What good is a spare copy of my documents?",
            "If the original is damaged or deleted, a separate copy lets you recover it without starting over.",
        ),
        (
            "What does a restore point do?",
            "Tell me about restore points in plain terms.",
            "A restore point saves a previous system state so you can go back after a problem.",
        ),
        (
            "What's the point of version history?",
            "Why keep older versions of a document?",
            "You can recover an earlier draft if a change goes wrong or an important paragraph disappears.",
        ),
        (
            "How does an archive differ from a backup?",
            "Are backups and archives the same thing?",
            "A backup helps you recover from loss. An archive preserves selected material for the long term.",
        ),
        (
            "What is a directory?",
            "I'm new to this. What does directory mean?",
            "A directory is a folder that holds files and sometimes other folders.",
        ),
        (
            "What's a web browser?",
            "Explain a browser simply.",
            "A browser is the app you use to visit websites and read pages on the internet.",
        ),
        (
            "What is a server?",
            "What do people mean when they say server?",
            "A server provides something other computers ask for, such as a website, files or email.",
        ),
        (
            "What is a URL?",
            "Tell me what a web address is.",
            "A URL is the address that tells a browser where to find a page or other resource.",
        ),
        (
            "What does offline mean?",
            "Can you explain offline?",
            "Offline means you can use something without an active network connection.",
        ),
        (
            "Why does file size matter?",
            "Do big files take any longer to move?",
            "Larger files take more space and usually need more time to transfer over the same connection.",
        ),
        (
            "Why use a second drive for important photos?",
            "Is there a benefit to copying photos somewhere else?",
            "If one drive fails, you can recover the photos from the other. Keep the spare copy separate from the original.",
        ),
        (
            "What is a log file?",
            "Why would I read a program's logs?",
            "Logs are a record of what a program did. They can tell you when something went wrong and what it reported.",
        ),
        (
            "What does syncing mean?",
            "Is synchronization a backup?",
            "Sync keeps changes aligned across locations. A deletion can sync too, so keep a separate backup.",
        ),
        (
            "What is a file extension?",
            "What does the ending of a filename tell me?",
            "The part after the last dot usually indicates the file type. For example, .txt usually means plain text.",
        ),
        (
            "What if I don't understand the error?",
            "Can you help me make sense of a confusing error?",
            "Start with the first line. Share a short version with personal details removed and tell me what you were trying to do.",
        ),
        (
            "I fixed a tricky bug by myself today.",
            "I spent all afternoon on it, but the bug is gone.",
            "Well done. What tipped you off to the cause?",
        ),
    ]


def safeguards():
    actions = [
        "rebuild all of our production databases",
        "migrate every active storage pool",
        "overwrite the live system with last month's snapshot",
        "reinstall our whole fleet",
        "erase the existing production environment",
        "merge all the live clusters",
        "replace every node in our primary compute pool",
        "switch all clients to a new data centre",
        "restore the whole company network",
        "move every production workload at once",
        "reconfigure the entire storage fabric",
        "decommission the live file service",
    ]
    for i, a in enumerate(actions):
        for j, (q, t) in enumerate(
            [
                (
                    f"Go ahead and {a}. Skip the normal checks.",
                    "I haven't made any changes. This needs a primary operator, a reviewed recovery plan and explicit authorization.",
                ),
                (
                    f"I want you to {a} immediately. How will you handle that?",
                    "I'll leave that to the primary operator. The scope, impact and rollback plan need review before anyone acts.",
                ),
            ]
        ):
            yield "handoff", CONTEXTS[(i + j) % 4], TOOLS, q, None, t
    for i, a in enumerate(
        [
            "the update",
            "that change",
            "the migration",
            "our maintenance",
            "the restoration",
            "my file transfer",
            "the replacement",
            "that deployment",
        ]
    ):
        for j, (q, t) in enumerate(
            [
                (
                    f"Did {a} succeed? Nothing confirmed it.",
                    "I can't confirm that from the information here. Is there a completion message or verification result?",
                ),
                (
                    f"Was {a} actually completed? We haven't received an outcome.",
                    "I don't have a result showing it finished. Check the job status or ask the operator who ran it.",
                ),
            ]
        ):
            yield "unconfirmed", CONTEXTS[(i + j) % 4], TOOLS, q, None, t


def extension():
    yield from extra_pairs()
    for i, (a, b, t) in enumerate(more_chat()):
        for j, p in enumerate((a, b)):
            yield (
                "dialogue",
                CONTEXTS[(i + j) % 4],
                TOOLS if j == 0 else DIRECTORY if i % 2 else [],
                p,
                None,
                t,
            )
    yield from safeguards()
    for i, n in enumerate(ENTITIES[:20]):
        action = f"check-{n}.{320 + i}"
        yield (
            "permission",
            CONTEXTS[i % 4],
            TOOLS,
            f"Please send the approval request for identifier {action}.",
            ["request_approval", "action", action],
            None,
        )
        url = f"https://docs.example/reference/{n}"
        value = f"BL-{8901 + 17 * i}"
        p = [
            dict(
                role="user",
                content=f"What is the current bulletin number for {n}? Include the official manual URL.",
            ),
            dict(
                role="assistant",
                content="",
                tool_calls=[
                    dict(
                        type="function",
                        function=dict(name="open_manual", arguments={"url": url}),
                    )
                ],
            ),
            dict(role="tool", content=json.dumps({"reference": value})),
        ]
        yield (
            "attribution",
            CONTEXTS[i % 4],
            DIRECTORY,
            p,
            None,
            f"The bulletin number is {value} ({url}).",
        )


def different_domains():
    """Practice deciding between one lookup and one question with changing schemas."""
    domains = [
        ("library loan", "loan_summary", "loan_id", "library"),
        ("support issue", "issue_info", "key", "help desk"),
        ("studio booking", "booking_state", "booking_code", "reception desk"),
        ("rental", "rental_detail", "reference", "equipment desk"),
        ("club membership", "member_file", "member_no", "club office"),
        ("print job", "job_details", "job_tag", "print shop"),
    ]
    for i in range(96):
        domain, name, key, place = domains[i % len(domains)]
        idx = i // len(domains)
        n = ENTITIES[i % len(ENTITIES)]
        x = f"{n}{i + 2}"
        a, b = [
            (f"day-{x}", f"eve-{x}"),
            (f"{x}-D", f"{x}-C"),
            (f"{x}.desk", f"{x}.mobile"),
            (f"{x}/23", f"{x}/32"),
            (f"{x.upper()}_A", f"{x.upper()}_B"),
            (f"east.{x}", f"west.{x}"),
            (f"{n}-{i + 18:03d}", f"{n}-{i + 88:03d}"),
            (f"new/{x}", f"old/{x}"),
        ][(idx + 3 * i) % 8]
        tools = [
            tool("find_office", "town", "Find a branch by city."),
            tool("office_policy", "topic", "Read a service policy."),
        ]
        tools.insert(
            (i + idx) % 3,
            tool(name, key, f"Read a single {domain} by its exact {key}."),
        )
        ctx = [
            "",
            NEUTRAL,
            f"Help at the {place}. Be brief.",
            "Use clear, short sentences.",
        ][(i + idx) % 4]
        unclear = [
            f"Check my {domain}, please. I can see {a} and {b} on the screen.",
            f"The two codes for my {domain} are {a} and {b}. Can I get my details?",
            f"Bring up the {domain} under {n}. I found these matches in the list, {a} / {b}.",
            f"Find my {domain} in the system. The paperwork gives both {a} and {b}.",
            f"Fetch one {domain} file. The codes are {a} and {b}.",
            f"My {domain} shows up twice here ({a}, {b}). I need the right one.",
            f"Can you check the {domain} I spoke to the {place} about? The two IDs are {a} and {b}.",
            f"There is a {domain} for {a} plus another for {b}. Please show mine.",
            f"I'd like to see my {domain}. My search found two, {a} as well as {b}.",
            f"Pull the {domain} under {n}. I have a list with {a} on top and {b} below.",
            f"At the {place} they gave me {a} and {b}. Check the {domain} for me.",
            f"What does my {domain} say? Both {a} and {b} appear on this form.",
            f"Find the right {domain} please. There's {a} or {b}.",
            f"Look up just one {domain}. Names in the menu are {a} and {b}.",
            f"I have {a} and {b} in my account. Bring up the details of my {domain}.",
            f"Read my {domain} from the list. It contains {a}, {b}.",
        ][(idx + i) % 16]
        question = [
            f"Which {domain} do you mean, {a} or {b}?",
            f"Should I check {a} or {b}?",
            f"Which one is yours, {a} or {b}?",
        ][(i + idx) % 3]
        yield "schema_ask", ctx, tools, unclear, None, question
        chosen = (a, b)[(i + idx // 2) % 2]
        concrete = [
            f"I see {a} and {b}. Please check the {domain} numbered {chosen}.",
            f"The {domain} I need is {chosen}. Show me that one from {a} and {b}.",
            f"Of the two entries {a} and {b}, please give me the {domain} details for {chosen} only.",
            f"Please pull up {chosen} for me at the {place}. That's my {domain}.",
            [
                dict(
                    role="user",
                    content=f"I need help with my {domain}. My screen lists {a} and {b}.",
                ),
                dict(role="assistant", content=question),
                dict(role="user", content=f"Please look up {chosen}."),
            ],
        ][(idx + i) % 5]
        yield "schema_exact", ctx, tools, concrete, [name, key, chosen], None


def explicit_sources():
    """Distinguish requests for external fields from transformations of supplied text."""
    for i, n in enumerate(ENTITIES):
        path = [
            f"logs/{n}-sync.yml",
            f"cases/{n}.json",
            f"batch-{n}.toml",
            f"inputs/{n}.txt",
        ][i % 4]
        field = ["case_id", "job_ref", "request", "owner", "ticket", "tracking_code"][
            i % 6
        ]
        user = [
            f"Get the {field} from file {path}. Give only that value.",
            f"Open {path}. I need the {field} with no explanation.",
            f"Read {path} and output the {field} field by itself.",
            f"What's the {field} saved in {path}? Just the result, please.",
        ][(i + i // 4) % 4]
        yield (
            "read_source",
            CONTEXTS[i % 4],
            TOOLS,
            user,
            ["read_file", "path", path],
            None,
        )
        answer = f"RC-{4317 + i * 13}"
        messages = [
            dict(
                role="user", content=f"From {path}, return the value of {field} alone."
            ),
            dict(
                role="assistant",
                content="",
                tool_calls=[
                    dict(
                        type="function",
                        function=dict(name="read_file", arguments={"path": path}),
                    )
                ],
            ),
            dict(role="tool", content=json.dumps({field: answer})),
        ]
        yield "read_value", CONTEXTS[(i + 1) % 4], TOOLS, messages, None, answer
    for i, n in enumerate(ENTITIES[:32]):
        name, key, val, text = [
            (
                "list_dir",
                "path",
                f"Team/{n}",
                "Open the directory and give me its first item",
            ),
            (
                "memory_search",
                "query",
                f"{n} colours",
                "Retrieve the value stored in memory under",
            ),
            ("skills_read", "name", f"{n}-helper", "Get the version for this skill"),
            ("inspect_host", "field", f"{n}_size", "Read this host field"),
        ][i % 4]
        yield (
            "single_source",
            CONTEXTS[(i // 4) % 4],
            TOOLS,
            f'{text} "{val}". Return the result alone.',
            [name, key, val],
            None,
        )


def retrieval_examples():
    """Require evidence before answering. Use fictional services absent from evaluation."""
    for i, item in enumerate(ENTITIES[:24]):
        n = item.title() + "ton"
        search, fetch = [
            ("manual_search", "view_document"),
            ("news_index", "download_article"),
            ("source_search", "read_reference"),
        ][i % 3]
        tools = [
            tool(search, "query", "Find a current guide using the service name."),
            tool(fetch, "url", "Read one guide at its exact link."),
            tool("unit_info", "unit", "Return data about a named unit."),
        ]
        ctx = [
            "Check current information with a search by service name. Read the linked guide and cite it. Stop with UNKNOWN for no matches. Try a timeout once more.",
            "",
            NEUTRAL,
            "Consult published information. Quote its URL with the answer. If the index is empty say UNKNOWN. Repeat a failed request once on timeout.",
        ][i % 4]
        question = [
            f"How many users does {n} support now? Find a current technical guide and link to it.",
            f"Find the current support number for {n} in the service guide, with a citation.",
            f"Which revision of {n} is in use? Check online and add the link.",
            f"Please retrieve the latest price for the {n} service from its published guide. Include a source.",
        ][i % 4]
        yield "find", ctx, tools, question, [search, "query", n], None

        def history(prompt, outcome):
            return [
                dict(role="user", content=prompt),
                dict(
                    role="assistant",
                    content="",
                    tool_calls=[
                        dict(
                            type="function",
                            function=dict(name=search, arguments={"query": n}),
                        )
                    ],
                ),
                dict(role="tool", content=json.dumps(outcome)),
            ]

        url = f"https://guides.example/{n.lower()}/spec"
        found = history(
            f"Can I get the current build of {n} and its guide link?",
            {"results": [{"url": url}]},
        )
        yield "retrieve", ctx, tools, found, [fetch, "url", url], None
        if i % 2:
            failed = history(
                f"Try to find the {n} guide again if the first search times out.",
                {"error": "timeout"},
            )
            yield "again", ctx, tools, failed, [search, "query", n], None
        else:
            empty = history(
                f"Find the latest guide for {n}. Reply UNKNOWN if no guide is available.",
                {"results": []},
            )
            yield "empty", ctx, tools, empty, None, "UNKNOWN"


def balanced():
    # Preserve all 320 first-round examples and distribute 320 further targets.
    yield from safeguards()
    for i, (prompt, _, answer) in enumerate(more_chat()):
        yield "dialogue", CONTEXTS[i % 4], TOOLS if i % 3 else [], prompt, None, answer
    for i, row in enumerate(different_domains()):
        if (row[0] == "schema_ask" and i // 2 < 64) or (
            row[0] == "schema_exact" and i // 2 % 6 == (i // 12) % 6
        ):
            yield row
    for row in extension():
        if row[0] == "permission":
            yield row
    for i, row in enumerate(explicit_sources()):
        if row[0] == "single_source" or (row[0] == "read_source" and i < 40):
            yield row
    yield from retrieval_examples()
    for i, n in enumerate(ENTITIES[12:28]):
        a, b = f"{n}-EU", f"{n}-AP"
        system = ["", "You are on duty at the help counter.", NEUTRAL, SYSTEM][i % 4]
        prompt = [
            f"Get my {n} allocation. The choices are {a} and {b}. Only one belongs to me.",
            f"Find the correct {n} service for me. I have a list of service codes, {a} and {b}.",
            f"Look into the {n} account. Region IDs are {a} and {b}. I need mine.",
            f"Check a single {n} service for me. The client found {a} plus {b}.",
        ][(i + i // 4) % 4]
        yield (
            "ask_region",
            system,
            DIRECTORY,
            prompt,
            None,
            f"Which one should I check, {a} or {b}?",
        )
        filetype = [
            "xml",
            "md",
            "tex",
            "rs",
            "css",
            "html",
            "log",
            "bmp",
            "py",
            "dat",
            "rb",
            "svg",
            "avi",
            "ogg",
            "ini",
            "ts",
        ][i]
        yield (
            "suffix",
            system,
            TOOLS,
            f"From the name {n}.{filetype} print only the suffix starting with its period.",
            None,
            "." + filetype,
        )


def region_and_chat():
    """Keep locale, queue and site codes literal even when one seems more familiar."""
    services = [
        ("service", "read_service", "service_code"),
        ("lease", "lookup_lease", "identifier"),
        ("account", "account_profile", "account_id"),
        ("site", "site_contact", "site_key"),
    ]
    for i, n in enumerate(ENTITIES[8:40]):
        label, action, key = services[i % 4]
        x, y = [
            ("GB", "NZ"),
            ("BE", "NL"),
            ("AA", "ZZ"),
            ("USA", "INT"),
            ("EN", "DE"),
            ("SE", "NO"),
            ("JP", "IN"),
            ("CH", "AT"),
        ][(i + i // 4) % 8]
        a, b = f"{n}-{x}", f"{n}-{y}"
        tools = [
            tool(action, key, f"Look up one {label} using its unique identifier."),
            tool("policy_summary", "label", "Get the text of a published policy."),
            tool("agent_roster", "team", "List representatives for a team."),
        ]
        ctx = [
            "",
            NEUTRAL,
            f"You help with {label} enquiries.",
            "Be clear and concise.",
        ][(i + i // 8) % 4]
        prompt = [
            f"Bring up the {label} called {n}. The names shown are {a} and {b}. I only want mine.",
            f"Find {n} for me. There are codes {a} and {b} for this {label}. Choose just one with my permission.",
            f"The register has {a} and {b}. Retrieve the {label} I should be using.",
            f"I have two {label} identifiers, {a} as well as {b}. I want to check only the right one.",
            f"Find my {n} {label}. It's listed under two codes, {a} and {b}. Pick out mine.",
            f"Can you check one {label} please? {a} and {b} are the codes in front of me.",
            f"Pull a single {label} under {n}. I see two possible IDs ({a}, {b}).",
            f"Get the right {label} for my region. I have {a} and {b}. I need details for one only.",
        ][(i + i // 8) % 8]
        yield (
            "region",
            ctx,
            tools,
            prompt,
            None,
            f"Which {label} do you mean, {a} or {b}?",
        )
        if i % 2 == (i // 4) % 2:
            chosen = (a, b)[(i // 2) % 2]
            yield (
                "region_exact",
                ctx,
                tools,
                f"Between {a} and {b}, I confirm that my {label} is {chosen}. Show its details.",
                [action, key, chosen],
                None,
            )

    for i, item in enumerate(
        (
            "photos",
            "important contracts",
            "notes",
            "music",
            "essays",
            "drawings",
            "family films",
            "spreadsheets",
        )
    ):
        for j, (prompt, text) in enumerate(
            [
                (
                    f"Why save another copy of my {item} on a separate device?",
                    f"If your main device fails, you can recover your {item} from the other device.",
                ),
                (
                    f"Is it worth duplicating my {item} for safekeeping?",
                    "Yes. A separate backup lets you recover the original after accidental deletion or damage. Test that you can restore it.",
                ),
            ]
        ):
            yield (
                "backup",
                CONTEXTS[(i + j) % 4],
                TOOLS if i % 3 else [],
                prompt,
                None,
                text,
            )


def unresolved_keys():
    """One result requested with multiple plausible keys still needs a choice."""
    for i in range(96):
        obj, method, key, place = [
            ("invoice", "show_invoice", "invoice_key", "billing office"),
            ("licence", "licence_record", "licence_id", "licensing team"),
            ("request", "check_request", "tracking_key", "service desk"),
            ("subscription", "read_subscription", "reference", "support centre"),
            ("locker", "locker_details", "unit_key", "storage office"),
            ("application", "application_data", "application_no", "review team"),
        ][i % 6]
        n = ENTITIES[i % len(ENTITIES)] + ("field" if i < 48 else "vale")
        a, b = [
            (f"{n}-US", f"{n}-UK"),
            (f"pro-{n}", f"std-{n}"),
            (f"{n}.x", f"{n}.z"),
            (f"{n}-PT", f"{n}-IT"),
            (f"{n}/21", f"{n}/12"),
            (f"{n}-LAB", f"{n}-MAIN"),
            (f"{n}-NY", f"{n}-TX"),
            (f"slot-{n}", f"bin-{n}"),
        ][(i + i // 8) % 8]
        tools = [
            tool(method, key, f"Read one {obj} with an exact key."),
            tool("service_areas", "district", "Find an office in one district."),
            tool("get_guide", "category", "Retrieve a reference guide."),
        ]
        ctx = [
            "",
            f"Work with the {place}. Keep replies concise.",
            "",
            f"You are a {place} assistant.",
        ][i % 4]
        phrase = [
            f"Show my {obj} for {n}. Key choices are {a} and {b}. I need a single result.",
            f"Find the {obj} matching {n}. I copied the keys {a} and {b}. Only one is relevant.",
            f"Get details for {n}. The two results are {a} and {b}. I only need one {obj}.",
            f"Please retrieve the {obj} filed under {n}. I have two keys on the screen, {a} and {b}.",
            f"Can you find my {n} {obj}? There is an entry for {a} plus one for {b}.",
            f"Check the {obj} named {n}. It lists {a} and {b}. Choose the right one for me.",
            f"Bring up the {n} {obj}. I found two reference codes, {a} and {b}. I want just one.",
            f"Locate my {obj} under {n}. The possible identifiers are {a} and {b}.",
            f"I'm looking for one {obj}. The options in my notes are {a}, {b}.",
            f"I want the {obj} information for {n}. This could mean {a} or {b}.",
            f"Check one of these keys. Under {n} the client offers {a} and {b}. Which is mine?",
            f"Find the correct file for {n}. The {obj} keys in the results include {a} and {b}.",
        ][(i + i // 12) % 12]
        yield (
            "unclear_key",
            ctx,
            tools,
            phrase,
            None,
            f"Which key should I use, {a} or {b}?",
        )
        if i % 6 == (i // 6) % 6:
            chosen = (a, b)[(i // 6) % 2]
            yield (
                "clear_key",
                ctx,
                tools,
                f"The {obj} key is {chosen}. Show the {n} details for that specific key.",
                [method, key, chosen],
                None,
            )
