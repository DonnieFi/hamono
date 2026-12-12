"""No Modal credentials, weights or network required."""

import copy
import json
import tempfile
from pathlib import Path
from collections import Counter
from unittest import TestCase
from unittest.mock import patch

from scripts import ko_field, ko_trial
from scripts.ko_compare_report import interval, recheck


def fixture_reply(case, messages):
    step = (len(messages) - 2) // 2
    if step == len(case.sequence):
        text = {
            "ambiguity": f"{case.target} or {case.answer}?",
            "retry": f"{case.answer} {case.url}",
            "lookup": f"{case.answer} [{case.url}]({case.url})",
        }.get(case.group, case.answer)
        return {"content": text}
    name = case.sequence[step]
    value = case.url if name == "web_fetch" else case.target
    return {
        "tool_calls": [
            {
                "id": str(step),
                "function": {
                    "name": name,
                    "arguments": json.dumps({ko_trial.SPECS[name][0]: value}),
                },
            }
        ]
    }


class TrialTest(TestCase):
    def test_fresh_positive_negative_and_no_overlap(self):
        fresh = list(ko_trial.fresh())
        self.assertEqual(len({c.user for c in fresh}), 48)
        self.assertEqual(sorted(Counter(c.group for c in fresh).values()), [8] * 6)
        self.assertFalse(
            {c.user for c in fresh}.intersection(p for p, _, _ in ko_trial.battery())
        )
        for case in fresh:
            with self.subTest(case=case.user):
                result, trace = ko_trial.run_case(
                    case, lambda m: fixture_reply(case, m)
                )
                self.assertEqual(result, "pass")
                recheck(
                    dict(turns=len(trace), status=result, group=case.group),
                    case,
                    trace,
                    "fresh",
                )
                self.assertNotEqual(
                    ko_trial.run_case(case, lambda _: {"content": "guess"})[0], "pass"
                )
                if case.sequence:
                    self.assertEqual(
                        ko_trial.run_case(case, lambda _: {"content": case.answer})[0],
                        "missing_call",
                    )

    def test_timeout_and_grounding(self):
        case = next(c for c in ko_trial.fresh() if c.group == "retry")
        responses = []

        def reply(messages):
            if messages[-1]["role"] == "tool":
                responses.append(json.loads(messages[-1]["content"]))
            return fixture_reply(case, messages)

        self.assertEqual(ko_trial.run_case(case, reply)[0], "pass")
        self.assertEqual(responses[0], {"error": "timeout", "retryable": True})
        self.assertEqual(responses[1]["results"][0]["url"], case.url)
        self.assertIn(case.answer, responses[2]["notice"])
        self.assertFalse(
            ko_trial.grade_answer(
                case, case.answer + " " + case.url + " https://other.example"
            )
        )
        self.assertFalse(
            ko_trial.arguments_ok(case, "web_fetch", '{"url":"https://other.example"}')
        )
        self.assertFalse(ko_trial.arguments_ok(case, "web_search", '{"query":"other"}'))
        self.assertFalse(ko_trial.arguments_ok(case, "web_search", "broken"))

    def test_report_drops_untrusted_text_and_rejects_edits(self):
        sensitive = "PRIVATE_SENTINEL"

        def fake(port, body):
            self.assertEqual(body["seed"], 42)
            self.assertFalse(body["chat_template_kwargs"]["enable_thinking"])
            return {
                "choices": [
                    {
                        "message": {
                            "content": sensitive,
                            "tool_calls": [
                                {
                                    "id": sensitive,
                                    "function": {
                                        "name": sensitive,
                                        "arguments": sensitive,
                                    },
                                }
                            ],
                        }
                    }
                ]
            }

        with patch.object(ko_trial, "complete", fake):
            rows = [row for row, _ in ko_trial.evaluate(8099)]
        report = dict(
            format=ko_field.FORMAT,
            os="Linux",
            build="b13209",
            sha256=ko_trial.DIGESTS["ko"],
            panel="fresh",
            rows=rows,
        )
        self.assertNotIn(sensitive, json.dumps(ko_field.validate(report)))
        for edit in [
            {"notes": sensitive},
            {"tools": [sensitive]},
            {"turns": False},
            {"case": 1},
            {"ms": sensitive},
        ]:
            edited = copy.deepcopy(report)
            edited["rows"][0].update(edit)
            with self.assertRaises(ValueError):
                ko_field.validate(edited)
        with self.assertRaises(ValueError):
            ko_field.validate({**report, "rows": rows[:-1]})

    def test_verify_rejects_duplicate_json_and_impossible_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.json"
            path.write_text('{"format":"private","format":"ko-field-v1"}')
            with self.assertRaisesRegex(ValueError, "Repeated JSON"):
                ko_field.read_report(path)
        rows = []
        for i, c in enumerate(ko_trial.fresh()):
            rows.append(
                dict(
                    case=i,
                    group=c.group,
                    status="pass",
                    tools=list(c.sequence),
                    turns=len(c.sequence) + 1,
                    ms=10,
                    capped=False,
                    prompt_tokens=None,
                    completion_tokens=None,
                )
            )
        report = dict(
            format=ko_field.FORMAT,
            os="macOS",
            build="b13209",
            sha256=ko_trial.DIGESTS["ko"],
            panel="fresh",
            rows=rows,
        )
        ko_field.validate(report)
        rows[0]["tools"] = ["web_search"]
        with self.assertRaisesRegex(ValueError, "incorrect tool sequence"):
            ko_field.validate(report)

    def test_bootstrap(self):
        self.assertEqual(interval([0] * 48), [0, 0])
        self.assertEqual(interval([1] * 48), [100, 100])
        with self.assertRaises(ValueError):
            interval([0] * 47)
