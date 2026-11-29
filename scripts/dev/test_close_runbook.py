"""Tests for scripts/close_runbook.py multi-project discovery, --uses/--received, draft cleanup, and rollback."""

from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import close_runbook  # noqa: E402
from _frontmatter import parse_frontmatter  # noqa: E402


class TestCloseRunbookAlignment(unittest.TestCase):
    def test_closes_multi_project_runbook_with_uses_received_draft_cleanup_and_rollback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for folder in ("data", "wiki", "raw", "inbox"):
                shutil.copytree(REPO_ROOT / folder, root / folder)

            rb_dir = root / "wiki" / "projects" / "harbor-ledger" / "runbooks"
            rb_dir.mkdir(parents=True, exist_ok=True)
            rb_en = rb_dir / "RB-0099.md"
            rb_zh = rb_dir / "RB-0099.zh.md"

            rb_en_orig = """---
id: RB-0099
title: "[Query][HLG] Reconciliation cutoff check"
stage: 07-maintenance
type: runbook
system: HLG
project: harbor-ledger
date: 2026-11-28
status: open
draft: true
tags:
  - query
  - hlg
  - draft
  - wip
links:
  - SYS-HLG
severity: P3
root_cause: TBD
time_to_resolve: 0.0
recurrence: 1
source_format: manual
---

# RB-0099: Reconciliation cutoff check

## Result fed back

TODO (human): Paste sanitized output.

## Resolution

TODO (human): Record final resolution.
"""
            rb_zh_orig = """---
id: RB-0099
title: "HLG 对账截点核查"
status: open
draft: true
tags:
  - query
  - wip
---

# RB-0099: HLG 对账截点核查
"""
            rb_en.write_text(rb_en_orig, encoding="utf-8")
            rb_zh.write_text(rb_zh_orig, encoding="utf-8")

            res_file = root / "inbox" / "rb99-result.txt"
            res_file.write_text("row_count = 42\nstatus = OK\n", encoding="utf-8")

            # Invalid --uses must fail validation and roll back both .md and .zh.md
            rc_bad = close_runbook.main(
                [
                    "RB-0099",
                    "--result-file",
                    str(res_file),
                    "--resolution",
                    "Confirmed cutoff aligned.",
                    "--received",
                    "2026-11-27",
                    "--published",
                    "2026-11-28",
                    "--uses",
                    "SOP-9999",
                    "--wiki",
                    str(root / "wiki"),
                    "--data",
                    str(root / "data"),
                ]
            )
            self.assertNotEqual(rc_bad, 0)
            self.assertEqual(rb_en.read_text(encoding="utf-8"), rb_en_orig)
            self.assertEqual(rb_zh.read_text(encoding="utf-8"), rb_zh_orig)

            # Valid close with --received, --published, and repeatable --uses
            rc_ok = close_runbook.main(
                [
                    "RB-0099",
                    "--result-file",
                    str(res_file),
                    "--resolution",
                    "Confirmed cutoff aligned via read-only HLG view.",
                    "--ttr",
                    "1.5",
                    "--root-cause",
                    "Synthetic cutoff lag on hlg-db-01.internal.example",
                    "--received",
                    "2026-11-27",
                    "--published",
                    "2026-11-28",
                    "--uses",
                    "SOP-0002",
                    "--uses",
                    "SKILL-0001",
                    "--wiki",
                    str(root / "wiki"),
                    "--data",
                    str(root / "data"),
                ]
            )
            self.assertEqual(rc_ok, 0)

            meta_en, body_en, err_en = parse_frontmatter(rb_en)
            self.assertIsNone(err_en)
            self.assertEqual(meta_en["status"], "closed")
            self.assertNotIn("draft", meta_en)
            self.assertEqual(meta_en["tags"], ["query", "hlg"])
            self.assertEqual(str(meta_en["received"]), "2026-11-27")
            self.assertEqual(str(meta_en["published"]), "2026-11-28")
            self.assertEqual(meta_en["uses"], ["SOP-0002", "SKILL-0001"])
            self.assertEqual(meta_en["time_to_resolve"], 1.5)
            self.assertIn("row_count = 42", body_en)

            meta_zh, _, err_zh = parse_frontmatter(rb_zh)
            self.assertIsNone(err_zh)
            self.assertEqual(meta_zh["status"], "closed")
            self.assertNotIn("draft", meta_zh)
            self.assertEqual(meta_zh["tags"], ["query"])


if __name__ == "__main__":
    unittest.main()
