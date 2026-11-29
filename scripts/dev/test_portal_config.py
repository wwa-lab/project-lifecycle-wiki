"""Unit tests for scripts/_portal_config.py and repository data/*.yaml configs."""

from __future__ import annotations

import datetime as dt
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import _portal_config as pc  # noqa: E402
import _portal_model as pm  # noqa: E402


VALID_PROJECTS_YAML = """defaults:
  weekly_report_project: beacon-ops

projects:
  - id: beacon-ops
    name_en: Beacon Ops Platform
    name_zh: 灯塔运维平台
    current_stage: 07-maintenance
    order: 1
  - id: harbor-ledger
    name_en: Harbor Ledger Migration
    name_zh: 港湾账本迁移
    current_stage: 03-build
    order: 2
"""

VALID_TOPICS_YAML = """topics:
  - id: batch
    name_en: Batch
    name_zh: 批处理
  - id: ops
    name_en: Operations
    name_zh: 运维
"""

VALID_SCENARIOS_YAML = """scenarios:
  - id: release
    name_en: Release
    name_zh: 发版
    sop:
      - SOP-0001
    skills:
      - SKILL-0002
    prompts:
      - PR-0002
      - PR-0004
    examples:
      - RB-0002
      - SYS-HLG
  - id: incident
    name_en: Incident
    name_zh: 故障
    sop:
      - SOP-0002
    skills:
      - SKILL-0001
    prompts:
      - PR-0001
    examples:
      - FF-2026-0005
  - id: research
    name_en: Research
    name_zh: 调研
    sop:
      - FLOW-0001
    skills:
      - SKILL-0003
    prompts:
      - PR-0003
    examples:
      - DSC-0001
"""

VALID_EVIDENCE_YAML = """window:
  start: 2026-11-01
  end: 2026-11-30
"""


def _write_valid_fixture_dir(base: Path) -> None:
    (base / "projects.yaml").write_text(VALID_PROJECTS_YAML, encoding="utf-8")
    (base / "topics.yaml").write_text(VALID_TOPICS_YAML, encoding="utf-8")
    (base / "scenarios.yaml").write_text(VALID_SCENARIOS_YAML, encoding="utf-8")
    (base / "evidence.yaml").write_text(VALID_EVIDENCE_YAML, encoding="utf-8")


def _run_cli(data_dir: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "_portal_config.py"), "--data", str(data_dir)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )


