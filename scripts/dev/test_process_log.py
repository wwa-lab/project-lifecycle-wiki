"""Tests for the generated process-record page."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _frontmatter import REPO_ROOT, iter_wiki_markdown
import build_process_log


class TestProcessLog(unittest.TestCase):
    def test_parse_log_entries_newest_first_after_reverse(self) -> None:
        path = REPO_ROOT / "wiki" / "log.md"
        entries = build_process_log.parse_log_entries(path)
        self.assertGreaterEqual(len(entries), 2)
        newest_first = list(reversed(entries))
        self.assertEqual(newest_first[0], entries[-1])
        self.assertEqual(newest_first[-1], entries[0])
        text = path.read_text(encoding="utf-8")
        last_heading = text.rfind("\n## [")
        self.assertGreater(last_heading, -1)
        last_title = text[last_heading + 1 :].splitlines()[0]
        self.assertTrue(newest_first[0].startswith(last_title))

    def test_collect_agent_runs_from_catalog_and_scorecards(self) -> None:
        runs = build_process_log.collect_agent_runs()
        self.assertEqual(len(runs), 3)
        by_title = {run.title: run for run in runs}
        self.assertEqual(by_title["Carbon baseline"].date, "2026-11-29")
        self.assertEqual(by_title["Carbon baseline"].score, "69 / 100")
        self.assertEqual(by_title["Carbon baseline"].p0_count, 2)
        self.assertEqual(by_title["Carbon baseline"].reviewer, "Carbon")
        self.assertEqual(by_title["Carbon round 1"].score, "85 / 100")
        self.assertEqual(by_title["Carbon round 1"].p0_count, 2)
        self.assertEqual(by_title["Carbon round 2"].score, "89 / 100")
        self.assertEqual(by_title["Carbon round 2"].p0_count, 1)
        self.assertEqual(runs[0].date, "2026-11-30")
        self.assertIn(runs[0].title, {"Carbon round 1", "Carbon round 2"})

    def test_render_rewrites_scorecard_backticks_and_table(self) -> None:
        runs = build_process_log.collect_agent_runs()
        published = {run.rel_source: run.dest_rel for run in runs}
        entries = [
            "## [2026-11-30] review | Carbon round 2: 89\n\n"
            "see [Weekly](projects/beacon-ops/reports/weekly-2026-11-27.md) and "
            "`docs/agent-runs/2026-11-30-carbon/scorecard-carbon-r2.md`"
        ]
        page = build_process_log.render_process_page(
            lang="en", entries=entries, runs=runs, published=published
        )
        self.assertIn("[Weekly](../projects/beacon-ops/reports/weekly-2026-11-27.md)", page)
        self.assertIn("id: HUB-PROCESS", page)
        self.assertIn("Process log", page)
        self.assertIn("89 / 100", page)
        self.assertIn("[Carbon round 2](runs/2026-11-30-carbon/scorecard-carbon-r2.md)", page)
        self.assertIn("[scorecard-carbon-r2.md](runs/2026-11-30-carbon/scorecard-carbon-r2.md)", page)
        self.assertNotIn("`docs/agent-runs/2026-11-30-carbon/scorecard-carbon-r2.md`", page)

    def test_sanitize_strips_pages_host_for_wiki_dlp(self) -> None:
        raw = "see https://wwa-lab.github.io/project-lifecycle-wiki/sitemap.xml"
        self.assertEqual(build_process_log.sanitize_for_wiki(raw), "see /sitemap.xml")

    def test_process_runs_are_skipped_by_frontmatter_scan(self) -> None:
        skipped = [
            path
            for path in (REPO_ROOT / "wiki" / "process" / "runs").rglob("*.md")
            if path.is_file()
        ]
        if not skipped:
            self.skipTest("process/runs copies have not been generated yet")
        scanned = {path.resolve() for path in iter_wiki_markdown(skip_mi=True)}
        for path in skipped:
            self.assertNotIn(path.resolve(), scanned)


if __name__ == "__main__":
    unittest.main()
