"""Offline checks for the Ko-bocho prototype."""

import json
import sys
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

if find_spec("modal"):
    with patch.object(
        sys, "path", [str(Path(__file__).resolve().parents[1] / "scripts"), *sys.path]
    ):
        import ko_build as ko


@unittest.skipUnless(find_spec("modal"), "optional Modal SDK")
class KoBuildTest(unittest.TestCase):
    def test_prompts(self):
        prompts = {p for p, _, _ in ko.battery()}
        self.assertEqual(len(prompts), 100)
        for _, steps, _ in ko.battery():
            for name, value, result in steps:
                self.assertIsInstance(value, str)
        with tempfile.TemporaryDirectory() as tmp, patch.object(ko, "root", Path(tmp)):
            for teacher in ("ink", "qwen", "clarify"):
                (Path(tmp) / (teacher + ".json")).write_text("[]")
            self.assertFalse(prompts.intersection(p for p, _, _ in ko.samples()))
        self.assertFalse(prompts.intersection(p for p, _, _ in ko.teacher_tasks()))

    def test_teacher(self):
        for _, call, targets in ko.teacher_tasks():
            if call:
                name, key, value = call
                fn = dict(name=name, arguments=json.dumps({key: value}))
                reply = dict(tool_calls=[dict(function=fn)])
                self.assertTrue(ko.verified(reply, call, targets))
                fn["arguments"] = "{}"
                self.assertFalse(ko.verified(reply, call, targets))
            else:
                reply = dict(content="Which, " + " or ".join(targets) + "?")
                self.assertTrue(ko.verified(reply, call, targets))
                reply["tool_calls"] = [{}]
                self.assertFalse(ko.verified(reply, call, targets))
