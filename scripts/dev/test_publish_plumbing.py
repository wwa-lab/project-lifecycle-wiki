"""Git-plumbing gh-pages publish against a temporary bare origin."""

from __future__ import annotations

import hashlib
import os
import shlex
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
HELPER = REPO_ROOT / "scripts" / "publish_gh_pages.sh"


def _rmtree(path: Path) -> None:
    for child in path.iterdir():
        if child.is_dir() and not child.is_symlink():
            _rmtree(child)
        else:
            child.unlink()
    path.rmdir()


class TestPublishPlumbing(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.origin = self.root / "origin.git"
        self.repo = self.root / "local"
        self.site = self.repo / "site"
        self.origin.mkdir()
        self._git(self.root, "init", "--bare", str(self.origin))
        self._git(self.root, "init", "-b", "main", str(self.repo))
        self._git(self.repo, "config", "user.name", "Test Publisher")
        self._git(self.repo, "config", "user.email", "publisher@example.com")
        (self.repo / "README").write_text("content repo\n", encoding="utf-8")
        self._git(self.repo, "add", "README")
        self._git(self.repo, "commit", "-m", "init")
        self._git(self.repo, "remote", "add", "origin", str(self.origin))
        self._git(self.repo, "push", "origin", "HEAD:refs/heads/main")
        self.source_sha = self._git(self.repo, "rev-parse", "--short=7", "HEAD").stdout.strip()
        self._write_site("hello")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _env(self, extra: dict[str, str] | None = None) -> dict[str, str]:
        env = os.environ.copy()
        env.update(
            {
                "GIT_AUTHOR_NAME": "Test Publisher",
                "GIT_AUTHOR_EMAIL": "publisher@example.com",
                "GIT_COMMITTER_NAME": "Test Publisher",
                "GIT_COMMITTER_EMAIL": "publisher@example.com",
            }
        )
        if extra:
            env.update(extra)
        return env

    def _git(self, cwd: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", *args],
            cwd=cwd,
            check=check,
            capture_output=True,
            text=True,
            env=self._env(),
        )

    def _write_site(self, body: str, symlink: bool = False) -> None:
        if self.site.exists():
            for child in self.site.iterdir():
                if child.is_dir() and not child.is_symlink():
                    _rmtree(child)
                else:
                    child.unlink()
        else:
            self.site.mkdir(parents=True)
        (self.site / "index.html").write_text(
            f"<html><body>{body}</body></html>\n", encoding="utf-8"
        )
        (self.site / "sitemap.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?><urlset></urlset>\n',
            encoding="utf-8",
        )
        (self.site / ".nojekyll").write_text("", encoding="utf-8")
        assets = self.site / "assets"
        assets.mkdir(exist_ok=True)
        (assets / "app.css").write_text(f"/* {body} */\n", encoding="utf-8")
        if symlink:
            link = self.site / "alias.html"
            if link.exists() or link.is_symlink():
                link.unlink()
            os.symlink("index.html", link)

    def _run_helper(
        self,
        *extra: str,
        hook: Path | None = None,
    ) -> subprocess.CompletedProcess[str]:
        env = self._env()
        if hook is not None:
            env["PRODKB_PUBLISH_BEFORE_PUSH_HOOK"] = str(hook)
        cmd = [
            "bash",
            str(HELPER),
            "--repo",
            str(self.repo),
            "--site",
            str(self.site),
            "--remote",
            "origin",
            "--source-sha",
            self.source_sha,
            *extra,
        ]
        return subprocess.run(cmd, cwd=self.repo, capture_output=True, text=True, env=env)

    def _snapshot(self) -> tuple[str, str, str, str | None]:
        head = self._git(self.repo, "rev-parse", "HEAD").stdout.strip()
        branch = self._git(self.repo, "symbolic-ref", "HEAD").stdout.strip()
        status = self._git(self.repo, "status", "--porcelain").stdout
        index = Path(self._git(self.repo, "rev-parse", "--git-path", "index").stdout.strip())
        if not index.is_absolute():
            index = self.repo / index
        digest = hashlib.sha256(index.read_bytes()).hexdigest() if index.is_file() else None
        return head, branch, status, digest

    def _origin_has_gh_pages(self) -> bool:
        result = self._git(self.origin, "show-ref", "--verify", "refs/heads/gh-pages", check=False)
        return result.returncode == 0

    def _origin_sha(self) -> str:
        return self._git(self.origin, "rev-parse", "refs/heads/gh-pages").stdout.strip()

    def _origin_files(self) -> list[str]:
        return self._git(self.origin, "ls-tree", "-r", "--name-only", "refs/heads/gh-pages").stdout.splitlines()

    def test_first_publish(self) -> None:
        before = self._snapshot()
        result = self._run_helper("--publish")
        combined = result.stdout + "\n" + result.stderr
        self.assertEqual(result.returncode, 0, combined)
        self.assertTrue(self._origin_has_gh_pages(), combined)
        files = self._origin_files()
        self.assertIn(".nojekyll", files)
        self.assertIn("index.html", files)
        self.assertIn("sitemap.xml", files)
        self.assertIn("assets/app.css", files)
        message = self._git(self.origin, "log", "-1", "--format=%s", "refs/heads/gh-pages").stdout.strip()
        self.assertEqual(message, f"Publish site from {self.source_sha} via scripts/publish.sh")
        parent_count = int(
            self._git(self.origin, "rev-list", "--count", "refs/heads/gh-pages").stdout.strip()
        )
        self.assertEqual(parent_count, 1)
        self.assertEqual(self._snapshot(), before)
        self.assertEqual(before[1], "refs/heads/main")

    def test_idempotent_skip(self) -> None:
        first = self._run_helper("--publish")
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        sha = self._origin_sha()
        before = self._snapshot()
        second = self._run_helper("--publish")
        combined = second.stdout + "\n" + second.stderr
        self.assertEqual(second.returncode, 0, combined)
        self.assertRegex(combined, r"SKIP: site tree identical")
        self.assertEqual(self._origin_sha(), sha)
        self.assertEqual(self._snapshot(), before)

    def test_lease_rejection_when_remote_moved(self) -> None:
        first = self._run_helper("--publish")
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        original = self._origin_sha()
        hook = self.root / "move-remote.sh"
        hook.write_text(
            "\n".join(
                [
                    "#!/usr/bin/env bash",
                    "set -euo pipefail",
                    f"ORIGIN={shlex.quote(str(self.origin))}",
                    'OLD="$(git --git-dir="$ORIGIN" rev-parse refs/heads/gh-pages)"',
                    (
                        "NEW=$(GIT_AUTHOR_NAME=mover GIT_AUTHOR_EMAIL=mover@example.com "
                        "GIT_COMMITTER_NAME=mover GIT_COMMITTER_EMAIL=mover@example.com "
                        'git --git-dir="$ORIGIN" commit-tree "${OLD}^{tree}" -p "$OLD" '
                        '-m "unrelated remote move")'
                    ),
                    'git --git-dir="$ORIGIN" update-ref refs/heads/gh-pages "$NEW"',
                    "",
                ]
            ),
            encoding="utf-8",
        )
        hook.chmod(hook.stat().st_mode | stat.S_IEXEC)
        self._write_site("changed-after-move")
        before = self._snapshot()
        result = self._run_helper("--publish", hook=hook)
        combined = result.stdout + "\n" + result.stderr
        self.assertNotEqual(result.returncode, 0, combined)
        self.assertRegex(combined, r"force-with-lease rejected|lease")
        moved_msg = self._git(self.origin, "log", "-1", "--format=%s", "refs/heads/gh-pages").stdout.strip()
        self.assertEqual(moved_msg, "unrelated remote move")
        self.assertNotEqual(self._origin_sha(), original)
        self.assertEqual(self._snapshot(), before)

    def test_symlink_rejection(self) -> None:
        self._write_site("with-symlink", symlink=True)
        before = self._snapshot()
        result = self._run_helper("--publish")
        combined = result.stdout + "\n" + result.stderr
        self.assertNotEqual(result.returncode, 0, combined)
        self.assertRegex(combined, r"symlinks are not allowed|mode 120000")
        self.assertFalse(self._origin_has_gh_pages())
        self.assertEqual(self._snapshot(), before)


if __name__ == "__main__":
    unittest.main()
