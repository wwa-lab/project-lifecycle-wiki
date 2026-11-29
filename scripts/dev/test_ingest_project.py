import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class IngestTest(unittest.TestCase):
    def test_inferred_project_received_and_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "ledger.eml"
            src.write_text("Subject: HLG report\nDate: Tue, 24 Nov 2026 12:00:00 +0000\n\nHLG")
            cmd = [sys.executable, str(ROOT / "scripts/ingest_email.py"), str(src), "--dry-run"]
            for args, project in [([], "harbor-ledger"), (["--project", "beacon-ops"], "beacon-ops")]:
                result = subprocess.check_output(cmd + args, text=True)
                self.assertIn("project: " + project, result)
                self.assertIn("received: 2026-11-24", result)
            self.assertNotEqual(subprocess.run(cmd + ["--project", "unknown"], capture_output=True).returncode, 0)
