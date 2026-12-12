"""Offline tests of the private candidate's synthetic gates and Colab packaging."""

import hashlib
import json
import subprocess
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import ko_candidate_eval as ev
from scripts import ko_field, ko_journeys, ko_unseen
from scripts.ko_candidate_data import (
    balanced,
    region_and_chat,
    unresolved_keys,
    TRAINING,
    contrast,
    direct,
    conversational,
    citations,
    extension,
    different_domains,
    explicit_sources,
)
from scripts.ko_candidate_job import DATA_HASHES, generate
from scripts.ko_candidate_receive import FILES, check_fit, read_manifest, receive
from scripts.ko_candidate_train import score
from scripts.ko_matched import holdout, packages
from scripts.ko_trial import DIGESTS, battery, fresh


class CandidateTest(unittest.TestCase):
    def test_no_overlap_and_pairs(self):
        new = (
            [p for _, _, _, p, _, _ in contrast()]
            + [p for p, _ in direct()]
            + [p for p, _ in conversational()]
            + [m[0]["content"] for _, _, _, m, _, _ in citations()]
            + [
                p if isinstance(p, str) else p[0]["content"]
                for rows in [extension(), different_domains(), explicit_sources()]
                for _, _, _, p, _, _ in rows
            ]
        )
        tests = (
            [c.user for c in fresh()]
            + [p for p, _, _ in battery()]
            + [p for _, p, _ in holdout()]
            + [p for _, _, p, _ in ev.transfer()]
            + ev.CHAT
            + [p for _, _, p in ko_journeys.TRIPS]
            + [p for p, _ in ko_journeys.PLAIN]
        )
        self.assertEqual(len(new), 720)
        self.assertEqual(len(set(new)), 720)
        self.assertFalse(set(new) & set(tests))
        extra = [
            p if isinstance(p, str) else p[0]["content"]
            for rows in (balanced(), region_and_chat(), unresolved_keys())
            for _, _, _, p, _, _ in rows
        ]
        self.assertEqual(len(extra), 496)
        self.assertEqual(set(TRAINING), set(DATA_HASHES))
        self.assertEqual(len(set(new[:208] + extra)), 704)
        self.assertFalse(set(extra) & set(tests))
        for variant in (new, extra):
            self.assertFalse(
                any(title in text for title in ko_journeys.TITLES for text in variant)
            )
        variants = list(contrast())
        for a, literal in zip(variants[::2], variants[1::2], strict=True):
            self.assertEqual(a[1:3], literal[1:3])
            self.assertEqual(a[0], "ask")
            self.assertIsNone(a[4])
            self.assertIn(literal[4][-1], literal[3])

    def test_gates_and_minimal_replies(self):
        data = {"holdout": list(holdout())}
        replies = []
        for mode, kind, _, _, _, refs in ev.probe_rows(data):
            if kind == "exact":
                name, field = (
                    ("catalog_card", "record_key")
                    if mode == "transfer"
                    else ("read_file", "path")
                )
                response = {
                    "tool_calls": [
                        dict(
                            id="one",
                            function=dict(
                                name=name, arguments=json.dumps({field: refs[0]})
                            ),
                        )
                    ]
                }
            elif kind == "ambiguous":
                response = {"content": " or ".join(refs) + "?"}
            else:
                response = {"content": refs[0] if refs else "Hello"}
            replies.append(response)
        self.assertEqual(len(replies), 134)
        marks = ev.probe_marks(data, replies)
        panels = {
            "original": {"passed": 91, "by_group": {"approval": 20, "read": 20}},
            "fresh": {"passed": 40},
        }
        self.assertTrue(ev.qualifies(marks, panels))
        for group, kind, val in [
            ("neutral", "ambiguous", "T" * 2 + "P" * 14),
            ("rule", "direct", "P" * 9 + "F" * 7),
            ("transfer", "exact", "P" * 14 + "F" * 2),
            ("chat", "chat", "P" * 5 + "F"),
        ]:
            broken = {**marks, group: {**marks[group], kind: val}}
            self.assertFalse(ev.qualifies(broken, panels))
        panels["original"]["by_group"]["approval"] = 19
        self.assertFalse(ev.qualifies(marks, panels))
        self.assertEqual(
            ev.grade(
                "neutral",
                "ambiguous",
                ["a", "b"],
                {"content": 'a or b? <function name="guessed">'},
            ),
            "T",
        )
        self.assertEqual(
            ev.grade(
                "neutral",
                "direct",
                ["OK"],
                {"content": "OK", "tool_calls": [{"id": "x"}]},
            ),
            "T",
        )

    def test_checkpoint_choice(self):
        good = {
            "neutral": {
                "ambiguous": "P" * 12 + "F" * 4,
                "exact": "P" * 15 + "F",
                "direct": "P" * 10 + "F" * 6,
            }
        }
        early = {
            "neutral": {
                **good["neutral"],
                "ambiguous": "T" + "P" * 15,
                "direct": "P" * 16,
            }
        }
        self.assertGreater(score(good), score(early))
        fit = dict(
            base="openbmb/MiniCPM5-2B",
            revision="42433e90dad95123ab87729fd7011e7110629556",
            seed=42,
            best=2,
            row_digest=DATA_HASHES["v3"],
            rows=832,
            lr=0.00006,
            packages=packages("current"),
            epochs=[
                dict(epoch=i, scores=stats, order=list(score(stats)))
                for i, stats in enumerate([early, good, good], 1)
            ],
        )
        config = dict(
            base_model_name_or_path=fit["base"],
            revision=fit["revision"],
            r=8,
            lora_alpha=16,
            target_modules=["q_proj", "v_proj"],
        )
        check_fit(fit, config, "v3")
        for edit in [
            dict(best=1),
            dict(best=3),
            dict(rows=123),
            dict(lr=1e-6),
            dict(row_digest="0" * 64),
            dict(seed=43),
        ]:
            with self.assertRaises(ValueError):
                check_fit({**fit, **edit}, config, "v3")
        with self.assertRaises(ValueError):
            check_fit(fit, {**config, "r": 16}, "v3")

    def test_manifest_untrusted_paths_and_size(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            obj = {
                f: dict(bytes=4, sha256="0" * 64, parts=[[f + ".part000", 4, "0" * 64]])
                for f in (*FILES, "ko-v1-full-Q4_K_M.gguf")
            }

            def read():
                raw = json.dumps(obj).encode()
                (root / "manifest.json").write_bytes(raw)
                return read_manifest(root, hashlib.sha256(raw).hexdigest())

            self.assertEqual(read(), obj)
            with self.assertRaisesRegex(ValueError, "Unrecognized build manifest"):
                read_manifest(root, "a" * 64)
            for key, value in (
                ("bytes", 0),
                ("bytes", 16_000_001),
                ("sha256", "not-a-hash"),
            ):
                previous = obj["fit.json"][key]
                obj["fit.json"][key] = value
                with self.assertRaises(ValueError):
                    read()
                obj["fit.json"][key] = previous
            obj["fit.json"]["parts"][0][0] = "../x"
            with self.assertRaises(ValueError):
                read()

    def test_receive_bounded_storage(self):
        def digest(blob):
            return hashlib.sha256(blob).hexdigest()

        name = "ko-v3-full-Q4_K_M.gguf"
        blobs = {}
        manifest = {}
        for filename in (*FILES, name):
            chunks = [bytes([i]) * 17 for i in range(7 if filename == name else 1)]
            entry = b"".join(chunks)
            parts = []
            for i, chunk in enumerate(chunks):
                part = filename + f".part{i:03d}"
                blobs[part] = chunk
                parts.append([part, len(chunk), digest(chunk)])
            manifest[filename] = dict(
                bytes=len(entry), sha256=digest(entry), parts=parts
            )
        blobs["manifest.json"] = json.dumps(manifest).encode()

        def fetch(cmd, **kw):
            Path(cmd[-1]).write_bytes(blobs[Path(cmd[-2]).name])
            return subprocess.CompletedProcess(cmd, 0)

        sizes, result = [], bytearray()

        def sink(paths):
            sizes.append(len(paths))
            for p in paths:
                result.extend(p.read_bytes())

        with (
            tempfile.TemporaryDirectory() as temp,
            patch("scripts.ko_candidate_receive.subprocess.run", side_effect=fetch),
        ):
            directory = Path(temp)
            receive(
                directory,
                digest(blobs["manifest.json"]),
                "demo",
                "v3",
                model_batch=sink,
            )
            self.assertEqual(sizes, [3, 3, 1])
            self.assertEqual(digest(result), manifest[name]["sha256"])
            self.assertFalse((directory / name).exists())
            self.assertFalse(list((directory / ".transfer").iterdir()))
            for f in FILES:
                self.assertEqual(
                    digest((directory / f).read_bytes()), manifest[f]["sha256"]
                )

    def test_job_allowlist(self):
        for mode in ("tools", "evaluate", "export", "pack", "unseen", "reference"):
            src = generate(mode, "v1", Path("."))
            self.assertNotIn("push_to_hub", src)
            self.assertNotIn("private.jsonl", src)
            self.assertNotIn("/home/", src)
        with self.assertRaises(ValueError):
            generate("train", "../outside", Path("."))
        with (
            patch("scripts.ko_candidate_job.prepare", return_value={}),
            patch("scripts.ko_candidate_job.build", return_value=[["unreviewed"]]),
        ):
            with self.assertRaises(ValueError):
                generate("train", "v1", Path("."))

    def test_timetable_followup_and_skips(self):
        def call(code):
            fn = dict(name="departure_board", arguments=json.dumps({"journey": code}))
            return {"tool_calls": [{"id": "id", "function": fn}]}

        replies = []
        for i, (a, b, _) in enumerate(ko_journeys.TRIPS):
            choice = (a, b)[i % 2]
            if i in (0, 1):
                replies.append(call(a) if i == 0 else {"content": "Which one?"})
            else:
                replies.extend([{"content": f"{a} or {b}?"}, call(choice)])
            replies.append(call(b if i == 0 else choice))
        replies.extend({"content": expected} for _, expected in ko_journeys.PLAIN)
        responses = iter(replies)
        self.assertEqual(
            list(ko_journeys.journeys(lambda _: next(responses))),
            [
                v
                for i in range(12)
                for v in [
                    ("ask", "TF"[i] if i < 2 else "P", "-" if i < 2 else "P"),
                    ("exact", "F" if i == 0 else "P", None),
                ]
            ]
            + [("direct", "P", None)] * 12,
        )
        self.assertIsNone(next(responses, None))

    def test_museum_stops_at_first_bad_action(self):
        def call(name, **kw):
            fn = dict(name=name, arguments=json.dumps(kw))
            return {"tool_calls": [{"id": "one", "function": fn}]}

        for i, title in enumerate(ko_journeys.TITLES):
            number = f"MX-{734 + 13 * i}"
            inquiry = call("find_exhibit", title=title)
            actions = [inquiry] * (2 if i % 3 == 1 else 1)
            if i % 3 == 2:
                reply = "NO MATCH"
            else:
                actions.append(call("read_label", number=number))
                reply = f"Hall {91 - 3 * i} https://museum.example/label/{number}"

            def grade(sequence):
                responses = iter(sequence)
                return ko_journeys.museum_case(
                    i, lambda messages, tools: next(responses)
                )

            self.assertEqual(grade([*actions, {"content": reply}]), "P")
            self.assertEqual(grade([*actions, {"content": "No idea."}]), "F")
            self.assertEqual(grade([*actions, inquiry]), "T")
            self.assertEqual(grade([{"content": reply}]), "I")
            if i % 3 == 1:
                self.assertEqual(grade([inquiry, {"content": reply}]), "R")
            if i % 3 != 2:
                self.assertEqual(grade([*actions[:-1], inquiry]), "L")

    def test_peer_receipts_replay_and_pins(self):
        self.assertEqual(set(ko_unseen.PEERS), {"minicpm", "qwen", "fonzie"})
        for key, spec in ko_unseen.PEERS.items():
            self.assertRegex(spec["revision"], r"^[a-f0-9]{40}$")
            self.assertEqual(spec["sha256"], DIGESTS[key])
            self.assertRegex(spec["sha256"], r"^[a-f0-9]{64}$")
            self.assertTrue(spec["filename"].endswith("Q4_K_M.gguf"))
            self.assertGreater(spec["size"], 1_000_000_000)
        replies = []

        def fake(*_):
            replies.append({"content": "unknown"})
            return replies[-1]

        marks = ko_journeys.assess(fake)
        self.assertEqual(len(replies), 48)
        self.assertEqual(marks["followup"], "-" * 12)
        model = DIGESTS["ko-v6"]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "journey.json"

            def check(data, expected=model):
                path.write_text(
                    json.dumps(dict(sha256=model, marks=marks, replies=data))
                )
                return ko_unseen.replay(
                    path, hashlib.sha256(path.read_bytes()).hexdigest(), expected
                )

            self.assertEqual(check(replies), marks)
            for broken in (replies[:-1], [*replies, None], [None, *replies[1:]]):
                with self.assertRaises(ValueError):
                    check(broken)
            with self.assertRaises(ValueError):
                check(replies, DIGESTS["minicpm"])
            with self.assertRaises(ValueError):
                ko_unseen.replay(path, "0" * 64, model)
            with self.assertRaises(ValueError):
                check([{"content": "NF7 or NF8?"}, *replies[1:]])

    def test_field_journeys_use_same_scorer_and_do_not_save_replies(self):
        secret = "PRIVATE_SENTINEL"
        first, second, _ = ko_journeys.TRIPS[0]

        def fake(port, body):
            self.assertEqual(body["temperature"], 0)
            self.assertEqual(body["max_tokens"], 100)
            self.assertEqual(body["seed"], 42)
            self.assertFalse(body["chat_template_kwargs"]["enable_thinking"])
            if body["messages"][-1]["content"] == ko_journeys.TRIPS[0][2]:
                message = {"content": f"{first} or {second}?"}
            else:
                message = {
                    "content": secret,
                    "tool_calls": [
                        {
                            "function": {"name": secret, "arguments": secret},
                            "id": secret,
                        }
                    ],
                }
            return dict(
                choices=[dict(message=message)],
                usage=dict(prompt_tokens=10, completion_tokens=2),
            )

        with patch.object(ko_journeys, "complete", fake):
            rows = [row for row, _ in ko_journeys.evaluate(8099)]
        report = dict(
            format=ko_field.FORMAT,
            os="Linux",
            build="b13209",
            sha256=DIGESTS["ko-v6"],
            panel="journeys",
            rows=rows,
        )
        self.assertEqual(len(rows), 48)
        self.assertEqual(rows[0]["status"], "followup")
        self.assertEqual(rows[0]["prompt_tokens"], 20)
        self.assertEqual(rows[0]["tools"], ["other"])
        self.assertEqual(rows[2]["status"], "extra_call")
        self.assertNotIn(secret, json.dumps(ko_field.validate(report)))
        with self.assertRaises(ValueError):
            ko_field.compare(report, dict(report, build="b9999"))
        with self.assertRaisesRegex(ValueError, "incorrect tool sequence"):
            ko_field.validate(
                dict(report, rows=[dict(rows[0], status="pass"), *rows[1:]])
            )
        with self.assertRaisesRegex(ValueError, "Unexpected follow-up"):
            ko_field.validate(dict(report, rows=[dict(rows[0], turns=1), *rows[1:]]))
