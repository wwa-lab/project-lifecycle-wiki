import sys
import unittest
from pathlib import Path

DEV_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = DEV_DIR.parent
for d in (SCRIPTS_DIR, DEV_DIR):
    if str(d) not in sys.path:
        sys.path.insert(0, str(d))

from build_portal import is_delivered
from verify_build_output import check_html_table_integrity


class EvidenceTest(unittest.TestCase):
    def test_systems_are_ledger_and_only_terminal_statuses_are_delivered(self):
        for status in ["done", "resolved", "closed", "planned", "at-risk", "in-progress"]:
            self.assertFalse(is_delivered(dict(type="system", status=status)))
            self.assertEqual(is_delivered(dict(type="task", status=status)), status in {"done", "resolved", "closed"})

    def test_table_integrity_checker_catches_column_mismatch_and_allows_colspan(self):
        bad_html = (
            '<table data-ev-table="project-stages">'
            "<thead><tr><th>Project</th><th>Stage</th><th>Total</th></tr></thead>"
            "<tbody><tr><td>Beacon</td><td>07</td><td>24</td><td>15</td><td>9</td></tr></tbody>"
            "</table>"
        )
        errs = check_html_table_integrity(bad_html, "evidence/index.html")
        self.assertEqual(len(errs), 1)
        self.assertIn("thead=3 != tbody=5", errs[0])

        good_html = (
            '<table data-ev-table="project-stages">'
            "<thead><tr><th>A</th><th>B</th><th>C</th><th>D</th><th>E</th></tr></thead>"
            '<tbody><tr><td>1</td><td>2</td><td>3</td><td>4</td><td>5</td></tr>'
            '<tr><td colspan="5">None</td></tr></tbody>'
            "</table>"
        )
        self.assertEqual(check_html_table_integrity(good_html, "evidence/index.html"), [])
