import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_dlp import findings, inspect
from check_precommit import check_draft_excerpts


class DlpTest(unittest.TestCase):
    def test_signatures_and_semver_exemption(self):
        for value in ["sk-" + "x" * 40, "AKIA" + "Z" * 16, "-----BEGIN RSA " + "PRIVATE KEY-----",
                      "api_key=" + "x" * 28, "staff@" + "fictional-fixture.biz", "https://fixture-fixture.xyz",
                      "synthetic-fixture.corp", "10.0.0.7", "fd00::7"]:
            with self.subTest(value=value):
                self.assertTrue(list(findings(value)))
        self.assertFalse(list(findings("staff@example.com node.internal.example")))
        for ver in ("v1.2.3.4", "v.1.2.3.4", "version 1.2.3.4", "release=10.2.3.4"):
            with self.subTest(ver=ver):
                self.assertFalse(list(findings(f"Upgrade note {ver} verified.")))

    def test_output_isolation_and_js_css_and_root_scanning(self):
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
            (site / "custom.js").write_text('const host = "https://fixture-fixture.xyz";')
            (site / "assets/stylesheets").mkdir(parents=True)
            (site / "assets/stylesheets/extra.css").write_text("/* 10.0.0.7 */")
            # Stock Material vendor bundle still checked for credentials, not vendor docs URLs
            (site / "assets/javascripts").mkdir(parents=True)
            (site / "assets/javascripts/bundle.abc123.min.js").write_text('var u="https://squidfunk.github.io";')
            self.assertEqual(
                {str(p) for p, _ in inspect(root, site)},
                {"renamed.txt", "notice.msg", "raw", "raw/notes.txt", "index.html", "custom.js", "assets/stylesheets/extra.css"},
            )

            (root / "wiki").mkdir()
            (root / "data").mkdir()
            (root / "raw").mkdir()
            (root / "mkdocs.yml").write_text("site_url: https://wwa-lab.github.io/project-lifecycle-wiki/\n")
            (root / "README.md").write_text("api_key=" + "z" * 28 + "\n")
            source_findings = {str(p): reason for p, reason in inspect(root)}
            self.assertNotIn("mkdocs.yml", source_findings)
            self.assertEqual(source_findings.get("README.md"), "credential signature")

    def test_precommit_blocks_draft_original_email_excerpt_and_allows_confirmed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ff_dir = root / "wiki" / "07-maintenance" / "ff"
            ff_dir.mkdir(parents=True)
            draft_ff = ff_dir / "FF-2026-9901.md"
            draft_ff.write_text(
                "---\nid: FF-2026-9901\ntitle: Draft\nstatus: open\ntags: [ff, draft]\n---\n\n"
                "## Original email excerpt\n\n```text\nraw body\n```\n",
                encoding="utf-8",
            )
            errs = check_draft_excerpts([draft_ff], repo_root=root)
            self.assertEqual(len(errs), 1)
            self.assertIn("Original email excerpt", errs[0])

            confirmed_ff = ff_dir / "FF-2026-9902.md"
            confirmed_ff.write_text(
                "---\nid: FF-2026-9902\ntitle: Confirmed\nstatus: closed\ntags: [ff]\n---\n\n"
                "## Original email excerpt\n\n```text\nsanitized\n```\n",
                encoding="utf-8",
            )
            self.assertEqual(check_draft_excerpts([confirmed_ff], repo_root=root), [])

            redacted_ff = ff_dir / "FF-2026-9903.md"
            redacted_ff.write_text(
                "---\nid: FF-2026-9903\ntitle: Redacted\nstatus: open\ntags: [ff, draft]\n---\n\n"
                "## Original email excerpt\n\n```text\n"
                "TODO (human): Summarize sanitized facts from archived raw/demo.eml "
                "(raw body withheld by --redact-excerpt).\n```\n",
                encoding="utf-8",
            )
            self.assertEqual(check_draft_excerpts([redacted_ff], repo_root=root), [])
