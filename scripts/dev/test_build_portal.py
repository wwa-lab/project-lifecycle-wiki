"""Unit tests for scripts/build_portal.py (H-07 portal pages, evidence parity, BR-27)."""

from __future__ import annotations

import datetime as dt
import html
import re
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import _frontmatter as fm  # noqa: E402
import _portal_config as pc  # noqa: E402
import _portal_model as pm  # noqa: E402
import build_portal  # noqa: E402


class _EvidenceHTMLParser(HTMLParser):
    """Parse data-ev-metric details counts and data-ev-table rows from generated markdown HTML."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.metric_counts: dict[str, int] = {}
        self.tables: dict[str, list[list[str]]] = {}
        self._cur_metric: str | None = None
        self._in_num = False
        self._num_buf: list[str] = []
        self._cur_table: str | None = None
        self._in_tbody = False
        self._cur_row: list[str] | None = None
        self._in_td = False
        self._td_buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        if tag == "details" and "data-ev-metric" in attr_map:
            self._cur_metric = attr_map["data-ev-metric"]
        elif tag == "span" and self._cur_metric and "portal-ev-num" in (attr_map.get("class") or ""):
            self._in_num = True
            self._num_buf = []
        elif tag == "table" and "data-ev-table" in attr_map:
            self._cur_table = attr_map["data-ev-table"]
            self.tables.setdefault(self._cur_table, [])
        elif tag == "tbody" and self._cur_table:
            self._in_tbody = True
        elif tag == "tr" and self._cur_table and self._in_tbody:
            self._cur_row = []
        elif tag == "td" and self._cur_row is not None:
            self._in_td = True
            self._td_buf = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "span" and self._in_num and self._cur_metric:
            self.metric_counts[self._cur_metric] = int("".join(self._num_buf).strip())
            self._in_num = False
        elif tag == "details" and self._cur_metric:
            self._cur_metric = None
        elif tag == "td" and self._in_td and self._cur_row is not None:
            self._cur_row.append(" ".join("".join(self._td_buf).split()))
            self._in_td = False
        elif tag == "tr" and self._cur_row is not None and self._cur_table:
            if self._cur_row and not (len(self._cur_row) == 1 and self._cur_row[0] in ("None", "无")):
                self.tables[self._cur_table].append(self._cur_row)
            self._cur_row = None
        elif tag == "tbody" and self._cur_table:
            self._in_tbody = False
        elif tag == "table" and self._cur_table:
            self._cur_table = None

    def handle_data(self, data: str) -> None:
        if self._in_num:
            self._num_buf.append(data)
        if self._in_td:
            self._td_buf.append(data)


def _parse_evidence_md(path: Path) -> _EvidenceHTMLParser:
    parser = _EvidenceHTMLParser()
    parser.feed(path.read_text(encoding="utf-8"))
    parser.close()
    return parser


class TestBuildPortalRepo(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.cfg = pc.load_all(REPO_ROOT / "data")
        cls.summary = build_portal.build_portal(wiki_dir=REPO_ROOT / "wiki", data_dir=REPO_ROOT / "data")

    def test_project_card_count_equals_cabinet_count_and_excludes_learn_reuse(self) -> None:
        entries = build_portal.load_wiki_entries(REPO_ROOT / "wiki")
        published = [e for e in entries if pm.is_published(e)]
        for lang, suffix in (("en", ".md"), ("zh", ".zh.md")):
            home_txt = (REPO_ROOT / "wiki" / f"index{suffix}").read_text(encoding="utf-8")
            for proj in self.cfg.projects:
                m = re.search(rf'href="projects/{re.escape(proj.id)}/".*?<b>(\d+)</b>', home_txt, re.DOTALL)
                self.assertIsNotNone(m, msg=f"Missing card count for {proj.id} ({lang})")
                card_count = int(m.group(1))
                proj_txt = (REPO_ROOT / "wiki" / "projects" / f"{proj.id}{suffix}").read_text(encoding="utf-8")
                cabinet_ids = re.findall(r'<span class="portal-id">([^<]+)</span>', proj_txt)
                self.assertEqual(card_count, len(cabinet_ids))
                for doc_id in cabinet_ids:
                    entry = next(e for e in published if e["id"] == doc_id)
                    self.assertIn(entry["type"], pm.PROJECT_ARTIFACT_TYPES)
                    self.assertNotIn(entry["type"], pm.LEARN_TYPES)
                    self.assertNotIn(entry["type"], pm.REUSE_TYPES)

    def test_evidence_counts_match_rows_and_lead_time_partition_exact(self) -> None:
        entries = build_portal.load_wiki_entries(REPO_ROOT / "wiki")
        published = [e for e in entries if pm.is_published(e)]
        win = self.cfg.evidence_window
        expected_win_outcomes = {
            str(e["id"])
            for e in published
            if e.get("type") in pm.PROJECT_ARTIFACT_TYPES
            and (pub := fm.normalize_date(e.get("published"))) is not None
            and win.start <= pub <= win.end
        }

        for lang, suffix in (("en", ".md"), ("zh", ".zh.md")):
            parsed = _parse_evidence_md(REPO_ROOT / "wiki" / "evidence" / f"index{suffix}")
            for metric in ("total", "outcomes", "learn", "reuse"):
                self.assertEqual(
                    parsed.metric_counts[metric],
                    len(parsed.tables[metric]),
                    msg=f"{lang} {metric} count mismatch",
                )
            union_ids = {
                row[0]
                for metric in ("outcomes", "learn", "reuse")
                for row in parsed.tables[metric]
            }
            total_ids = {row[0] for row in parsed.tables["total"]}
            self.assertEqual(total_ids, union_ids)

            # Reuse table: SOP / Skill only (no FLOW-0001 or PR-*)
            reuse_rows = parsed.tables["reused-assets"]
            self.assertGreaterEqual(len(reuse_rows), 1)
            for row in reuse_rows:
                asset_id = row[0].split()[0]
                asset_entry = next(e for e in published if e["id"] == asset_id)
                self.assertIn(asset_entry["type"], pm.REUSE_METRIC_TYPES)
                self.assertGreaterEqual(int(row[1]), 2)

            # Lead time included + excluded = exact partition of in-window project outcomes
            inc_rows = parsed.tables["lead-time-included"]
            exc_rows = parsed.tables["lead-time-excluded"]
            inc_ids = {row[0] for row in inc_rows}
            exc_ids = {row[0] for row in exc_rows}
            self.assertTrue(inc_ids.isdisjoint(exc_ids))
            self.assertEqual(inc_ids | exc_ids, expected_win_outcomes)

            for row in inc_rows:
                rec = dt.date.fromisoformat(row[1])
                pub = dt.date.fromisoformat(row[2])
                days = int(row[3])
                self.assertEqual(days, (pub - rec).days)
                self.assertGreaterEqual(days, 0)

            for row in exc_rows:
                item = next(e for e in published if e["id"] == row[0])
                self.assertTrue(
                    fm.normalize_date(item.get("received")) is None
                    or fm.normalize_date(item.get("published")) is None
                )

            # Table ④ has 5 matching <th> headers and 5 <td> columns with portal-num alignment
            ev_txt = (REPO_ROOT / "wiki" / "evidence" / f"index{suffix}").read_text(encoding="utf-8")
            m_t4 = re.search(
                r'<table class="portal-ev-table" data-ev-table="project-stages">\s*<thead><tr>(.*?)</tr></thead>\s*<tbody>(.*?)</tbody>',
                ev_txt,
                re.DOTALL,
            )
            self.assertIsNotNone(m_t4, msg=f"Missing project-stages table in {lang}")
            th_cells = re.findall(r"<th>(.*?)</th>", m_t4.group(1))
            self.assertEqual(len(th_cells), 5, msg=f"Expected 5 headers in Table 4 ({lang}), got {th_cells}")
            for tr in re.findall(r"<tr>(.*?)</tr>", m_t4.group(2)):
                tds = re.findall(r"<td([^>]*)>(.*?)</td>", tr)
                self.assertEqual(len(tds), 5, msg=f"Expected 5 cells in Table 4 row ({lang}): {tr}")
                for col_idx in (2, 3, 4):
                    self.assertIn('class="portal-num"', tds[col_idx][0])
                self.assertEqual(int(tds[3][1]) + int(tds[4][1]), int(tds[2][1]))

            # All-time labels and dual cycle-time display + indented sub-rows on evidence & homepage
            home_txt = (REPO_ROOT / "wiki" / f"index{suffix}").read_text(encoding="utf-8")
            self.assertIn('portal-ev-det portal-ev-det--sub" data-ev-metric="delivered"', ev_txt)
            self.assertIn('portal-ev-det portal-ev-det--sub" data-ev-metric="tracking"', ev_txt)
            self.assertIn("↳ ", ev_txt)
            if lang == "zh":
                self.assertIn("含首尾", ev_txt)
                self.assertIn("不限区间", ev_txt)
                self.assertIn("不限区间", home_txt)
                self.assertIn('data-ev-median-delivered="4 天"', ev_txt)
                self.assertIn('data-ev-median="7 天"', ev_txt)
                self.assertIn("全口径参考", home_txt)
            else:
                self.assertIn("inclusive", ev_txt.lower())
                self.assertIn("all time", ev_txt.lower())
                self.assertIn("all time", home_txt.lower())
                self.assertIn('data-ev-median-delivered="4 days"', ev_txt)
                self.assertIn('data-ev-median="7 days"', ev_txt)
                self.assertIn("all counted:", home_txt.lower())

    def test_scenarios_have_quickstart_steps_and_reuse_assets_are_actionable(self) -> None:
        for scen in self.cfg.scenarios:
            for suffix, expected_step in ((".md", scen.steps_en[0]), (".zh.md", scen.steps_zh[0])):
                txt = (REPO_ROOT / "wiki" / "scenarios" / f"{scen.id}{suffix}").read_text(encoding="utf-8")
                self.assertIn("portal-steps", txt)
                m_steps = re.search(r'<ol class="portal-steps__list">(.*?)</ol>', txt, re.DOTALL)
                self.assertIsNotNone(m_steps)
                plain_steps = html.unescape(re.sub(r"<[^>]+>", "", m_steps.group(1)))
                self.assertIn(expected_step, plain_steps)
                self.assertIn("<code>bash scripts/build.sh</code>", txt)
                if scen.id == "release":
                    self.assertIn('<a href="../../reuse/SOP-0001/">SOP-0001</a>', txt)
                elif scen.id == "incident":
                    self.assertIn('<a href="../../reuse/SOP-0002/">SOP-0002</a>', txt)
                elif scen.id == "research":
                    self.assertIn('<a href="../../reuse/FLOW-0001/">FLOW-0001</a>', txt)

        for asset_id in ("SOP-0001", "SOP-0002", "FLOW-0001", "SKILL-0001", "SKILL-0002", "SKILL-0003", "PR-0001", "PR-0002", "PR-0003"):
            for suffix in (".md", ".zh.md"):
                content = (REPO_ROOT / "wiki" / "reuse" / f"{asset_id}{suffix}").read_text(encoding="utf-8")
                self.assertGreater(len(content.splitlines()), 18, msg=f"{asset_id}{suffix} should be actionable, not a stub")
                if asset_id.startswith("PR-"):
                    self.assertIn("```text", content, msg=f"{asset_id}{suffix} missing copy-ready prompt block")

        for kn_id in ("KN-0001", "KN-0002", "KN-0003", "KN-0004"):
            for suffix in (".md", ".zh.md"):
                content = (REPO_ROOT / "wiki" / "learn" / f"{kn_id}{suffix}").read_text(encoding="utf-8")
                self.assertGreater(len(content.splitlines()), 18, msg=f"{kn_id}{suffix} should not be a one-line stub")

    def test_idempotent_double_run(self) -> None:
        before = {
            p.relative_to(REPO_ROOT).as_posix(): p.read_text(encoding="utf-8")
            for p in self.summary["written"]
        }
        second = build_portal.build_portal(wiki_dir=REPO_ROOT / "wiki", data_dir=REPO_ROOT / "data")
        after = {
            p.relative_to(REPO_ROOT).as_posix(): p.read_text(encoding="utf-8")
            for p in second["written"]
        }
        self.assertEqual(before, after)


class TestBuildPortalFixtures(unittest.TestCase):
    def test_scenario_draft_and_missing_ref_omitted_empty_state_shown_and_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data_dir = root / "data"
            wiki_dir = root / "wiki"
            data_dir.mkdir()
            (wiki_dir / "reuse").mkdir(parents=True)
            (wiki_dir / "reports").mkdir(parents=True)

            (data_dir / "projects.yaml").write_text(
                """defaults:
  weekly_report_project: beacon-ops
