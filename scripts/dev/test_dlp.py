import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_dlp import findings, inspect


class DlpTest(unittest.TestCase):
    def test_signatures(self):
        for value in ["sk-" + "x" * 40, "AKIA" + "Z" * 16, "-----BEGIN RSA " + "PRIVATE KEY-----",
                      "api_key=" + "x" * 28, "staff@" + "fictional-fixture.biz", "https://fixture-fixture.xyz",
                      "synthetic-fixture.corp", "10.0.0.7", "fd00::7"]:
            with self.subTest(value=value):
                self.assertTrue(list(findings(value)))
        self.assertFalse(list(findings("staff@example.com node.internal.example")))

    def test_output_isolation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            site = root / "site"
            site.mkdir()
            (root / "inbox").mkdir()
            (root / "inbox/private.txt").write_text("fixture processing output")
            (site / "renamed.txt").write_text("fixture processing output")
            (site / "notice.msg").write_bytes(b"fake")
            (site / "raw").mkdir()
            (site / "raw/notes.txt").write_text("private")
            (site / "index.html").write_text("ghp_" + "A" * 36)
            self.assertEqual({str(p) for p, _ in inspect(root, site)},
                             {"renamed.txt", "notice.msg", "raw", "raw/notes.txt", "index.html"})
