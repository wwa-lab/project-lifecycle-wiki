"""Close a draft Runbook by injecting operator-fed query results and resolution."""

from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

import yaml

from _frontmatter import (
    WIKI_DIR,
    date_to_str,
    escape_md_text,
    fenced_code_block,
    normalize_date,
    parse_frontmatter,
    strip_control_chars,
)
from _portal_config import DEFAULT_DATA_DIR, PortalConfigError, load_projects
import sync_nav
import validate_frontmatter

RUNBOOKS_DIR = WIKI_DIR / "07-maintenance" / "runbooks"
H2_LINE_RE = re.compile(r"^##\s+(.+?)\s*$")
FENCE_OPEN_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
FENCE_CLOSE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})[ \t]*$")


def dump_frontmatter(meta: dict[str, Any]) -> str:
    dumped = yaml.safe_dump(
        meta,
        sort_keys=False,
        allow_unicode=True,
        default_flow_style=False,
    ).strip()
    return f"---\n{dumped}\n---"


def _find_h2_sections(body: str) -> list[tuple[str, int, int]]:
    """Return (heading, line_start, line_end_no_eol) for ## headings outside fenced code blocks."""
    sections: list[tuple[str, int, int]] = []
    fence_char = ""
    fence_len = 0
    pos = 0

    for line in body.splitlines(keepends=True):
        line_no_eol = line.rstrip("\r\n")
        if fence_char:
            close_m = FENCE_CLOSE_RE.match(line_no_eol)
            if close_m and close_m.group(1)[0] == fence_char and len(close_m.group(1)) >= fence_len:
                fence_char = ""
                fence_len = 0
        else:
            open_m = FENCE_OPEN_RE.match(line_no_eol)
            if open_m:
                marker, info = open_m.group(1), open_m.group(2)
                if marker[0] == "~" or "`" not in info:
                    fence_char = marker[0]
                    fence_len = len(marker)
                    pos += len(line)
                    continue
            h2_m = H2_LINE_RE.match(line_no_eol)
            if h2_m:
                sections.append((h2_m.group(1).strip(), pos, pos + len(line_no_eol)))
        pos += len(line)

    return sections


