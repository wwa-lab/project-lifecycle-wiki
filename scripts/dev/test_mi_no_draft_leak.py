"""Regression tests verifying public MI pages never leak draft counts or draft inventory."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
DEV_DIR = Path(__file__).resolve().parent
for _d in (SCRIPTS_DIR, DEV_DIR):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))

import build_mi  # noqa: E402
from verify_build_output import DRAFT_COUNT_LEAK_RE  # noqa: E402

DRAFT_IDS = (
    "FF-2026-0006",
    "FF-2026-0007",
    "RB-0005",
    "DSC-0003",
    "KN-0005",
    "SKILL-0004",
    "PR-0004",
)


class TestMINoDraftLeak(unittest.TestCase):
    def test_collect_metrics_excludes_drafts_and_open_status(self) -> None:
        data = build_mi.collect_metrics(wiki_dir=REPO_ROOT / "wiki")
        self.assertNotIn("draft_open_items", data)
        self.assertNotIn("open", data["status_counts"])
        for rec in data["records"]:
            self.assertTrue(build_mi.is_published(rec))
            self.assertNotIn(rec.get("id"), DRAFT_IDS)

        for lang in ("en", "zh"):
            md = build_mi.render_mi_markdown(data, lang=lang)
            for did in DRAFT_IDS:
                self.assertNotIn(did, md)
            self.assertIsNone(DRAFT_COUNT_LEAK_RE.search(md), msg=f"Draft leak wording in {lang} MI markdown")
            self.assertNotIn("kb-status-open", md)
            self.assertIn("Beacon Ops Platform" if lang == "en" else "灯塔运维平台", md)
            self.assertIn("Harbor Ledger Migration" if lang == "en" else "港湾账本迁移", md)
            self.assertIn("Counts by Project" if lang == "en" else "按项目分布", md)

    def test_built_site_mi_has_zero_draft_count_and_zero_draft_ids(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_repo = Path(tmpdir) / "repo"
            tmp_repo.mkdir()
            shutil.copy2(REPO_ROOT / "mkdocs.yml", tmp_repo / "mkdocs.yml")
            for folder in ("data", "scripts", "wiki", "raw"):
                shutil.copytree(REPO_ROOT / folder, tmp_repo / folder)
            (tmp_repo / "inbox").mkdir()
            (tmp_repo / ".venv").symlink_to(REPO_ROOT / ".venv")

            # Inject an extra synthetic draft to verify dynamic draft count does not appear on /mi/
            extra_draft = tmp_repo / "wiki" / "07-maintenance" / "ff" / "FF-2026-9876.md"
            extra_draft.write_text(
                "---\n"
                "id: FF-2026-9876\n"
                "title: Extra Hidden Draft\n"
                "stage: 07-maintenance\n"
                "type: ff\n"
                "system: OPG\n"
                "date: 2026-11-29\n"
                "status: open\n"
                "tags: [ff, draft]\n"
                "links: [SYS-OPG]\n"
                "severity: P3\n"
                "root_cause: TBD\n"
                "time_to_resolve: 0.0\n"
                "recurrence: 1\n"
                "---\n\n# Extra draft\n",
                encoding="utf-8",
            )

            env = dict(os.environ, NO_MKDOCS_2_WARNING="1")
            res = subprocess.run(
                ["bash", "scripts/build.sh"],
                cwd=tmp_repo,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, msg=res.stdout + "\n" + res.stderr)

            for mi_rel in ("mi/index.html", "zh/mi/index.html"):
                mi_html = (tmp_repo / "site" / mi_rel).read_text(encoding="utf-8")
                self.assertNotIn("FF-2026-9876", mi_html)
                for did in DRAFT_IDS:
                    self.assertNotIn(did, mi_html)
                self.assertNotIn("kb-status-open", mi_html)
                self.assertIsNone(DRAFT_COUNT_LEAK_RE.search(re.sub(r"<[^>]+>", " ", mi_html)))


if __name__ == "__main__":
    unittest.main()
