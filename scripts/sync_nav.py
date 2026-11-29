"""Synchronize mkdocs.yml (EN & ZH nav blocks) and 07-maintenance index tables from disk.

Note: `sync_mkdocs_nav()` rewrites ONLY the `# BEGIN GENERATED:ZH_NAV` block and the
top-level `nav:` block in `mkdocs.yml`, preserving all other configuration unchanged.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path
from typing import Any

from _frontmatter import (
    REPO_ROOT,
    WIKI_DIR,
    date_to_str,
    escape_md_inline,
    is_translation_file,
    parse_frontmatter,
    sanitize_title_text,
)

MKDOCS_YML = REPO_ROOT / "mkdocs.yml"
MAINT_DIR = WIKI_DIR / "07-maintenance"
MAINT_INDEX_EN = MAINT_DIR / "index.md"
MAINT_INDEX_ZH = MAINT_DIR / "index.zh.md"
PROJECT_DIR = WIKI_DIR / "project"

DEFAULT_NAV_LIMIT = 20

NAV_HEADER_RE = re.compile(r"^nav:\s*(?:#.*)?$")
TOP_LEVEL_KEY_RE = re.compile(r"^[A-Za-z0-9_.-]+\s*:")
YAML_SPECIAL_RE = re.compile(r'[:#\[\]{}"\'*&!|>%@`<]')

ZH_NAV_BEGIN = "# BEGIN GENERATED:ZH_NAV"
ZH_NAV_END = "# END GENERATED:ZH_NAV"

RB_BEGIN = "<!-- BEGIN GENERATED:RUNBOOKS -->"
RB_END = "<!-- END GENERATED:RUNBOOKS -->"
FF_BEGIN = "<!-- BEGIN GENERATED:FF -->"
FF_END = "<!-- END GENERATED:FF -->"
LATEST_RPT_BEGIN = "<!-- BEGIN GENERATED:LATEST_REPORT -->"
LATEST_RPT_END = "<!-- END GENERATED:LATEST_REPORT -->"


def strip_tag_and_id_affixes(title: str) -> str:
    """Sanitise and strip leading [tags] and trailing (IDs) from a page title."""
    sanitized = sanitize_title_text(title or "")
    cleaned = re.sub(r"^(\s*\[[^\]]*\]\s*)+", "", sanitized)
    cleaned = re.sub(r"\s*\([^)]*\)\s*$", "", cleaned)
    return " ".join(cleaned.split()).strip()


def format_nav_label(doc_id: str, title: str, max_title_len: int = 40) -> str:
    """Format a sanitised concise nav label as '<id> <short title>' without duplicating id."""
    collapsed = sanitize_title_text(title)
    if collapsed.lower().startswith(doc_id.lower()):
        remainder = collapsed[len(doc_id) :].lstrip(" :-—")
        collapsed = remainder or collapsed
    if len(collapsed) > max_title_len:
        collapsed = collapsed[: max_title_len - 1].rstrip() + "…"
    return f"{doc_id} {collapsed}".strip() if collapsed else doc_id


def short_en_title(doc_id: str, title: str, max_len: int = 40) -> str:
    """Derive a sanitised concise English title without leading [tags] or trailing (IDs)."""
    sanitized = sanitize_title_text(title or "")
    stripped = strip_tag_and_id_affixes(sanitized) or sanitized
    if stripped.lower().startswith(doc_id.lower()):
        remainder = stripped[len(doc_id) :].lstrip(" :-—")
        stripped = remainder or stripped
    if len(stripped) > max_len:
        stripped = stripped[: max_len - 1].rstrip() + "…"
    return stripped or doc_id


def yaml_nav_key(label: str) -> str:
    """Sanitise and quote a nav mapping key if it contains YAML-special syntax or edge whitespace."""
    cleaned = sanitize_title_text(label)
    if not cleaned or cleaned != label.strip() or YAML_SPECIAL_RE.search(cleaned) or cleaned.startswith(("-", "?")):
        return json.dumps(cleaned, ensure_ascii=False)
    return cleaned


def scan_folder(folder: Path) -> list[dict[str, Any]]:
    """Scan default-language Markdown files in folder and sort deterministically by id."""
    items: list[dict[str, Any]] = []
    if not folder.exists():
        return items
    for path in sorted(folder.glob("*.md")):
        if is_translation_file(path):
            continue
        meta, _body, err = parse_frontmatter(path)
        if err or meta is None:
            meta = {}
        doc_id = str(meta.get("id") or path.stem)
        title = str(meta.get("title") or path.stem)
        nav_title = str(meta.get("nav_title") or "").strip()
        nav_title_en = str(meta.get("nav_title_en") or "").strip()
        items.append(
            {
                "id": doc_id,
                "title": title,
                "nav_title": nav_title,
                "nav_title_en": nav_title_en,
                "system": str(meta.get("system") or "n/a"),
                "severity": str(meta.get("severity") or "-"),
                "status": str(meta.get("status") or "-"),
                "recurrence": meta.get("recurrence", "-"),
                "date": date_to_str(meta.get("date")),
                "rel_wiki": path.relative_to(WIKI_DIR).as_posix(),
                "rel_maint": path.relative_to(MAINT_DIR).as_posix()
                if MAINT_DIR in path.parents
                else path.relative_to(WIKI_DIR).as_posix(),
                "filename": path.name,
            }
        )
    items.sort(key=lambda r: (r["id"], r["filename"]))
    return items


def sort_latest_first(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return items sorted by date desc (missing dates last), then id asc."""
    ordered = sorted(items, key=lambda r: (r["id"], r["filename"]))
    ordered.sort(key=lambda r: (r["date"] != "-", r["date"]), reverse=True)
    return ordered


