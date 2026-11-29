"""Fixture-based unit tests for extended front matter validation (H-04)."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))


PROJECTS_YAML = """defaults:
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

TOPICS_YAML = """topics:
  - id: batch
    name_en: Batch
    name_zh: 批处理
  - id: ops
    name_en: Operations
    name_zh: 运维
"""

SCENARIOS_YAML = """scenarios:
  - id: release
    name_en: Release
    name_zh: 发版
    sop: [SOP-0001]
    skills: [SKILL-0001]
    prompts: [PR-0001]
    examples: [RPT-BASE]
"""

EVIDENCE_YAML = """window:
  start: 2026-11-01
  end: 2026-11-30
"""


def _write_base_fixture(root: Path) -> tuple[Path, Path]:
    data_dir = root / "data"
    wiki_dir = root / "wiki"
    data_dir.mkdir(parents=True, exist_ok=True)
    (wiki_dir / "systems").mkdir(parents=True, exist_ok=True)
    (wiki_dir / "reports").mkdir(parents=True, exist_ok=True)

    (data_dir / "projects.yaml").write_text(PROJECTS_YAML, encoding="utf-8")
    (data_dir / "topics.yaml").write_text(TOPICS_YAML, encoding="utf-8")
    (data_dir / "scenarios.yaml").write_text(SCENARIOS_YAML, encoding="utf-8")
    (data_dir / "evidence.yaml").write_text(EVIDENCE_YAML, encoding="utf-8")

    (wiki_dir / "index.md").write_text(
        """---
id: HUB-ROOT
title: Home
type: hub
date: 2026-11-27
status: in-progress
tags: [hub]
links: [SYS-OPG]
---

# Home
""",
        encoding="utf-8",
    )
    (wiki_dir / "systems" / "opg.md").write_text(
        """---
id: SYS-OPG
title: OPG System
type: system
project: beacon-ops
stage: 07-maintenance
system: OPG
date: 2026-11-20
published: 2026-11-20
status: in-progress
tags: [system]
links: [HUB-ROOT]
---

# SYS-OPG
""",
        encoding="utf-8",
    )
    (wiki_dir / "reports" / "RPT-BASE.md").write_text(
        """---
id: RPT-BASE
title: Baseline Report
type: report
project: beacon-ops
stage: 07-maintenance
system: n/a
date: 2026-11-20
published: 2026-11-20
status: done
tags: [report]
links: [SYS-OPG]
---

# RPT-BASE
""",
        encoding="utf-8",
    )
    return wiki_dir, data_dir


def _run_validator(
    wiki_dir: Path,
    data_dir: Path,
    *,
    extra_args: list[str] | None = None,
) -> subprocess.CompletedProcess[str]:
    cmd = [
        sys.executable,
        str(SCRIPTS_DIR / "validate_frontmatter.py"),
        "--wiki",
        str(wiki_dir),
        "--data",
        str(data_dir),
        *(extra_args or []),
    ]
    return subprocess.run(
        cmd,
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )


