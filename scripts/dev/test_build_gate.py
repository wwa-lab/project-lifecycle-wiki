"""Tests for site_url/sitemap generation and mandatory build/publish verification gates."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import mkdocs_hooks  # noqa: E402
import verify_build_output  # noqa: E402


class TestSiteUrlAndBuildGate(unittest.TestCase):
    def test_mkdocs_yml_sets_expected_site_url(self) -> None:
        cfg = yaml.safe_load((REPO_ROOT / "mkdocs.yml").read_text(encoding="utf-8"))
        self.assertEqual(
            cfg.get("site_url"),
            "https://wwa-lab.github.io/project-lifecycle-wiki/",
        )

    def test_on_config_supports_prodkb_site_url_override(self) -> None:
        old = os.environ.get("PRODKB_SITE_URL")
        try:
            os.environ["PRODKB_SITE_URL"] = "https://pages.internal.example/org/wiki"
            cfg = {"site_url": "https://wwa-lab.github.io/project-lifecycle-wiki/"}
            out = mkdocs_hooks.on_config(cfg)
            self.assertEqual(out["site_url"], "https://pages.internal.example/org/wiki/")
        finally:
            if old is None:
                os.environ.pop("PRODKB_SITE_URL", None)
            else:
                os.environ["PRODKB_SITE_URL"] = old

    def test_build_and_publish_scripts_enforce_verify_build_output(self) -> None:
        build_sh = (REPO_ROOT / "scripts" / "build.sh").read_text(encoding="utf-8")
        publish_sh = (REPO_ROOT / "scripts" / "publish.sh").read_text(encoding="utf-8")
        self.assertIn("scripts/dev/verify_build_output.py", build_sh)
        self.assertIn("scripts/build.sh", publish_sh)
        self.assertIn("scripts/publish_gh_pages.sh", publish_sh)
        self.assertNotIn("--no-site-build", publish_sh)
        helper_sh = (REPO_ROOT / "scripts" / "publish_gh_pages.sh").read_text(encoding="utf-8")
        self.assertIn("write-tree", helper_sh)
        self.assertIn("commit-tree", helper_sh)
        self.assertIn("--force-with-lease", helper_sh)
        # Mentions in comments are fine; the publish path must not invoke mkdocs gh-deploy.
        command_lines = "\n".join(
            line for line in (publish_sh + "\n" + helper_sh).splitlines()
            if line.lstrip() and not line.lstrip().startswith("#")
        )
        self.assertNotIn("gh-deploy", command_lines)

    def test_built_sitemap_has_valid_absolute_urls_and_no_drafts(self) -> None:
        sitemap_path = REPO_ROOT / "site" / "sitemap.xml"
        self.assertTrue(sitemap_path.is_file(), f"Missing {sitemap_path}")
        root = ET.fromstring(sitemap_path.read_text(encoding="utf-8"))
        locs = [
            (el.text or "").strip()
            for el in root.iter()
            if el.tag.endswith("loc") and (el.text or "").strip()
        ]
        self.assertGreater(len(locs), 10)
        base = "https://wwa-lab.github.io/project-lifecycle-wiki/"
        self.assertIn(base, locs)
        self.assertIn(f"{base}zh/", locs)
        for loc in locs:
            self.assertTrue(loc.startswith(base), msg=f"Unexpected loc {loc!r}")
        for draft_id in ("FF-2026-0006", "FF-2026-0007", "RB-0005", "DSC-0003", "KN-0005", "SKILL-0004", "PR-0004"):
            self.assertFalse(any(draft_id in loc for loc in locs), msg=f"Draft {draft_id} in sitemap.xml")



    def test_legacy_weekly_report_redirects_are_written_and_excluded(self) -> None:
        base = "https://wwa-lab.github.io/project-lifecycle-wiki/"
        slug = "weekly-2026-11-27"
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            new_page = site / "projects" / "beacon-ops" / "reports" / slug / "index.html"
            new_html = site / "projects" / "beacon-ops" / "reports" / f"{slug}.html"
            new_txt = site / "projects" / "beacon-ops" / "reports" / f"{slug}.email.txt"
            new_page.parent.mkdir(parents=True, exist_ok=True)
            new_page.write_text("<html><body>new en page</body></html>\n", encoding="utf-8")
            (site / "zh" / "projects" / "beacon-ops" / "reports" / slug).mkdir(parents=True, exist_ok=True)
            (site / "zh" / "projects" / "beacon-ops" / "reports" / slug / "index.html").write_text(
                "<html><body>new zh page</body></html>\n", encoding="utf-8"
            )
            new_html.write_text("<html><body>attachment</body></html>\n", encoding="utf-8")
            new_txt.write_text("Subject: weekly\n", encoding="utf-8")

            (site / "search").mkdir(parents=True, exist_ok=True)
            (site / "zh" / "search").mkdir(parents=True, exist_ok=True)
            empty_idx = json.dumps({"docs": [{"location": "projects/beacon-ops/reports/weekly-2026-11-27/", "title": "ok"}]})
            (site / "search" / "search_index.json").write_text(empty_idx, encoding="utf-8")
            (site / "zh" / "search" / "search_index.json").write_text(empty_idx, encoding="utf-8")
            (site / "sitemap.xml").write_text(
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                f"<url><loc>{base}</loc></url>"
                f"<url><loc>{base}zh/</loc></url>"
                f"<url><loc>{base}projects/beacon-ops/reports/{slug}/</loc></url>"
                "</urlset>\n",
                encoding="utf-8",
            )

            written = mkdocs_hooks.write_legacy_weekly_report_redirects(site, base)
            self.assertGreaterEqual(len(written), 4)

            html = (site / "project" / "reports" / slug / "index.html").read_text(encoding="utf-8")
            target = f"{base}projects/beacon-ops/reports/{slug}/"
            self.assertIn("noindex", html)
            self.assertIn('http-equiv="refresh"', html)
            self.assertIn(target, html)
            self.assertIn('rel="canonical"', html)
            self.assertIn(f"location.replace({json.dumps(target)})", html)

            zh_html = (site / "zh" / "project" / "reports" / slug / "index.html").read_text(encoding="utf-8")
            self.assertIn("页面已迁移", zh_html)
            self.assertIn(f"{base}zh/projects/beacon-ops/reports/{slug}/", zh_html)

            copied = (site / "project" / "reports" / f"{slug}.email.txt").read_text(encoding="utf-8")
            self.assertEqual(copied, "Subject: weekly\n")

            errors = verify_build_output.check_legacy_weekly_report_redirects(site, base)
            self.assertEqual(errors, [])

            # Sitemap must not advertise the old URL.
            sm = site / "sitemap.xml"
            sm.write_text(
                sm.read_text(encoding="utf-8").replace(
                    "</urlset>",
                    f"<url><loc>{base}project/reports/{slug}/</loc></url></urlset>",
                ),
                encoding="utf-8",
            )
            sm_errors = verify_build_output.check_legacy_weekly_report_redirects(site, base)
            self.assertTrue(any("sitemap.xml" in err for err in sm_errors))

    def test_built_site_has_legacy_weekly_redirects_outside_sitemap(self) -> None:
        site = REPO_ROOT / "site"
        sitemap_path = site / "sitemap.xml"
        self.assertTrue(sitemap_path.is_file(), f"Missing {sitemap_path}")
        errors = verify_build_output.check_legacy_weekly_report_redirects(
            site, "https://wwa-lab.github.io/project-lifecycle-wiki/"
        )
        self.assertEqual(errors, [], msg=errors)
        locs = [
            (el.text or "").strip()
            for el in ET.fromstring(sitemap_path.read_text(encoding="utf-8")).iter()
            if el.tag.endswith("loc") and (el.text or "").strip()
        ]
        self.assertFalse(any("project/reports/weekly-2026-11-27" in loc for loc in locs))


    def test_legacy_project_move_redirects_are_written_and_excluded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            wiki = tmp_path / "wiki"
            (wiki / "projects" / "beacon-ops" / "milestones").mkdir(parents=True)
            (wiki / "projects" / "beacon-ops" / "milestones" / "MS-01.md").write_text("# ms\n", encoding="utf-8")
            (wiki / "projects" / "beacon-ops" / "tasks").mkdir(parents=True)
            (wiki / "projects" / "beacon-ops" / "tasks" / "TSK-001.md").write_text("# tsk\n", encoding="utf-8")
            site = tmp_path / "site"
            (site / "projects").mkdir(parents=True)
            (site / "projects" / "index.html").write_text("<html>overview</html>", encoding="utf-8")
            (site / "zh" / "projects").mkdir(parents=True)
            (site / "zh" / "projects" / "index.html").write_text("<html>总览</html>", encoding="utf-8")
            for rel in (
                "projects/beacon-ops/milestones/MS-01/index.html",
                "zh/projects/beacon-ops/milestones/MS-01/index.html",
                "projects/beacon-ops/milestones/MS-01.html",
                "projects/beacon-ops/tasks/TSK-001/index.html",
                "zh/projects/beacon-ops/tasks/TSK-001/index.html",
                "projects/beacon-ops/tasks/TSK-001.html",
            ):
                dest = site / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text("<html>ok</html>", encoding="utf-8")
            (site / "sitemap.xml").write_text(
                '<urlset><url><loc>https://wwa-lab.github.io/project-lifecycle-wiki/projects/</loc></url></urlset>',
                encoding="utf-8",
            )
            (site / "search").mkdir(parents=True)
            (site / "search" / "search_index.json").write_text(
                json.dumps({"docs": [{"location": "projects/", "title": "ok"}]}),
                encoding="utf-8",
            )
            base = "https://wwa-lab.github.io/project-lifecycle-wiki/"
            written = mkdocs_hooks.write_legacy_project_move_redirects(site, base, wiki_dir=wiki)
            self.assertGreaterEqual(len(written), 8)
            html = (site / "project" / "index.html").read_text(encoding="utf-8")
            self.assertIn('http-equiv="refresh"', html)
            self.assertIn(f"{base}projects/", html)
            zh_html = (site / "zh" / "project" / "index.html").read_text(encoding="utf-8")
            self.assertIn("页面已迁移", zh_html)
            ms_html = (site / "project" / "milestones" / "MS-01" / "index.html").read_text(encoding="utf-8")
            self.assertIn(f"{base}projects/beacon-ops/milestones/MS-01/", ms_html)
            errors = verify_build_output.check_legacy_project_move_redirects(site, base, wiki_dir=wiki)
            self.assertEqual(errors, [], msg=errors)
            sm = site / "sitemap.xml"
            sm.write_text(
                sm.read_text(encoding="utf-8").replace(
                    "</urlset>",
                    "<url><loc>https://wwa-lab.github.io/project-lifecycle-wiki/project/milestones/MS-01/</loc></url></urlset>",
                ),
                encoding="utf-8",
            )
            sm_errors = verify_build_output.check_legacy_project_move_redirects(site, base, wiki_dir=wiki)
            self.assertTrue(any("sitemap.xml" in err for err in sm_errors))

    def test_built_site_has_legacy_project_move_redirects_outside_sitemap(self) -> None:
        site = REPO_ROOT / "site"
        sitemap_path = site / "sitemap.xml"
        self.assertTrue(sitemap_path.is_file(), f"Missing {sitemap_path}")
        errors = verify_build_output.check_legacy_project_move_redirects(
            site, "https://wwa-lab.github.io/project-lifecycle-wiki/", wiki_dir=REPO_ROOT / "wiki"
        )
        self.assertEqual(errors, [], msg=errors)
        locs = [
            (el.text or "").strip()
            for el in ET.fromstring(sitemap_path.read_text(encoding="utf-8")).iter()
            if el.tag.endswith("loc") and (el.text or "").strip()
        ]
        self.assertFalse(any("/project/milestones/" in loc or "/project/tasks/" in loc for loc in locs))
        self.assertTrue((site / "project" / "index.html").is_file())
        self.assertTrue((site / "project" / "milestones" / "MS-01" / "index.html").is_file())
        self.assertIn("refresh", (site / "project" / "index.html").read_text(encoding="utf-8"))




if __name__ == "__main__":
    unittest.main()