def en_label(item: dict[str, Any]) -> str:
    short = item["nav_title_en"] or short_en_title(item["id"], item["title"], max_len=40)
    return format_nav_label(item["id"], short, max_title_len=40)


def zh_label(item: dict[str, Any]) -> str:
    return format_nav_label(item["id"], item["nav_title"] or item["title"], max_title_len=44)


def build_nav_block_en(nav_limit: int = DEFAULT_NAV_LIMIT) -> list[str]:
    systems = scan_folder(MAINT_DIR / "systems")
    runbooks = sort_latest_first(scan_folder(MAINT_DIR / "runbooks"))
    ffs = sort_latest_first(scan_folder(MAINT_DIR / "ff"))
    milestones = scan_folder(PROJECT_DIR / "milestones")
    tasks = scan_folder(PROJECT_DIR / "tasks")
    reports = sort_latest_first(scan_folder(PROJECT_DIR / "reports"))

    rb_shown = runbooks[:nav_limit]
    ff_shown = ffs[:nav_limit]

    lines: list[str] = [
        "nav:",
        "  # Auto-generated nav block by scripts/sync_nav.py (preserves hub/stage/MI structure)",
        "  - Home: index.md",
        "  - SDLC Stages:",
        "      - 01 Estimation: 01-estimation/index.md",
        "      - 02 Discovery: 02-discovery/index.md",
        "      - 03 Build: 03-build/index.md",
        "      - 04 Testing: 04-testing/index.md",
        "      - 05 Deployment: 05-deployment/index.md",
        "      - 06 Implementation: 06-implementation/index.md",
        "      - 07 Maintenance:",
        "          - Overview: 07-maintenance/index.md",
        "          - Systems:",
    ]
    for item in systems:
        lines.append(f"              - {yaml_nav_key(en_label(item))}: {item['rel_wiki']}")

    lines.append("          - Runbooks:")
    for item in rb_shown:
        lines.append(f"              - {yaml_nav_key(en_label(item))}: {item['rel_wiki']}")
    lines.append(f"              - {yaml_nav_key(f'All Runbooks ({len(runbooks)})')}: /07-maintenance/#runbooks")

    lines.append("          - Firefighting (FF):")
    for item in ff_shown:
        lines.append(f"              - {yaml_nav_key(en_label(item))}: {item['rel_wiki']}")
    lines.append(f"              - {yaml_nav_key(f'All FF Entries ({len(ffs)})')}: /07-maintenance/#firefighting")

    lines.extend(
        [
            "  - Project:",
            "      - Overview: project/index.md",
            "      - Milestones:",
        ]
    )
    for item in milestones:
        lines.append(f"          - {yaml_nav_key(en_label(item))}: {item['rel_wiki']}")

    lines.append("      - Tasks:")
    for item in tasks:
        lines.append(f"          - {yaml_nav_key(en_label(item))}: {item['rel_wiki']}")

    lines.append("      - Reports:")
    for item in reports:
        lines.append(f"          - {yaml_nav_key(en_label(item))}: {item['rel_wiki']}")

    lines.append("  - MI Dashboard: mi/index.md")
    return lines


