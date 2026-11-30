"""Generate weekly status report (.md, .email.txt, .html) from project front matter."""

from __future__ import annotations

import argparse
import datetime as dt
import html
import os
import sys
from pathlib import Path
from typing import Any

from _frontmatter import (
    WIKI_DIR,
    date_to_str,
    escape_md_inline,
    is_translation_file,
    iter_wiki_markdown,
    normalize_date,
    parse_frontmatter,
    sanitize_title_text,
)
from _portal_config import DEFAULT_DATA_DIR, PortalConfigError, load_projects
from _portal_model import is_published


def reports_dir_for(project_id: str, wiki_dir: Path | None = None) -> Path:
    base = wiki_dir if wiki_dir is not None else WIKI_DIR
    return base / "projects" / project_id / "reports"


def rel_link(from_dir: Path, target_path: Path) -> str:
    return Path(os.path.relpath(target_path, from_dir)).as_posix()


def load_project_items(
    project_id: str | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    milestones: list[dict[str, Any]] = []
    tasks: list[dict[str, Any]] = []
    for path in iter_wiki_markdown(skip_mi=True):
        meta, _body, err = parse_frontmatter(path)
        if err or meta is None:
            continue
        if not is_published(meta):
            continue
        item_proj = meta.get("project")
        if project_id and item_proj != project_id:
            continue
        rec = dict(meta)
        rec["_path"] = path
        if rec.get("type") == "milestone":
            milestones.append(rec)
        elif rec.get("type") == "task":
            tasks.append(rec)
    milestones.sort(key=lambda r: str(r.get("id", "")))
    tasks.sort(key=lambda r: str(r.get("id", "")))
    return milestones, tasks


def infer_default_week_ending(items: list[dict[str, Any]]) -> dt.date:
    dates = [
        d
        for d in (normalize_date(item.get("date")) for item in items)
        if d is not None
    ]
    if not dates:
        raise ValueError("No valid 'date' found in milestone or task front matter")
    return max(dates)


def classify_items(
    week_ending: dt.date,
    milestones: list[dict[str, Any]],
    tasks: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    week_start = week_ending - dt.timedelta(days=6)
    next_start = week_ending + dt.timedelta(days=1)
    next_end = week_ending + dt.timedelta(days=7)

    all_items = milestones + tasks

    completed: list[dict[str, Any]] = []
    next_plan: list[dict[str, Any]] = []
    risks: list[dict[str, Any]] = []

    for item in all_items:
        status = item.get("status")
        actual = normalize_date(item.get("actual_date"))
        planned = normalize_date(item.get("planned_date"))
        rag = item.get("rag_status")
        risk = item.get("risk")

        if status == "done" and actual is not None and week_start <= actual <= week_ending:
            completed.append(item)

        if status != "done" and planned is not None and next_start <= planned <= next_end:
            next_plan.append(item)

        if rag in {"amber", "red"} or (isinstance(risk, str) and bool(risk.strip())):
            risks.append(item)

    return completed, next_plan, risks


def render_markdown(
    week_ending: dt.date,
    completed: list[dict[str, Any]],
    next_plan: list[dict[str, Any]],
    risks: list[dict[str, Any]],
    milestones: list[dict[str, Any]],
    *,
    project_id: str,
    report_id: str,
    stem: str,
    reports_dir: Path | None = None,
) -> str:
    target_reports_dir = reports_dir if reports_dir is not None else reports_dir_for(project_id)
    date_str = week_ending.isoformat()
    week_start = (week_ending - dt.timedelta(days=6)).isoformat()
    next_start = (week_ending + dt.timedelta(days=1)).isoformat()
    next_end = (week_ending + dt.timedelta(days=7)).isoformat()

    link_ids = sorted(
        {str(item["id"]) for item in (completed + next_plan + risks + milestones)}
    )

    fm_title = sanitize_title_text(f"项目周报 ({date_str})")
    fm_nav_title = sanitize_title_text(f"{date_str} 周报")
    fm_nav_title_en = sanitize_title_text(f"Weekly Report {date_str}")

    lines = [
        "---",
        f"id: {report_id}",
        f"title: {fm_title}",
        f"nav_title: {fm_nav_title}",
        f"nav_title_en: {fm_nav_title_en}",
        f"project: {project_id}",
        "stage: project",
        "type: report",
        "system: n/a",
        f"date: {date_str}",
        f"received: {date_str}",
        f"published: {date_str}",
        "status: done",
        "tags:",
        "  - report",
        "  - weekly",
        "  - project",
        "links:",
    ]
    for lid in link_ids or ["HUB-ROOT"]:
        lines.append(f"  - {lid}")
    lines.extend(
        [
            "---",
            "",
            f"# 项目周报 — 截至 {date_str}",
            "",
            f"> 报告周期：`{week_start}` 至 `{date_str}`（虚构 POC 数据 / Example Corp）。",
            "",
            f"- Outlook 邮件正文：[{stem}.email.txt]({stem}.email.txt)",
            f"- 独立 HTML 附件：[{stem}.html]({stem}.html)",
            "",
            "## 本周完成",
            "",
        ]
    )

    if completed:
        lines.extend(
            [
                "| ID | 类型 | 名称 | 系统 | 负责人 | 实际完成 |",
                "| --- | --- | --- | --- | --- | --- |",
            ]
        )
        for item in completed:
            target = rel_link(target_reports_dir, item["_path"])
            lines.append(
                f"| [{item['id']}]({target}) | `{item['type']}` | {escape_md_inline(item['title'])} | "
                f"`{item['system']}` | {escape_md_inline(item['owner'])} | `{date_to_str(item.get('actual_date'))}` |"
            )
    else:
        lines.append("- 本周期内无已标记 `done` 的里程碑或任务。")

    lines.extend(
        [
            "",
            f"## 下周计划 ({next_start} ~ {next_end})",
            "",
        ]
    )
    if next_plan:
        lines.extend(
            [
                "| ID | 类型 | 名称 | 系统 | 负责人 | 计划日期 | RAG |",
                "| --- | --- | --- | --- | --- | --- | --- |",
            ]
        )
        for item in next_plan:
            target = rel_link(target_reports_dir, item["_path"])
            lines.append(
                f"| [{item['id']}]({target}) | `{item['type']}` | {escape_md_inline(item['title'])} | "
                f"`{item['system']}` | {escape_md_inline(item['owner'])} | `{date_to_str(item.get('planned_date'))}` | "
                f"`{item['rag_status']}` |"
            )
    else:
        lines.append("- 未来 7 天内暂无未完成计划项。")

    lines.extend(
        [
            "",
            "## 风险阻塞",
            "",
        ]
    )
    if risks:
        lines.extend(
            [
                "| ID | 类型 | 系统 | 负责人 | RAG | 风险与阻塞说明 |",
                "| --- | --- | --- | --- | --- | --- |",
            ]
        )
        for item in risks:
            target = rel_link(target_reports_dir, item["_path"])
            risk_text = escape_md_inline(item.get("risk") or "-")
            lines.append(
                f"| [{item['id']}]({target}) | `{item['type']}` | `{item['system']}` | "
                f"{escape_md_inline(item['owner'])} | `{item['rag_status']}` | {risk_text} |"
            )
    else:
        lines.append("- 当前无 amber/red 风险项。")

    lines.extend(
        [
            "",
            "## 里程碑 RAG 总览",
            "",
            "| ID | 里程碑 | 系统 | 负责人 | 计划日期 | 实际日期 | RAG | 状态 |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
    )
    for ms in milestones:
        target = rel_link(target_reports_dir, ms["_path"])
        lines.append(
            f"| [{ms['id']}]({target}) | {escape_md_inline(ms['title'])} | `{ms['system']}` | {escape_md_inline(ms['owner'])} | "
            f"`{date_to_str(ms.get('planned_date'))}` | `{date_to_str(ms.get('actual_date'))}` | "
            f"`{ms['rag_status']}` | `{ms['status']}` |"
        )

    lines.append("")
    return "\n".join(lines)


def render_email_txt(
    week_ending: dt.date,
    completed: list[dict[str, Any]],
    next_plan: list[dict[str, Any]],
    risks: list[dict[str, Any]],
    milestones: list[dict[str, Any]],
    attachment: str,
) -> str:
    date_str = week_ending.isoformat()
    week_start = (week_ending - dt.timedelta(days=6)).isoformat()
    next_start = (week_ending + dt.timedelta(days=1)).isoformat()
    next_end = (week_ending + dt.timedelta(days=7)).isoformat()

    lines = [
        f"Subject: [Weekly Status][FAKE DATA POC] Example Corp Project Lifecycle Update ({date_str})",
        "",
        f"Hi Team,",
        "",
        f"以下为 {week_start} 至 {date_str} 的项目与生产支持周报摘要（虚构 POC 示例数据）：",
        "",
        "一、本周完成",
    ]
    if completed:
        for item in completed:
            lines.append(
                f"- [{item['id']}] {item['title']} ({item['system']}, {item['owner']}, 实际完成: {date_to_str(item.get('actual_date'))})"
            )
    else:
        lines.append("- 无")

    lines.extend(["", f"二、下周计划 ({next_start} ~ {next_end})"])
    if next_plan:
        for item in next_plan:
            lines.append(
                f"- [{item['id']}] {item['title']} ({item['system']}, {item['owner']}, 计划: {date_to_str(item.get('planned_date'))}, RAG: {item['rag_status'].upper()})"
            )
    else:
        lines.append("- 无")

    lines.extend(["", "三、风险阻塞"])
    if risks:
        for item in risks:
            lines.append(
                f"- [{item['id']}] ({item['rag_status'].upper()}, {item['owner']}) {item['title']} — {item.get('risk') or '未填写具体说明'}"
            )
    else:
        lines.append("- 无")

    lines.extend(["", "四、里程碑 RAG 概览"])
    for ms in milestones:
        lines.append(
            f"- {ms['id']} {ms['title']}: RAG={ms['rag_status'].upper()}, Status={ms['status']}, Planned={date_to_str(ms.get('planned_date'))}, Actual={date_to_str(ms.get('actual_date'))}"
        )

    lines.extend(["", "附件：" + attachment, ""])
    return "\n".join(lines)


def rag_badge(rag: str) -> str:
    colors = {
        "green": ("#dcfce7", "#166534"),
        "amber": ("#fef3c7", "#92400e"),
        "red": ("#fee2e2", "#991b1b"),
    }
    bg, fg = colors.get(rag, ("#e2e8f0", "#334155"))
    return (
        f'<span style="display:inline-block;padding:2px 8px;border-radius:999px;'
        f'font-size:12px;font-weight:600;background:{bg};color:{fg};">'
        f"{html.escape(rag.upper())}</span>"
    )


def render_standalone_html(
    week_ending: dt.date,
    completed: list[dict[str, Any]],
    next_plan: list[dict[str, Any]],
    risks: list[dict[str, Any]],
    milestones: list[dict[str, Any]],
) -> str:
    date_str = week_ending.isoformat()
    week_start = (week_ending - dt.timedelta(days=6)).isoformat()

    def build_rows(items: list[dict[str, Any]], mode: str) -> str:
        if not items:
            return '<tr><td colspan="6">暂无记录</td></tr>'
        out = []
        for item in items:
            esc = html.escape
            if mode == "done":
                col4 = esc(date_to_str(item.get("actual_date")))
                col5 = rag_badge(str(item.get("rag_status", "green")))
            elif mode == "plan":
                col4 = esc(date_to_str(item.get("planned_date")))
                col5 = rag_badge(str(item.get("rag_status", "green")))
            else:
                col4 = rag_badge(str(item.get("rag_status", "amber")))
                col5 = esc(str(item.get("risk") or "-"))
            out.append(
                "<tr>"
                f"<td><code>{esc(str(item['id']))}</code></td>"
                f"<td>{esc(str(item['title']))}</td>"
                f"<td><code>{esc(str(item['system']))}</code></td>"
                f"<td>{esc(str(item['owner']))}</td>"
                f"<td>{col4}</td>"
                f"<td>{col5}</td>"
                "</tr>"
            )
        return "\n".join(out)

    ms_rows = (
        "\n".join(
            "<tr>"
            f"<td><code>{html.escape(str(ms['id']))}</code></td>"
            f"<td>{html.escape(str(ms['title']))}</td>"
            f"<td>{html.escape(str(ms['owner']))}</td>"
            f"<td>{html.escape(date_to_str(ms.get('planned_date')))}</td>"
            f"<td>{html.escape(date_to_str(ms.get('actual_date')))}</td>"
            f"<td>{rag_badge(str(ms['rag_status']))}</td>"
            f"<td><code>{html.escape(str(ms['status']))}</code></td>"
            "</tr>"
            for ms in milestones
        )
        if milestones
        else '<tr><td colspan="7">暂无记录</td></tr>'
    )

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>项目周报 - {date_str} (FAKE DATA POC)</title>
<style>
  body {{ font-family: "PingFang SC", "Microsoft YaHei", system-ui, -apple-system, sans-serif; margin: 0; padding: 24px; background: #f8fafc; color: #0f172a; line-height: 1.55; }}
  .container {{ max-width: 900px; margin: 0 auto; background: #ffffff; border: 1px solid #e2e8f0; border-radius: 10px; padding: 24px 28px; }}
  .notice {{ background: #fefce8; border-left: 4px solid #ca8a04; padding: 10px 14px; border-radius: 4px; font-size: 13px; margin-bottom: 18px; }}
  h1 {{ margin: 0 0 6px; font-size: 22px; }}
  .meta {{ color: #475569; font-size: 13px; margin-bottom: 20px; }}
  h2 {{ font-size: 17px; margin: 22px 0 10px; border-bottom: 1px solid #e2e8f0; padding-bottom: 6px; color: #0f4c5c; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; margin-bottom: 12px; }}
  th, td {{ border: 1px solid #e2e8f0; padding: 8px 10px; text-align: left; vertical-align: top; }}
  th {{ background: #f1f5f9; font-weight: 600; }}
  code {{ background: #f1f5f9; padding: 1px 5px; border-radius: 4px; font-size: 12px; }}
</style>
</head>
<body>
  <div class="container">
    <div class="notice"><strong>FAKE DATA ONLY (M0 POC):</strong> 本周报全部内容均为 Example Corp 虚构示例数据，仅用于演示独立 HTML 邮件附件导出。</div>
    <h1>项目与生产支持周报（截至 {date_str}）</h1>
    <div class="meta">报告周期：{week_start} ~ {date_str} | 来源：wiki/projects/ front matter</div>

    <h2>本周完成</h2>
    <table>
      <thead><tr><th>ID</th><th>事项</th><th>系统</th><th>负责人</th><th>实际完成</th><th>RAG</th></tr></thead>
      <tbody>{build_rows(completed, "done")}</tbody>
    </table>

    <h2>下周计划</h2>
    <table>
      <thead><tr><th>ID</th><th>事项</th><th>系统</th><th>负责人</th><th>计划日期</th><th>RAG</th></tr></thead>
      <tbody>{build_rows(next_plan, "plan")}</tbody>
    </table>

    <h2>风险阻塞</h2>
    <table>
      <thead><tr><th>ID</th><th>事项</th><th>系统</th><th>负责人</th><th>RAG</th><th>风险说明</th></tr></thead>
      <tbody>{build_rows(risks, "risk")}</tbody>
    </table>

    <h2>里程碑 RAG 总览</h2>
    <table>
      <thead><tr><th>ID</th><th>里程碑</th><th>负责人</th><th>计划日期</th><th>实际日期</th><th>RAG</th><th>状态</th></tr></thead>
      <tbody>{ms_rows}</tbody>
    </table>
  </div>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate weekly status report from project front matter.")
    parser.add_argument(
        "--week-ending",
        help="Week-ending date in YYYY-MM-DD format (defaults to latest date in project data).",
    )
    parser.add_argument(
        "--only-if-empty",
        action="store_true",
        help="Skip generation if any weekly-*.md report already exists in the project's reports directory (used by routine build.sh).",
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=DEFAULT_DATA_DIR,
        help=f"Directory containing projects.yaml (default: {DEFAULT_DATA_DIR}).",
    )
    parser.add_argument(
        "--project",
        help="Override target project ID (defaults to defaults.weekly_report_project in projects.yaml).",
    )
    args = parser.parse_args()

    try:
        projects_cfg = load_projects(args.data / "projects.yaml")
    except PortalConfigError as exc:
        print(f"ERROR: Failed to load projects config:\n{exc}", file=sys.stderr)
        return 1

    project_id = args.project.strip() if args.project else projects_cfg.weekly_report_project
    if project_id not in projects_cfg.by_id:
        print(
            f"ERROR: Unknown weekly report project {project_id!r}; configured={list(projects_cfg.project_ids)}",
            file=sys.stderr,
        )
        return 1

    reports_dir = reports_dir_for(project_id)
    existing = {}
    for path in reports_dir.glob("weekly-*.md"):
        if is_translation_file(path):
            continue
        meta, _, err = parse_frontmatter(path)
        if not err and meta and meta.get("project") == project_id and meta.get("id"):
            existing[normalize_date(meta.get("date"))] = (path.stem, meta["id"])
    if args.only_if_empty and not args.week_ending and existing:
        print(f"Preserving existing weekly reports for {project_id}")
        return 0

    milestones, tasks = load_project_items(project_id=project_id)
    if args.week_ending:
        week_ending = dt.date.fromisoformat(args.week_ending)
    else:
        week_ending = infer_default_week_ending(milestones + tasks)

    completed, next_plan, risks = classify_items(week_ending, milestones, tasks)

    reports_dir.mkdir(parents=True, exist_ok=True)
    date_str = week_ending.isoformat()

    stem, report_id = existing.get(
        week_ending, (f"weekly-{project_id}-{date_str}", f"RPT-{project_id}-{date_str}")
    )
    md_path = reports_dir / f"{stem}.md"
    txt_path = reports_dir / f"{stem}.email.txt"
    html_path = reports_dir / f"{stem}.html"

    md_path.write_text(
        render_markdown(
            week_ending,
            completed,
            next_plan,
            risks,
            milestones,
            project_id=project_id,
            report_id=report_id,
            stem=stem,
            reports_dir=reports_dir,
        ),
        encoding="utf-8",
    )
    txt_path.write_text(
        render_email_txt(week_ending, completed, next_plan, risks, milestones, html_path.name),
        encoding="utf-8",
    )
    html_path.write_text(
        render_standalone_html(week_ending, completed, next_plan, risks, milestones),
        encoding="utf-8",
    )

    print(
        f"Generated weekly report for {date_str}: "
        f"{md_path.relative_to(WIKI_DIR.parent)}, "
        f"{txt_path.relative_to(WIKI_DIR.parent)}, "
        f"{html_path.relative_to(WIKI_DIR.parent)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
