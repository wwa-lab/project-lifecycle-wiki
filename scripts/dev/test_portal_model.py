"""Unit tests for scripts/_portal_model.py (pure domain logic, no disk I/O)."""

from __future__ import annotations

import datetime as dt
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import _portal_model as pm  # noqa: E402


class TestStagesAndTypes(unittest.TestCase):
    def test_seven_stages_exact_order_and_names(self) -> None:
        expected = [
            ("01-estimation", "01", "Estimation", "估算"),
            ("02-discovery", "02", "Discovery", "调研"),
            ("03-build", "03", "Build", "建设"),
            ("04-testing", "04", "Testing", "测试"),
            ("05-deployment", "05", "Deployment", "部署"),
            ("06-implementation", "06", "Implementation", "实施"),
            ("07-maintenance", "07", "Maintenance", "生产维护"),
        ]
        self.assertEqual(len(pm.STAGES), 7)
        actual = [(s.key, s.number, s.en, s.zh) for s in pm.STAGES]
        self.assertEqual(actual, expected)
        self.assertEqual(list(pm.STAGE_KEYS), [item[0] for item in expected])
        for key, _num, en, zh in expected:
            self.assertEqual(pm.stage_label(key, "en"), en)
            self.assertEqual(pm.stage_label(key, "zh"), zh)
        self.assertEqual(pm.stage_label("project", "en"), "Project-level")
        self.assertEqual(pm.stage_label("project", "zh"), "项目级")
        with self.assertRaises(KeyError):
            pm.stage_label("01-budget", "en")

    def test_type_blocks_and_labels_including_ff(self) -> None:
        self.assertEqual(
            pm.PROJECT_ARTIFACT_TYPES,
            frozenset({"runbook", "ff", "system", "milestone", "task", "report"}),
        )
        self.assertEqual(
            pm.LEARN_TYPES,
            frozenset({"study", "research-note", "reference"}),
        )
        self.assertEqual(
            pm.REUSE_TYPES,
            frozenset({"sop", "flow", "skill", "prompt"}),
        )
        # Blocks are mutually exclusive
        self.assertTrue(pm.PROJECT_ARTIFACT_TYPES.isdisjoint(pm.LEARN_TYPES))
        self.assertTrue(pm.PROJECT_ARTIFACT_TYPES.isdisjoint(pm.REUSE_TYPES))
        self.assertTrue(pm.LEARN_TYPES.isdisjoint(pm.REUSE_TYPES))

        expected_labels = {
            "runbook": ("Runbook", "Runbook"),
            "ff": ("FF", "FF"),
            "system": ("System", "系统"),
            "milestone": ("Milestone", "里程碑"),
            "task": ("Task", "任务"),
            "report": ("Report", "报告"),
            "study": ("Study", "学习笔记"),
            "research-note": ("Research note", "调研笔记"),
            "reference": ("Reference", "收集资料"),
            "sop": ("SOP", "SOP"),
            "flow": ("Flow", "Flow"),
            "skill": ("Skill", "Skill"),
            "prompt": ("Prompt", "Prompt"),
        }
        self.assertEqual(set(pm.TYPE_LABELS.keys()), set(expected_labels.keys()))
        for doc_type, (en, zh) in expected_labels.items():
            self.assertEqual(pm.type_label(doc_type, "en"), en)
            self.assertEqual(pm.type_label(doc_type, "zh"), zh)

        self.assertEqual(pm.type_label("ff", "en"), "FF")
        self.assertEqual(pm.type_label("ff", "zh"), "FF")
        self.assertNotEqual(pm.type_label("ff", "zh"), "消防")

        self.assertEqual(pm.classify_block({"type": "ff"}), pm.BLOCK_PROJECT_ARTIFACTS)
        self.assertEqual(pm.classify_block({"type": "study"}), pm.BLOCK_LEARN)
        self.assertEqual(pm.classify_block({"type": "sop"}), pm.BLOCK_REUSE)
        self.assertIsNone(pm.classify_block({"type": "hub"}))
        self.assertIsNone(pm.classify_block({"type": "stage-index"}))


