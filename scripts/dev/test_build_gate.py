"""Tests for site_url/sitemap generation and mandatory build/publish verification gates."""

from __future__ import annotations

import os
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import mkdocs_hooks  # noqa: E402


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
        self.assertNotIn("--no-site-build", publish_sh)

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


if __name__ == "__main__":
    unittest.main()