def build_nav_block_zh(nav_limit: int = DEFAULT_NAV_LIMIT, indent: str = "          ") -> list[str]:
    systems = scan_folder(MAINT_DIR / "systems")
    runbooks = sort_latest_first(scan_folder(MAINT_DIR / "runbooks"))
    ffs = sort_latest_first(scan_folder(MAINT_DIR / "ff"))
    milestones = scan_folder(PROJECT_DIR / "milestones")
    tasks = scan_folder(PROJECT_DIR / "tasks")
    reports = sort_latest_first(scan_folder(PROJECT_DIR / "reports"))

    rb_shown = runbooks[:nav_limit]
    ff_shown = ffs[:nav_limit]

    p0 = indent
    p1 = indent + "  "
    p2 = indent + "      "
    p3 = indent + "          "
    p4 = indent + "              "

    lines: list[str] = [
        f"{p0}nav:",
        f"{p1}- 首页: index.md",
        f"{p1}- SDLC 阶段:",
        f"{p2}- 01 估算: 01-estimation/index.md",
        f"{p2}- 02 Discovery: 02-discovery/index.md",
        f"{p2}- 03 Build: 03-build/index.md",
        f"{p2}- 04 Testing: 04-testing/index.md",
        f"{p2}- 05 Deployment: 05-deployment/index.md",
        f"{p2}- 06 实施: 06-implementation/index.md",
        f"{p2}- 07 生产维护:",
        f"{p3}- 阶段总览: 07-maintenance/index.md",
        f"{p3}- 系统台账:",
    ]
    for item in systems:
        lines.append(f"{p4}- {yaml_nav_key(zh_label(item))}: {item['rel_wiki']}")

    lines.append(f"{p3}- 闭环 Runbooks:")
    for item in rb_shown:
        lines.append(f"{p4}- {yaml_nav_key(zh_label(item))}: {item['rel_wiki']}")
    lines.append(f"{p4}- {yaml_nav_key(f'全部 Runbooks（{len(runbooks)}）')}: /zh/07-maintenance/#runbooks")

    lines.append(f"{p3}- FF 知识库:")
    for item in ff_shown:
        lines.append(f"{p4}- {yaml_nav_key(zh_label(item))}: {item['rel_wiki']}")
    lines.append(f"{p4}- {yaml_nav_key(f'全部 FF 条目（{len(ffs)}）')}: /zh/07-maintenance/#firefighting")

    lines.extend(
        [
            f"{p1}- 项目管理:",
            f"{p2}- 项目总览: project/index.md",
            f"{p2}- 里程碑:",
        ]
    )
    for item in milestones:
        lines.append(f"{p3}- {yaml_nav_key(zh_label(item))}: {item['rel_wiki']}")

    lines.append(f"{p2}- 任务:")
    for item in tasks:
        lines.append(f"{p3}- {yaml_nav_key(zh_label(item))}: {item['rel_wiki']}")

    lines.append(f"{p2}- 周报:")
    for item in reports:
        lines.append(f"{p3}- {yaml_nav_key(zh_label(item))}: {item['rel_wiki']}")

    lines.append(f"{p1}- MI 报表: mi/index.md")
    return lines


def replace_marker_block(text: str, begin_marker: str, end_marker: str, content: str, path: Path) -> str:
    pattern = re.compile(
        re.escape(begin_marker) + r".*?" + re.escape(end_marker),
        re.DOTALL,
    )
    if not pattern.search(text):
        raise ValueError(f"Missing marker pair {begin_marker} ... {end_marker} in {path}")
    replacement = f"{begin_marker}\n{content}\n{end_marker}"
    return pattern.sub(lambda _m: replacement, text, count=1)


