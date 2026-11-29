"""Lightweight pre-commit guard: run DLP, block unredacted draft email excerpts, and run unit tests."""

from __future__ import annotations

import argparse
from collections.abc import Iterable
import os
from pathlib import Path
import re
import subprocess
import sys

from _frontmatter import REPO_ROOT, parse_effective_frontmatter
from _portal_model import is_published
import check_dlp

EXCERPT_HEADING_RE = re.compile(r"(?im)^##\s+Original\s+email\s+excerpt\s*$")
NEXT_H2_RE = re.compile(r"(?m)^##\s+")
REDACTED_EXCERPT_MARKER = "(raw body withheld by --redact-excerpt)"


def _excerpt_is_redacted(body: str) -> bool:
    match = EXCERPT_HEADING_RE.search(body)
    if match is None:
        return True
    after_heading = body[match.end():]
    next_heading = NEXT_H2_RE.search(after_heading)
    section = after_heading[:next_heading.start()] if next_heading else after_heading
    return REDACTED_EXCERPT_MARKER in section


def check_draft_excerpts(paths: Iterable[Path], *, repo_root: Path = REPO_ROOT) -> list[str]:
    """Flag draft wiki pages that still retain an unredacted '## Original email excerpt' section."""
    root = repo_root.resolve()
    wiki_root = root / "wiki"
    mi_root = wiki_root / "mi"
    errors: list[str] = []
    for raw_path in paths:
        p = raw_path if raw_path.is_absolute() else (root / raw_path)
        if not p.is_file() or p.suffix.lower() != ".md":
            continue
        resolved = p.resolve()
        if not resolved.is_relative_to(wiki_root) or resolved.is_relative_to(mi_root):
            continue
        meta, body, err = parse_effective_frontmatter(resolved)
        if err is not None or meta is None:
            continue
        if not is_published(meta) and not _excerpt_is_redacted(body):
            rel = resolved.relative_to(root).as_posix()
            errors.append(
                f"{rel}: draft page still contains '## Original email excerpt' "
                "(sanitize or ingest with --redact-excerpt before committing; "
                "set PRODKB_ALLOW_DRAFT_EXCERPT=1 to bypass for fictional fixtures)"
            )
    return errors


def _staged_paths(repo_root: Path) -> list[Path]:
    proc = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACM", "-z"],
        cwd=repo_root,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        return []
    raw_items = [item for item in proc.stdout.split(b"\x00") if item]
    return [repo_root / item.decode("utf-8", errors="ignore") for item in raw_items]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--files",
        nargs="*",
        type=Path,
        default=None,
        help="Explicit paths to check for draft excerpts instead of git staged files",
    )
    parser.add_argument(
        "--allow-draft-excerpt",
        action="store_true",
        help="Allow draft pages containing '## Original email excerpt'",
    )
    parser.add_argument(
        "--skip-tests",
        action="store_true",
        help="Skip unittest discovery (run DLP + staged draft guard only)",
    )
    args = parser.parse_args(argv)

    dlp_errors = list(check_dlp.inspect(REPO_ROOT))
    if dlp_errors:
        for path, reason in dlp_errors:
            print(f"DLP blocked {path}: {reason}", file=sys.stderr)
        return 1

    allow_excerpt = args.allow_draft_excerpt or os.environ.get("PRODKB_ALLOW_DRAFT_EXCERPT") == "1"
    if not allow_excerpt:
        target_paths = args.files if args.files is not None else _staged_paths(REPO_ROOT)
        excerpt_errors = check_draft_excerpts(target_paths, repo_root=REPO_ROOT)
        if excerpt_errors:
            for msg in excerpt_errors:
                print(f"PRE-COMMIT BLOCKED: {msg}", file=sys.stderr)
            return 1

    if not args.skip_tests:
        res = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "scripts/dev", "-p", "test_*.py"],
            cwd=REPO_ROOT,
            check=False,
        )
        if res.returncode != 0:
            return res.returncode

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
