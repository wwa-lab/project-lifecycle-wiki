"""Unit tests for Stage 01 rename (01-budget -> 01-estimation) in validate_frontmatter."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import validate_frontmatter as vf  # noqa: E402


def _make_stage_index_meta(stage: str) -> dict[str, object]:
    return {
        "id": "IDX-01-ESTIMATION",
        "title": "01 Estimation",
        "stage": stage,
        "type": "stage-index",
        "system": "n/a",
        "date": "2026-11-27",
        "status": "planned",
        "tags": ["sdlc", "estimation"],
        "links": ["HUB-ROOT"],
    }


class TestStageRenameValidation(unittest.TestCase):
    def test_allowed_stages_uses_01_estimation_not_01_budget(self) -> None:
        self.assertIn("01-estimation", vf.ALLOWED_STAGES)
        self.assertNotIn("01-budget", vf.ALLOWED_STAGES)

    def test_validate_record_accepts_01_estimation(self) -> None:
        errors = vf.validate_record(
            "wiki/01-estimation/index.md",
            _make_stage_index_meta("01-estimation"),
            allowed_systems={"n/a"},
        )
        self.assertEqual(errors, [])

    def test_validate_record_rejects_01_budget_with_rename_hint(self) -> None:
        for bad_stage in ("01-budget", " 01-budget "):
            with self.subTest(bad_stage=bad_stage):
                errors = vf.validate_record(
                    "wiki/01-budget/index.md",
                    _make_stage_index_meta(bad_stage),
                    allowed_systems={"n/a"},
                )
                self.assertEqual(len(errors), 1)
                self.assertIn("01-budget", errors[0])
                self.assertIn("01-estimation", errors[0])

    def test_validate_record_rejects_unknown_stage(self) -> None:
        errors = vf.validate_record(
            "wiki/99-unknown/index.md",
            _make_stage_index_meta("99-unknown"),
            allowed_systems={"n/a"},
        )
        self.assertEqual(len(errors), 1)
        self.assertIn("invalid 'stage'", errors[0])
        self.assertIn("allowed=", errors[0])


if __name__ == "__main__":
    unittest.main()