def sync_mkdocs_nav(nav_limit: int = DEFAULT_NAV_LIMIT) -> bool:
    """Rewrite only the generated ZH nav block and top-level `nav:` block in mkdocs.yml."""
    original = MKDOCS_YML.read_text(encoding="utf-8")

    # 1. Update indented ZH nav block inside i18n plugin if markers are present
    text = original
    zh_marker_match = re.search(
        r"^([ \t]*)" + re.escape(ZH_NAV_BEGIN) + r".*?" + re.escape(ZH_NAV_END),
        text,
        re.MULTILINE | re.DOTALL,
    )
    if zh_marker_match:
        indent = zh_marker_match.group(1)
        zh_block = "\n".join(build_nav_block_zh(nav_limit=nav_limit, indent=indent))
        text = replace_marker_block(
            text,
            f"{indent}{ZH_NAV_BEGIN}",
            f"{indent}{ZH_NAV_END}",
            zh_block,
            MKDOCS_YML,
        )

    # 2. Update top-level EN `nav:` block
    raw_lines = text.splitlines()
    nav_start = None
    for idx, line in enumerate(raw_lines):
        if NAV_HEADER_RE.match(line):
            nav_start = idx
            break
    if nav_start is None:
        raise ValueError(f"Could not find top-level 'nav:' key in {MKDOCS_YML}")

    nav_end = len(raw_lines)
    for idx in range(nav_start + 1, len(raw_lines)):
        line = raw_lines[idx]
        if line and not line[0].isspace() and not line.startswith("#") and TOP_LEVEL_KEY_RE.match(line):
            nav_end = idx
            break

    new_nav = build_nav_block_en(nav_limit=nav_limit)
    updated_lines = raw_lines[:nav_start] + new_nav + raw_lines[nav_end:]
    updated = "\n".join(updated_lines) + ("\n" if original.endswith("\n") or nav_end == len(raw_lines) else "")

    if updated == original:
        return False
    MKDOCS_YML.write_text(updated, encoding="utf-8")
    return True


def md_cell(text: str) -> str:
    return escape_md_inline(text)


def pill(kind: str, value: str) -> str:
    slug = re.sub(r"[^a-z0-9-]+", "-", str(value).lower()).strip("-") or "unknown"
    return f'<span class="kb-pill kb-{kind}-{slug}">{html.escape(str(value))}</span>'


def render_runbooks_table(runbooks: list[dict[str, Any]], lang: str = "en") -> str:
    if lang == "zh":
        lines = [
            "| ID | 日期 | 标题 | 系统 | 严重度 | 状态 | 重复次数 | 页面 |",
            "| --- | ---: | --- | --- | --- | --- | ---: | --- |",
        ]
    else:
        lines = [
            "| ID | Date | Title | System | Severity | Status | Recurrence | Page |",
            "| --- | ---: | --- | --- | --- | --- | ---: | --- |",
        ]
    for item in sort_latest_first(runbooks):
        title_text = (
            item["nav_title"] or item["title"]
            if lang == "zh"
            else (item["nav_title_en"] or strip_tag_and_id_affixes(item["title"]) or item["title"])
        )
        lines.append(
            f"| `{item['id']}` | {item['date']} | {md_cell(title_text)} | `{item['system']}` | "
            f"{pill('sev', item['severity'])} | {pill('status', item['status'])} | {item['recurrence']} | "
            f"[{item['id']}]({item['rel_maint']}) |"
        )
    return "\n".join(lines)


def render_ff_table(ffs: list[dict[str, Any]], lang: str = "en") -> str:
    if lang == "zh":
        lines = [
            "| ID | 日期 | 系统 | 严重度 | 状态 | 标题 | 页面 |",
            "| --- | ---: | --- | --- | --- | --- | --- |",
        ]
    else:
        lines = [
            "| ID | Date | System | Severity | Status | Title | Page |",
            "| --- | ---: | --- | --- | --- | --- | --- |",
        ]
    for item in sort_latest_first(ffs):
        title_text = (
            item["nav_title"] or item["title"]
            if lang == "zh"
            else (item["nav_title_en"] or strip_tag_and_id_affixes(item["title"]) or item["title"])
        )
        lines.append(
            f"| `{item['id']}` | {item['date']} | `{item['system']}` | "
            f"{pill('sev', item['severity'])} | {pill('status', item['status'])} | {md_cell(title_text)} | "
            f"[{item['id']}]({item['rel_maint']}) |"
        )
    return "\n".join(lines)


def _sync_one_maint_index(path: Path, runbooks: list[dict[str, Any]], ffs: list[dict[str, Any]], lang: str) -> bool:
    if not path.exists():
        return False
    original = path.read_text(encoding="utf-8")
    updated = replace_marker_block(original, RB_BEGIN, RB_END, render_runbooks_table(runbooks, lang=lang), path)
    updated = replace_marker_block(updated, FF_BEGIN, FF_END, render_ff_table(ffs, lang=lang), path)
    if updated == original:
        return False
    path.write_text(updated, encoding="utf-8")
    return True


