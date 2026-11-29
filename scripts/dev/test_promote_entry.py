from datetime import date
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from promote_entry import promote
from _frontmatter import parse_frontmatter


class PromotionTest(unittest.TestCase):
    def test_reviewed_pairs_and_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wiki = root / "wiki"
            shutil.copytree(ROOT / "wiki", wiki)
            for folder in ("raw", "inbox"):
                shutil.copytree(ROOT / folder, root / folder)
            for entry in ("FF-2026-0006", "KN-0005", "PR-0004", "DSC-0003"):
                path = next(wiki.rglob(entry + ".md"))
                original = path.read_bytes()
                args = (entry, date(2026, 11, 24), date(2026, 11, 30))
                with self.assertRaises(ValueError):
                    promote(*args, "unknown-project", wiki, ROOT / "data")
                self.assertEqual(path.read_bytes(), original)
                promote(*args, "beacon-ops", wiki, ROOT / "data", uses=["SOP-0002"])
                meta, _, _ = parse_frontmatter(path)
                self.assertIn("SOP-0002", meta["uses"])
                self.assertIn(meta["status"], ("done", "closed"))
                self.assertNotIn("draft", meta["tags"])
