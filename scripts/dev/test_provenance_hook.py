"""Tests for mkdocs_hooks Human+Agent provenance bar and bidirectional asset links."""

from __future__ import annotations

import os
import posixpath
import re
import sys
import unittest
from html.parser import HTMLParser
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import mkdocs_hooks  # noqa: E402


class _CollabBarParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.bars: list[dict[str, object]] = []
        self._bar_depth = 0
        self._text: list[str] = []
        self._hrefs: list[str] = []
        self._current_id = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str | None, str | None]]) -> None:
        attr_map = {k: (v or "") for k, v in attrs if k}
        if tag == "div" and "data-kb-provenance" in attr_map:
            self._bar_depth = 1
            self._current_id = attr_map["data-kb-provenance"]
            self._text = []
            self._hrefs = []
            return
        if self._bar_depth > 0:
            if tag == "div":
                self._bar_depth += 1
            if tag == "a" and "href" in attr_map:
                self._hrefs.append(attr_map["href"])

    def handle_endtag(self, tag: str) -> None:
        if self._bar_depth > 0 and tag == "div":
            self._bar_depth -= 1
            if self._bar_depth == 0:
                self.bars.append(
                    {
                        "id": self._current_id,
                        "text": " ".join("".join(self._text).split()),
                        "hrefs": list(self._hrefs),
                    }
                )

    def handle_data(self, data: str) -> None:
        if self._bar_depth > 0:
            self._text.append(data)


def _resolve_site_target(site_dir: Path, html_path: Path, href: str) -> Path:
    rel_dir = html_path.parent.relative_to(site_dir).as_posix()
    joined = posixpath.normpath(posixpath.join(rel_dir, href))
    target = site_dir / joined
    if target.is_dir():
        return target / "index.html"
    return target


class TestProvenanceHook(unittest.TestCase):
    def test_unit_escaping_and_injection_helper(self) -> None:
        md = "---\nid: X\n---\n\n# Heading 1\n\nBody paragraph.\n"
        out = mkdocs_hooks._inject_after_h1(md, '<div class="kb-collab-bar">bar</div>')
        self.assertIn("# Heading 1\n\n<div class=\"kb-collab-bar\">bar</div>\n\nBody paragraph.", out)

        escaped = mkdocs_hooks._clean_html('Tom & <script>alert(1)</script> "quote"')
        self.assertIn("&amp;", escaped)
        self.assertNotIn("&amp;amp;", escaped)
        self.assertNotIn("<script>", escaped)

    def test_built_en_and_zh_pages_render_provenance_and_bidirectional_links(self) -> None:
        site_dir = REPO_ROOT / "site"
        if not site_dir.is_dir():
            self.skipTest("site/ directory not present; run build.sh first")

        draft_ids = ("FF-2026-0006", "FF-2026-0007", "RB-0005", "DSC-0003", "KN-0005", "SKILL-0004", "PR-0004")

        # Forward: TSK-0021 uses SKILL-0001 & belongs to harbor-ledger
        for lang_prefix, expect_word, manual_word, reject_manual_word in (
            ("", "AI-assisted draft · Human reviewed", "Human authored · Reviewed", "AI-assisted"),
            ("zh/", "AI 辅助起草 · 人工审核确认", "人工编撰 · 审核已确认", "AI 辅助起草"),
        ):
            tsk_html = site_dir / f"{lang_prefix}projects/harbor-ledger/TSK-0021/index.html"
            self.assertTrue(tsk_html.is_file(), msg=f"Missing {tsk_html}")
            parser = _CollabBarParser()
            parser.feed(tsk_html.read_text(encoding="utf-8"))
            self.assertEqual(len(parser.bars), 1, msg=f"Expected 1 provenance bar in {tsk_html}")
            bar = parser.bars[0]
            self.assertEqual(bar["id"], "TSK-0021")
            self.assertIn(expect_word, str(bar["text"]))
            self.assertIn("SKILL-0001", str(bar["text"]))
            hrefs = [str(h) for h in bar["hrefs"]]  # type: ignore[union-attr]
            resolved_targets = [_resolve_site_target(site_dir, tsk_html, h) for h in hrefs]
            expected_proj = site_dir / f"{lang_prefix}projects/harbor-ledger/index.html"
            expected_skill = site_dir / f"{lang_prefix}reuse/SKILL-0001/index.html"
            self.assertIn(expected_skill, resolved_targets, msg=f"Missing SKILL-0001 target in {resolved_targets}")
            self.assertIn(expected_proj, resolved_targets, msg=f"Missing harbor-ledger target in {resolved_targets}")
            for resolved in resolved_targets:
                self.assertTrue(resolved.is_file(), msg=f"Broken provenance link -> {resolved}")

            # Reverse: SKILL-0001 shows Used by including TSK-0021 (and must NOT mention drafts)
            sk_html = site_dir / f"{lang_prefix}reuse/SKILL-0001/index.html"
            self.assertTrue(sk_html.is_file(), msg=f"Missing {sk_html}")
            sk_parser = _CollabBarParser()
            sk_parser.feed(sk_html.read_text(encoding="utf-8"))
            self.assertEqual(len(sk_parser.bars), 1)
            sk_bar = sk_parser.bars[0]
            self.assertIn("TSK-0021", str(sk_bar["text"]))
            for d_id in draft_ids:
                self.assertNotIn(d_id, str(sk_bar["text"]))
            for h in sk_bar["hrefs"]:  # type: ignore[union-attr]
                resolved = _resolve_site_target(site_dir, sk_html, str(h))
                self.assertTrue(resolved.is_file(), msg=f"Broken reverse provenance link {h} -> {resolved}")

            # Missing received shows explicit clear wording on FF-2026-0001, and manual-only badge
            ff1_html = site_dir / f"{lang_prefix}07-maintenance/ff/FF-2026-0001/index.html"
            self.assertTrue(ff1_html.is_file())
            ff1_parser = _CollabBarParser()
            ff1_parser.feed(ff1_html.read_text(encoding="utf-8"))
            self.assertEqual(len(ff1_parser.bars), 1)
            ff1_text = str(ff1_parser.bars[0]["text"])
            expected_missing = "未记录 received 日期" if lang_prefix == "zh/" else "received not recorded"
            self.assertIn(expected_missing, ff1_text)
            self.assertIn(manual_word, ff1_text)
            self.assertNotIn(reject_manual_word, ff1_text)

            # Manual source_format WITH uses (FF-2026-0003) shows AI-assisted badge
            ff3_html = site_dir / f"{lang_prefix}07-maintenance/ff/FF-2026-0003/index.html"
            self.assertTrue(ff3_html.is_file())
            ff3_parser = _CollabBarParser()
            ff3_parser.feed(ff3_html.read_text(encoding="utf-8"))
            self.assertEqual(len(ff3_parser.bars), 1)
            self.assertIn(expect_word, str(ff3_parser.bars[0]["text"]))

            # Archived raw source path shown on FF-2026-0005 in <code>, never as hyperlink
            ff5_html = site_dir / f"{lang_prefix}07-maintenance/ff/FF-2026-0005/index.html"
            self.assertTrue(ff5_html.is_file())
            ff5_parser = _CollabBarParser()
            ff5_parser.feed(ff5_html.read_text(encoding="utf-8"))
            self.assertEqual(len(ff5_parser.bars), 1)
            ff5_text = str(ff5_parser.bars[0]["text"])
            self.assertIn("raw/2026-11-18-ff-opg-timeout-recurrence.eml", ff5_text)


if __name__ == "__main__":
    unittest.main()