def sync_maintenance_index() -> bool:
    """Update generated Runbooks and FF tables in 07-maintenance/index.md and index.zh.md."""
    runbooks = scan_folder(MAINT_DIR / "runbooks")
    ffs = scan_folder(MAINT_DIR / "ff")
    en_changed = _sync_one_maint_index(MAINT_INDEX_EN, runbooks, ffs, lang="en")
    zh_changed = _sync_one_maint_index(MAINT_INDEX_ZH, runbooks, ffs, lang="zh")
    return en_changed or zh_changed


def _sync_latest_report_in_file(path: Path, content: str) -> bool:
    if not path.exists():
        return False
    original = path.read_text(encoding="utf-8")
    pattern = re.compile(
        r"^([ \t]*)" + re.escape(LATEST_RPT_BEGIN) + r".*?" + re.escape(LATEST_RPT_END),
        re.MULTILINE | re.DOTALL,
    )
    m = pattern.search(original)
    if not m:
        raise ValueError(f"Missing marker pair {LATEST_RPT_BEGIN} ... {LATEST_RPT_END} in {path}")
    indent = m.group(1)
    indented_content = "\n".join(f"{indent}{ln}" if ln else "" for ln in content.splitlines())
    replacement = f"{indent}{LATEST_RPT_BEGIN}\n{indented_content}\n{indent}{LATEST_RPT_END}"
    updated = pattern.sub(lambda _m: replacement, original, count=1)
    if updated == original:
        return False
    path.write_text(updated, encoding="utf-8")
    return True


def sync_latest_report_links() -> bool:
    """Update Latest Weekly Report links in hub and project index pages."""
    reports = sort_latest_first(scan_folder(PROJECT_DIR / "reports"))
    if reports:
        latest = reports[0]
        rpt_date = latest["date"]
        rel_from_hub = latest["rel_wiki"]
        rel_from_project = f"reports/{latest['filename']}"
        hub_en = f"[Project Overview](project/index.md) · [Latest Weekly Report ({rpt_date})]({rel_from_hub})"
        hub_zh = f"[项目总览](project/index.md) · [最新周报 ({rpt_date})]({rel_from_hub})"
        proj_en = f"- [{rpt_date} Weekly Status Report]({rel_from_project})"
        proj_zh = f"- [{rpt_date} 周报 (Weekly Status Report)]({rel_from_project})"
    else:
        hub_en = "[Project Overview](project/index.md)"
        hub_zh = "[项目总览](project/index.md)"
        proj_en = "- No weekly reports generated yet."
        proj_zh = "- 暂无已生成周报。"

    changed = False
    for path, content in (
        (WIKI_DIR / "index.md", hub_en),
        (WIKI_DIR / "index.zh.md", hub_zh),
        (PROJECT_DIR / "index.md", proj_en),
        (PROJECT_DIR / "index.zh.md", proj_zh),
    ):
        if _sync_latest_report_in_file(path, content):
            changed = True
    return changed


def sync_all(nav_limit: int = DEFAULT_NAV_LIMIT) -> tuple[bool, bool]:
    nav_changed = sync_mkdocs_nav(nav_limit=nav_limit)
    maint_changed = sync_maintenance_index()
    rpt_changed = sync_latest_report_links()
    return nav_changed, maint_changed or rpt_changed


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync mkdocs.yml nav and 07-maintenance index tables.")
    parser.add_argument(
        "--nav-limit",
        type=int,
        default=DEFAULT_NAV_LIMIT,
        help=f"Maximum number of latest Runbook and FF entries in sidebar nav (default: {DEFAULT_NAV_LIMIT}).",
    )
    args = parser.parse_args()
    if args.nav_limit < 1:
        print("ERROR: --nav-limit must be >= 1", file=sys.stderr)
        return 2

    nav_changed, idx_changed = sync_all(nav_limit=args.nav_limit)
    print(
        f"Synced nav (limit={args.nav_limit}) & maintenance index "
        f"(mkdocs.yml changed={nav_changed}, 07-maintenance index changed={idx_changed})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
