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
            with patch.object(report, "WIKI_DIR", root):
                for project in ("beacon-ops", "harbor-ledger"):
                    with patch.object(sys, "argv", ["weekly", "--project", project, "--week-ending", "2026-11-27"]):
                        self.assertEqual(report.main(), 0)
            self.assertFalse((root / "project" / "reports").exists())
            for project in ("beacon-ops", "harbor-ledger"):
                proj_dir = report.reports_dir_for(project, wiki_dir=root)
                self.assertEqual(proj_dir, root / "projects" / project / "reports")
                files = list(proj_dir.iterdir())
                self.assertEqual(len(files), 3)
                md_files = list(proj_dir.glob("*.md"))
                self.assertEqual(len(md_files), 1)
                path = md_files[0]
                meta, _, err = report.parse_frontmatter(path)
                self.assertIsNone(err)
                self.assertEqual(meta["project"], project)
                self.assertIn(project, meta["id"])
                self.assertIn(project, path.name)
                self.assertEqual(str(meta["received"]), "2026-11-27")
                self.assertEqual(str(meta["published"]), "2026-11-27")
                self.assertIn(path.with_suffix(".html").name, path.with_suffix(".email.txt").read_text(encoding="utf-8"))

    def test_only_if_empty_and_historical_stem_preservation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            beacon_dir = report.reports_dir_for("beacon-ops", wiki_dir=root)
            beacon_dir.mkdir(parents=True)
            hist_md = beacon_dir / "weekly-2026-11-27.md"
            hist_md.write_text(
                "---\n"
                "id: RPT-2026-11-27\n"
                "title: Historical Report\n"
                "project: beacon-ops\n"
                "stage: project\n"
                "type: report\n"
                "system: n/a\n"
                "date: 2026-11-27\n"
                "published: 2026-11-27\n"
                "status: done\n"
                "tags: [report]\n"
                "links: [HUB-ROOT]\n"
                "---\n\nSENTINEL-KEEP-ME\n",
                encoding="utf-8",
            )
            with patch.object(report, "WIKI_DIR", root):
                with patch.object(sys, "argv", ["weekly", "--project", "beacon-ops", "--only-if-empty"]):
                    self.assertEqual(report.main(), 0)
                self.assertIn("SENTINEL-KEEP-ME", hist_md.read_text(encoding="utf-8"))

                # Different project still generates when its own reports directory is empty.
                with patch.object(sys, "argv", ["weekly", "--project", "harbor-ledger", "--only-if-empty"]):
                    self.assertEqual(report.main(), 0)
                hl_dir = report.reports_dir_for("harbor-ledger", wiki_dir=root)
                self.assertEqual(len(list(hl_dir.iterdir())), 3)

                # Explicit regeneration of same historical week preserves stem and ID.
                with patch.object(sys, "argv", ["weekly", "--project", "beacon-ops", "--week-ending", "2026-11-27"]):
                    self.assertEqual(report.main(), 0)
                self.assertFalse((beacon_dir / "weekly-beacon-ops-2026-11-27.md").exists())
                meta, body, err = report.parse_frontmatter(hist_md)
                self.assertIsNone(err)
                self.assertEqual(meta["id"], "RPT-2026-11-27")
                self.assertNotIn("SENTINEL-KEEP-ME", body)


if __name__ == "__main__":
    unittest.main()
