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
            src.write_text("Subject: HLG report\nDate: Tue, 24 Nov 2026 12:00:00 +0000\n\nHLG secret-body-text")
            cmd = [sys.executable, str(ROOT / "scripts/ingest_email.py"), str(src), "--dry-run"]
            for args, project, expected_subpath in [
                ([], "harbor-ledger", "wiki/projects/harbor-ledger/runbooks/"),
                (["--project", "beacon-ops"], "beacon-ops", "wiki/07-maintenance/runbooks/"),
            ]:
                result = subprocess.check_output(cmd + args, text=True)
                self.assertIn("project: " + project, result)
                self.assertIn("received: 2026-11-24", result)
                self.assertIn(expected_subpath, result)
            redacted = subprocess.check_output(cmd + ["--redact-excerpt"], text=True)
            self.assertNotIn("secret-body-text", redacted)
            self.assertIn("--redact-excerpt", redacted)
            self.assertNotEqual(subprocess.run(cmd + ["--project", "unknown"], capture_output=True).returncode, 0)
