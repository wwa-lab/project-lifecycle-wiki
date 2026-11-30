"""Unit and repository-level verification tests for build-time draft exclusion and nav syncing (H-09)."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import _frontmatter  # noqa: E402
import _portal_config  # noqa: E402
import _portal_model  # noqa: E402
import build_mi  # noqa: E402
import build_portal  # noqa: E402
import mkdocs_hooks  # noqa: E402
import sync_nav  # noqa: E402

DRAFT_IDS = (
    "FF-2026-0006",
    "FF-2026-0007",
    "RB-0005",
    "DSC-0003",
    "KN-0005",
    "SKILL-0004",
    "PR-0004",
)


def _write_md(path: Path, frontmatter: str, body: str = "# Body\n") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\n{frontmatter.strip()}\n---\n\n{body}", encoding="utf-8")


class _MockFiles(list):
    """Minimal list-backed collection supporting MkDocs Files.remove()."""


class NavAndGateTests(unittest.TestCase):
    def test_shared_is_published_identity(self) -> None:
        self.assertIs(mkdocs_hooks.is_published, _portal_model.is_published)
        self.assertIs(sync_nav.is_published, _portal_model.is_published)
        self.assertIs(build_portal.is_published, _portal_model.is_published)
        self.assertIs(build_mi.is_published, _portal_model.is_published)

    def test_on_files_runs_before_i18n(self) -> None:
        # mkdocs-static-i18n uses event_priority(-100); hook must run strictly earlier.
        prio = getattr(mkdocs_hooks.on_files, "priority", 0)
        self.assertGreater(prio, -100)

    def test_on_files_excludes_draft_pairs_and_keeps_published_and_mi(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            files_specs = [
                # Confirmed EN+ZH pair -> kept
                (
                    "projects/p1/CONF-1.md",
                    "id: CONF-1\ntitle: Confirmed\nproject: beacon-ops\nstage: 03-build\n"
                    "type: report\nsystem: n/a\ndate: 2026-11-20\npublished: 2026-11-20\n"
                    "status: done\ntags: [report]\nlinks: [HUB-ROOT]",
                ),
                (
                    "projects/p1/CONF-1.zh.md",
                    "id: CONF-1\ntitle: 已确认\nproject: beacon-ops\nstage: 03-build\n"
                    "type: report\nsystem: n/a\ndate: 2026-11-20\npublished: 2026-11-20\n"
                    "status: done\ntags: [report]\nlinks: [HUB-ROOT]",
                ),
                # draft: true pair -> both removed
                (
                    "projects/p1/DRF-1.md",
                    "id: DRF-1\ntitle: Draft flag\nproject: beacon-ops\nstage: 03-build\n"
                    "type: report\nsystem: n/a\ndate: 2026-11-20\ndraft: true\n"
                    "status: done\ntags: [report]\nlinks: [HUB-ROOT]",
                ),
                (
                    "projects/p1/DRF-1.zh.md",
                    "id: DRF-1\ntitle: 草稿标志\nproject: beacon-ops\nstage: 03-build\n"
                    "type: report\nsystem: n/a\ndate: 2026-11-20\n"
                    "status: done\ntags: [report]\nlinks: [HUB-ROOT]",
                ),
                # status: open pair -> both removed
                (
                    "07-maintenance/ff/DRF-2.md",
                    "id: DRF-2\ntitle: Open FF\nstage: 07-maintenance\ntype: ff\nsystem: OPG\n"
                    "date: 2026-11-20\nstatus: open\ntags: [ff]\nlinks: [SYS-OPG]\n"
                    "severity: P3\nroot_cause: TBD\ntime_to_resolve: 0\nrecurrence: 1",
                ),
                (
                    "07-maintenance/ff/DRF-2.zh.md",
                    "id: DRF-2\ntitle: 未闭环 FF\nstage: 07-maintenance\ntype: ff\nsystem: OPG\n"
                    "date: 2026-11-20\nstatus: closed\ntags: [ff]\nlinks: [SYS-OPG]\n"
                    "severity: P3\nroot_cause: TBD\ntime_to_resolve: 1\nrecurrence: 1",
                ),
                # tags: [wip] on canonical only; translation omits wip -> both removed via canonical check
                (
                    "learn/DRF-3.md",
                    "id: DRF-3\ntitle: WIP learn\nstage: project\ntype: study\nsystem: n/a\n"
                    "date: 2026-11-20\nstatus: in-progress\ntags: [wip]\nlinks: [HUB-ROOT]",
                ),
                (
                    "learn/DRF-3.zh.md",
                    "id: DRF-3\ntitle: 進行中\nstage: project\ntype: study\nsystem: n/a\n"
                    "date: 2026-11-20\nstatus: done\ntags: [learn]\nlinks: [HUB-ROOT]",
                ),
                # MI page (not excluded by on_files)
                ("mi/index.md", "id: MI\ntitle: MI\nstatus: done"),
            ]

            mock_files = _MockFiles()
            for rel, fm in files_specs:
                abs_path = root / rel
                _write_md(abs_path, fm)
                mock_files.append(SimpleNamespace(src_uri=rel, abs_src_path=str(abs_path)))

            kept = mkdocs_hooks.on_files(mock_files, config={})
            kept_uris = sorted(f.src_uri for f in kept)
            self.assertEqual(
                kept_uris,
                ["mi/index.md", "projects/p1/CONF-1.md", "projects/p1/CONF-1.zh.md"],
            )

    def test_repo_nav_lists_and_mi_have_zero_draft_ids(self) -> None:
        targets = [
            REPO_ROOT / "mkdocs.yml",
            REPO_ROOT / "wiki" / "07-maintenance" / "index.md",
            REPO_ROOT / "wiki" / "07-maintenance" / "index.zh.md",
            REPO_ROOT / "wiki" / "mi" / "index.md",
            REPO_ROOT / "wiki" / "mi" / "index.zh.md",
        ]
        for path in targets:
            text = path.read_text(encoding="utf-8")
            for draft_id in DRAFT_IDS:
                self.assertNotIn(
                    draft_id,
                    text,
                    f"Draft ID {draft_id} leaked into {path.relative_to(REPO_ROOT)}",
                )

    def test_en_and_zh_nav_contain_all_public_portal_pages(self) -> None:
        mk_data = yaml.safe_load((REPO_ROOT / "mkdocs.yml").read_text(encoding="utf-8"))
        cfg = _portal_config.load_all(REPO_ROOT / "data")

        expected_urls = {
            "index.md",
            "learn/index.md",
            "reuse/index.md",
            "scenarios/index.md",
            "evidence/index.md",
            "learn/KN-0001.md",
            "learn/KN-0002.md",
            "learn/KN-0003.md",
            "learn/KN-0004.md",
            "reuse/FLOW-0001.md",
            "reuse/PR-0001.md",
            "reuse/PR-0002.md",
            "reuse/PR-0003.md",
            "reuse/SKILL-0001.md",
            "reuse/SKILL-0002.md",
            "reuse/SKILL-0003.md",
            "reuse/SOP-0001.md",
            "reuse/SOP-0002.md",
            "projects/harbor-ledger/EST-0001.md",
            "projects/harbor-ledger/DSC-0001.md",
            "projects/harbor-ledger/DSC-0002.md",
            *(f"projects/{p.id}.md" for p in cfg.projects),
            *(f"scenarios/{s.id}.md" for s in cfg.scenarios),
        }

        def _collect_urls(nav_tree: list) -> set[str]:
            urls: set[str] = set()
            for item in nav_tree:
                if isinstance(item, dict):
                    for v in item.values():
                        if isinstance(v, str):
                            urls.add(v)
                        elif isinstance(v, list):
                            urls.update(_collect_urls(v))
                elif isinstance(item, str):
                    urls.add(item)
            return urls

        en_nav = mk_data["nav"]
        en_top_keys = [next(iter(d.keys())) for d in en_nav if isinstance(d, dict)]
        self.assertEqual(
            en_top_keys,
            ["Projects", "Learning & knowledge", "Reusable assets", "Scenarios", "Evidence", "Process log"],
        )
        en_urls = _collect_urls(en_nav)
        self.assertTrue(expected_urls.issubset(en_urls), f"Missing EN nav URLs: {expected_urls - en_urls}")

        i18n_cfg = next(p["i18n"] for p in mk_data["plugins"] if isinstance(p, dict) and "i18n" in p)
        zh_lang = next(l for l in i18n_cfg["languages"] if l.get("locale") == "zh")
        zh_nav = zh_lang["nav"]
        zh_top_keys = [next(iter(d.keys())) for d in zh_nav if isinstance(d, dict)]
        self.assertEqual(
            zh_top_keys,
            ["项目", "学习与知识", "可复用资产", "场景", "管理层证据", "过程记录"],
        )
        zh_urls = _collect_urls(zh_nav)
        self.assertTrue(expected_urls.issubset(zh_urls), f"Missing ZH nav URLs: {expected_urls - zh_urls}")


if __name__ == "__main__":
    unittest.main()
