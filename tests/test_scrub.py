"""Exercise the public CLI, not the scrubber's internal matchers."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SAFE = "The fixture lookup returned INCIDENT-4821."
MARKERS = (
    "synthetic-nested-header-value",
    "synthetic-local-session-id",
    "synthetic-second-line-value",
    "synthetic-pem-body-value",
    "sample.person@example.net",
    "/home/invented-user/workspace",
)
RESIDUAL = "AK" + "IA" + "SYNTHETICEXAMPLE"


def save_jsonl(path, rows):
    path.write_bytes(b"".join((json.dumps(row) + "\n").encode() for row in rows))


class DiscoveryCLI(unittest.TestCase):
    def discover(self, path, since="2026-12-01"):
        return subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "pipelines.scrub",
                "discover",
                "--harness",
                "openclaw",
                "--sessions-dir",
                str(path),
                "--since",
                since,
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=10,
        )

    def test_only_direct_regular_candidates_at_or_after_midnight(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        cutoff = 1796083200 * 10**9
        for name, delta in [
            ("private.jsonl", 0),
            ("later.jsonl", 1),
            ("old.jsonl", -1),
            (".hidden.jsonl", 1),
            ("sessions.json", 1),
            ("archive.jsonl.bak", 1),
        ]:
            path = root / name
            path.write_bytes(b"not a transcript: \xff")
            os.utime(path, ns=(cutoff, cutoff + delta))
        nested = root / "nested.jsonl"
        nested.mkdir()
        (nested / "ignored.jsonl").touch()
        (root / "alias.jsonl").symlink_to(root / "private.jsonl")
        before = set(root.iterdir())
        result = self.discover(root)
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        self.assertEqual(json.loads(result.stdout), {"candidate_files": 2})
        self.assertEqual(before, set(root.iterdir()))

    def test_bad_date_and_invalid_roots_fail_without_echo(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        alias = root / "private-link"
        alias.symlink_to(root, target_is_directory=True)
        for path, day in [
            (root, "private-date"),
            (alias, "2026-12-01"),
            (root / "private-missing", "2026-12-01"),
        ]:
            result = self.discover(path, day)
            self.assertEqual((result.returncode, result.stdout), (1, ""))
            self.assertTrue(result.stderr.startswith("scrub: "))
            self.assertNotIn("private", result.stderr)
            self.assertNotIn(str(root), result.stderr)


class ScrubCLI(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.source = self.root / "fixture.jsonl"
        self.output = self.root / "scrubbed"
        self.data = self.output / "sessions.jsonl"
        self.report = self.output / "scrub-report.json"
        header, session, password, pem, email, home = MARKERS
        save_jsonl(
            self.source,
            [
                {
                    "role": "user",
                    "content": "Password:\n" + password,
                    "session_id": session,
                },
                {
                    "role": "tool",
                    "content": "-----BEGIN PRIVATE KEY-----\n"
                    + pem
                    + "\n-----END PRIVATE KEY-----",
                },
                {"role": "user", "content": f"Synthetic contact: {email} ({home})"},
                {
                    "role": "assistant",
                    "content": SAFE,
                    "headers": {"Authorization": header},
                },
            ],
        )

    def cli(self, *args):
        return subprocess.run(
            [sys.executable, "-B", "-m", "pipelines.scrub", *map(str, args)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=10,
        )

    def plan(self):
        return self.cli("plan", "--input", self.source)

    def export(self, *flags):
        return self.cli(
            "export", "--input", self.source, "--output-dir", self.output, *flags
        )

    def verify(self):
        return self.cli("verify", "--input", self.data, "--report", self.report)

    def approved(self):
        self.assertEqual(self.export("--i-consent").returncode, 0)

    def test_same_fixture_denied_then_verified(self):
        before = self.source.read_bytes()
        denied = self.export()
        self.assertEqual(denied.returncode, 2)
        self.assertEqual(
            denied.stderr.strip(), "export requires --i-consent; nothing written"
        )
        self.assertFalse(self.output.exists())
        self.assertEqual(list(self.root.iterdir()), [self.source])

        preview = self.plan()
        self.assertEqual((preview.returncode, preview.stderr), (0, ""))
        counts = {
            "records": 4,
            "dropped_fields": 2,
            "redacted_bodies": 3,
            "redaction_count": 5,
        }
        self.assertEqual(json.loads(preview.stdout), counts)
        self.assertEqual(list(self.root.iterdir()), [self.source])
        self.assertEqual(self.source.read_bytes(), before)

        self.approved()
        self.assertEqual(self.source.read_bytes(), before)
        self.assertEqual(
            {p.name for p in self.output.iterdir()}, {self.data.name, self.report.name}
        )
        verified = self.verify()
        self.assertEqual((verified.returncode, verified.stderr), (0, ""))
        self.assertEqual(
            json.loads(verified.stdout),
            {
                "consent": True,
                "records": 4,
                "redaction_count": 5,
                "secret_hits": 0,
            },
        )
        self.assertEqual(
            json.loads(self.report.read_bytes()), {"consent": True, **counts}
        )

        # Independent of verify: exact-literal and exact-shape checks. No CLI
        # matcher or decision is reused to check the known source values.
        rows = [json.loads(line) for line in self.data.read_bytes().splitlines()]
        self.assertEqual(
            rows,
            [
                {"role": "user", "content": "[REDACTED]"},
                {"role": "tool", "content": "[REDACTED]"},
                {"role": "user", "content": "[REDACTED]"},
                {"role": "assistant", "content": SAFE},
            ],
        )
        for marker in MARKERS:
            self.assertTrue(marker.encode() in before, "test marker missing from input")
            leaked = any(
                marker.encode() in artifact.read_bytes()
                for artifact in (self.data, self.report)
            )
            self.assertFalse(leaked or marker in preview.stdout, "seeded marker survived")

    def test_workspace_blocks_are_removed_as_whole_bodies(self):
        blocks = [
            "## USER.md\nsynthetic-profile\nsecond line",
            "<file path='workspace/MeMoRy.MD'>\nsynthetic-note\n</file>",
            "BEGIN user.md\r\nsynthetic-unclosed",
        ]
        safe = "Read README.md for memory usage and user roles."
        save_jsonl(
            self.source, [{"role": "tool", "content": body} for body in blocks + [safe]]
        )
        self.assertEqual(self.export().returncode, 2)
        self.assertFalse(self.output.exists())
        self.approved()
        bodies = [
            json.loads(line)["content"] for line in self.data.read_bytes().splitlines()
        ]
        self.assertEqual(bodies, ["[REDACTED]"] * len(blocks) + [safe])
        self.assertNotIn(b"synthetic-", self.report.read_bytes())
        result = self.verify()
        self.assertEqual(result.returncode, 0)
        self.assertEqual(
            json.loads(result.stdout),
            {"consent": True, "records": 4, "redaction_count": 3, "secret_hits": 0},
        )

    def test_verify_rejects_planted_workspace_blocks(self):
        self.approved()
        original = self.data.read_bytes()
        for name in ("USER.md", "memory.MD"):
            with self.subTest(name=name):
                block = json.dumps(f"# {name}\nsynthetic-private")[1:-1].encode()
                self.data.write_bytes(original.replace(SAFE.encode(), block))
                result = self.verify()
                self.assertEqual(result.returncode, 1)
                self.assertGreater(json.loads(result.stdout)["secret_hits"], 0)
                self.assertNotIn("synthetic-private", result.stdout + result.stderr)

    def test_known_patterns_are_redacted_individually(self):
        inputs = (
            "api_key=synthetic-assignment-value",
            "Set-Cookie: sample=synthetic-cookie-value",
            "Bearer synthetic-bearer-value",
            "Generated handle: " + "h" + "f_" + "synthetic-prefix-only",
            "Contact isolated.person@example.net",
            "Located at /Users/invented-user/fixture-folder",
            r"File: C:\Users\invented-user\fixture-folder",
        )
        for index, content in enumerate(inputs):
            with self.subTest(case=index):
                self.output = self.root / f"scrubbed-{index}"
                save_jsonl(self.source, [{"role": "user", "content": content}])
                self.approved()
                row = json.loads((self.output / "sessions.jsonl").read_bytes())
                self.assertEqual(row, {"role": "user", "content": "[REDACTED]"})

    def test_consent_is_required_before_opening_input(self):
        self.source.unlink()
        denied = self.export()
        self.assertEqual(denied.returncode, 2)
        self.assertIn("requires --i-consent", denied.stderr)
        abbreviated = self.export("--i-consen")
        self.assertEqual(abbreviated.returncode, 2)
        self.assertFalse(self.output.exists())

    def test_verify_finds_residual_with_original_clean_report(self):
        self.approved()
        rows = [json.loads(line) for line in self.data.read_bytes().splitlines()]
        rows[-1]["content"] += " " + RESIDUAL
        save_jsonl(self.data, rows)
        result = self.verify()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["secret_hits"], 1)
        self.assertFalse(
            RESIDUAL in result.stdout + result.stderr, "verifier echoed candidate"
        )

    def test_export_refuses_residual_before_creating_directory(self):
        with self.source.open("ab") as source:
            source.write(
                (json.dumps({"role": "tool", "content": RESIDUAL}) + "\n").encode()
            )
        result = self.export("--i-consent")
        self.assertEqual(result.returncode, 1)
        self.assertIn("residual sensitive content", result.stderr)
        self.assertFalse(self.output.exists())

    def test_plan_refuses_residual_without_echo_or_writes(self):
        save_jsonl(self.source, [{"role": "tool", "content": RESIDUAL}])
        before = self.source.read_bytes()
        result = self.plan()
        self.assertEqual((result.returncode, result.stdout), (1, ""))
        self.assertEqual(
            result.stderr.strip(), "scrub: residual sensitive content; nothing written"
        )
        self.assertEqual(list(self.root.iterdir()), [self.source])
        self.assertEqual(self.source.read_bytes(), before)

    def test_plan_counts_noop_without_consent_or_files(self):
        save_jsonl(self.source, [{"role": "assistant", "content": SAFE}])
        before = self.source.read_bytes()
        result = self.plan()
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        self.assertEqual(
            json.loads(result.stdout),
            {"records": 1, "dropped_fields": 0, "redacted_bodies": 0, "redaction_count": 0},
        )
        self.assertNotIn(SAFE, result.stdout)
        self.assertEqual(list(self.root.iterdir()), [self.source])
        self.assertEqual(self.source.read_bytes(), before)

    def test_verify_refuses_unconsented_or_modified_reports(self):
        self.approved()
        report = json.loads(self.report.read_bytes())
        for patch in (
            {"consent": False},
            {"consent": 1},
            {"redaction_count": 0},
            {"records": 40},
            {"dropped_fields": True},
            {"secret_hits": 0},
            {"redacted_bodies": 4, "redaction_count": 6},
        ):
            with self.subTest(fields=tuple(patch)):
                self.report.write_text(json.dumps(report | patch), encoding="utf-8")
                self.assertEqual(self.verify().returncode, 1)

    def test_verify_refuses_extra_export_fields(self):
        self.approved()
        with self.data.open("ab") as target:
            target.write(b'{"role":"user","content":"extra","unreviewed":"field"}\n')
        self.assertEqual(self.verify().returncode, 1)

    def test_invalid_raw_rows_are_never_echoed_or_published(self):
        valid = self.source.read_bytes()
        for bad_row in (
            b"not-json-sensitive-value",
            b'{"role":"user","role":"tool","content":"hidden"}',
            b'{"role":"system","content":"system context"}',
            b'{"role":"user","content":NaN}',
        ):
            with self.subTest():
                self.source.write_bytes(valid + bad_row + b"\n")
                result = self.export("--i-consent")
                self.assertEqual(result.returncode, 1)
                self.assertEqual(
                    result.stderr.strip(), "scrub: invalid normalized JSONL at record 5"
                )
                self.assertEqual(result.stdout, "")
                self.assertFalse(self.output.exists())

    def test_noop_input_is_not_a_redaction_proof(self):
        save_jsonl(self.source, [{"role": "assistant", "content": SAFE}])
        self.assertEqual(self.export("--i-consent").returncode, 1)
        self.assertFalse(self.output.exists())

    IDENTIFIERS = (
        "10.23.45.67:443",
        "192.0.2.42/24",
        "[2001:db8::42]:443",
        "::1",
        "2001:db8::",
        "fe80::ab%ethernet",
        "2001:db8:1:2:3:4:5:6",
        "::ffff:192.0.2.7",
        "02:AA:bb:cc:dd:ee",
        "02-AA-BB-CC-DD-EE",
        "02aa.bbcc.ddee",
        "node.example.ts.net",
        "printer.local",
        "test.lan",
        "host.home.arpa",
        "/mnt/demo/file",
        "/media/demo/key",
        "/Volumes/Fixture/file",
        r"\\fixture\share\notes",
        "~/private",
        "C:/Users/Example/Documents",
    )

    def test_network_and_mount_export(self):
        safe = "Version 3.12.1 at 10:20:30; read docs/guide.md for std::vector"
        rows = [
            {"role": "tool", "content": "endpoint: " + value + "\nprivate"}
            for value in self.IDENTIFIERS
        ]
        rows.append({"role": "assistant", "content": safe})
        save_jsonl(self.source, rows)
        self.assertEqual(self.export().returncode, 2)
        self.assertFalse(self.output.exists())
        self.approved()
        bodies = [
            json.loads(line)["content"] for line in self.data.read_bytes().splitlines()
        ]
        self.assertEqual(bodies, ["[REDACTED]"] * len(self.IDENTIFIERS) + [safe])
        result = self.verify()
        self.assertEqual(result.returncode, 0)
        self.assertEqual(
            json.loads(result.stdout),
            {
                "consent": True,
                "records": len(rows),
                "secret_hits": 0,
                "redaction_count": len(self.IDENTIFIERS),
            },
        )

    def test_verify_rejects_each_planted_identifier(self):
        self.approved()
        original = self.data.read_bytes()
        for value in self.IDENTIFIERS:
            with self.subTest(value=value):
                planted = json.dumps(value)[1:-1].encode()
                self.data.write_bytes(original.replace(SAFE.encode(), planted))
                result = self.verify()
                self.assertEqual(result.returncode, 1)
                self.assertGreater(json.loads(result.stdout)["secret_hits"], 0)
                self.assertNotIn(value, result.stdout + result.stderr)

    def test_approved_export_does_not_overwrite(self):
        self.approved()
        before = (self.data.read_bytes(), self.report.read_bytes())
        self.assertEqual(self.export("--i-consent").returncode, 1)
        self.assertEqual((self.data.read_bytes(), self.report.read_bytes()), before)


if __name__ == "__main__":
    unittest.main()
