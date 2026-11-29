import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build_portal import is_delivered


class EvidenceTest(unittest.TestCase):
    def test_systems_are_ledger_and_only_terminal_statuses_are_delivered(self):
        for status in ["done", "resolved", "closed", "planned", "at-risk", "in-progress"]:
            self.assertFalse(is_delivered(dict(type="system", status=status)))
            self.assertEqual(is_delivered(dict(type="task", status=status)), status in {"done", "resolved", "closed"})