class TestPublishingGate(unittest.TestCase):
    def test_is_published_draft_flag_truthy_and_falsy(self) -> None:
        self.assertFalse(pm.is_published({"draft": True}))
        self.assertFalse(pm.is_published({"draft": 1}))
        self.assertFalse(pm.is_published({"draft": "true"}))
        self.assertFalse(pm.is_published({"draft": "TRUE"}))
        self.assertFalse(pm.is_published({"draft": "yes"}))
        self.assertTrue(pm.is_published({"draft": False}))
        self.assertTrue(pm.is_published({"draft": 0}))
        self.assertTrue(pm.is_published({"draft": None}))
        self.assertTrue(pm.is_published({"draft": "false"}))
        self.assertTrue(pm.is_published({}))
        self.assertTrue(pm.is_published(None))

    def test_is_published_status_open_and_draft_tokens(self) -> None:
        for bad_status in ("open", "draft", "pending", "wip", "unpublished", "review"):
            with self.subTest(status=bad_status):
                self.assertFalse(pm.is_published({"status": bad_status}))
                self.assertFalse(pm.is_published({"status": f" {bad_status.upper()} "}))

    def test_is_published_tags_draft_tokens(self) -> None:
        for token in ("draft", "pending", "wip", "unpublished", "review"):
            with self.subTest(tag=token):
                self.assertFalse(pm.is_published({"status": "closed", "tags": ["opg", token]}))
                self.assertFalse(pm.is_published({"status": "closed", "tags": token}))

    def test_is_published_non_draft_statuses(self) -> None:
        for ok_status in ("in-progress", "planned", "resolved", "closed", "done", "at-risk"):
            with self.subTest(status=ok_status):
                self.assertTrue(pm.is_published({"status": ok_status, "tags": ["opg"]}))

    def test_is_published_exact_token_matching_no_substring_false_positives(self) -> None:
        # Substrings like 'preview' or 'reviewed' must not trigger 'review';
        # 'open' in tags is not a draft token (only status: open is a draft condition).
        self.assertTrue(pm.is_published({"status": "preview", "tags": ["preview", "reviewed"]}))
        self.assertTrue(
            pm.is_published(
                {
                    "status": "done",
                    "tags": ["drafted", "pending-approval", "wip-notes", "open-banking", "open"],
                }
            )
        )


class TestSortingAndProjectCounting(unittest.TestCase):
    def test_sort_n01_date_desc_id_asc_and_missing_date_last(self) -> None:
        items = [
            {"id": "RB-0002", "date": "2026-11-10"},
            {"id": "FF-2026-0009", "date": None},
            {"id": "RB-0001", "date": "2026-11-10"},
            {"id": "FF-2026-0001", "date": dt.date(2026, 11, 15)},
            {"id": "AA-0001"},
            {"id": "BAD-DATE", "date": "2026-13-40"},
        ]
        snapshot = list(items)
        ordered = pm.sort_n01(items)
        self.assertEqual(items, snapshot)
        self.assertEqual(
            [item["id"] for item in ordered],
            ["FF-2026-0001", "RB-0001", "RB-0002", "AA-0001", "BAD-DATE", "FF-2026-0009"],
        )

    def test_count_project_artifacts_includes_project_level_excludes_drafts_learn_reuse(self) -> None:
        items = [
            # Confirmed project artifacts for beacon-ops (various stages + project-level)
            {"id": "FF-0001", "type": "ff", "project": "beacon-ops", "stage": "07-maintenance", "status": "closed", "date": "2026-11-10"},
            {"id": "MS-01", "type": "milestone", "project": "beacon-ops", "stage": "project", "status": "done", "date": "2026-11-12"},
            {"id": "TSK-01", "type": "task", "project": "beacon-ops", "status": "in-progress", "date": "2026-11-11"},  # missing stage -> project-level
            {"id": "RPT-01", "type": "report", "project": "beacon-ops", "stage": "custom-other", "status": "done", "date": "2026-11-09"},
            # Drafts -> excluded
            {"id": "FF-DRAFT", "type": "ff", "project": "beacon-ops", "stage": "07-maintenance", "status": "open", "tags": ["draft"]},
            {"id": "RB-DRAFT", "type": "runbook", "project": "beacon-ops", "stage": "07-maintenance", "status": "closed", "draft": True},
            # Other / missing project -> excluded
            {"id": "SYS-HLG", "type": "system", "project": "harbor-ledger", "stage": "03-build", "status": "done"},
            {"id": "RPT-UNMAPPED", "type": "report", "stage": "project", "status": "done"},
            # Learn & Reuse -> excluded even if project field is present
            {"id": "KN-0001", "type": "study", "project": "beacon-ops", "status": "done"},
            {"id": "SOP-0001", "type": "sop", "project": "beacon-ops", "status": "done"},
            # Structural -> excluded
            {"id": "HUB-ROOT", "type": "hub", "project": "beacon-ops", "status": "done"},
            {"id": "IDX-07", "type": "stage-index", "project": "beacon-ops", "stage": "07-maintenance", "status": "done"},
        ]
        self.assertEqual(pm.count_project_artifacts(items, "beacon-ops"), 4)
        self.assertEqual(pm.count_project_artifacts(items, "harbor-ledger"), 1)

        stage_groups, project_level = pm.group_project_artifacts_by_stage(
            items, "beacon-ops", "07-maintenance"
        )
        self.assertEqual(
            [stage for stage, _ in stage_groups],
            [
                "07-maintenance",
                "01-estimation",
                "02-discovery",
                "03-build",
                "04-testing",
                "05-deployment",
                "06-implementation",
            ],
        )
        self.assertEqual([x["id"] for x in stage_groups[0][1]], ["FF-0001"])
        self.assertEqual([x["id"] for x in project_level], ["MS-01", "TSK-01", "RPT-01"])
        total_grouped = sum(len(entries) for _, entries in stage_groups) + len(project_level)
        self.assertEqual(total_grouped, pm.count_project_artifacts(items, "beacon-ops"))


