"""Tests for the intranet offline-asset gate."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _frontmatter import REPO_ROOT  # noqa: E402
from offline_assets import (  # noqa: E402
    check_offline_assets,
    is_allowed_url,
    rewrite_site_cdn_urls,
)


SITE_URL = "https://wwa-lab.github.io/project-lifecycle-wiki/"


class TestOfflineAssets(unittest.TestCase):
    def test_mkdocs_theme_is_offline_configured(self) -> None:
        cfg = yaml.safe_load((REPO_ROOT / "mkdocs.yml").read_text(encoding="utf-8"))
        theme = cfg.get("theme") or {}
        self.assertFalse(theme.get("font"))
        self.assertNotIn("repo_url", cfg)
        self.assertNotIn("analytics", cfg)
        markdown = cfg.get("markdown_extensions") or []
        flat = []
        for item in markdown:
            if isinstance(item, str):
                flat.append(item)
            elif isinstance(item, dict):
                flat.extend(item.keys())
        self.assertNotIn("pymdownx.emoji", flat)
        self.assertFalse(any("mermaid" in str(item).lower() for item in markdown))

    def test_same_site_and_relative_urls_are_allowed(self) -> None:
        self.assertTrue(is_allowed_url("../assets/stylesheets/extra.css", site_url=SITE_URL))
        self.assertTrue(is_allowed_url("/project-lifecycle-wiki/assets/x.css", site_url=SITE_URL))
        self.assertTrue(is_allowed_url(SITE_URL + "process/", site_url=SITE_URL))
        self.assertTrue(is_allowed_url("data:image/svg+xml;base64,AAA", site_url=SITE_URL))
        self.assertFalse(is_allowed_url("https://unpkg.com/mermaid@11/dist/mermaid.min.js", site_url=SITE_URL))
        self.assertFalse(is_allowed_url("//fonts.googleapis.com/css?family=Roboto", site_url=SITE_URL))

    def test_scanner_flags_external_script_and_allows_canonical(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            html = site / "index.html"
            html.write_text(
                "<html><head>"
                f'<link rel="canonical" href="{SITE_URL}">'
                '<link rel="stylesheet" href="assets/app.css">'
                '<script src="https://unpkg.com/jquery.js"></script>'
                "</head></html>\n",
                encoding="utf-8",
            )
            (site / "assets").mkdir()
            (site / "assets" / "app.css").write_text("body{background:url(logo.png)}\n", encoding="utf-8")
            findings = check_offline_assets(site, SITE_URL)
            self.assertTrue(any("unpkg.com" in item for item in findings), findings)
            self.assertFalse(any("canonical" in item for item in findings), findings)

    def test_rewrite_replaces_material_cdn_loaders(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            js = site / "assets" / "javascripts" / "bundle.abc.min.js"
            js.parent.mkdir(parents=True)
            js.write_text(
                'typeof ResizeObserver=="undefined"?_t("https://unpkg.com/resize-observer-polyfill"):x;'
                '_t("https://unpkg.com/mermaid@11/dist/mermaid.min.js")',
                encoding="utf-8",
            )
            changed = rewrite_site_cdn_urls(site, SITE_URL)
            self.assertEqual(changed, ["assets/javascripts/bundle.abc.min.js"])
            text = js.read_text(encoding="utf-8")
            self.assertNotIn("unpkg.com", text)
            self.assertIn("/project-lifecycle-wiki/assets/javascripts/resize-observer-polyfill.js", text)
            self.assertIn("/project-lifecycle-wiki/assets/javascripts/mermaid-stub.js", text)
            self.assertEqual(check_offline_assets(site, SITE_URL), [])


if __name__ == "__main__":
    unittest.main()
