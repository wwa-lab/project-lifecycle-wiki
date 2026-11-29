import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import weekly_report as report


class WeeklyTest(unittest.TestCase):
    def test_same_week_two_projects(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.object(report, "REPORTS_DIR", root), patch.object(report, "WIKI_DIR", root):
                for project in ("beacon-ops", "harbor-ledger"):
                    with patch.object(sys, "argv", ["weekly", "--project", project, "--week-ending", "2026-11-27"]):
                        self.assertEqual(report.main(), 0)
            self.assertEqual(len(list(root.iterdir())), 6)
            for path in root.glob("*.md"):
                meta, _, err = report.parse_frontmatter(path)
                self.assertIsNone(err)
                self.assertIn(meta["project"], meta["id"])
                self.assertIn(meta["project"], path.name)
                self.assertEqual(str(meta["received"]), "2026-11-27")
                self.assertEqual(str(meta["published"]), "2026-11-27")
                self.assertIn(path.with_suffix(".html").name, path.with_suffix(".email.txt").read_text())