class TestValidateFrontmatterExtended(unittest.TestCase):
    def test_01_q1_confirmed_artifact_missing_project_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wiki_dir, data_dir = _write_base_fixture(Path(tmp))
            (wiki_dir / "reports" / "RPT-NO-PROJ.md").write_text(
                """---
id: RPT-NO-PROJ
title: Missing Project Report
type: report
stage: 03-build
system: n/a
date: 2026-11-21
published: 2026-11-21
status: done
tags: [report]
links: [HUB-ROOT]
---

# RPT-NO-PROJ
""",
                encoding="utf-8",
            )
            res = _run_validator(wiki_dir, data_dir)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("RPT-NO-PROJ", res.stderr)

    def test_02_q1_confirmed_artifact_unconfigured_project_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wiki_dir, data_dir = _write_base_fixture(Path(tmp))
            (wiki_dir / "reports" / "RPT-X-0001.md").write_text(
                """---
id: RPT-X-0001
title: Unmapped Report
type: report
project: atlas-x
stage: 02-discovery
system: n/a
date: 2026-11-18
published: 2026-11-18
status: done
tags: [report]
links: [HUB-ROOT]
---

# RPT-X-0001
""",
                encoding="utf-8",
            )
            res = _run_validator(wiki_dir, data_dir)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("RPT-X-0001", res.stderr)
            self.assertIn("atlas-x", res.stderr)

    def test_03_q1_two_violations_both_ids_listed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wiki_dir, data_dir = _write_base_fixture(Path(tmp))
            (wiki_dir / "reports" / "RPT-MISS.md").write_text(
                """---
id: RPT-MISS
title: Missing Project
type: report
stage: 03-build
date: 2026-11-21
published: 2026-11-21
status: done
tags: [report]
links: [HUB-ROOT]
---
""",
                encoding="utf-8",
            )
            (wiki_dir / "reports" / "RPT-X-0001.md").write_text(
                """---
id: RPT-X-0001
title: Unmapped Project
type: report
project: atlas-x
stage: 02-discovery
date: 2026-11-18
published: 2026-11-18
status: done
tags: [report]
links: [HUB-ROOT]
---
""",
                encoding="utf-8",
            )
            res = _run_validator(wiki_dir, data_dir)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("RPT-MISS", res.stderr)
            self.assertIn("RPT-X-0001", res.stderr)

    def test_04_draft_project_artifact_missing_project_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wiki_dir, data_dir = _write_base_fixture(Path(tmp))
            (wiki_dir / "reports" / "FF-DRAFT-1.md").write_text(
                """---
id: FF-DRAFT-1
title: Draft FF Without Project
type: ff
stage: 07-maintenance
system: OPG
date: 2026-11-25
status: open
tags: [ff, draft]
links: [SYS-OPG]
severity: P3
root_cause: TBD
time_to_resolve: 0.0
recurrence: 1
---
""",
                encoding="utf-8",
            )
            res = _run_validator(wiki_dir, data_dir)
            self.assertEqual(res.returncode, 0, msg=res.stderr)

    def test_05_learn_without_stage_project_and_reuse_without_project_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wiki_dir, data_dir = _write_base_fixture(Path(tmp))
            (wiki_dir / "learn").mkdir()
            (wiki_dir / "reuse").mkdir()
            (wiki_dir / "learn" / "KN-0001.md").write_text(
                """---
id: KN-0001
title: Batch job patterns
type: study
date: 2026-10-24
published: 2026-10-24
status: done
tags: [learn]
topics: [batch]
scenarios: [release]
---
""",
                encoding="utf-8",
            )
            (wiki_dir / "reuse" / "SOP-0001.md").write_text(
                """---
id: SOP-0001
title: Release SOP
type: sop
date: 2026-11-08
published: 2026-11-08
status: done
tags: [reuse, sop]
scenarios: [release]
---
""",
                encoding="utf-8",
            )
            (wiki_dir / "reuse" / "FLOW-0001.md").write_text(
                """---
id: FLOW-0001
title: Research flow
type: flow
date: 2026-10-26
published: 2026-10-26
status: done
tags: [reuse, flow]
scenarios: []
---
""",
                encoding="utf-8",
            )
            res = _run_validator(wiki_dir, data_dir)
            self.assertEqual(res.returncode, 0, msg=res.stderr)

    def test_06_stage_01_budget_rejected_with_01_estimation_hint(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wiki_dir, data_dir = _write_base_fixture(Path(tmp))
            (wiki_dir / "reports" / "EST-OLD.md").write_text(
                """---
id: EST-OLD
title: Old Budget Stage
type: report
project: harbor-ledger
stage: 01-budget
date: 2026-11-03
published: 2026-11-03
status: done
tags: [estimation]
links: [HUB-ROOT]
---
""",
                encoding="utf-8",
            )
            res = _run_validator(wiki_dir, data_dir)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("01-budget", res.stderr)
            self.assertIn("01-estimation", res.stderr)

    def test_07_topics_undefined_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wiki_dir, data_dir = _write_base_fixture(Path(tmp))
            (wiki_dir / "learn").mkdir()
            (wiki_dir / "learn" / "KN-BAD-TOPIC.md").write_text(
                """---
id: KN-BAD-TOPIC
title: Unknown Topic Note
type: research-note
date: 2026-11-16
published: 2026-11-16
status: done
tags: [learn]
topics: [unknown-topic]
---
""",
                encoding="utf-8",
            )
            res = _run_validator(wiki_dir, data_dir)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("unknown-topic", res.stderr)
            self.assertIn("KN-BAD-TOPIC", res.stderr)

    def test_08_current_stage_in_front_matter_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wiki_dir, data_dir = _write_base_fixture(Path(tmp))
            (wiki_dir / "reports" / "RPT-CUR.md").write_text(
                """---
id: RPT-CUR
title: Bad Current Stage Field
type: report
project: harbor-ledger
stage: 03-build
current_stage: 03-build
date: 2026-11-10
published: 2026-11-10
status: done
tags: [report]
links: [HUB-ROOT]
---
""",
                encoding="utf-8",
            )
            res = _run_validator(wiki_dir, data_dir)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("current_stage", res.stderr)
            self.assertIn("RPT-CUR", res.stderr)

    def test_09_translation_parity_project_date_received_published_uses(self) -> None:
        base_doc = """---
id: RPT-ZH-PARITY
title: EN Title
type: report
project: harbor-ledger
stage: 03-build
date: 2026-11-10
received: 2026-11-05
published: 2026-11-10
uses: [SOP-0001]
status: done
tags: [report]
links: [HUB-ROOT]
---
"""
        cases = [
            ("project: beacon-ops", "project"),
            ("date: 2026-11-11", "date"),
            ("received: 2026-11-06", "received"),
            ("published: 2026-11-11", "published"),
            ("uses: [SOP-0002]", "uses"),
        ]
        for override, expected_field in cases:
            with self.subTest(field=expected_field):
                with tempfile.TemporaryDirectory() as tmp:
                    wiki_dir, data_dir = _write_base_fixture(Path(tmp))
                    (wiki_dir / "reuse").mkdir(exist_ok=True)
                    for asset_id in ("SOP-0001", "SOP-0002"):
                        (wiki_dir / "reuse" / f"{asset_id}.md").write_text(
                            f"""---
id: {asset_id}
title: Reuse Asset {asset_id}
type: sop
date: 2026-11-01
published: 2026-11-01
status: done
tags: [reuse, sop]
---
""",
                            encoding="utf-8",
                        )
                    (wiki_dir / "reports" / "RPT-ZH-PARITY.md").write_text(base_doc, encoding="utf-8")
                    zh_doc = base_doc.replace("title: EN Title", "title: 中文标题")
                    for line in base_doc.splitlines():
                        if line.startswith(f"{expected_field}:"):
                            zh_doc = zh_doc.replace(line, override, 1)
                            break
                    (wiki_dir / "reports" / "RPT-ZH-PARITY.zh.md").write_text(zh_doc, encoding="utf-8")
                    res = _run_validator(wiki_dir, data_dir)
                    self.assertNotEqual(res.returncode, 0)
                    self.assertIn(expected_field, res.stderr)

    def test_10_qi_negative_received_after_published_fails_and_lists_all(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wiki_dir, data_dir = _write_base_fixture(Path(tmp))
            (wiki_dir / "reports" / "RPT-QI-1.md").write_text(
                """---
id: RPT-QI-1
title: Inverted Dates 1
type: report
project: beacon-ops
stage: 07-maintenance
date: 2026-11-10
received: 2026-11-20
published: 2026-11-10
status: done
tags: [report]
links: [HUB-ROOT]
---
""",
                encoding="utf-8",
            )
            res1 = _run_validator(wiki_dir, data_dir)
            self.assertNotEqual(res1.returncode, 0)
            self.assertIn("RPT-QI-1", res1.stderr)

            (wiki_dir / "reports" / "RPT-QI-2.md").write_text(
                """---
id: RPT-QI-2
title: Inverted Dates 2
type: report
project: harbor-ledger
stage: 03-build
date: 2026-11-12
received: 2026-11-15
published: 2026-11-12
status: done
tags: [report]
links: [HUB-ROOT]
---
""",
                encoding="utf-8",
            )
            res2 = _run_validator(wiki_dir, data_dir)
            self.assertNotEqual(res2.returncode, 0)
            self.assertIn("RPT-QI-1", res2.stderr)
            self.assertIn("RPT-QI-2", res2.stderr)

    def test_11_qi_positive_controls_and_missing_published_report(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wiki_dir, data_dir = _write_base_fixture(Path(tmp))
            # received < published
            (wiki_dir / "reports" / "RPT-EARLIER.md").write_text(
                """---
id: RPT-EARLIER
title: Earlier Received
type: report
project: beacon-ops
stage: 07-maintenance
date: 2026-11-10
received: 2026-11-08
published: 2026-11-10
status: done
tags: [report]
links: [HUB-ROOT]
---
""",
                encoding="utf-8",
            )
            # received == published
            (wiki_dir / "reports" / "RPT-EQUAL.md").write_text(
                """---
id: RPT-EQUAL
title: Equal Dates
type: report
project: beacon-ops
stage: 07-maintenance
date: 2026-11-10
received: 2026-11-10
published: 2026-11-10
status: done
tags: [report]
links: [HUB-ROOT]
---
""",
                encoding="utf-8",
            )
            # missing received
            (wiki_dir / "reports" / "RPT-NO-RCV.md").write_text(
                """---
id: RPT-NO-RCV
title: Missing Received
type: report
project: harbor-ledger
stage: 03-build
date: 2026-11-12
published: 2026-11-12
status: done
tags: [report]
links: [HUB-ROOT]
---
""",
                encoding="utf-8",
            )
            # missing published (non-fatal, listed in stdout report)
            (wiki_dir / "reports" / "RPT-NO-PUB.md").write_text(
                """---
id: RPT-NO-PUB
title: Missing Published
type: report
project: harbor-ledger
stage: 03-build
date: 2026-11-12
status: done
tags: [report]
links: [HUB-ROOT]
---
""",
                encoding="utf-8",
            )
            # draft with received > published -> allowed (not confirmed)
            (wiki_dir / "reports" / "RPT-DRAFT-QI.md").write_text(
                """---
id: RPT-DRAFT-QI
title: Draft Inverted Dates
type: report
stage: 03-build
date: 2026-11-10
received: 2026-11-25
published: 2026-11-10
status: open
tags: [report, draft]
links: [HUB-ROOT]
---
""",
                encoding="utf-8",
            )
            res = _run_validator(wiki_dir, data_dir)
            self.assertEqual(res.returncode, 0, msg=res.stderr)
            self.assertIn("RPT-NO-PUB", res.stdout)

    def test_12_invalid_scenarios_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wiki_dir, data_dir = _write_base_fixture(Path(tmp))
            (wiki_dir / "reuse").mkdir()
            (wiki_dir / "reuse" / "SOP-BAD-SCEN.md").write_text(
                """---
id: SOP-BAD-SCEN
title: Bad Scenario Ref
type: sop
date: 2026-11-08
published: 2026-11-08
status: done
tags: [sop]
scenarios: [no-such-scenario]
---
""",
                encoding="utf-8",
            )
            res = _run_validator(wiki_dir, data_dir)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("no-such-scenario", res.stderr)
            self.assertIn("SOP-BAD-SCEN", res.stderr)

    def test_13_translation_metadata_inheritance(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wiki_dir, data_dir = _write_base_fixture(Path(tmp))
            (wiki_dir / "reuse").mkdir()
            (wiki_dir / "reuse" / "SOP-0001.md").write_text(
                """---
id: SOP-0001
title: Standard Release SOP
type: sop
date: 2026-11-01
published: 2026-11-01
status: done
tags: [reuse, sop]
---
""",
                encoding="utf-8",
            )
            (wiki_dir / "reports" / "RPT-MIN.md").write_text(
                """---
id: RPT-MIN
title: Minimal Inheritance Base
type: report
project: harbor-ledger
stage: 03-build
system: n/a
date: 2026-11-10
received: 2026-11-06
published: 2026-11-10
uses: [SOP-0001]
status: done
tags: [report]
links: [HUB-ROOT]
---
""",
                encoding="utf-8",
            )
            # Minimal .zh.md defining only id, title, and nav_title inherits the rest
            (wiki_dir / "reports" / "RPT-MIN.zh.md").write_text(
                """---
id: RPT-MIN
title: 极简继承中文标题
nav_title: "极简继承"
---

# RPT-MIN: 极简继承中文标题
""",
                encoding="utf-8",
            )
            res = _run_validator(wiki_dir, data_dir)
            self.assertEqual(res.returncode, 0, msg=res.stderr)

            # Explicit mismatch must still fail
            (wiki_dir / "reports" / "RPT-MIN.zh.md").write_text(
                """---
id: RPT-MIN
title: 冲突日期中文标题
published: 2026-11-15
---
""",
                encoding="utf-8",
            )
            bad_res = _run_validator(wiki_dir, data_dir)
            self.assertNotEqual(bad_res.returncode, 0)
            self.assertIn("published", bad_res.stderr)

    def test_14_uses_target_id_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wiki_dir, data_dir = _write_base_fixture(Path(tmp))
            # Unknown asset ID in uses -> fails
            (wiki_dir / "reports" / "RPT-BAD-USE.md").write_text(
                """---
id: RPT-BAD-USE
title: Unknown Reuse Ref
type: report
project: beacon-ops
stage: 07-maintenance
system: OPG
date: 2026-11-15
published: 2026-11-15
uses: [SOP-9999]
status: done
tags: [report]
links: [SYS-OPG]
---
""",
                encoding="utf-8",
            )
            bad1 = _run_validator(wiki_dir, data_dir)
            self.assertNotEqual(bad1.returncode, 0)
            self.assertIn("SOP-9999", bad1.stderr)

            # Known non-reuse ID (RPT-BASE) in uses -> fails
            (wiki_dir / "reports" / "RPT-BAD-USE.md").write_text(
                """---
id: RPT-BAD-USE
title: Non-Reuse Target Ref
type: report
project: beacon-ops
stage: 07-maintenance
system: OPG
date: 2026-11-15
published: 2026-11-15
uses: [RPT-BASE]
status: done
tags: [report]
links: [SYS-OPG]
---
""",
                encoding="utf-8",
            )
            bad2 = _run_validator(wiki_dir, data_dir)
            self.assertNotEqual(bad2.returncode, 0)
            self.assertIn("RPT-BASE", bad2.stderr)
            self.assertIn("not a reusable asset", bad2.stderr)

    def test_15_missing_gitignored_raw_source_reports_by_default_and_fails_with_require_raw(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wiki_dir, data_dir = _write_base_fixture(Path(tmp))
            (wiki_dir / "reports" / "FF-LOCAL-RAW.md").write_text(
                """---
id: FF-LOCAL-RAW
title: Local Raw Incident
type: ff
project: beacon-ops
stage: 07-maintenance
system: OPG
date: 2026-11-28
received: 2026-11-28
published: 2026-11-28
status: closed
tags: [ff, opg]
links: [SYS-OPG]
severity: P3
root_cause: Synthetic local raw test
time_to_resolve: 1.0
recurrence: 1
source_format: eml
source_file: "raw/2026-11-29-local-only.eml"
---
""",
                encoding="utf-8",
            )
            default_res = _run_validator(wiki_dir, data_dir)
            self.assertEqual(default_res.returncode, 0, msg=default_res.stderr)
            self.assertIn("REPORT:", default_res.stdout)
            self.assertIn("raw/2026-11-29-local-only.eml", default_res.stdout)

            strict_res = _run_validator(wiki_dir, data_dir, extra_args=["--require-raw"])
            self.assertNotEqual(strict_res.returncode, 0)
            self.assertIn("does not exist on disk", strict_res.stderr)
            self.assertIn("raw/2026-11-29-local-only.eml", strict_res.stderr)

    def test_16_source_file_safety_rejects_escape_absolute_and_non_raw_prefix(self) -> None:
        bad_paths = [
            ("../../etc/passwd", "escapes repository root"),
            ("/etc/passwd", "escapes repository root"),
            ("scripts/build.sh", "must stay under 'raw/'"),
            ("raw", "must stay under 'raw/'"),
        ]
        for bad_sf, expected_msg in bad_paths:
            with self.subTest(source_file=bad_sf):
                with tempfile.TemporaryDirectory() as tmp:
                    wiki_dir, data_dir = _write_base_fixture(Path(tmp))
                    (wiki_dir / "reports" / "FF-BAD-SF.md").write_text(
                        f"""---
id: FF-BAD-SF
title: Bad Source File Path
type: ff
project: beacon-ops
stage: 07-maintenance
system: OPG
date: 2026-11-28
status: closed
tags: [ff]
links: [SYS-OPG]
severity: P3
root_cause: Synthetic path test
time_to_resolve: 0.0
recurrence: 1
source_format: manual
source_file: "{bad_sf}"
---
""",
                        encoding="utf-8",
                    )
                    res = _run_validator(wiki_dir, data_dir)
                    self.assertNotEqual(res.returncode, 0)
                    self.assertIn(expected_msg, res.stderr)


if __name__ == "__main__":
    unittest.main()
