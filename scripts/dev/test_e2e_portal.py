"""End-to-end fixture build tests running bash scripts/build.sh on temp repo copies (H-10)."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent.parent

REPO_DRAFTS = (
    "FF-2026-0006",
    "FF-2026-0007",
    "RB-0005",
    "DSC-0003",
    "KN-0005",
    "SKILL-0004",
    "PR-0004",
)


def _create_temp_repo(tmpdir: str) -> Path:
    """Copy tracked repo structure into an isolated temp workspace with symlinked .venv."""
    tmp_repo = Path(tmpdir) / "repo"
    tmp_repo.mkdir(parents=True, exist_ok=True)
    shutil.copy2(REPO_ROOT / "mkdocs.yml", tmp_repo / "mkdocs.yml")
    for folder in ("data", "scripts", "wiki", "raw"):
        shutil.copytree(REPO_ROOT / folder, tmp_repo / folder)
    (tmp_repo / "inbox").mkdir(exist_ok=True)
    (tmp_repo / ".venv").symlink_to(REPO_ROOT / ".venv")
    return tmp_repo


def _run_build(tmp_repo: Path) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, NO_MKDOCS_2_WARNING="1")
    return subprocess.run(
        ["bash", "scripts/build.sh"],
        cwd=tmp_repo,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def _extract_portal_page(html_path: Path) -> str:
    text = html_path.read_text(encoding="utf-8")
    m = re.search(r'<div class="portal-page">.*?</div>\s*</article>', text, re.DOTALL)
    assert m is not None, f"Could not find .portal-page in {html_path}"
    return m.group(0)


def _extract_project_card(home_html: Path, project_id: str) -> str:
    text = home_html.read_text(encoding="utf-8")
    pattern = re.compile(
        r'<a class="portal-pcard" href="projects/' + re.escape(project_id) + r'/">.*?</a>',
        re.DOTALL,
    )
    m = pattern.search(text)
    assert m is not None, f"Could not find project card {project_id!r} in {home_html}"
    return m.group(0)


def _extract_evidence_project_row(evidence_html: Path, project_id: str) -> str:
    text = evidence_html.read_text(encoding="utf-8")
    m_tbl = re.search(
        r'<table class="portal-ev-table" data-ev-table="project-stages">.*?</table>',
        text,
        re.DOTALL,
    )
    assert m_tbl is not None, f"Could not find project-stages table in {evidence_html}"
    m_row = re.search(
        r'<tr><td><a href="[^"]*projects/' + re.escape(project_id) + r'/">.*?</tr>',
        m_tbl.group(0),
        re.DOTALL,
    )
    assert m_row is not None, f"Could not find project row {project_id!r} in {evidence_html}"
    return m_row.group(0)


def _scan_site_for_ids(site_dir: Path, forbidden_ids: tuple[str, ...]) -> list[tuple[str, str]]:
    hits: list[tuple[str, str]] = []
    pattern = re.compile("|".join(re.escape(fid) for fid in forbidden_ids))
    for path in sorted(site_dir.rglob("*")):
        if not path.is_file():
            continue
        raw = path.read_bytes()
        text = raw.decode("utf-8", errors="ignore")
        for m in pattern.finditer(text):
            hits.append((path.relative_to(site_dir).as_posix(), m.group(0)))
    return hits


class TestPortalEndToEndFixtures(unittest.TestCase):
    def test_new_weekly_bundles_build_for_both_projects(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _create_temp_repo(tmp)
            for project in ("beacon-ops", "harbor-ledger"):
                subprocess.run([sys.executable, "scripts/weekly_report.py", "--project", project,
                                "--week-ending", "2026-12-04"], cwd=repo, check=True)
            result = _run_build(repo)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            for project in ("beacon-ops", "harbor-ledger"):
                stem = f"weekly-{project}-2026-12-04"
                for prefix in ("", "zh"):
                    legacy_dir = repo / "site" / prefix / "project" / "reports"
                    if legacy_dir.exists():
                        leaked = [
                            item.name
                            for item in legacy_dir.iterdir()
                            if item.name == stem or stem in item.name
                        ]
                        self.assertEqual(
                            leaked,
                            [],
                            msg=f"New report {stem} leaked into {legacy_dir}",
                        )
                    index = repo / "site" / prefix / "projects" / project / "reports" / stem / "index.html"
                    self.assertTrue(index.is_file(), f"Missing built report page: {index}")
                    html_txt = index.read_text(encoding="utf-8")
                    for ext in (".email.txt", ".html"):
                        m = re.search(rf'href="([^"]*{re.escape(stem + ext)})"', html_txt)
                        self.assertIsNotNone(m, msg=f"Missing link to {stem}{ext} in {index}")
                        target = (index.parent / m.group(1)).resolve()
                        self.assertTrue(
                            target.is_file(),
                            msg=f"Broken attachment link {m.group(1)} -> {target} from {index}",
                        )

    def test_ac16_current_stage_change_isolated_to_project_x(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_repo = _create_temp_repo(tmpdir)
            res0 = _run_build(tmp_repo)
            self.assertEqual(res0.returncode, 0, f"Baseline build failed:\n{res0.stdout}\n{res0.stderr}")

            site = tmp_repo / "site"
            beacon_before = {
                "home_en": _extract_project_card(site / "index.html", "beacon-ops"),
                "home_zh": _extract_project_card(site / "zh" / "index.html", "beacon-ops"),
                "proj_en": _extract_portal_page(site / "projects" / "beacon-ops" / "index.html"),
                "proj_zh": _extract_portal_page(site / "zh" / "projects" / "beacon-ops" / "index.html"),
                "ev_en": _extract_evidence_project_row(site / "evidence" / "index.html", "beacon-ops"),
                "ev_zh": _extract_evidence_project_row(site / "zh" / "evidence" / "index.html", "beacon-ops"),
            }

            proj_yaml = tmp_repo / "data" / "projects.yaml"
            cfg = yaml.safe_load(proj_yaml.read_text(encoding="utf-8"))
            for p in cfg["projects"]:
                if p["id"] == "harbor-ledger":
                    self.assertEqual(p["current_stage"], "03-build")
                    p["current_stage"] = "04-testing"
            proj_yaml.write_text(yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False), encoding="utf-8")

            res1 = _run_build(tmp_repo)
            self.assertEqual(res1.returncode, 0, f"Updated build failed:\n{res1.stdout}\n{res1.stderr}")

            # Project X (harbor-ledger) updated in both EN & ZH across card, project page, and evidence
            for lang, stage_label, empty_msg in (
                ("en", "04 Testing", "No confirmed artifacts yet"),
                ("zh", "04 测试", "暂无已确认产出"),
            ):
                base = site if lang == "en" else site / "zh"
                hl_card = _extract_project_card(base / "index.html", "harbor-ledger")
                self.assertIn(stage_label, hl_card)
                self.assertRegex(
                    hl_card,
                    r'class="is-cur"\s+aria-current="step"\s+title="' + re.escape(stage_label) + r'"',
                )
                self.assertNotIn("03 Build" if lang == "en" else "03 建设", hl_card.split("Current stage")[0] if "Current stage" in hl_card else hl_card.split('class="portal-chip-cur"')[1].split("</span>")[0])

                hl_page = _extract_portal_page(base / "projects" / "harbor-ledger" / "index.html")
                self.assertIn(f"<b>{stage_label}</b>", hl_page)
                self.assertRegex(
                    hl_page,
                    r'class="portal-rail__step is-cur"\s+aria-current="step"\s+title="' + re.escape(stage_label) + r'"',
                )
                self.assertNotIn(
                    f'aria-current="step" title="{"03 Build" if lang == "en" else "03 建设"}"',
                    hl_page,
                )
                first_group = re.search(r'<section class="portal-group[^"]*">.*?</section>', hl_page, re.DOTALL)
                self.assertIsNotNone(first_group)
                self.assertIn(f'<h2 class="portal-gh">{stage_label}', first_group.group(0))
                self.assertIn(empty_msg, first_group.group(0))

                ev_row = _extract_evidence_project_row(base / "evidence" / "index.html", "harbor-ledger")
                self.assertIn(stage_label, ev_row)
                self.assertNotIn("03 Build" if lang == "en" else "03 建设", ev_row)

            # Project Y (beacon-ops) must remain verbatim identical everywhere
            beacon_after = {
                "home_en": _extract_project_card(site / "index.html", "beacon-ops"),
                "home_zh": _extract_project_card(site / "zh" / "index.html", "beacon-ops"),
                "proj_en": _extract_portal_page(site / "projects" / "beacon-ops" / "index.html"),
                "proj_zh": _extract_portal_page(site / "zh" / "projects" / "beacon-ops" / "index.html"),
                "ev_en": _extract_evidence_project_row(site / "evidence" / "index.html", "beacon-ops"),
                "ev_zh": _extract_evidence_project_row(site / "zh" / "evidence" / "index.html", "beacon-ops"),
            }
            for key in beacon_before:
                self.assertEqual(beacon_before[key], beacon_after[key], f"AC-16 isolation broken for beacon-ops {key}")

    def test_q1_negative_missing_and_unconfigured_project_fail_build(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_repo = _create_temp_repo(tmpdir)
            bad_path = tmp_repo / "wiki" / "projects" / "harbor-ledger" / "RPT-MISS-0001.md"

            # Case 1: confirmed project artifact missing 'project'
            bad_path.write_text(
                "---\n"
                "id: RPT-MISS-0001\n"
                "title: Missing project field\n"
                "stage: 03-build\n"
                "type: report\n"
                "system: n/a\n"
                "date: 2026-11-20\n"
                "published: 2026-11-20\n"
                "status: done\n"
                "tags: [report]\n"
                "links: [HUB-ROOT]\n"
                "---\n\n# RPT-MISS-0001\n",
                encoding="utf-8",
            )
            res_missing = _run_build(tmp_repo)
            self.assertNotEqual(res_missing.returncode, 0, "Expected non-zero exit when project is missing")
            self.assertIn("RPT-MISS-0001", res_missing.stdout + res_missing.stderr)
            self.assertFalse((tmp_repo / "site").exists(), "site/ should not be generated on failed build")

            # Case 2: confirmed project artifact pointing to unconfigured project 'atlas-x'
            bad_path.unlink()
            bad_x = tmp_repo / "wiki" / "projects" / "harbor-ledger" / "RPT-X-0001.md"
            bad_x.write_text(
                "---\n"
                "id: RPT-X-0001\n"
                "title: Unconfigured project field\n"
                "project: atlas-x\n"
                "stage: 03-build\n"
                "type: report\n"
                "system: n/a\n"
                "date: 2026-11-20\n"
                "published: 2026-11-20\n"
                "status: done\n"
                "tags: [report]\n"
                "links: [HUB-ROOT]\n"
                "---\n\n# RPT-X-0001\n",
                encoding="utf-8",
            )
            res_x = _run_build(tmp_repo)
            self.assertNotEqual(res_x.returncode, 0, "Expected non-zero exit when project is unconfigured")
            self.assertIn("RPT-X-0001", res_x.stdout + res_x.stderr)
            self.assertFalse((tmp_repo / "site").exists(), "site/ should not be generated on failed build")

    def test_qi_negative_and_positive_control(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_repo = _create_temp_repo(tmpdir)
            qi_path = tmp_repo / "wiki" / "projects" / "harbor-ledger" / "RPT-QI-E2E.md"

            def _write_qi(received: str, published: str) -> None:
                qi_path.write_text(
                    "---\n"
                    "id: RPT-QI-E2E\n"
                    "title: Q-I lead time test\n"
                    "project: harbor-ledger\n"
                    "stage: 03-build\n"
                    "type: report\n"
                    "system: n/a\n"
                    f"date: {published}\n"
                    f"received: {received}\n"
                    f"published: {published}\n"
                    "status: done\n"
                    "tags: [report]\n"
                    "links: [HUB-ROOT]\n"
                    "---\n\n# RPT-QI-E2E\n",
                    encoding="utf-8",
                )

            _write_qi("2026-11-25", "2026-11-20")
            res_fail = _run_build(tmp_repo)
            self.assertNotEqual(res_fail.returncode, 0, "Expected non-zero exit when received > published")
            self.assertIn("RPT-QI-E2E", res_fail.stdout + res_fail.stderr)
            self.assertFalse((tmp_repo / "site").exists(), "site/ should not be built when Q-I fails")

            # Positive control in same fixture: received == published builds cleanly
            _write_qi("2026-11-20", "2026-11-20")
            res_ok = _run_build(tmp_repo)
            self.assertEqual(res_ok.returncode, 0, f"Positive control build failed:\n{res_ok.stdout}\n{res_ok.stderr}")
            self.assertTrue((tmp_repo / "site" / "index.html").is_file())

    def test_publish_gate_excludes_unpushed_and_drafts_and_includes_confirmed(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_repo = _create_temp_repo(tmpdir)

            # Unscanned working file simulating unpushed workspace note
            (tmp_repo / "inbox" / "UNPUSHED-9999.md").write_text(
                "---\nid: UNPUSHED-9999\ntitle: Unpushed draft\n---\n",
                encoding="utf-8",
            )

            hl_dir = tmp_repo / "wiki" / "projects" / "harbor-ledger"
            new_drafts = [
                ("DRF-FLAG-01", "draft: true\nstatus: done", "tags: [report]"),
                ("DRF-OPEN-01", "status: open", "tags: [report]"),
                ("DRF-WIP-01", "status: in-progress", "tags: [report, wip]"),
            ]
            for did, status_part, tags_part in new_drafts:
                for suffix, title in ((".md", f"EN {did}"), (".zh.md", f"ZH {did}")):
                    (hl_dir / f"{did}{suffix}").write_text(
                        "---\n"
                        f"id: {did}\n"
                        f"title: {title}\n"
                        "project: harbor-ledger\n"
                        "stage: 03-build\n"
                        "type: report\n"
                        "system: n/a\n"
                        "date: 2026-11-29\n"
                        f"{status_part}\n"
                        f"{tags_part}\n"
                        "links: [HUB-ROOT]\n"
                        "---\n\n# Draft\n",
                        encoding="utf-8",
                    )

            for suffix, title in ((".md", "CONF-NEW-01 Confirmed report"), (".zh.md", "CONF-NEW-01 已确认报告")):
                (hl_dir / f"CONF-NEW-01{suffix}").write_text(
                    "---\n"
                    "id: CONF-NEW-01\n"
                    f"title: {title}\n"
                    "project: harbor-ledger\n"
                    "stage: 03-build\n"
                    "type: report\n"
                    "system: n/a\n"
                    "date: 2026-11-29\n"
                    "published: 2026-11-29\n"
                    "status: done\n"
                    "tags: [report]\n"
                    "links: [HUB-ROOT]\n"
                    "---\n\n# CONF-NEW-01\n",
                    encoding="utf-8",
                )

            res = _run_build(tmp_repo)
            self.assertEqual(res.returncode, 0, f"Build failed:\n{res.stdout}\n{res.stderr}")

            site = tmp_repo / "site"
            forbidden = ("UNPUSHED-9999", "DRF-FLAG-01", "DRF-OPEN-01", "DRF-WIP-01", *REPO_DRAFTS)
            hits = _scan_site_for_ids(site, forbidden)
            self.assertEqual(hits, [], f"Draft/unpushed IDs leaked into built site: {hits}")

            for did in ("DRF-FLAG-01", "DRF-OPEN-01", "DRF-WIP-01"):
                self.assertFalse((site / "projects" / "harbor-ledger" / did).exists())
                self.assertFalse((site / "zh" / "projects" / "harbor-ledger" / did).exists())

            # Confirmed new artifact must appear and increment harbor-ledger count 6 -> 7 in EN & ZH
            for base, card_re, page_count in (
                (site, r"Confirmed outcomes\s*<b>7</b>", "<small>7 in total</small>"),
                (site / "zh", r"已确认成果\s*<b>7</b>\s*条", "<small>7 条</small>"),
            ):
                card = _extract_project_card(base / "index.html", "harbor-ledger")
                self.assertRegex(card, card_re)
                proj_page = _extract_portal_page(base / "projects" / "harbor-ledger" / "index.html")
                self.assertIn("CONF-NEW-01", proj_page)
                self.assertIn(page_count, proj_page)
                ev_row = _extract_evidence_project_row(base / "evidence" / "index.html", "harbor-ledger")
                self.assertIn('<td class="portal-num">7</td>', ev_row)

    def test_scenario_invalid_refs_non_fatal_with_empty_state_and_report(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_repo = _create_temp_repo(tmpdir)
            scen_yaml = tmp_repo / "data" / "scenarios.yaml"
            cfg = yaml.safe_load(scen_yaml.read_text(encoding="utf-8"))
            cfg["scenarios"].append(
                {
                    "id": "audit-empty",
                    "name_en": "Audit empty",
                    "name_zh": "审计空态",
                    "sop": ["DSC-0003"],
                    "skills": ["NO-SUCH-999"],
                    "prompts": [],
                    "examples": [],
                }
            )
            scen_yaml.write_text(yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False), encoding="utf-8")

            res = _run_build(tmp_repo)
            self.assertEqual(res.returncode, 0, f"Build with invalid scenario ref failed:\n{res.stdout}\n{res.stderr}")
            combined = res.stdout + "\n" + res.stderr
            self.assertIn("DSC-0003", combined)
            self.assertIn("NO-SUCH-999", combined)

            site = tmp_repo / "site"
            en_page = _extract_portal_page(site / "scenarios" / "audit-empty" / "index.html")
            self.assertIn("None confirmed yet", en_page)
            self.assertNotIn("DSC-0003", en_page)
            self.assertNotIn("NO-SUCH-999", en_page)

            zh_page = _extract_portal_page(site / "zh" / "scenarios" / "audit-empty" / "index.html")
            self.assertIn("暂无已确认", zh_page)
            self.assertNotIn("DSC-0003", zh_page)
            self.assertNotIn("NO-SUCH-999", zh_page)

    def test_clean_clone_build_succeeds_without_gitignored_raw_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_repo = _create_temp_repo(tmpdir)
            ff_path = tmp_repo / "wiki" / "07-maintenance" / "ff" / "FF-2026-0099.md"
            ff_path.write_text(
                "---\n"
                "id: FF-2026-0099\n"
                'title: "[FF][OPG] Gitignored local raw notice"\n'
                'nav_title: "本地未追踪通知"\n'
                "stage: 07-maintenance\n"
                "type: ff\n"
                "system: OPG\n"
                "project: beacon-ops\n"
                "date: 2026-11-28\n"
                "received: 2026-11-27\n"
                "published: 2026-11-28\n"
                "status: closed\n"
                "tags: [ff, opg]\n"
                "links: [SYS-OPG]\n"
                "severity: P3\n"
                'root_cause: "Synthetic local-only raw archive test"\n'
                "time_to_resolve: 1.0\n"
                "recurrence: 1\n"
                "source_format: eml\n"
                'source_file: "raw/2026-11-29-gitignored-notice.eml"\n'
                "---\n\n# FF-2026-0099: Gitignored local raw notice\n",
                encoding="utf-8",
            )

            res = _run_build(tmp_repo)
            self.assertEqual(res.returncode, 0, msg=res.stdout + "\n" + res.stderr)
            self.assertIn("REPORT:", res.stdout)
            self.assertIn("raw/2026-11-29-gitignored-notice.eml", res.stdout)
            self.assertTrue((tmp_repo / "site" / "07-maintenance" / "ff" / "FF-2026-0099" / "index.html").is_file())

            strict_raw = subprocess.run(
                [
                    str(tmp_repo / ".venv" / "bin" / "python"),
                    "scripts/validate_frontmatter.py",
                    "--require-raw",
                ],
                cwd=tmp_repo,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(strict_raw.returncode, 0)
            self.assertIn("does not exist on disk", strict_raw.stderr)
            self.assertIn("2026-11-29-gitignored-notice.eml", strict_raw.stderr)


if __name__ == "__main__":
    unittest.main()
