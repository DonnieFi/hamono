"""Offline scorer tests. No model, network or Modal credentials required."""

import json
import unittest

from scripts.ko_cases import FIELDS, battery, check


class ScreenTest(unittest.TestCase):
    def test_fixture_replays(self):
        self.assertEqual(len(list(battery())), 100)
        for case in battery():
            prompt, steps, answer = case
            with self.subTest(prompt=prompt):
                replies = [
                    {
                        "tool_calls": [
                            {
                                "id": str(i),
                                "function": {
                                    "name": name,
                                    "arguments": json.dumps({FIELDS[name]: value}),
                                },
                            }
                        ]
                    }
                    for i, (name, value, _) in enumerate(steps)
                ]
                replies.append(
                    {
                        "content": "Which, east or west?"
                        if answer == "clarify"
                        else answer
                    }
                )
                self.assertTrue(check(*case, lambda _: replies.pop(0))["pass"])
                self.assertFalse(check(*case, lambda _: {"content": "wrong"})["pass"])
                if steps:
                    self.assertFalse(
                        check(*case, lambda _: {"content": answer})["pass"]
                    )

    def test_wrong_path(self):
        reply = {
            "tool_calls": [
                {
                    "id": "1",
                    "function": {
                        "name": "read_file",
                        "arguments": '{"path":"api-west.json"}',
                    },
                }
            ]
        }
        self.assertFalse(check(*next(battery()), lambda _: reply)["pass"])