class TestPortalConfigPositive(unittest.TestCase):
    def test_load_repo_data_dir(self) -> None:
        cfg = pc.load_all(REPO_ROOT / "data")
        self.assertEqual(len(cfg.projects), 2)
        self.assertEqual([p.id for p in cfg.projects], ["beacon-ops", "harbor-ledger"])
        self.assertEqual(cfg.projects[0].current_stage, "07-maintenance")
        self.assertEqual(cfg.projects[1].current_stage, "03-build")
        self.assertEqual(cfg.weekly_report_project, "beacon-ops")

        self.assertGreaterEqual(len(cfg.topics), 1)
        self.assertEqual(len(cfg.topics), 5)

        self.assertGreaterEqual(len(cfg.scenarios), 3)
        self.assertEqual(cfg.scenario_ids, ("release", "incident", "research"))

        self.assertEqual(cfg.evidence_window.start, dt.date(2026, 11, 1))
        self.assertEqual(cfg.evidence_window.end, dt.date(2026, 11, 30))
        self.assertEqual(cfg.window, cfg.evidence_window)

    def test_projects_sorted_by_order_and_compatible_with_portal_model(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            _write_valid_fixture_dir(tmp_dir)
            (tmp_dir / "projects.yaml").write_text(
                """defaults:
  weekly_report_project: harbor-ledger

projects:
  - id: harbor-ledger
    name_en: Harbor Ledger Migration
    name_zh: 港湾账本迁移
    current_stage: 03-build
    order: 20
  - id: beacon-ops
    name_en: Beacon Ops Platform
    name_zh: 灯塔运维平台
    current_stage: 07-maintenance
    order: 5
""",
                encoding="utf-8",
            )
            cfg = pc.load_all(tmp_dir)
            self.assertEqual([p.id for p in cfg.projects], ["beacon-ops", "harbor-ledger"])
            self.assertEqual(cfg.weekly_report_project, "harbor-ledger")

            items = [
                {
                    "id": "SYS-HLG",
                    "type": "system",
                    "project": "harbor-ledger",
                    "stage": "03-build",
                    "date": "2026-11-25",
                    "status": "resolved",
                    "uses": ["SOP-0001"],
                },
                {
                    "id": "RB-0002",
                    "type": "runbook",
                    "project": "beacon-ops",
                    "stage": "07-maintenance",
                    "date": "2026-11-12",
                    "status": "closed",
                    "uses": ["SOP-0001"],
                },
                {
                    "id": "SOP-0001",
                    "type": "sop",
                    "date": "2026-11-08",
                    "status": "closed",
                },
            ]
            stages = pm.compute_project_stages(items, cfg.projects)
            self.assertEqual([s.project_id for s in stages], ["beacon-ops", "harbor-ledger"])
            self.assertEqual([s.artifact_count for s in stages], [1, 1])

            reused = pm.compute_reused_assets(items, cfg.projects)
            self.assertEqual(reused.count, 1)
            self.assertEqual(reused.items[0].id, "SOP-0001")

    def test_equal_start_and_end_window_allowed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            _write_valid_fixture_dir(tmp_dir)
            (tmp_dir / "evidence.yaml").write_text(
                "window:\n  start: 2026-11-15\n  end: 2026-11-15\n",
                encoding="utf-8",
            )
            cfg = pc.load_all(tmp_dir)
            self.assertEqual(cfg.evidence_window.start, dt.date(2026, 11, 15))
            self.assertEqual(cfg.evidence_window.end, dt.date(2026, 11, 15))

    def test_cli_succeeds_on_repo_data(self) -> None:
        proc = _run_cli(REPO_ROOT / "data")
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertIn("Portal config OK", proc.stdout)


class TestPortalConfigNegative(unittest.TestCase):
    def _assert_fails_both(self, tmp_dir: Path, *expected_substrings: str) -> None:
        with self.assertRaises(pc.PortalConfigError) as ctx:
            pc.load_all(tmp_dir)
        msg = str(ctx.exception)
        for sub in expected_substrings:
            self.assertIn(sub, msg)

        proc = _run_cli(tmp_dir)
        self.assertNotEqual(proc.returncode, 0)
        for sub in expected_substrings:
            self.assertIn(sub, proc.stderr)

    def test_missing_each_required_file(self) -> None:
        for filename in ("projects.yaml", "topics.yaml", "scenarios.yaml", "evidence.yaml"):
            with self.subTest(missing=filename):
                with tempfile.TemporaryDirectory() as tmp:
                    tmp_dir = Path(tmp)
                    _write_valid_fixture_dir(tmp_dir)
                    (tmp_dir / filename).unlink()
                    self._assert_fails_both(tmp_dir, filename, "missing")

    def test_invalid_yaml_syntax_and_non_mapping_root(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            _write_valid_fixture_dir(tmp_dir)
            (tmp_dir / "topics.yaml").write_text("topics: [\n", encoding="utf-8")
            self._assert_fails_both(tmp_dir, "topics.yaml", "invalid YAML")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            _write_valid_fixture_dir(tmp_dir)
            (tmp_dir / "evidence.yaml").write_text("- not-a-mapping\n", encoding="utf-8")
            self._assert_fails_both(tmp_dir, "evidence.yaml", "mapping")

    def test_empty_lists_rejected(self) -> None:
        cases = [
            ("projects.yaml", "defaults:\n  weekly_report_project: beacon-ops\nprojects: []\n", "projects"),
            ("topics.yaml", "topics: []\n", "topics"),
            ("scenarios.yaml", "scenarios: []\n", "scenarios"),
        ]
        for filename, content, key in cases:
            with self.subTest(file=filename):
                with tempfile.TemporaryDirectory() as tmp:
                    tmp_dir = Path(tmp)
                    _write_valid_fixture_dir(tmp_dir)
                    (tmp_dir / filename).write_text(content, encoding="utf-8")
                    self._assert_fails_both(tmp_dir, key, "non-empty list")

    def test_duplicate_ids_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            _write_valid_fixture_dir(tmp_dir)
            (tmp_dir / "projects.yaml").write_text(
                """defaults:
  weekly_report_project: beacon-ops
projects:
  - id: beacon-ops
    name_en: Beacon One
    name_zh: 灯塔一
    current_stage: 07-maintenance
    order: 1
  - id: beacon-ops
    name_en: Beacon Two
    name_zh: 灯塔二
    current_stage: 03-build
    order: 2
""",
                encoding="utf-8",
            )
            self._assert_fails_both(tmp_dir, "duplicate id", "beacon-ops")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            _write_valid_fixture_dir(tmp_dir)
            (tmp_dir / "topics.yaml").write_text(
                """topics:
  - id: ops
    name_en: Ops 1
    name_zh: 运维 1
  - id: ops
    name_en: Ops 2
    name_zh: 运维 2
""",
                encoding="utf-8",
            )
            self._assert_fails_both(tmp_dir, "duplicate id", "ops")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            _write_valid_fixture_dir(tmp_dir)
            (tmp_dir / "scenarios.yaml").write_text(
                """scenarios:
  - id: release
    name_en: Release
    name_zh: 发版
    sop: [SOP-0001]
    skills: [SKILL-0002]
    prompts: [PR-0002]
    examples: [RB-0002]
  - id: release
    name_en: Release 2
    name_zh: 发版 2
    sop: [SOP-0001]
    skills: [SKILL-0002]
    prompts: [PR-0002]
    examples: [RB-0002]
""",
                encoding="utf-8",
            )
            self._assert_fails_both(tmp_dir, "duplicate id", "release")

    def test_invalid_kebab_case_ids_rejected(self) -> None:
        for bad_id in ("BeaconOps", "beacon_ops", "beacon ops"):
            with self.subTest(bad_id=bad_id):
                with tempfile.TemporaryDirectory() as tmp:
                    tmp_dir = Path(tmp)
                    _write_valid_fixture_dir(tmp_dir)
                    (tmp_dir / "projects.yaml").write_text(
                        f"""defaults:
  weekly_report_project: {bad_id}
projects:
  - id: {bad_id}
    name_en: Bad Project
    name_zh: 坏项目
    current_stage: 03-build
    order: 1
""",
                        encoding="utf-8",
                    )
                    self._assert_fails_both(tmp_dir, "invalid id", bad_id)

    def test_illegal_current_stage_including_01_budget_never_falls_back(self) -> None:
        for bad_stage in ("01-budget", "project", "99-unknown"):
            with self.subTest(bad_stage=bad_stage):
                with tempfile.TemporaryDirectory() as tmp:
                    tmp_dir = Path(tmp)
                    _write_valid_fixture_dir(tmp_dir)
                    (tmp_dir / "projects.yaml").write_text(
                        f"""defaults:
  weekly_report_project: beacon-ops
projects:
  - id: beacon-ops
    name_en: Beacon Ops Platform
    name_zh: 灯塔运维平台
    current_stage: {bad_stage}
    order: 1
""",
                        encoding="utf-8",
                    )
                    self._assert_fails_both(
                        tmp_dir, "invalid current_stage", bad_stage, "01-estimation"
                    )

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            _write_valid_fixture_dir(tmp_dir)
            (tmp_dir / "projects.yaml").write_text(
                """defaults:
  weekly_report_project: beacon-ops
projects:
  - id: beacon-ops
    name_en: Beacon Ops Platform
    name_zh: 灯塔运维平台
    order: 1
""",
                encoding="utf-8",
            )
            self._assert_fails_both(tmp_dir, "current_stage")

    def test_invalid_project_order_and_names(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            _write_valid_fixture_dir(tmp_dir)
            (tmp_dir / "projects.yaml").write_text(
                """defaults:
  weekly_report_project: beacon-ops
projects:
  - id: beacon-ops
    name_en: ""
    name_zh: 灯塔运维平台
    current_stage: 07-maintenance
    order: true
""",
                encoding="utf-8",
            )
            self._assert_fails_both(tmp_dir, "name_en", "'order' must be an integer")

    def test_invalid_defaults_weekly_report_project(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            _write_valid_fixture_dir(tmp_dir)
            (tmp_dir / "projects.yaml").write_text(
                """defaults:
  weekly_report_project: nonexistent-project
projects:
  - id: beacon-ops
    name_en: Beacon Ops Platform
    name_zh: 灯塔运维平台
    current_stage: 07-maintenance
    order: 1
""",
                encoding="utf-8",
            )
            self._assert_fails_both(tmp_dir, "weekly_report_project", "nonexistent-project")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            _write_valid_fixture_dir(tmp_dir)
            (tmp_dir / "projects.yaml").write_text(
                """projects:
  - id: beacon-ops
    name_en: Beacon Ops Platform
    name_zh: 灯塔运维平台
    current_stage: 07-maintenance
    order: 1
""",
                encoding="utf-8",
            )
            self._assert_fails_both(tmp_dir, "defaults")

    def test_invalid_scenario_fields(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            _write_valid_fixture_dir(tmp_dir)
            (tmp_dir / "scenarios.yaml").write_text(
                """scenarios:
  - id: release
    name_en: Release
    name_zh: 发版
    sop: SOP-0001
    skills:
      - ""
    prompts: []
""",
                encoding="utf-8",
            )
            self._assert_fails_both(tmp_dir, "sop", "skills[0]", "examples")

    def test_invalid_evidence_dates_and_inverted_window(self) -> None:
        bad_windows = [
            ("start: 2026-1-5\n  end: 2026-11-30", "window.start"),
            ("start: 2026/11/01\n  end: 2026-11-30", "window.start"),
            ("start: 2026-11-01\n  end: 2026-02-30", "invalid YAML"),
            ("start: 2026-11-01T00:00:00\n  end: 2026-11-30", "window.start"),
            ("start: 2026-11-01\n  end: not-a-date", "window.end"),
            ("start: 2026-12-01\n  end: 2026-11-30", "must be <="),
        ]
        for body, expected in bad_windows:
            with self.subTest(body=body):
                with tempfile.TemporaryDirectory() as tmp:
                    tmp_dir = Path(tmp)
                    _write_valid_fixture_dir(tmp_dir)
                    (tmp_dir / "evidence.yaml").write_text(f"window:\n  {body}\n", encoding="utf-8")
                    self._assert_fails_both(tmp_dir, expected)


if __name__ == "__main__":
    unittest.main()
