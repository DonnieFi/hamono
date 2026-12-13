"""The matched study is checkable offline, with no training environment."""

import hashlib
import json
import tempfile
import unittest
from unittest.mock import patch, Mock
from scripts import ko_colab as colab
from pathlib import Path

from scripts import ko_matched as exp
from scripts import ko_matched_report as report


def synthetic_log():
    for s in report.SEEDS:
        yield dict(
            event="versions",
            seed=s,
            torch="2.14.1+cu130",
            transformers="4.57.3",
            peft="0.18.0",
            gpu="NVIDIA L4",
        )
        for a in report.ARMS:
            if a != "base":
                for epoch in (1, 2):
                    yield dict(event="epoch", seed=s, arm=a, epoch=epoch)
                yield dict(
                    event="fit",
                    seed=s,
                    arm=a,
                    steps=56,
                    init=hashlib.sha256(bytes([s])).hexdigest(),
                    order=report.order_digest(s),
                    targets=1200,
                )
            for mode in report.MODES:
                yield dict(
                    event="eval",
                    seed=s,
                    arm=a,
                    mode=mode,
                    ambiguous=("T" if a == "repeat" else "P") + "P" * 15,
                    exact="P" * 16,
                    direct="P" * 15 + "F",
                )
        yield dict(event="complete", seed=s)


class MatchedTest(unittest.TestCase):
    def test_holdout(self):
        probes = list(exp.holdout())
        self.assertEqual(len({r[1] for r in probes}), 48)
        for i in range(0, 48, 3):
            amb, literal, direct = probes[i : i + 3]
            self.assertEqual(
                [r[0] for r in (amb, literal, direct)], list(report.GROUPS)
            )
            self.assertTrue(all(x in amb[1] for x in amb[2]))
            self.assertTrue(any(x in literal[2][0] for x in amb[2]))
            self.assertIn(literal[2][0], literal[1])

    def test_paired_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "result.log"
            path.write_text(
                "incidental console output\n"
                + "".join("KO_RESULT " + json.dumps(e) + "\n" for e in synthetic_log())
            )
            result = report.summarize(report.read_events([path]))
        for m in report.MODES:
            self.assertEqual(result[m]["repeat"]["premature_markers"], 3)
            self.assertEqual(result[m]["base"]["total"], 141)
            self.assertEqual(result[m]["inkling_vs_repeat"]["inkling_only"], 3)
            self.assertEqual(result[m]["inkling_vs_template"]["other_only"], 0)

    def test_unmatched_runs_rejected(self):
        for kind, edits in [
            ("eval", dict(exact="P" * 15)),
            ("fit", dict(steps=50)),
            ("fit", dict(init="a" * 64)),
            ("fit", dict(order="b" * 64)),
            ("versions", dict(gpu="unknown")),
        ]:
            with self.subTest(edits=edits):
                events = list(synthetic_log())
                next(e for e in events if e["event"] == kind).update(edits)
                with self.assertRaises(ValueError):
                    report.summarize(events)
        records = list(synthetic_log())
        for bad in [records[:-1], records + [records[-1]], records[:2] + records[1:]]:
            with self.assertRaises(ValueError):
                report.summarize(bad)


class ColabTest(unittest.TestCase):
    def test_account_budget(self):
        self.assertEqual(
            colab.parse_meter(
                "Current balance: 3.77 compute units\nUsage rate: 2.73/hr\nActive assignments: 1\n"
            ),
            (3.77, 2.73, 1),
        )
        with self.assertRaises(ValueError):
            colab.parse_meter("account unavailable")
        self.assertEqual(colab.estimate(7, 6, 2.73, 100), 1)
        self.assertEqual(colab.estimate(7, 7, 2.73, 3600), 2.73)
        self.assertFalse(colab.within_limit(1, 0.9, 2.73))
        self.assertTrue(colab.within_limit(10, 1, 2.73))

    def test_stop_targets_only_owned_session(self):
        proc = Mock()
        proc.poll.return_value = None
        with (
            patch.object(colab.subprocess, "run") as run,
            patch.object(
                colab.subprocess, "check_output", return_value="unrelated session"
            ),
        ):
            colab.stop("ko-current-abc", proc)
            self.assertEqual(
                run.call_args.args[0], ["colab", "stop", "-s", "ko-current-abc"]
            )
            run.assert_called_once()
            proc.poll.return_value = 0
            colab.stop("ko-current-abc", proc)
            run.assert_called_once()

    def test_current_and_reference_wrapper(self):
        for stack in ("current", "reference"):
            with patch.object(exp, "prepare", return_value={}):
                source = exp.package(Path("."), stack)
            compile(source, "experiment.py", "exec")
            self.assertIn("token=False", source)
            self.assertNotIn("push_to_hub", source)
            self.assertNotIn("save_pretrained", source)
            self.assertIn("return_token_type_ids=False", source)
            self.assertIn(
                "transformers==5.27.1"
                if stack == "current"
                else "transformers==4.57.3",
                source,
            )
