"""Tests for cross-project SDLC stage index views, cross-project delivery overview, and converged nav."""

from __future__ import annotations

import unittest
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent.parent


class TestCrossProjectViews(unittest.TestCase):
    def test_stage_indexes_01_to_06_remove_placeholder_copy_and_aggregate_projects(self) -> None:
        stale_phrases = ("v1 占位", "Stage Placeholder", "优先跑通", "reserved for")
        for stage_dir in (
            "01-estimation",
            "02-discovery",
            "03-build",
            "04-testing",
            "05-deployment",
            "06-implementation",
        ):
            for suffix in (".md", ".zh.md"):
                txt = (REPO_ROOT / "wiki" / stage_dir / f"index{suffix}").read_text(encoding="utf-8")
                for bad in stale_phrases:
                    self.assertNotIn(bad, txt, msg=f"Stale placeholder {bad!r} found in {stage_dir}/index{suffix}")

        # 03-build should list harbor-ledger as active project and include SYS-HLG & TSK-0021
        en_03 = (REPO_ROOT / "wiki" / "03-build" / "index.md").read_text(encoding="utf-8")
        zh_03 = (REPO_ROOT / "wiki" / "03-build" / "index.zh.md").read_text(encoding="utf-8")
        self.assertIn("Harbor Ledger Migration", en_03)
        self.assertIn("港湾账本迁移", zh_03)
        self.assertIn("SYS-HLG", en_03)
        self.assertIn("TSK-0021", en_03)
        self.assertIn("账本 API 服务", zh_03)

        # 02-discovery should list DSC-0001 and DSC-0002, and exclude draft DSC-0003
        en_02 = (REPO_ROOT / "wiki" / "02-discovery" / "index.md").read_text(encoding="utf-8")
        self.assertIn("DSC-0001", en_02)
        self.assertIn("DSC-0002", en_02)
        self.assertNotIn("DSC-0003", en_02)

    def test_07_maintenance_and_project_overview_aggregate_both_projects(self) -> None:
        for suffix in (".md", ".zh.md"):
            maint = (REPO_ROOT / "wiki" / "07-maintenance" / f"index{suffix}").read_text(encoding="utf-8")
            self.assertIn("SYS-OPG", maint)
            self.assertIn("SYS-HLG", maint)
            self.assertNotIn("Primary active workspace in v1", maint)
            self.assertNotIn("v1 优先跑通", maint)

            proj = (REPO_ROOT / "wiki" / "projects" / f"index{suffix}").read_text(encoding="utf-8")
            self.assertIn("MS-01", proj)
            self.assertIn("MS-0101", proj)
            self.assertIn("TSK-001", proj)
            self.assertIn("TSK-0021", proj)

    def test_mkdocs_nav_converged_with_cross_project_items(self) -> None:
        mk_txt = (REPO_ROOT / "mkdocs.yml").read_text(encoding="utf-8")
        mk_data = yaml.safe_load(mk_txt)
        self.assertIn("Cross-Project Stages", mk_txt)
        self.assertIn("跨项目阶段视图", mk_txt)
        self.assertIn("SYS-HLG", mk_txt)
        self.assertIn("MS-0101", mk_txt)
        self.assertIn("TSK-0021", mk_txt)
        self.assertIsNotNone(mk_data)

    def test_project_pages_cross_link_stage_and_delivery_views(self) -> None:
        for proj_id in ("beacon-ops", "harbor-ledger"):
            for suffix in (".md", ".zh.md"):
                txt = (REPO_ROOT / "wiki" / "projects" / f"{proj_id}{suffix}").read_text(encoding="utf-8")
                self.assertIn('class="portal-gh__cross"', txt)
                self.assertIn("../01-estimation/", txt)
                self.assertIn("../07-maintenance/", txt)
                self.assertIn('portal-gh__cross" href="../"', txt)


if __name__ == "__main__":
    unittest.main()
