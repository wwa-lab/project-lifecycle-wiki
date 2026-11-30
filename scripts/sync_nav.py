"""Synchronize mkdocs.yml (EN & ZH nav blocks) and 07-maintenance index tables from disk.

Uses the shared publishing gate (`_portal_model.is_published`) and portal configs
(`_portal_config.load_all`) so drafts never appear in nav or generated list pages.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from _frontmatter import (
    REPO_ROOT,
    WIKI_DIR,
    date_to_str,
    escape_md_inline,
    is_translation_file,
    iter_wiki_markdown,
    parse_frontmatter,
    sanitize_title_text,
)
from _portal_config import DEFAULT_DATA_DIR, PortalConfig, load_all
from _portal_model import LEARN_TYPES, REUSE_TYPES, STAGES, is_published, type_label

MKDOCS_YML = REPO_ROOT / "mkdocs.yml"
MAINT_DIR = WIKI_DIR / "07-maintenance"
MAINT_INDEX_EN = MAINT_DIR / "index.md"
MAINT_INDEX_ZH = MAINT_DIR / "index.zh.md"
PROJECT_DIR = WIKI_DIR / "projects"

DEFAULT_NAV_LIMIT = 20

NAV_HEADER_RE = re.compile(r"^nav:\s*(?:#.*)?$")
TOP_LEVEL_KEY_RE = re.compile(r"^[A-Za-z0-9_.-]+\s*:")
YAML_SPECIAL_RE = re.compile(r'[:#\[\]{}"\'*&!|>%@`<]')

ZH_NAV_BEGIN = "# BEGIN GENERATED:ZH_NAV"
ZH_NAV_END = "# END GENERATED:ZH_NAV"

SYS_BEGIN = "<!-- BEGIN GENERATED:SYSTEMS -->"
SYS_END = "<!-- END GENERATED:SYSTEMS -->"
RB_BEGIN = "<!-- BEGIN GENERATED:RUNBOOKS -->"
RB_END = "<!-- END GENERATED:RUNBOOKS -->"
FF_BEGIN = "<!-- BEGIN GENERATED:FF -->"
FF_END = "<!-- END GENERATED:FF -->"
MS_BEGIN = "<!-- BEGIN GENERATED:MILESTONES -->"
MS_END = "<!-- END GENERATED:MILESTONES -->"
TSK_BEGIN = "<!-- BEGIN GENERATED:TASKS -->"
TSK_END = "<!-- END GENERATED:TASKS -->"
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


def scan_by_types(
    doc_types: Iterable[str],
    *,
    wiki_dir: Path = WIKI_DIR,
    maint_dir: Path | None = None,
    project_dir: Path | None = None,
) -> list[dict[str, Any]]:
    """Scan all published canonical Markdown files matching ``doc_types`` across ``wiki_dir``."""
    allowed_types = frozenset(doc_types)
    target_maint = maint_dir if maint_dir is not None else (wiki_dir / "07-maintenance")
    target_proj = project_dir if project_dir is not None else (wiki_dir / "projects")
    items: list[dict[str, Any]] = []
    for path in iter_wiki_markdown(skip_mi=True, include_translations=False, wiki_dir=wiki_dir):
        meta, _body, err = parse_frontmatter(path)
        if err or meta is None:
            continue
        if meta.get("type") not in allowed_types or not is_published(meta):
            continue
        doc_id = str(meta.get("id") or path.stem)
        title = str(meta.get("title") or path.stem)
        nav_title = str(meta.get("nav_title") or "").strip()
        nav_title_en = str(meta.get("nav_title_en") or "").strip()
        if not nav_title:
            zh_path = path.with_name(f"{path.stem}.zh.md")
            if zh_path.exists():
                zh_meta, _zh_body, zh_err = parse_frontmatter(zh_path)
                if not zh_err and zh_meta and isinstance(zh_meta.get("title"), str):
                    nav_title = zh_meta["title"].strip()

        topics = [
            str(t).strip()
            for t in (meta.get("topics") or [])
            if isinstance(t, str) and t.strip()
        ]
        items.append(
            {
                "id": doc_id,
                "type": str(meta.get("type") or ""),
                "title": title,
                "nav_title": nav_title,
                "nav_title_en": nav_title_en,
                "project": str(meta.get("project") or "-"),
                "stage": str(meta.get("stage") or "-"),
                "system": str(meta.get("system") or "n/a"),
                "severity": str(meta.get("severity") or "-"),
                "status": str(meta.get("status") or "-"),
                "rag_status": str(meta.get("rag_status") or "-"),
                "owner": str(meta.get("owner") or "-"),
                "planned_date": date_to_str(meta.get("planned_date")),
                "actual_date": date_to_str(meta.get("actual_date")),
                "recurrence": meta.get("recurrence", "-"),
                "date": date_to_str(meta.get("date")),
                "topics": topics,
                "rel_wiki": path.relative_to(wiki_dir).as_posix(),
                "rel_maint": Path(os.path.relpath(path, target_maint)).as_posix(),
                "rel_project": Path(os.path.relpath(path, target_proj)).as_posix(),
                "filename": path.name,
            }
        )
    items.sort(key=lambda r: (r["id"], r["filename"]))
    return items


def scan_by_type(
    doc_type: str,
    *,
    wiki_dir: Path = WIKI_DIR,
    maint_dir: Path | None = None,
    project_dir: Path | None = None,
) -> list[dict[str, Any]]:
    """Scan all published canonical Markdown files of ``doc_type`` across ``wiki_dir``."""
    return scan_by_types(
        (doc_type,),
        wiki_dir=wiki_dir,
        maint_dir=maint_dir,
        project_dir=project_dir,
    )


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


def build_nav_block_en(
    nav_limit: int = DEFAULT_NAV_LIMIT,
    *,
    cfg: PortalConfig | None = None,
    wiki_dir: Path = WIKI_DIR,
) -> list[str]:
    portal_cfg = cfg if cfg is not None else load_all(DEFAULT_DATA_DIR)
    maint_dir = wiki_dir / "07-maintenance"
    project_dir = wiki_dir / "projects"

    systems = scan_by_type("system", wiki_dir=wiki_dir, maint_dir=maint_dir, project_dir=project_dir)
    runbooks = sort_latest_first(
        scan_by_type("runbook", wiki_dir=wiki_dir, maint_dir=maint_dir, project_dir=project_dir)
    )
    ffs = sort_latest_first(
        scan_by_type("ff", wiki_dir=wiki_dir, maint_dir=maint_dir, project_dir=project_dir)
    )
    milestones = scan_by_type("milestone", wiki_dir=wiki_dir, maint_dir=maint_dir, project_dir=project_dir)
    tasks = scan_by_type("task", wiki_dir=wiki_dir, maint_dir=maint_dir, project_dir=project_dir)
    all_reports = scan_by_type("report", wiki_dir=wiki_dir, maint_dir=maint_dir, project_dir=project_dir)
    reports = sort_latest_first([r for r in all_reports if r["id"].startswith("RPT-")])
    stage_reports = [r for r in all_reports if not r["id"].startswith("RPT-")]
    learn_items = scan_by_types(LEARN_TYPES, wiki_dir=wiki_dir, maint_dir=maint_dir, project_dir=project_dir)
    reuse_items = scan_by_types(REUSE_TYPES, wiki_dir=wiki_dir, maint_dir=maint_dir, project_dir=project_dir)

    rb_shown = runbooks[:nav_limit]
    ff_shown = ffs[:nav_limit]

    lines: list[str] = [
        "nav:",
        "  # Auto-generated nav block by scripts/sync_nav.py (preserves portal tabs & published items)",
        "  - Projects:",
        "      - Overview: index.md",
    ]
    for proj in portal_cfg.projects:
        lines.append(f"      - {yaml_nav_key(proj.name_en)}: projects/{proj.id}.md")

    lines.append("      - Cross-Project Stages:")
    for spec in STAGES:
        if spec.key == "07-maintenance":
            continue
        stage_lbl = f"{spec.number} {spec.en}"
        docs_here = [d for d in stage_reports if d["stage"] == spec.key]
        if docs_here:
            lines.append(f"          - {yaml_nav_key(stage_lbl)}:")
            lines.append(f"              - Overview: {spec.key}/index.md")
            for d in docs_here:
                lines.append(f"              - {yaml_nav_key(en_label(d))}: {d['rel_wiki']}")
        else:
            lines.append(f"          - {stage_lbl}: {spec.key}/index.md")

    lines.extend(
        [
            "          - 07 Maintenance:",
            "              - Overview: 07-maintenance/index.md",
            "              - Systems:",
        ]
    )
    for item in systems:
        lines.append(f"                  - {yaml_nav_key(en_label(item))}: {item['rel_wiki']}")

    lines.append("              - Runbooks:")
    for item in rb_shown:
        lines.append(f"                  - {yaml_nav_key(en_label(item))}: {item['rel_wiki']}")
    lines.append(f"                  - {yaml_nav_key(f'All Runbooks ({len(runbooks)})')}: /07-maintenance/#runbooks")

    lines.append("              - Firefighting (FF):")
    for item in ff_shown:
        lines.append(f"                  - {yaml_nav_key(en_label(item))}: {item['rel_wiki']}")
    lines.append(f"                  - {yaml_nav_key(f'All FF Entries ({len(ffs)})')}: /07-maintenance/#firefighting")

    lines.extend(
        [
            "      - Cross-Project Delivery & MI:",
            "          - Delivery Overview: projects/index.md",
            "          - Milestones:",
        ]
    )
    for item in milestones:
        lines.append(f"              - {yaml_nav_key(en_label(item))}: {item['rel_wiki']}")

    lines.append("          - Tasks:")
    for item in tasks:
        lines.append(f"              - {yaml_nav_key(en_label(item))}: {item['rel_wiki']}")

    lines.append("          - Reports:")
    for item in reports:
        lines.append(f"              - {yaml_nav_key(en_label(item))}: {item['rel_wiki']}")

    lines.append("          - MI Dashboard: mi/index.md")
    if learn_items:
        lines.append("  - Learning & knowledge:")
        lines.append("      - Overview: learn/index.md")
        seen_learn: set[str] = set()
        for topic in portal_cfg.topics:
            topic_items = [
                item
                for item in learn_items
                if item["id"] not in seen_learn and item["topics"] and item["topics"][0] == topic.id
            ]
            if not topic_items:
                continue
            lines.append(f"      - {yaml_nav_key(topic.name_en)}:")
            for item in topic_items:
                seen_learn.add(item["id"])
                lines.append(f"          - {yaml_nav_key(en_label(item))}: {item['rel_wiki']}")
        for item in learn_items:
            if item["id"] not in seen_learn:
                lines.append(f"      - {yaml_nav_key(en_label(item))}: {item['rel_wiki']}")
    else:
        lines.append("  - Learning & knowledge: learn/index.md")

    if reuse_items:
        lines.append("  - Reusable assets:")
        lines.append("      - Overview: reuse/index.md")
        for asset_type in ("sop", "flow", "skill", "prompt"):
            group_items = [item for item in reuse_items if item["type"] == asset_type]
            if not group_items:
                continue
            lines.append(f"      - {yaml_nav_key(type_label(asset_type, 'en'))}:")
            for item in group_items:
                lines.append(f"          - {yaml_nav_key(en_label(item))}: {item['rel_wiki']}")
    else:
        lines.append("  - Reusable assets: reuse/index.md")
    lines.append("  - Scenarios:")
    lines.append("      - Overview: scenarios/index.md")
    for scen in portal_cfg.scenarios:
        lines.append(f"      - {yaml_nav_key(scen.name_en)}: scenarios/{scen.id}.md")
    lines.append("  - Evidence: evidence/index.md")
    lines.append("  - Process log: process/index.md")
    return lines


def build_nav_block_zh(
    nav_limit: int = DEFAULT_NAV_LIMIT,
    indent: str = "          ",
    *,
    cfg: PortalConfig | None = None,
    wiki_dir: Path = WIKI_DIR,
) -> list[str]:
    portal_cfg = cfg if cfg is not None else load_all(DEFAULT_DATA_DIR)
    maint_dir = wiki_dir / "07-maintenance"
    project_dir = wiki_dir / "projects"

    systems = scan_by_type("system", wiki_dir=wiki_dir, maint_dir=maint_dir, project_dir=project_dir)
    runbooks = sort_latest_first(
        scan_by_type("runbook", wiki_dir=wiki_dir, maint_dir=maint_dir, project_dir=project_dir)
    )
    ffs = sort_latest_first(
        scan_by_type("ff", wiki_dir=wiki_dir, maint_dir=maint_dir, project_dir=project_dir)
    )
    milestones = scan_by_type("milestone", wiki_dir=wiki_dir, maint_dir=maint_dir, project_dir=project_dir)
    tasks = scan_by_type("task", wiki_dir=wiki_dir, maint_dir=maint_dir, project_dir=project_dir)
    all_reports = scan_by_type("report", wiki_dir=wiki_dir, maint_dir=maint_dir, project_dir=project_dir)
    reports = sort_latest_first([r for r in all_reports if r["id"].startswith("RPT-")])
    stage_reports = [r for r in all_reports if not r["id"].startswith("RPT-")]
    learn_items = scan_by_types(LEARN_TYPES, wiki_dir=wiki_dir, maint_dir=maint_dir, project_dir=project_dir)
    reuse_items = scan_by_types(REUSE_TYPES, wiki_dir=wiki_dir, maint_dir=maint_dir, project_dir=project_dir)

    rb_shown = runbooks[:nav_limit]
    ff_shown = ffs[:nav_limit]

    p0 = indent
    p1 = indent + "  "
    p2 = indent + "      "
    p3 = indent + "          "
    p4 = indent + "              "
    p5 = indent + "                  "

    lines: list[str] = [
        f"{p0}nav:",
        f"{p1}- 项目:",
        f"{p2}- 项目一览: index.md",
    ]
    for proj in portal_cfg.projects:
        lines.append(f"{p2}- {yaml_nav_key(proj.name_zh)}: projects/{proj.id}.md")

    lines.append(f"{p2}- 跨项目阶段视图:")
    for spec in STAGES:
        if spec.key == "07-maintenance":
            continue
        stage_lbl = f"{spec.number} {spec.zh}"
        docs_here = [d for d in stage_reports if d["stage"] == spec.key]
        if docs_here:
            lines.append(f"{p3}- {yaml_nav_key(stage_lbl)}:")
            lines.append(f"{p4}- 阶段总览: {spec.key}/index.md")
            for d in docs_here:
                lines.append(f"{p4}- {yaml_nav_key(zh_label(d))}: {d['rel_wiki']}")
        else:
            lines.append(f"{p3}- {stage_lbl}: {spec.key}/index.md")

    lines.extend(
        [
            f"{p3}- 07 生产维护:",
            f"{p4}- 阶段总览: 07-maintenance/index.md",
            f"{p4}- 系统台账:",
        ]
    )
    for item in systems:
        lines.append(f"{p5}- {yaml_nav_key(zh_label(item))}: {item['rel_wiki']}")

    lines.append(f"{p4}- 闭环 Runbooks:")
    for item in rb_shown:
        lines.append(f"{p5}- {yaml_nav_key(zh_label(item))}: {item['rel_wiki']}")
    lines.append(f"{p5}- {yaml_nav_key(f'全部 Runbooks（{len(runbooks)}）')}: /zh/07-maintenance/#runbooks")

    lines.append(f"{p4}- FF 知识库:")
    for item in ff_shown:
        lines.append(f"{p5}- {yaml_nav_key(zh_label(item))}: {item['rel_wiki']}")
    lines.append(f"{p5}- {yaml_nav_key(f'全部 FF 条目（{len(ffs)}）')}: /zh/07-maintenance/#firefighting")

    lines.extend(
        [
            f"{p2}- 跨项目交付与 MI:",
            f"{p3}- 交付总览: projects/index.md",
            f"{p3}- 里程碑:",
        ]
    )
    for item in milestones:
        lines.append(f"{p4}- {yaml_nav_key(zh_label(item))}: {item['rel_wiki']}")

    lines.append(f"{p3}- 任务:")
    for item in tasks:
        lines.append(f"{p4}- {yaml_nav_key(zh_label(item))}: {item['rel_wiki']}")

    lines.append(f"{p3}- 周报:")
    for item in reports:
        lines.append(f"{p4}- {yaml_nav_key(zh_label(item))}: {item['rel_wiki']}")

    lines.append(f"{p3}- MI 报表: mi/index.md")
    if learn_items:
        lines.append(f"{p1}- 学习与知识:")
        lines.append(f"{p2}- 总览: learn/index.md")
        seen_learn_zh: set[str] = set()
        for topic in portal_cfg.topics:
            topic_items = [
                item
                for item in learn_items
                if item["id"] not in seen_learn_zh and item["topics"] and item["topics"][0] == topic.id
            ]
            if not topic_items:
                continue
            lines.append(f"{p2}- {yaml_nav_key(topic.name_zh)}:")
            for item in topic_items:
                seen_learn_zh.add(item["id"])
                lines.append(f"{p3}- {yaml_nav_key(zh_label(item))}: {item['rel_wiki']}")
        for item in learn_items:
            if item["id"] not in seen_learn_zh:
                lines.append(f"{p2}- {yaml_nav_key(zh_label(item))}: {item['rel_wiki']}")
    else:
        lines.append(f"{p1}- 学习与知识: learn/index.md")

    if reuse_items:
        lines.append(f"{p1}- 可复用资产:")
        lines.append(f"{p2}- 总览: reuse/index.md")
        for asset_type in ("sop", "flow", "skill", "prompt"):
            group_items = [item for item in reuse_items if item["type"] == asset_type]
            if not group_items:
                continue
            lines.append(f"{p2}- {yaml_nav_key(type_label(asset_type, 'zh'))}:")
            for item in group_items:
                lines.append(f"{p3}- {yaml_nav_key(zh_label(item))}: {item['rel_wiki']}")
    else:
        lines.append(f"{p1}- 可复用资产: reuse/index.md")
    lines.append(f"{p1}- 场景:")
    lines.append(f"{p2}- 场景总览: scenarios/index.md")
    for scen in portal_cfg.scenarios:
        lines.append(f"{p2}- {yaml_nav_key(scen.name_zh)}: scenarios/{scen.id}.md")
    lines.append(f"{p1}- 管理层证据: evidence/index.md")
    lines.append(f"{p1}- 过程记录: process/index.md")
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


def sync_mkdocs_nav(
    nav_limit: int = DEFAULT_NAV_LIMIT,
    *,
    mkdocs_yml: Path = MKDOCS_YML,
    wiki_dir: Path = WIKI_DIR,
    data_dir: Path = DEFAULT_DATA_DIR,
) -> bool:
    """Rewrite only the generated ZH nav block and top-level `nav:` block in mkdocs.yml."""
    cfg = load_all(data_dir)
    original = mkdocs_yml.read_text(encoding="utf-8")

    text = original
    zh_marker_match = re.search(
        r"^([ \t]*)" + re.escape(ZH_NAV_BEGIN) + r".*?" + re.escape(ZH_NAV_END),
        text,
        re.MULTILINE | re.DOTALL,
    )
    if zh_marker_match:
        indent = zh_marker_match.group(1)
        zh_block = "\n".join(build_nav_block_zh(nav_limit=nav_limit, indent=indent, cfg=cfg, wiki_dir=wiki_dir))
        text = replace_marker_block(
            text,
            f"{indent}{ZH_NAV_BEGIN}",
            f"{indent}{ZH_NAV_END}",
            zh_block,
            mkdocs_yml,
        )

    raw_lines = text.splitlines()
    nav_start = None
    for idx, line in enumerate(raw_lines):
        if NAV_HEADER_RE.match(line):
            nav_start = idx
            break
    if nav_start is None:
        raise ValueError(f"Could not find top-level 'nav:' key in {mkdocs_yml}")

    nav_end = len(raw_lines)
    for idx in range(nav_start + 1, len(raw_lines)):
        line = raw_lines[idx]
        if line and not line[0].isspace() and not line.startswith("#") and TOP_LEVEL_KEY_RE.match(line):
            nav_end = idx
            break

    new_nav = build_nav_block_en(nav_limit=nav_limit, cfg=cfg, wiki_dir=wiki_dir)
    updated_lines = raw_lines[:nav_start] + new_nav + raw_lines[nav_end:]
    updated = "\n".join(updated_lines) + ("\n" if original.endswith("\n") or nav_end == len(raw_lines) else "")

    if updated == original:
        return False
    mkdocs_yml.write_text(updated, encoding="utf-8")
    return True


def md_cell(text: str) -> str:
    return escape_md_inline(text)


def pill(kind: str, value: str) -> str:
    slug = re.sub(r"[^a-z0-9-]+", "-", str(value).lower()).strip("-") or "unknown"
    return f'<span class="kb-pill kb-{kind}-{slug}">{html.escape(str(value))}</span>'


def _item_display_title(item: dict[str, Any], lang: str) -> str:
    if lang == "zh":
        return item["nav_title"] or item["title"]
    return item["nav_title_en"] or strip_tag_and_id_affixes(item["title"]) or item["title"]


def _project_label(project_id: str, cfg: PortalConfig | None, lang: str) -> str:
    if cfg and project_id in cfg.projects_by_id:
        return cfg.projects_by_id[project_id].label(lang)
    return project_id


def render_systems_table(
    systems: list[dict[str, Any]], lang: str = "en", cfg: PortalConfig | None = None
) -> str:
    if lang == "zh":
        lines = [
            "| 项目 | ID | 系统代码 | 系统名称 | 阶段 | 状态 | 页面 |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
    else:
        lines = [
            "| Project | ID | Code | System Name | Stage | Status | Page |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
    for item in systems:
        proj_lbl = _project_label(item["project"], cfg, lang)
        title_text = _item_display_title(item, lang)
        lines.append(
            f"| {md_cell(proj_lbl)} | `{item['id']}` | `{item['system']}` | {md_cell(title_text)} | "
            f"`{item['stage']}` | {pill('status', item['status'])} | [{item['id']}]({item['rel_maint']}) |"
        )
    return "\n".join(lines)


def render_runbooks_table(
    runbooks: list[dict[str, Any]], lang: str = "en", cfg: PortalConfig | None = None
) -> str:
    if lang == "zh":
        lines = [
            "| 项目 | ID | 日期 | 标题 | 系统 | 严重度 | 状态 | 重复次数 | 页面 |",
            "| --- | --- | ---: | --- | --- | --- | --- | ---: | --- |",
        ]
    else:
        lines = [
            "| Project | ID | Date | Title | System | Severity | Status | Recurrence | Page |",
            "| --- | --- | ---: | --- | --- | --- | --- | ---: | --- |",
        ]
    for item in sort_latest_first(runbooks):
        proj_lbl = _project_label(item["project"], cfg, lang)
        title_text = _item_display_title(item, lang)
        lines.append(
            f"| {md_cell(proj_lbl)} | `{item['id']}` | {item['date']} | {md_cell(title_text)} | `{item['system']}` | "
            f"{pill('sev', item['severity'])} | {pill('status', item['status'])} | {item['recurrence']} | "
            f"[{item['id']}]({item['rel_maint']}) |"
        )
    return "\n".join(lines)


def render_ff_table(
    ffs: list[dict[str, Any]], lang: str = "en", cfg: PortalConfig | None = None
) -> str:
    if lang == "zh":
        lines = [
            "| 项目 | ID | 日期 | 系统 | 严重度 | 状态 | 标题 | 页面 |",
            "| --- | --- | ---: | --- | --- | --- | --- | --- |",
        ]
    else:
        lines = [
            "| Project | ID | Date | System | Severity | Status | Title | Page |",
            "| --- | --- | ---: | --- | --- | --- | --- | --- |",
        ]
    for item in sort_latest_first(ffs):
        proj_lbl = _project_label(item["project"], cfg, lang)
        title_text = _item_display_title(item, lang)
        lines.append(
            f"| {md_cell(proj_lbl)} | `{item['id']}` | {item['date']} | `{item['system']}` | "
            f"{pill('sev', item['severity'])} | {pill('status', item['status'])} | {md_cell(title_text)} | "
            f"[{item['id']}]({item['rel_maint']}) |"
        )
    return "\n".join(lines)


def render_milestones_table(
    milestones: list[dict[str, Any]], lang: str = "en", cfg: PortalConfig | None = None
) -> str:
    if lang == "zh":
        lines = [
            "| 项目 | ID | 名称 | 系统 | 负责人 | 计划日期 | 实际日期 | RAG | 状态 | 页面 |",
            "| --- | --- | --- | --- | --- | ---: | ---: | --- | --- | --- |",
        ]
    else:
        lines = [
            "| Project | ID | Milestone | System | Owner | Planned | Actual | RAG | Status | Page |",
            "| --- | --- | --- | --- | --- | ---: | ---: | --- | --- | --- |",
        ]
    for item in milestones:
        proj_lbl = _project_label(item["project"], cfg, lang)
        title_text = _item_display_title(item, lang)
        lines.append(
            f"| {md_cell(proj_lbl)} | `{item['id']}` | {md_cell(title_text)} | `{item['system']}` | "
            f"{md_cell(item['owner'])} | {item['planned_date']} | {item['actual_date']} | "
            f"{pill('rag', item['rag_status'])} | {pill('status', item['status'])} | "
            f"[{item['id']}]({item['rel_project']}) |"
        )
    return "\n".join(lines)


def render_tasks_table(
    tasks: list[dict[str, Any]], lang: str = "en", cfg: PortalConfig | None = None
) -> str:
    if lang == "zh":
        lines = [
            "| 项目 | ID | 任务 | 系统 | 负责人 | 计划日期 | 实际日期 | RAG | 状态 |",
            "| --- | --- | --- | --- | --- | ---: | ---: | --- | --- |",
        ]
    else:
        lines = [
            "| Project | ID | Task | System | Owner | Planned | Actual | RAG | Status |",
            "| --- | --- | --- | --- | --- | ---: | ---: | --- | --- |",
        ]
    for item in tasks:
        proj_lbl = _project_label(item["project"], cfg, lang)
        title_text = _item_display_title(item, lang)
        lines.append(
            f"| {md_cell(proj_lbl)} | [{item['id']}]({item['rel_project']}) | {md_cell(title_text)} | "
            f"`{item['system']}` | {md_cell(item['owner'])} | {item['planned_date']} | {item['actual_date']} | "
            f"{pill('rag', item['rag_status'])} | {pill('status', item['status'])} |"
        )
    return "\n".join(lines)


def _sync_one_maint_index(
    path: Path,
    systems: list[dict[str, Any]],
    runbooks: list[dict[str, Any]],
    ffs: list[dict[str, Any]],
    lang: str,
    cfg: PortalConfig | None = None,
) -> bool:
    if not path.exists():
        return False
    original = path.read_text(encoding="utf-8")
    updated = original
    if SYS_BEGIN in updated and SYS_END in updated:
        updated = replace_marker_block(updated, SYS_BEGIN, SYS_END, render_systems_table(systems, lang=lang, cfg=cfg), path)
    updated = replace_marker_block(updated, RB_BEGIN, RB_END, render_runbooks_table(runbooks, lang=lang, cfg=cfg), path)
    updated = replace_marker_block(updated, FF_BEGIN, FF_END, render_ff_table(ffs, lang=lang, cfg=cfg), path)
    if updated == original:
        return False
    path.write_text(updated, encoding="utf-8")
    return True


def sync_maintenance_index(*, wiki_dir: Path = WIKI_DIR, cfg: PortalConfig | None = None) -> bool:
    """Update generated Systems, Runbooks, and FF tables in 07-maintenance/index(.zh).md (published only)."""
    maint_dir = wiki_dir / "07-maintenance"
    project_dir = wiki_dir / "projects"
    systems = scan_by_type("system", wiki_dir=wiki_dir, maint_dir=maint_dir, project_dir=project_dir)
    runbooks = scan_by_type("runbook", wiki_dir=wiki_dir, maint_dir=maint_dir, project_dir=project_dir)
    ffs = scan_by_type("ff", wiki_dir=wiki_dir, maint_dir=maint_dir, project_dir=project_dir)
    en_changed = _sync_one_maint_index(maint_dir / "index.md", systems, runbooks, ffs, lang="en", cfg=cfg)
    zh_changed = _sync_one_maint_index(maint_dir / "index.zh.md", systems, runbooks, ffs, lang="zh", cfg=cfg)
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


def sync_project_overview(
    *, wiki_dir: Path = WIKI_DIR, cfg: PortalConfig | None = None
) -> bool:
    """Update Latest Weekly Reports, Milestones, and Tasks in wiki/projects/index(.zh).md."""
    project_dir = wiki_dir / "projects"
    maint_dir = wiki_dir / "07-maintenance"
    reports = sort_latest_first(
        [
            r
            for r in scan_by_type("report", wiki_dir=wiki_dir, maint_dir=maint_dir, project_dir=project_dir)
            if r["id"].startswith("RPT-")
        ]
    )
    milestones = scan_by_type("milestone", wiki_dir=wiki_dir, maint_dir=maint_dir, project_dir=project_dir)
    tasks = scan_by_type("task", wiki_dir=wiki_dir, maint_dir=maint_dir, project_dir=project_dir)

    if reports:
        en_lines = []
        zh_lines = []
        for rpt in reports:
            proj_en = _project_label(rpt["project"], cfg, "en")
            proj_zh = _project_label(rpt["project"], cfg, "zh")
            en_title = _item_display_title(rpt, "en")
            zh_title = _item_display_title(rpt, "zh")
            en_lines.append(f"- [{md_cell(proj_en)} · {md_cell(en_title)}]({rpt['rel_project']})")
            zh_lines.append(f"- [{md_cell(proj_zh)} · {md_cell(zh_title)}]({rpt['rel_project']})")
        proj_en = "\n".join(en_lines)
        proj_zh = "\n".join(zh_lines)
    else:
        proj_en = "- No weekly reports generated yet."
        proj_zh = "- 暂无已生成周报。"

    changed = False
    for path, content, lang in (
        (project_dir / "index.md", proj_en, "en"),
        (project_dir / "index.zh.md", proj_zh, "zh"),
    ):
        if not path.exists():
            continue
        txt = path.read_text(encoding="utf-8")
        if LATEST_RPT_BEGIN in txt:
            if _sync_latest_report_in_file(path, content):
                changed = True
                txt = path.read_text(encoding="utf-8")
        updated = txt
        if MS_BEGIN in updated and MS_END in updated:
            updated = replace_marker_block(updated, MS_BEGIN, MS_END, render_milestones_table(milestones, lang=lang, cfg=cfg), path)
        if TSK_BEGIN in updated and TSK_END in updated:
            updated = replace_marker_block(updated, TSK_BEGIN, TSK_END, render_tasks_table(tasks, lang=lang, cfg=cfg), path)
        if updated != txt:
            path.write_text(updated, encoding="utf-8")
            changed = True
    return changed


def sync_all(
    nav_limit: int = DEFAULT_NAV_LIMIT,
    *,
    mkdocs_yml: Path = MKDOCS_YML,
    wiki_dir: Path = WIKI_DIR,
    data_dir: Path = DEFAULT_DATA_DIR,
) -> tuple[bool, bool]:
    cfg = load_all(data_dir)
    nav_changed = sync_mkdocs_nav(
        nav_limit=nav_limit, mkdocs_yml=mkdocs_yml, wiki_dir=wiki_dir, data_dir=data_dir
    )
    maint_changed = sync_maintenance_index(wiki_dir=wiki_dir, cfg=cfg)
    rpt_changed = sync_project_overview(wiki_dir=wiki_dir, cfg=cfg)
    return nav_changed, maint_changed or rpt_changed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sync mkdocs.yml nav and 07-maintenance index tables.")
    parser.add_argument(
        "--nav-limit",
        type=int,
        default=DEFAULT_NAV_LIMIT,
        help=f"Maximum number of latest Runbook and FF entries in sidebar nav (default: {DEFAULT_NAV_LIMIT}).",
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=DEFAULT_DATA_DIR,
        help=f"Directory containing portal YAML configs (default: {DEFAULT_DATA_DIR}).",
    )
    parser.add_argument(
        "--wiki",
        type=Path,
        default=WIKI_DIR,
        help=f"Wiki directory (default: {WIKI_DIR}).",
    )
    parser.add_argument(
        "--mkdocs-yml",
        type=Path,
        default=MKDOCS_YML,
        help=f"Path to mkdocs.yml (default: {MKDOCS_YML}).",
    )
    args = parser.parse_args(argv)
    if args.nav_limit < 1:
        print("ERROR: --nav-limit must be >= 1", file=sys.stderr)
        return 2

    nav_changed, idx_changed = sync_all(
        nav_limit=args.nav_limit,
        mkdocs_yml=args.mkdocs_yml,
        wiki_dir=args.wiki,
        data_dir=args.data,
    )
    print(
        f"Synced nav (limit={args.nav_limit}) & maintenance index "
        f"(mkdocs.yml changed={nav_changed}, 07-maintenance index changed={idx_changed})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