class TestEvidenceCalculations(unittest.TestCase):
    def test_evidence_published_in_window_inclusive_boundaries(self) -> None:
        items = [
            {"id": "AT-START", "type": "ff", "status": "closed", "published": "2026-11-01"},
            {"id": "AT-END", "type": "study", "status": "done", "published": "2026-11-30"},
            {"id": "BEFORE-START", "type": "ff", "status": "closed", "published": "2026-10-31"},
            {"id": "AFTER-END", "type": "sop", "status": "done", "published": "2026-12-01"},
            {"id": "NO-PUB", "type": "task", "status": "done", "date": "2026-11-15"},
            {"id": "DRAFT-IN-WIN", "type": "ff", "status": "open", "tags": ["draft"], "published": "2026-11-15"},
        ]
        res = pm.compute_published_in_window(items, "2026-11-01", "2026-11-30")
        self.assertEqual(res.total_count, 2)
        self.assertEqual({x["id"] for x in res.total_items}, {"AT-START", "AT-END"})
        self.assertEqual(res.by_block_counts[pm.BLOCK_PROJECT_ARTIFACTS], 1)
        self.assertEqual(res.by_block_counts[pm.BLOCK_LEARN], 1)
        self.assertEqual(res.by_block_counts[pm.BLOCK_REUSE], 0)
        self.assertEqual([x["id"] for x in res.missing_published_items], ["NO-PUB"])

    def test_evidence_published_in_window_three_blocks_and_id_dedup(self) -> None:
        items = [
            {"id": "PA-1", "type": "runbook", "status": "closed", "published": "2026-11-05"},
            {"id": "PA-2", "type": "milestone", "status": "done", "published": "2026-11-10"},
            {"id": "KN-1", "type": "research-note", "status": "done", "published": "2026-11-12"},
            {"id": "RS-1", "type": "skill", "status": "done", "published": "2026-11-15"},
            # Same id appearing in two blocks: counts in each block, once in deduped total
            {"id": "SHARED-01", "type": "sop", "status": "done", "published": "2026-11-20"},
            {"id": "SHARED-01", "type": "report", "status": "done", "published": "2026-11-20"},
        ]
        res = pm.compute_published_in_window(items, dt.date(2026, 11, 1), dt.date(2026, 11, 30))
        self.assertEqual(res.by_block_counts[pm.BLOCK_PROJECT_ARTIFACTS], 3)
        self.assertEqual(res.by_block_counts[pm.BLOCK_LEARN], 1)
        self.assertEqual(res.by_block_counts[pm.BLOCK_REUSE], 2)
        # Sum of blocks = 6, deduped total = 5
        self.assertEqual(res.total_count, 5)
        self.assertEqual(len(res.total_items), res.total_count)
        for block, items_in_block in res.by_block_items.items():
            self.assertEqual(len(items_in_block), res.by_block_counts[block])
            for entry in items_in_block:
                self.assertIn("id", entry)

    def test_evidence_reused_assets_only_sop_and_skill_threshold_two(self) -> None:
        projects = [
            {"id": "beacon-ops", "current_stage": "07-maintenance"},
            {"id": "harbor-ledger", "current_stage": "03-build"},
        ]
        items = [
            # Reusable assets
            {"id": "SOP-0001", "type": "sop", "status": "done", "published": "2026-10-01"},
            {"id": "SOP-SINGLE", "type": "sop", "status": "done", "published": "2026-11-01"},
            {"id": "SOP-DRAFT", "type": "sop", "status": "open", "tags": ["draft"]},
            {"id": "SKILL-0001", "type": "skill", "status": "done", "published": "2026-11-02"},
            # Negative examples: Flow and Prompt referenced by BOTH projects must NOT be counted
            {"id": "FLOW-0001", "type": "flow", "status": "done", "published": "2026-11-03"},
            {"id": "PR-0001", "type": "prompt", "status": "done", "published": "2026-11-04"},
            # Referencing project artifacts (note: SOP-0001 dates span outside Nov window; reuse is all-time)
            {
                "id": "RB-0001",
                "type": "runbook",
                "project": "beacon-ops",
                "status": "closed",
                "uses": ["SOP-0001", "SOP-SINGLE", "SOP-DRAFT", "SKILL-0001", "FLOW-0001", "PR-0001"],
            },
            {
                "id": "RB-0002",
                "type": "runbook",
                "project": "beacon-ops",
                "status": "closed",
                "uses": ["SOP-SINGLE"],  # still only 1 distinct project
            },
            {
                "id": "TSK-0021",
                "type": "task",
                "project": "harbor-ledger",
                "status": "done",
                "uses": ["SOP-0001", "SOP-DRAFT", "SKILL-0001", "FLOW-0001", "PR-0001"],
            },
            # Draft artifact & unconfigured project must not push SOP-SINGLE to 2
            {
                "id": "TSK-DRAFT",
                "type": "task",
                "project": "harbor-ledger",
                "status": "open",
                "tags": ["draft"],
                "uses": ["SOP-SINGLE"],
            },
            {
                "id": "RPT-X",
                "type": "report",
                "project": "atlas-x",
                "status": "done",
                "uses": ["SOP-SINGLE"],
            },
        ]
        res = pm.compute_reused_assets(items, projects)
        self.assertEqual(res.count, 2)
        self.assertEqual([e.id for e in res.items], ["SKILL-0001", "SOP-0001"])
        for entry in res.items:
            self.assertIn(entry.type, ("sop", "skill"))
            self.assertEqual(entry.projects, ["beacon-ops", "harbor-ledger"])
            self.assertEqual(entry.project_count, 2)
            self.assertEqual({r["id"] for r in entry.referencing_items}, {"RB-0001", "TSK-0021"})

        # Flow & Prompt associations remain inspectable via helper without polluting metric
        assocs = pm.compute_asset_project_associations(items, projects)
        self.assertEqual(assocs["FLOW-0001"]["project_count"], 2)
        self.assertEqual(assocs["PR-0001"]["project_count"], 2)

    def test_evidence_lead_time_median_odd_even_zero_negative_and_missing_dates(self) -> None:
        base_items = [
            {"id": "A-1", "type": "ff", "status": "closed", "received": "2026-11-01", "published": "2026-11-02"},  # 1d
            {"id": "A-2", "type": "runbook", "status": "closed", "received": "2026-11-01", "published": "2026-11-04"},  # 3d
            {"id": "A-3", "type": "task", "status": "done", "received": "2026-11-01", "published": "2026-11-11"},  # 10d
            # Excluded due to missing dates
            {"id": "MS-NO-REC", "type": "milestone", "status": "done", "published": "2026-11-15"},
            {"id": "FF-NO-PUB", "type": "ff", "status": "closed", "received": "2026-11-10"},
            # Out of window -> ignored
            {"id": "OLD-ITEM", "type": "ff", "status": "closed", "received": "2026-10-01", "published": "2026-10-05"},
            # Non-project artifact -> ignored
            {"id": "KN-1", "type": "study", "status": "done", "received": "2026-11-01", "published": "2026-11-20"},
            # Draft -> ignored
            {"id": "FF-DRAFT", "type": "ff", "status": "open", "tags": ["draft"], "received": "2026-11-01", "published": "2026-11-02"},
        ]

        # Odd count: [1, 3, 10] -> 3.0
        odd_res = pm.compute_lead_time_median(base_items, "2026-11-01", "2026-11-30")
        self.assertEqual(odd_res.included_count, 3)
        self.assertEqual(odd_res.median_days, 3.0)
        self.assertEqual(
            {e.id: e.reason for e in odd_res.excluded_items},
            {"MS-NO-REC": "missing_received", "FF-NO-PUB": "missing_published"},
        )

        # Even count: [1, 2, 3, 10] -> (2 + 3) / 2 = 2.5
        even_items = list(base_items) + [
            {"id": "A-4", "type": "report", "status": "done", "received": "2026-11-03", "published": "2026-11-05"},  # 2d
        ]
        even_res = pm.compute_lead_time_median(even_items, "2026-11-01", "2026-11-30")
        self.assertEqual(even_res.included_count, 4)
        self.assertEqual(even_res.median_days, 2.5)

        # Zero and negative days preserved without clamping
        edge_items = [
            {"id": "Z-1", "type": "ff", "status": "closed", "received": "2026-11-05", "published": "2026-11-05"},  # 0d
            {"id": "N-1", "type": "ff", "status": "closed", "received": "2026-11-06", "published": "2026-11-05"},  # -1d
        ]
        edge_res = pm.compute_lead_time_median(edge_items, "2026-11-01", "2026-11-30")
        self.assertEqual({e.id: e.days for e in edge_res.included_items}, {"Z-1": 0, "N-1": -1})
        self.assertEqual(edge_res.median_days, -0.5)

        # Empty included set -> None
        empty_res = pm.compute_lead_time_median([], "2026-11-01", "2026-11-30")
        self.assertIsNone(empty_res.median_days)
        self.assertIsNone(empty_res.delivered_median_days)
        self.assertEqual(empty_res.included_count, 0)
        self.assertEqual(empty_res.delivered_count, 0)

    def test_evidence_lead_time_delivered_excludes_system_ledger(self) -> None:
        items = [
            {"id": "RB-1", "type": "runbook", "status": "closed", "received": "2026-11-01", "published": "2026-11-03"},  # 2d
            {"id": "TSK-1", "type": "task", "status": "done", "received": "2026-11-02", "published": "2026-11-05"},  # 3d
            {"id": "EST-1", "type": "report", "status": "done", "received": "2026-11-01", "published": "2026-11-05"},  # 4d
            {"id": "SYS-1", "type": "system", "status": "in-progress", "received": "2026-11-01", "published": "2026-11-11"},  # 10d
            {"id": "SYS-2", "type": "system", "status": "done", "received": "2026-11-01", "published": "2026-11-14"},  # 13d (still system!)
        ]
        res = pm.compute_lead_time_median(items, "2026-11-01", "2026-11-30")
        self.assertEqual(res.included_count, 5)
        self.assertEqual(res.median_days, 4.0)
        self.assertEqual(res.delivered_count, 3)
        self.assertEqual(res.delivered_median_days, 3.0)
        self.assertEqual([e.id for e in res.delivered_items], ["EST-1", "TSK-1", "RB-1"])

    def test_evidence_project_stages_and_counts(self) -> None:
        projects = [
            {"id": "harbor-ledger", "name_en": "Harbor Ledger", "name_zh": "港湾账本迁移", "current_stage": "03-build", "order": 2},
            {"id": "beacon-ops", "name_en": "Beacon Ops", "name_zh": "灯塔运维平台", "current_stage": "07-maintenance", "order": 1},
        ]
        items = [
            {"id": "FF-1", "type": "ff", "project": "beacon-ops", "stage": "07-maintenance", "status": "closed", "date": "2026-11-10"},
            {"id": "MS-1", "type": "milestone", "project": "beacon-ops", "stage": "project", "status": "done", "date": "2026-11-11"},
            {"id": "FF-D", "type": "ff", "project": "beacon-ops", "stage": "07-maintenance", "status": "open", "tags": ["draft"]},
            {"id": "SYS-H", "type": "system", "project": "harbor-ledger", "stage": "03-build", "status": "done", "date": "2026-11-12"},
            {"id": "KN-1", "type": "study", "project": "harbor-ledger", "status": "done"},
        ]
        summaries = pm.compute_project_stages(items, projects)
        self.assertEqual([s.project_id for s in summaries], ["beacon-ops", "harbor-ledger"])
        self.assertEqual(summaries[0].current_stage, "07-maintenance")
        self.assertEqual(summaries[0].stage_label_en, "Maintenance")
        self.assertEqual(summaries[0].stage_label_zh, "生产维护")
        self.assertEqual(summaries[0].artifact_count, 2)
        self.assertEqual(summaries[1].current_stage, "03-build")
        self.assertEqual(summaries[1].artifact_count, 1)

        with self.assertRaises(ValueError):
            pm.compute_project_stages(items, [{"id": "bad-proj", "current_stage": "01-budget"}])


if __name__ == "__main__":
    unittest.main()