projects:
  - id: beacon-ops
    name_en: Beacon Ops
    name_zh: 灯塔运维
    current_stage: 07-maintenance
    order: 1
""",
                encoding="utf-8",
            )
            (data_dir / "topics.yaml").write_text(
                "topics:\n  - id: ops\n    name_en: Ops\n    name_zh: 运维\n",
                encoding="utf-8",
            )
            (data_dir / "scenarios.yaml").write_text(
                """scenarios:
  - id: incident
    name_en: Incident
    name_zh: 故障
    sop: [SOP-OK]
    skills: [SKILL-DRAFT]
    prompts: [PR-MISSING]
    examples: [RPT-NO-PUB]
""",
                encoding="utf-8",
            )
            (data_dir / "evidence.yaml").write_text(
                "window:\n  start: 2026-11-01\n  end: 2026-11-30\n",
                encoding="utf-8",
            )

            (wiki_dir / "reuse" / "SOP-OK.md").write_text(
                "---\nid: SOP-OK\ntitle: Good SOP\ntype: sop\ndate: 2026-11-10\npublished: 2026-11-10\nstatus: done\ntags: [sop]\n---\n",
                encoding="utf-8",
            )
            (wiki_dir / "reuse" / "SKILL-DRAFT.md").write_text(
                "---\nid: SKILL-DRAFT\ntitle: Draft Skill\ntype: skill\ndate: 2026-11-12\nstatus: open\ntags: [skill, draft]\n---\n",
                encoding="utf-8",
            )
            (wiki_dir / "reports" / "RPT-NO-PUB.md").write_text(
                "---\nid: RPT-NO-PUB\ntitle: Missing Pub Report\nproject: beacon-ops\nstage: 07-maintenance\ntype: report\ndate: 2026-11-15\nstatus: done\ntags: [report]\nlinks: [HUB-ROOT]\n---\n",
                encoding="utf-8",
            )

            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "build_portal.py"),
                    "--wiki",
                    str(wiki_dir),
                    "--data",
                    str(data_dir),
                ],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertIn("SKILL-DRAFT", proc.stdout)
            self.assertIn("PR-MISSING", proc.stdout)
            self.assertIn("RPT-NO-PUB", proc.stdout)

            scen_en = (wiki_dir / "scenarios" / "incident.md").read_text(encoding="utf-8")
            scen_zh = (wiki_dir / "scenarios" / "incident.zh.md").read_text(encoding="utf-8")
            self.assertIn("SOP-OK", scen_en)
            self.assertNotIn("SKILL-DRAFT", scen_en)
            self.assertNotIn("SKILL-DRAFT", scen_zh)
            self.assertNotIn("PR-MISSING", scen_en)
            self.assertIn("None confirmed yet", scen_en)
            self.assertIn("暂无已确认", scen_zh)


if __name__ == "__main__":
    unittest.main()
