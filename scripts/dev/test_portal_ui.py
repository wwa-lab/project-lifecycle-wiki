"""Tests for site rename, bilingual title fallback, card RAG/risk line, responsive subnav, and UI consistency."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent.parent


class TestPortalUIEnhancements(unittest.TestCase):
    def test_site_renamed_consistently_en_and_zh(self) -> None:
        mk_cfg = yaml.safe_load((REPO_ROOT / "mkdocs.yml").read_text(encoding="utf-8"))
        self.assertEqual(mk_cfg["site_name"], "Project Lifecycle Wiki (FAKE DATA POC)")
        i18n_cfg = next(p["i18n"] for p in mk_cfg["plugins"] if isinstance(p, dict) and "i18n" in p)
        zh_cfg = next(lang for lang in i18n_cfg["languages"] if lang.get("locale") == "zh")
        self.assertEqual(zh_cfg["site_name"], "项目生命周期协作知识库（虚构数据 POC）")

        en_idx = (REPO_ROOT / "wiki" / "index.md").read_text(encoding="utf-8")
        zh_idx = (REPO_ROOT / "wiki" / "index.zh.md").read_text(encoding="utf-8")
        self.assertIn("Project Lifecycle Wiki", en_idx)
        self.assertIn("项目生命周期协作知识库", zh_idx)
        self.assertNotIn("Prod-Support", en_idx)
        self.assertNotIn("生产运维与项目知识库", zh_idx)

    def test_bilingual_title_fallbacks_in_project_and_evidence_pages(self) -> None:
        zh_beacon = (REPO_ROOT / "wiki" / "projects" / "beacon-ops.zh.md").read_text(encoding="utf-8")
        self.assertIn("ACL 账单导出延迟", zh_beacon)
        self.assertIn("OPG 连接池扩容", zh_beacon)
        self.assertIn("2026-11-27 周报", zh_beacon)

        en_evidence = (REPO_ROOT / "wiki" / "evidence" / "index.md").read_text(encoding="utf-8")
        self.assertIn("Weekly Report 2026-11-27", en_evidence)
        self.assertNotIn("项目周报", en_evidence)

        zh_evidence = (REPO_ROOT / "wiki" / "evidence" / "index.zh.md").read_text(encoding="utf-8")
        self.assertIn("2026-11-27 周报", zh_evidence)

    def test_homepage_project_cards_display_rag_risk_counts_without_breaking_b_count(self) -> None:
        en_home = (REPO_ROOT / "wiki" / "index.md").read_text(encoding="utf-8")
        zh_home = (REPO_ROOT / "wiki" / "index.zh.md").read_text(encoding="utf-8")

        m_beacon_en = re.search(r'<a class="portal-pcard" href="projects/beacon-ops/">(.*?)</a>', en_home, re.DOTALL)
        self.assertIsNotNone(m_beacon_en)
        self.assertIn("portal-pcard__risk", m_beacon_en.group(1))
        self.assertIn("Red 1 milestone", m_beacon_en.group(1))
        self.assertIn("Amber 1 milestone", m_beacon_en.group(1))

        m_harbor_en = re.search(r'<a class="portal-pcard" href="projects/harbor-ledger/">(.*?)</a>', en_home, re.DOTALL)
        self.assertIsNotNone(m_harbor_en)
        self.assertIn("All green (0 at-risk)", m_harbor_en.group(1))

        m_beacon_zh = re.search(r'<a class="portal-pcard" href="projects/beacon-ops/">(.*?)</a>', zh_home, re.DOTALL)
        self.assertIsNotNone(m_beacon_zh)
        self.assertIn("红灯 1 里程碑", m_beacon_zh.group(1))
        self.assertIn("黄灯 1 里程碑", m_beacon_zh.group(1))

    def test_portal_pages_have_subnav_and_compact_empty_stages_and_status_badges(self) -> None:
        for rel in (
            "index.html",
            "zh/index.html",
            "projects/beacon-ops/index.html",
            "zh/projects/beacon-ops/index.html",
            "learn/index.html",
            "reuse/index.html",
            "scenarios/index.html",
            "evidence/index.html",
        ):
            html_txt = (REPO_ROOT / "site" / rel).read_text(encoding="utf-8")
            self.assertIn('class="portal-subnav"', html_txt, msg=f"Missing .portal-subnav in {rel}")

        beacon_proj = (REPO_ROOT / "wiki" / "projects" / "beacon-ops.md").read_text(encoding="utf-8")
        self.assertIn("portal-group--empty", beacon_proj)
        self.assertIn("portal-st--at-risk", beacon_proj)
        self.assertIn("No confirmed artifacts yet", beacon_proj)
        self.assertIn('class="portal-risk-jump" href="#project-level"', beacon_proj)

        css_txt = (REPO_ROOT / "wiki" / "assets" / "stylesheets" / "extra.css").read_text(encoding="utf-8")
        self.assertIn("--kb-radius-pill: 999px;", css_txt)
        m_pcard = re.search(r"\.md-typeset \.portal-pcard\s*\{([^}]*)\}", css_txt)
        self.assertIsNotNone(m_pcard)
        self.assertIn("display: flex;", m_pcard.group(1))
        self.assertIn("flex-direction: column;", m_pcard.group(1))
        m_foot = re.search(r"\.md-typeset \.portal-pcard__foot\s*\{([^}]*)\}", css_txt)
        self.assertIsNotNone(m_foot)
        self.assertIn("margin-top: auto;", m_foot.group(1))


if __name__ == "__main__":
    unittest.main()