def update_section(body: str, heading: str, new_content: str) -> str:
    sections = _find_h2_sections(body)
    target_idx = None
    for idx, (sec_heading, _start, _end) in enumerate(sections):
        if sec_heading.lower() == heading.strip().lower():
            target_idx = idx
            break

    replacement_block = f"\n\n{new_content.strip()}\n\n"

    if target_idx is None:
        return body.rstrip() + f"\n\n## {heading}{replacement_block}".rstrip() + "\n"

    sec_start = sections[target_idx][2]
    sec_end = sections[target_idx + 1][1] if target_idx + 1 < len(sections) else len(body)
    existing = body[sec_start:sec_end].strip()

    # Replace placeholder TODO lines; if real content already exists, append new content.
    non_todo_lines = [
        ln for ln in existing.splitlines() if ln.strip() and "TODO (human)" not in ln
    ]
    if not existing or not non_todo_lines:
        final_block = replacement_block
    else:
        final_block = f"\n\n{existing}\n\n{new_content.strip()}\n\n"

    updated = body[:sec_start] + final_block + body[sec_end:]
    return updated.rstrip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Close a draft runbook with human-fed query results and resolution."
    )
    parser.add_argument("runbook_id", help="Runbook ID or path (e.g. RB-0004 or wiki/.../RB-0004.md)")
    parser.add_argument(
        "--result-file",
        required=True,
        type=Path,
        help="Path to text file containing human-fed read-only query results",
    )
    parser.add_argument(
        "--resolution",
        required=True,
        help="Final resolution summary text",
    )
    parser.add_argument(
        "--ttr",
        type=float,
        default=None,
        help="Optional time_to_resolve in hours (>= 0)",
    )
    parser.add_argument(
        "--root-cause",
        default=None,
        help="Optional verified root_cause string",
    )
    parser.add_argument(
        "--project",
        default=None,
        help="Target project ID (defaults to existing meta['project'] or defaults.weekly_report_project)",
    )
    parser.add_argument(
        "--published",
        default=None,
        help="Explicit publication date YYYY-MM-DD (defaults to existing published/date/today)",
    )
    args = parser.parse_args()

    raw_name = Path(args.runbook_id).name
    if not raw_name or raw_name in {".", ".."}:
        print(f"ERROR: Invalid runbook identifier: {args.runbook_id!r}", file=sys.stderr)
        return 1
    rb_name = raw_name if raw_name.endswith(".md") else f"{raw_name}.md"
    runbooks_dir = RUNBOOKS_DIR.resolve()
    rb_path = (runbooks_dir / rb_name).resolve()
    if rb_path.parent != runbooks_dir or not rb_path.exists() or not rb_path.is_file():
        print(f"ERROR: Runbook not found: {rb_path}", file=sys.stderr)
        return 1

    if not args.result_file.exists() or not args.result_file.is_file():
        print(f"ERROR: Result file not found: {args.result_file}", file=sys.stderr)
        return 1

    if args.ttr is not None and args.ttr < 0:
        print(f"ERROR: --ttr must be >= 0 (got {args.ttr})", file=sys.stderr)
        return 1

    if args.root_cause is not None and not args.root_cause.strip():
        print("ERROR: --root-cause must be a non-empty string", file=sys.stderr)
        return 1

    if not args.resolution.strip():
        print("ERROR: --resolution must be a non-empty string", file=sys.stderr)
        return 1

    result_text = args.result_file.read_text(encoding="utf-8").strip()
    if not result_text:
        print(f"ERROR: Result file is empty: {args.result_file}", file=sys.stderr)
        return 1

    meta, body, err = parse_frontmatter(rb_path)
    if err or meta is None:
        print(f"ERROR: Failed to parse front matter in {rb_path}: {err}", file=sys.stderr)
        return 1

    if meta.get("type") != "runbook":
        print(
            f"ERROR: Target file {rb_path} has type={meta.get('type')!r}, expected 'runbook'.",
            file=sys.stderr,
        )
        return 1

    try:
        projects_cfg = load_projects(DEFAULT_DATA_DIR / "projects.yaml")
    except PortalConfigError as exc:
        print(f"ERROR: Failed to load projects config:\n{exc}", file=sys.stderr)
        return 1

    target_project = (
        args.project.strip()
        if args.project
        else (str(meta.get("project") or "").strip() or projects_cfg.weekly_report_project)
    )
    if target_project not in projects_cfg.by_id:
        print(
            f"ERROR: Unknown project {target_project!r}; configured={list(projects_cfg.project_ids)}",
            file=sys.stderr,
        )
        return 1

    if args.published is not None:
        pub_date = normalize_date(args.published)
        if pub_date is None:
            print(f"ERROR: --published must be YYYY-MM-DD (got {args.published!r})", file=sys.stderr)
            return 1
        published_str = pub_date.isoformat()
    else:
        existing_pub = normalize_date(meta.get("published"))
        existing_date = normalize_date(meta.get("date"))
        published_str = (existing_pub or existing_date or dt.date.today()).isoformat()

    meta["project"] = target_project
    meta["published"] = published_str
    meta["status"] = "closed"
    tags = list(meta.get("tags") or [])
    meta["tags"] = [t for t in tags if str(t) != "draft"]

    if args.ttr is not None:
        meta["time_to_resolve"] = round(args.ttr, 2)
    if args.root_cause is not None:
        meta["root_cause"] = strip_control_chars(args.root_cause, preserve_newlines=False)

    rel_path = rb_path.relative_to(WIKI_DIR.parent.resolve()).as_posix()
    allowed_systems = validate_frontmatter.discover_system_codes() | {"n/a"}
    pre_errors = validate_frontmatter.validate_record(
        rel_path,
        meta,
        allowed_systems=allowed_systems,
        configured_projects=set(projects_cfg.project_ids),
    )
    if pre_errors:
        print("ERROR: Front matter validation failed before writing:", file=sys.stderr)
        for msg in pre_errors:
            print(f"  - {msg}", file=sys.stderr)
        return 1

    result_block = fenced_code_block(result_text, lang="text")
    resolution_block = escape_md_text(args.resolution.strip())
    updated_body = update_section(body, "Result fed back", result_block)
    updated_body = update_section(updated_body, "Resolution", resolution_block)

    dumped_fm = dump_frontmatter(meta)
    try:
        yaml.safe_load(dumped_fm.strip("-\n"))
    except yaml.YAMLError as exc:
        print(f"ERROR: Generated front matter is invalid YAML: {exc}", file=sys.stderr)
        return 1

    new_text = dumped_fm + "\n\n" + updated_body.lstrip("\n")
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=runbooks_dir,
            prefix=f".{rb_path.stem}.",
            suffix=".tmp",
            delete=False,
        ) as tf:
            tf.write(new_text)
            tmp_path = Path(tf.name)
        os.replace(tmp_path, rb_path)
    finally:
        if tmp_path is not None and tmp_path.exists():
            tmp_path.unlink(missing_ok=True)

    rc = validate_frontmatter.main()
    if rc != 0:
        print(f"ERROR: Front matter validation failed after updating {rb_path}", file=sys.stderr)
        return rc

    sync_nav.sync_all()
    print(f"Closed runbook {meta.get('id', rb_path.stem)}: {rb_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
