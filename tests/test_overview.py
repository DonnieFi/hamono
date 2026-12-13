"""The board can offer a claim only when a contributor can take the task."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("overview", ROOT / "scripts/build-overview.py")
overview = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(overview)


class BoardTest(unittest.TestCase):
    def test_claim_requires_an_open_unassigned_unblocked_task(self):
        rows = [
            {"id": "hamono-ready"},
            {"id": "hamono-assigned", "status": "open", "assignee": "private-handle"},
            {"id": "hamono-done", "status": "closed"},
            {"id": "hamono-busy", "status": "in_progress"},
            {"id": "hamono-epic", "issue_type": "epic"},
            {"id": "hamono-gate", "issue_type": "gate"},
            {"id": "hamono-later", "status": "deferred"},
        ]
        for name, target in (("blocked", "busy"), ("unblocked", "done")):
            rows.append({
                "id": "hamono-" + name,
                "dependencies": [{"depends_on_id": "hamono-" + target, "type": "blocks"}],
            })
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "issues.jsonl"
            source.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
            with patch.object(overview, "ISSUES_PATH", source):
                cards = {row["short"]: row for row in overview.load_beads()}
        self.assertNotIn("gate", cards)
        self.assertEqual({k for k, v in cards.items() if v["claimable"]}, {"ready", "unblocked"})
        self.assertIn("assigned", cards["assigned"]["stand"])
        self.assertNotIn("private-handle", json.dumps(cards))

    def test_checked_in_board_matches_the_records(self):
        page = (ROOT / "docs/overview.html").read_text(encoding="utf-8")
        data = json.loads(page.split("const DATA = ", 1)[1].split(";\nconst COLUMNS", 1)[0])
        ids = json.loads(page.split("const NEXT = new Set(", 1)[1].split(");", 1)[0])
        cards = overview.load_beads()
        self.assertEqual(data["beads"], cards)
        self.assertEqual(ids, sorted(row["short"] for row in cards if row["claimable"]))
