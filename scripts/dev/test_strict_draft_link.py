"""Negative test confirming `mkdocs build --strict` fails if a confirmed page links to an excluded draft (H-11 1b)."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent


class TestStrictDraftLinkFailure(unittest.TestCase):
    def test_strict_build_fails_when_confirmed_page_links_to_draft(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_repo = Path(tmpdir) / "repo"
            tmp_repo.mkdir()
            shutil.copy2(REPO_ROOT / "mkdocs.yml", tmp_repo / "mkdocs.yml")
            for folder in ("data", "scripts", "wiki", "raw"):
                shutil.copytree(REPO_ROOT / folder, tmp_repo / folder)
            (tmp_repo / "inbox").mkdir()
            (tmp_repo / ".venv").symlink_to(REPO_ROOT / ".venv")

            bad_page = tmp_repo / "wiki" / "bad-draft-link-check.md"
            bad_page.write_text(
                "---\n"
                "id: KN-BAD-LINK\n"
                "title: Confirmed page linking excluded draft\n"
                "stage: project\n"
                "type: study\n"
                "system: n/a\n"
                "date: 2026-11-28\n"
                "published: 2026-11-28\n"
                "status: done\n"
                "tags: [learn]\n"
                "links: [HUB-ROOT]\n"
                "---\n\n"
                "# Broken link anti-example\n\n"
                "See [draft FF-2026-0006](07-maintenance/ff/FF-2026-0006.md).\n",
                encoding="utf-8",
            )

            proc = subprocess.run(
                [str(tmp_repo / ".venv" / "bin" / "mkdocs"), "build", "--strict"],
                cwd=tmp_repo,
                env=dict(os.environ, NO_MKDOCS_2_WARNING="1"),
                capture_output=True,
                text=True,
                check=False,
            )
            combined = proc.stdout + "\n" + proc.stderr
            self.assertNotEqual(
                proc.returncode,
                0,
                f"Expected mkdocs build --strict to fail on draft link, but got rc=0:\n{combined}",
            )
            self.assertIn(
                "FF-2026-0006",
                combined,
                f"Expected strict failure output to name FF-2026-0006:\n{combined}",
            )


if __name__ == "__main__":
    unittest.main()
