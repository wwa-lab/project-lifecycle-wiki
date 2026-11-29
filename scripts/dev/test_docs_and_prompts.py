from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class DocsAndPromptsConsistencyTests(unittest.TestCase):
    def test_github_prompts_align_with_v11_scripts_and_flags(self) -> None:
        prompts_dir = ROOT / ".github" / "prompts"
        expected_scripts = {
            "ingest-ff-mail.prompt.md": ("ingest_email.py", "promote_entry.py", "build.sh", "--project", "--dry-run", "--redact-excerpt"),
            "new-query-case.prompt.md": ("ingest_email.py", "close_runbook.py", "promote_entry.py", "build.sh", "--project", "--dry-run"),
            "close-runbook.prompt.md": ("close_runbook.py", "promote_entry.py", "build.sh", "--uses", "--received"),
            "weekly-report.prompt.md": ("weekly_report.py", "promote_entry.py", "build.sh", "--project", "--week-ending"),
        }
        for filename, tokens in expected_scripts.items():
            content = (prompts_dir / filename).read_text(encoding="utf-8")
            for token in tokens:
                self.assertIn(token, content, msg=f"{filename} missing {token}")

    def test_reuse_prompts_and_github_prompts_share_core_cli_contracts(self) -> None:
        reuse_pr = {
            "PR-0001.md": ("ingest_email.py", "close_runbook.py", "promote_entry.py", "build.sh", "--project", ".github/prompts/new-query-case.prompt.md"),
            "PR-0002.md": ("weekly_report.py", "build.sh", "verify_build_output.py", "--project", ".github/prompts/weekly-report.prompt.md"),
            "PR-0003.md": ("validate_frontmatter.py", "FLOW-0001", "SKILL-0003", "{{PROJECT_ID}}"),
        }
        for filename, tokens in reuse_pr.items():
            content = (ROOT / "wiki" / "reuse" / filename).read_text(encoding="utf-8")
            for token in tokens:
                self.assertIn(token, content, msg=f"{filename} missing {token}")
                if token.startswith(".github/prompts/"):
                    self.assertTrue((ROOT / token).is_file(), msg=f"Missing linked prompt {token}")

        referenced_scripts = [
            "scripts/ingest_email.py",
            "scripts/close_runbook.py",
            "scripts/promote_entry.py",
            "scripts/weekly_report.py",
            "scripts/validate_frontmatter.py",
            "scripts/build.sh",
            "scripts/dev/verify_build_output.py",
        ]
        for rel in referenced_scripts:
            self.assertTrue((ROOT / rel).is_file(), msg=f"Missing referenced script {rel}")

    def test_readme_en_and_zh_are_current_and_free_of_stale_claims(self) -> None:
        stale_tokens = (
            "(6 steps)",
            "（6 步）",
            "--no-site-build",
            "placeholders (v1)",
            "占位页（v1）",
        )
        required_tokens = (
            "requirements.lock",
            "promote_entry.py",
            "verify_build_output.py",
            "--require-raw",
            "docs/archive/",
        )
        for name in ("README.md", "README.zh-CN.md"):
            text = (ROOT / name).read_text(encoding="utf-8")
            for stale in stale_tokens:
                self.assertNotIn(stale, text, msg=f"{name} contains stale token {stale!r}")
            for req in required_tokens:
                self.assertIn(req, text, msg=f"{name} missing required token {req!r}")


if __name__ == "__main__":
    unittest.main()
