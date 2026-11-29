"""Generate deterministic build-time MI pages (EN & ZH) with inline SVG charts and hub KPI strips."""

from __future__ import annotations

import html
import math
import os
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from _frontmatter import (
    MI_DIR,
    WIKI_DIR,
    date_to_str,
    escape_md_inline,
    iter_wiki_markdown,
    md_code_span,
    normalize_date,
    parse_frontmatter,
)
from _portal_config import PortalConfigError, load_projects
from _portal_model import PROJECT_ARTIFACT_TYPES, is_published

KPI_BEGIN = "<!-- KPI:BEGIN -->"
KPI_END = "<!-- KPI:END -->"

HUB_EN = WIKI_DIR / "index.md"
HUB_ZH = WIKI_DIR / "index.zh.md"


def rel_link(from_dir: Path, target_path: Path) -> str:
    """Compute POSIX relative link from from_dir to target_path."""
    return Path(os.path.relpath(target_path, from_dir)).as_posix()


def esc(text: Any) -> str:
    return html.escape(str(text), quote=True)


def pill(kind: str, value: Any) -> str:
    val = str(value)
    slug = re.sub(r"[^a-z0-9-]+", "-", val.lower()).strip("-") or "unknown"
    return f'<span class="kb-pill kb-{kind}-{slug}">{esc(val)}</span>'


def css_bar(count: float, max_count: float, tone: str = "primary") -> str:
    """Render a compact CSS-variable progress bar safe for light/dark themes and strict Markdown."""
    pct = 0 if max_count <= 0 else round((count / max_count) * 100)
    pct = max(4, pct) if count > 0 else 0
    return (
        f'<span class="kb-bar" aria-hidden="true">'
        f'<span class="kb-bar__fill kb-bar__fill--{tone}" style="width:{pct}%"></span>'
        f"</span>"
    )


def strip_affixes(title: str) -> str:
    cleaned = re.sub(r"^(\s*\[[^\]]*\]\s*)+", "", title or "")
    cleaned = re.sub(r"\s*\([^)]*\)\s*$", "", cleaned)
    return " ".join(cleaned.split()).strip() or title


def _svg_open(width: int, height: int, title_text: str, aria_label: str) -> str:
    return (
        f'<svg class="kb-svg" viewBox="0 0 {width} {height}" width="100%" '
        f'role="img" aria-label="{esc(aria_label)}" xmlns="http://www.w3.org/2000/svg">'
        f"<title>{esc(title_text)}</title>"
    )


def svg_ff_per_month(ff_by_month: Counter[str], lang: str) -> str:
    months = sorted(ff_by_month.keys())
    title_text = "每月 FF 事件趋势" if lang == "zh" else "Monthly Firefighting Incidents"
    if not months:
        empty_msg = "暂无月度 FF 数据" if lang == "zh" else "No monthly FF data"
        return (
            '<figure class="kb-chart">'
            + _svg_open(640, 120, title_text, title_text)
            + f'<text x="320" y="64" text-anchor="middle" fill="currentColor" font-size="13">{esc(empty_msg)}</text>'
            + "</svg></figure>"
        )

    w, h = 640, 210
    pad_l, pad_r, pad_t, pad_b = 44, 20, 24, 38
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b
    max_val = max(ff_by_month.values())
    y_max = max(2, int(math.ceil(max_val)))
    step_y = 1 if y_max <= 5 else max(1, int(math.ceil(y_max / 4)))

    parts = ['<figure class="kb-chart">' + _svg_open(w, h, title_text, title_text)]
    for tick in range(0, y_max + 1, step_y):
        y = pad_t + plot_h - (tick / y_max) * plot_h
        parts.append(
            f'<line x1="{pad_l}" y1="{y:.1f}" x2="{w - pad_r}" y2="{y:.1f}" '
            f'stroke="var(--kb-chart-grid)" stroke-width="1" />'
            f'<text x="{pad_l - 8}" y="{y + 4:.1f}" text-anchor="end" fill="var(--md-default-fg-color--light)" '
            f'font-size="11" class="kb-svg-num">{tick}</text>'
        )

    n = len(months)
    slot_w = plot_w / n
    bar_w = min(56.0, slot_w * 0.52)
    for idx, month in enumerate(months):
        val = ff_by_month[month]
        bar_h = (val / y_max) * plot_h if y_max else 0
        x = pad_l + idx * slot_w + (slot_w - bar_w) / 2
        y = pad_t + plot_h - bar_h
        cx = x + bar_w / 2
        parts.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" rx="3" fill="var(--kb-chart-primary)" />'
            f'<text x="{cx:.1f}" y="{max(14.0, y - 6):.1f}" text-anchor="middle" fill="currentColor" '
            f'font-size="12" font-weight="600" class="kb-svg-num">{val}</text>'
            f'<text x="{cx:.1f}" y="{h - 14}" text-anchor="middle" fill="var(--md-default-fg-color--light)" '
            f'font-size="11" class="kb-svg-num">{esc(month)}</text>'
        )
    parts.append("</svg>")
    cap = "图 1：每月新增 FF 事件数" if lang == "zh" else "Chart 1: Monthly FF incidents"
    parts.append(f"<figcaption>{esc(cap)}</figcaption></figure>")
    return "".join(parts)


def svg_horizontal_bars(
    items: list[tuple[str, float, str]],
    title_text: str,
    caption: str,
    bar_var: str = "var(--kb-chart-primary)",
) -> str:
    if not items:
        return (
            '<figure class="kb-chart">'
            + _svg_open(640, 100, title_text, title_text)
            + f'<text x="320" y="54" text-anchor="middle" fill="currentColor" font-size="13">{esc(title_text)}: 0</text>'
            + "</svg></figure>"
        )

    w = 640
    row_h = 34
    pad_l, pad_r, pad_t, pad_b = 76, 88, 14, 10
    h = pad_t + pad_b + len(items) * row_h
    track_w = w - pad_l - pad_r
    max_val = max(v for _, v, _ in items) or 1.0

    parts = ['<figure class="kb-chart">' + _svg_open(w, h, title_text, title_text)]
    for idx, (label, val, value_text) in enumerate(items):
        y_center = pad_t + idx * row_h + row_h / 2
        bar_y = y_center - 8
        fill_w = max(4.0, (val / max_val) * track_w) if val > 0 else 0.0
        parts.append(
            f'<text x="{pad_l - 12}" y="{y_center + 4:.1f}" text-anchor="end" fill="currentColor" '
            f'font-size="12" font-weight="600" class="kb-svg-num">{esc(label)}</text>'
            f'<rect x="{pad_l}" y="{bar_y:.1f}" width="{track_w}" height="16" rx="3" fill="var(--kb-chart-track)" />'
            f'<rect x="{pad_l}" y="{bar_y:.1f}" width="{fill_w:.1f}" height="16" rx="3" fill="{bar_var}" />'
            f'<text x="{pad_l + track_w + 10}" y="{y_center + 4:.1f}" text-anchor="start" fill="currentColor" '
            f'font-size="12" class="kb-svg-num">{esc(value_text)}</text>'
        )
    parts.append("</svg>")
    parts.append(f"<figcaption>{esc(caption)}</figcaption></figure>")
    return "".join(parts)


def svg_rag_mix(rag_counts: Counter[str], lang: str) -> str:
    green = rag_counts.get("green", 0)
    amber = rag_counts.get("amber", 0)
    red = rag_counts.get("red", 0)
    total = green + amber + red
    title_text = "里程碑 RAG 状态分布" if lang == "zh" else "Milestone RAG Mix"

    w, h = 640, 104
    pad_x = 12
    bar_w = w - pad_x * 2
    bar_y, bar_h = 18, 26

    parts = ['<figure class="kb-chart">' + _svg_open(w, h, title_text, title_text)]
    if total == 0:
        parts.append(
            f'<rect x="{pad_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="4" fill="var(--kb-chart-track)" />'
        )
    else:
        segments = [
            ("GREEN", green, "var(--kb-green-bar)"),
            ("AMBER", amber, "var(--kb-amber-bar)"),
            ("RED", red, "var(--kb-red-bar)"),
        ]
        cur_x = float(pad_x)
        non_zero = [(lbl, cnt, col) for lbl, cnt, col in segments if cnt > 0]
        for idx, (lbl, cnt, col) in enumerate(non_zero):
            seg_w = (bar_x_end := pad_x + bar_w) - cur_x if idx == len(non_zero) - 1 else (cnt / total) * bar_w
            parts.append(
                f'<rect x="{cur_x:.1f}" y="{bar_y}" width="{seg_w:.1f}" height="{bar_h}" fill="{col}" />'
            )
            if seg_w >= 46:
                pct = round((cnt / total) * 100)
                parts.append(
                    f'<text x="{cur_x + seg_w / 2:.1f}" y="{bar_y + 17}" text-anchor="middle" '
                    f'fill="var(--kb-bar-label-fg)" font-size="11" font-weight="700" class="kb-svg-num">{cnt} ({pct}%)</text>'
                )
            cur_x += seg_w

    legend_items = [
        ("Green" if lang == "en" else "Green 正常", green, "var(--kb-green-bar)"),
        ("Amber" if lang == "en" else "Amber 关注", amber, "var(--kb-amber-bar)"),
        ("Red" if lang == "en" else "Red 风险", red, "var(--kb-red-bar)"),
    ]
    lx = float(pad_x)
    for lbl, cnt, col in legend_items:
        pct = round((cnt / total) * 100) if total else 0
        parts.append(
            f'<rect x="{lx:.1f}" y="66" width="12" height="12" rx="2" fill="{col}" />'
            f'<text x="{lx + 18:.1f}" y="76" fill="currentColor" font-size="12" class="kb-svg-num">'
            f"{esc(lbl)}: {cnt} ({pct}%)</text>"
        )
        lx += 165.0

    parts.append("</svg>")
    cap = "图 4：里程碑 RAG 状态占比" if lang == "zh" else "Chart 4: Milestone RAG status distribution"
    parts.append(f"<figcaption>{esc(cap)}</figcaption></figure>")
    return "".join(parts)


def replace_marker_block(text: str, begin_marker: str, end_marker: str, content: str, path: Path) -> str:
    pattern = re.compile(
        re.escape(begin_marker) + r".*?" + re.escape(end_marker),
        re.DOTALL,
    )
    if not pattern.search(text):
        raise ValueError(f"Missing marker pair {begin_marker} ... {end_marker} in {path}")
    replacement = f"{begin_marker}\n{content}\n{end_marker}"
    return pattern.sub(lambda _m: replacement, text, count=1)


def render_kpi_strip(
    total_ff: int,
    confirmed_runbooks: int,
    latest_month: str,
    ff_this_month: int,
    avg_ttr: float,
    avg_ttr_n: int,
    milestones_at_risk: int,
    red_cnt: int,
    amber_cnt: int,
    lang: str,
) -> str:
    risk_cls = " kb-kpi--alert" if red_cnt > 0 else (" kb-kpi--warn" if amber_cnt > 0 else "")
    month_label = latest_month or "-"
    ttr_display = f"{avg_ttr:.2f}h" if avg_ttr_n > 0 else "-"

    if lang == "zh":
        cards = [
            ("kb-kpi", str(total_ff), "累计 FF 事件", "已确认并归档的 FF 事件"),
            ("kb-kpi", str(confirmed_runbooks), "已闭环 Runbook", "已确认并发布"),
            ("kb-kpi", str(ff_this_month), "本月新增 FF", f"统计月份 {month_label}"),
            ("kb-kpi", ttr_display, "平均处置时长", f"已闭环样本均值 (n={avg_ttr_n})"),
            (f"kb-kpi{risk_cls}", str(milestones_at_risk), "风险里程碑", f"Red {red_cnt} / Amber {amber_cnt}"),
        ]
        region_label = "核心运维与项目 KPI 摘要"
    else:
        cards = [
            ("kb-kpi", str(total_ff), "Confirmed FF Incidents", "Published firefighting cases"),
            ("kb-kpi", str(confirmed_runbooks), "Confirmed Runbooks", "Published & closed/resolved"),
            ("kb-kpi", str(ff_this_month), "FF This Month", f"Latest month {month_label}"),
            ("kb-kpi", ttr_display, "Average TTR", f"Resolved/closed (n={avg_ttr_n})"),
            (f"kb-kpi{risk_cls}", str(milestones_at_risk), "Milestones at Risk", f"Red {red_cnt} / Amber {amber_cnt}"),
        ]
        region_label = "Key Operational and Project KPIs"

    items_html = "".join(
        f'<div class="{cls}">'
        f'<div class="kb-kpi__value">{esc(val)}</div>'
        f'<div class="kb-kpi__label">{esc(lbl)}</div>'
        f'<div class="kb-kpi__sub">{esc(sub)}</div>'
        f"</div>"
        for cls, val, lbl, sub in cards
    )
    return f'<div class="kb-kpi-strip" role="region" aria-label="{esc(region_label)}">{items_html}</div>'


def render_mi_markdown(data: dict[str, Any], lang: str, mi_dir: Path = MI_DIR) -> str:
    records = data["records"]
    system_pages = data["system_pages"]
    stage_counts = data["stage_counts"]
    type_counts = data["type_counts"]
    status_counts = data["status_counts"]
    ff_records = data["ff_records"]
    ff_by_month = data["ff_by_month"]
    ff_by_system = data["ff_by_system"]
    recurring = data["recurring"]
    avg_items = data["avg_items"]
    source_format_counts = data["source_format_counts"]
    rag_counts = data["rag_counts"]
    milestone_records = data["milestone_records"]
    avg_ttr = data["avg_ttr"]
    avg_ttr_n = data["avg_ttr_n"]
    latest_month = data["latest_month"]

    is_zh = lang == "zh"
    lines: list[str] = []

    if is_zh:
        lines.extend(
            [
                "# MI 统计看板 (Build-Time Management Information)",
                "",
                '!!! info "构建时自动生成（仅统计已确认条目）"',
                "    本页面由 `scripts/build_mi.py` 在构建时聚合 `wiki/`（不含 `wiki/mi/`）中**已确认并发布**的 YAML front matter 生成（草稿及未闭环条目已在构建期过滤，不输出任何草稿计数），包含静态内联 SVG 图表与明细表，无需后端数据库或外部脚本。",
                "",
            ]
        )
    else:
        lines.extend(
            [
                "# Management Information (MI) Dashboard",
                "",
                '!!! info "Generated at build time (confirmed entries only)"',
                "    This page is generated during `scripts/build_mi.py` from **confirmed & published** YAML front matter across `wiki/` (excluding `wiki/mi/`). Unpublished drafts and open items are excluded at build time with zero draft inventory or counts emitted.",
                "",
            ]
        )

    lines.append(
        render_kpi_strip(
            total_ff=len(ff_records),
            confirmed_runbooks=type_counts.get("runbook", 0),
            latest_month=latest_month,
            ff_this_month=ff_by_month.get(latest_month, 0) if latest_month else 0,
            avg_ttr=avg_ttr,
            avg_ttr_n=avg_ttr_n,
            milestones_at_risk=data["milestones_at_risk"],
            red_cnt=rag_counts.get("red", 0),
            amber_cnt=rag_counts.get("amber", 0),
            lang=lang,
        )
    )
    lines.append("")

    if is_zh:
        lines.append(
            f"- **已确认页面总数（不含 MI）：** {len(records)} | **闭环 Runbook：** {type_counts.get('runbook', 0)} | **项目里程碑：** {len(milestone_records)} | **项目任务：** {type_counts.get('task', 0)}"
        )
    else:
        lines.append(
            f"- **Confirmed Wiki Pages (excl. MI):** {len(records)} | **Runbooks:** {type_counts.get('runbook', 0)} | **Milestones:** {len(milestone_records)} | **Tasks:** {type_counts.get('task', 0)}"
        )

    # 1. Monthly FF Chart + Table
    lines.extend(
        [
            "",
            "## 每月 FF 事件数量" if is_zh else "## Firefighting Incidents per Month",
            "",
            svg_ff_per_month(ff_by_month, lang),
            "",
            "| 月份 | FF 数量 | 趋势 |" if is_zh else "| Month | FF Count | Distribution |",
            "| --- | ---: | --- |",
        ]
    )
    max_month = max(ff_by_month.values(), default=1)
    for month in sorted(ff_by_month.keys()):
        cnt = ff_by_month[month]
        lines.append(f"| `{month}` | {cnt} | {css_bar(cnt, max_month, 'amber')} |")

    # 2. FF by System Chart + Table
    sys_ff_sorted = sorted(ff_by_system.items(), key=lambda kv: (-kv[1], kv[0]))
    sys_chart_items = [(code, float(cnt), str(cnt)) for code, cnt in sys_ff_sorted]
    lines.extend(
        [
            "",
            "## 按系统分布的 FF 事件" if is_zh else "## Firefighting Incidents by System",
            "",
            svg_horizontal_bars(
                sys_chart_items,
                "按系统分布的 FF 事件数" if is_zh else "FF Incidents by System",
                "图 2：各虚构系统累计 FF 数量" if is_zh else "Chart 2: Cumulative FF count by system",
                bar_var="var(--kb-chart-primary)",
            ),
            "",
            "| 系统 | FF 数量 | 分布 |" if is_zh else "| System | FF Count | Distribution |",
            "| --- | ---: | --- |",
        ]
    )
    max_sys_ff = max(ff_by_system.values(), default=1)
    for sys_code, cnt in sys_ff_sorted:
        sys_cell = (
            f"[{sys_code}]({rel_link(mi_dir, system_pages[sys_code])})"
            if sys_code in system_pages
            else f"`{sys_code}`"
        )
        lines.append(f"| {sys_cell} | {cnt} | {css_bar(cnt, max_sys_ff, 'primary')} |")

    # 3. Average TTR by System Chart + Table
    ttr_chart_items = [
        (sys_code, avg_val, f"{avg_val:.2f}h (n={sample_n})")
        for sys_code, sample_n, avg_val in sorted(avg_items, key=lambda x: (-x[2], x[0]))
    ]
    ttr_summary = (
        f"已确认且已闭环样本平均处置时长：**{avg_ttr:.2f}h**（`n={avg_ttr_n}`，仅统计 `resolved`/`closed` 且 `TTR > 0` 的已确认条目）。"
        if is_zh
        else f"Confirmed resolved/closed average TTR: **{avg_ttr:.2f}h** (`n={avg_ttr_n}`, confirmed `resolved`/`closed` items with `TTR > 0`)."
    )
    lines.extend(
        [
            "",
            "## 按系统平均处理时长" if is_zh else "## Average Time to Resolve (TTR) by System",
            "",
            ttr_summary,
            "",
            svg_horizontal_bars(
                ttr_chart_items,
                "按系统平均处置时长（小时）" if is_zh else "Average TTR by System (Hours)",
                "图 3：各系统已闭环 Runbook 与 FF 平均处理耗时（仅含已确认且 TTR > 0 条目）"
                if is_zh
                else "Chart 3: Mean hours to resolve for confirmed resolved/closed Runbooks and FF entries (TTR > 0)",
                bar_var="var(--kb-chart-secondary)",
            ),
            "",
            "| 系统 | 样本数 (已闭环) | 平均耗时 (小时) | 对比 |"
            if is_zh
            else "| System | Samples (Resolved/Closed) | Avg TTR (h) | Comparison |",
            "| --- | ---: | ---: | --- |",
        ]
    )
    max_avg = max((x[2] for x in avg_items), default=1.0)
    for sys_code, sample_n, avg_val in avg_items:
        sys_cell = (
            f"[{sys_code}]({rel_link(mi_dir, system_pages[sys_code])})"
            if sys_code in system_pages
            else f"`{sys_code}`"
        )
        lines.append(
            f"| {sys_cell} | {sample_n} | {avg_val:.2f} | {css_bar(avg_val, max_avg, 'secondary')} |"
        )

    # 4. Milestone RAG Mix Chart + Tables
    lines.extend(
        [
            "",
            "## 里程碑进度与 RAG 汇总" if is_zh else "## Milestone Summary & RAG Mix",
            "",
            svg_rag_mix(rag_counts, lang),
            "",
            "| RAG 状态 | 里程碑数量 | 分布 |" if is_zh else "| RAG Status | Milestones | Distribution |",
            "| --- | ---: | --- |",
        ]
    )
    max_rag = max(rag_counts.values(), default=1)
    for rag in ("green", "amber", "red"):
        cnt = rag_counts.get(rag, 0)
        lines.append(f"| {pill('rag', rag)} | {cnt} | {css_bar(cnt, max_rag, rag)} |")

    lines.extend(
        [
            "",
            "| ID | 名称 | 负责人 | 计划日期 | 实际日期 | RAG | 状态 |"
            if is_zh
            else "| ID | Milestone | Owner | Planned | Actual | RAG | Status |",
            "| --- | --- | --- | ---: | ---: | --- | --- |",
        ]
    )
    for ms in milestone_records:
        ms_id = str(ms["id"])
        target = rel_link(mi_dir, ms["_path"])
        ms_name = (
            ms.get("nav_title") or ms.get("title")
            if is_zh
            else (ms.get("nav_title_en") or ms.get("title"))
        )
        lines.append(
            f"| [{ms_id}]({target}) | {escape_md_inline(ms_name or '')} | {escape_md_inline(ms.get('owner', '-'))} | "
            f"{date_to_str(ms.get('planned_date'))} | {date_to_str(ms.get('actual_date'))} | "
            f"{pill('rag', ms.get('rag_status', '-'))} | {pill('status', ms.get('status', '-'))} |"
        )

    # 5. Top Recurring Issues
    lines.extend(
        [
            "",
            "## 重复问题 Top 10" if is_zh else "## Top 10 Recurring Issues",
            "",
            "| ID | 类型 | 系统 | 严重度 | 重复次数 | 标题 |"
            if is_zh
            else "| ID | Type | System | Severity | Recurrence | Title |",
            "| --- | --- | --- | --- | ---: | --- |",
        ]
    )
    for rec in recurring:
        doc_id = str(rec["id"])
        target = rel_link(mi_dir, rec["_path"])
        sys_code = str(rec.get("system", "n/a"))
        sev = str(rec.get("severity", "-"))
        cnt = int(rec.get("recurrence", 0))
        raw_title = str(rec.get("title") or doc_id)
        title = (
            str(rec.get("nav_title") or raw_title)
            if is_zh
            else str(rec.get("nav_title_en") or strip_affixes(raw_title))
        )
        lines.append(
            f"| [{doc_id}]({target}) | {pill('type', rec['type'])} | `{sys_code}` | "
            f"{pill('sev', sev)} | {cnt} | {escape_md_inline(title)} |"
        )

    # 6. Breakdown Tables (Confirmed / Published items only; AC-20 forbids draft counts on public pages)
    project_breakdown = data.get("project_breakdown", [])
    if project_breakdown:
        lines.extend(
            [
                "",
                "## 按项目分布" if is_zh else "## Counts by Project",
                "",
                "| 项目 | 已确认成果 | 系统 | Runbook | FF | 里程碑 | 任务 | 风险项 | 占比条 |"
                if is_zh
                else "| Project | Outcomes | Systems | Runbooks | FF | Milestones | Tasks | At-Risk | Distribution |",
                "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
            ]
        )
        max_proj = max((row["total"] for row in project_breakdown), default=1)
        for row in project_breakdown:
            label = row["name_zh"] if is_zh else row["name_en"]
            proj_page = row.get("page_path")
            if proj_page is not None:
                proj_cell = f"[{escape_md_inline(label)}]({rel_link(mi_dir, proj_page)})"
            else:
                proj_cell = escape_md_inline(label)
            lines.append(
                f"| {proj_cell} | {row['total']} | {row['system']} | {row['runbook']} | {row['ff']} | "
                f"{row['milestone']} | {row['task']} | {row['at_risk']} | {css_bar(row['total'], max_proj, 'primary')} |"
            )

    lines.extend(
        [
            "",
            "## 按阶段分布" if is_zh else "## Counts by SDLC Stage",
            "",
            "| 阶段 | 页面数 | 占比条 |" if is_zh else "| Stage | Pages | Distribution |",
            "| --- | ---: | --- |",
        ]
    )
    max_stage = max(stage_counts.values(), default=1)
    for stage, cnt in sorted(stage_counts.items()):
        lines.append(f"| `{stage}` | {cnt} | {css_bar(cnt, max_stage, 'primary')} |")

    lines.extend(
        [
            "",
            "## 按类型分布" if is_zh else "## Counts by Page Type",
            "",
            "| 类型 | 页面数 | 占比条 |" if is_zh else "| Type | Pages | Distribution |",
            "| --- | ---: | --- |",
        ]
    )
    max_type = max(type_counts.values(), default=1)
    for doc_type, cnt in sorted(type_counts.items()):
        lines.append(f"| {pill('type', doc_type)} | {cnt} | {css_bar(cnt, max_type, 'secondary')} |")

    lines.extend(
        [
            "",
            "## 按状态分布" if is_zh else "## Counts by Status",
            "",
            "| 状态 | 页面数 | 占比条 |" if is_zh else "| Status | Pages | Distribution |",
            "| --- | ---: | --- |",
        ]
    )
    max_status = max(status_counts.values(), default=1)
    for status, cnt in sorted(status_counts.items()):
        lines.append(f"| {pill('status', status)} | {cnt} | {css_bar(cnt, max_status, 'primary')} |")

    lines.extend(
        [
            "",
            "## 入库来源格式分布" if is_zh else "## Ingest Source Formats",
            "",
            "| 来源格式 | 页面数 (Runbook + FF) | 占比条 |"
            if is_zh
            else "| Source Format | Pages (Runbook + FF) | Distribution |",
            "| --- | ---: | --- |",
        ]
    )
    max_sf = max(source_format_counts.values(), default=1)
    for fmt_name in ("eml", "msg", "pdf", "manual", "unspecified"):
        cnt = source_format_counts.get(fmt_name, 0)
        if cnt == 0 and fmt_name == "unspecified":
            continue
        lines.append(f"| `{fmt_name}` | {cnt} | {css_bar(cnt, max_sf, 'secondary')} |")
    for fmt_name in sorted(source_format_counts.keys()):
        if fmt_name not in {"eml", "msg", "pdf", "manual", "unspecified"}:
            cnt = source_format_counts[fmt_name]
            lines.append(f"| `{fmt_name}` | {cnt} | {css_bar(cnt, max_sf, 'secondary')} |")

    lines.append("")
    return "\n".join(lines)


def collect_metrics(wiki_dir: Path = WIKI_DIR, data_dir: Path | None = None) -> dict[str, Any]:
    records: list[dict[str, Any]] = []
    system_pages: dict[str, Path] = {}

    for path in iter_wiki_markdown(skip_mi=True, include_translations=False, wiki_dir=wiki_dir):
        meta, _body, err = parse_frontmatter(path)
        if err or meta is None:
            continue
        if not is_published(meta):
            continue
        rec = dict(meta)
        rec["_path"] = path
        records.append(rec)
        if rec.get("type") == "system" and rec.get("system"):
            system_pages[str(rec["system"])] = path

    resolved_data = data_dir if data_dir is not None else (wiki_dir.parent / "data")
    proj_names: dict[str, tuple[str, str]] = {}
    ordered_pids: list[str] = []
    proj_yaml = resolved_data / "projects.yaml"
    if proj_yaml.is_file():
        try:
            proj_cfg = load_projects(proj_yaml)
            for p in proj_cfg.projects:
                ordered_pids.append(p.id)
                proj_names[p.id] = (p.name_en, p.name_zh)
        except PortalConfigError:
            pass

    by_proj_records: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in records:
        if r.get("type") not in PROJECT_ARTIFACT_TYPES:
            continue
        pid = str(r.get("project") or "").strip()
        if not pid:
            continue
        by_proj_records[pid].append(r)
        if pid not in proj_names:
            ordered_pids.append(pid)
            proj_names[pid] = (pid, pid)

    project_breakdown: list[dict[str, Any]] = []
    for pid in ordered_pids:
        items_p = by_proj_records.get(pid, [])
        t_counts = Counter(str(r.get("type", "")) for r in items_p)
        at_risk_cnt = sum(
            1
            for r in items_p
            if r.get("type") in {"milestone", "task"}
            and (r.get("rag_status") in {"amber", "red"} or r.get("status") == "at-risk")
        )
        proj_page = wiki_dir / "projects" / f"{pid}.md"
        name_en, name_zh = proj_names[pid]
        project_breakdown.append(
            {
                "project_id": pid,
                "name_en": name_en,
                "name_zh": name_zh,
                "total": len(items_p),
                "system": t_counts.get("system", 0),
                "runbook": t_counts.get("runbook", 0),
                "ff": t_counts.get("ff", 0),
                "milestone": t_counts.get("milestone", 0),
                "task": t_counts.get("task", 0),
                "report": t_counts.get("report", 0),
                "at_risk": at_risk_cnt,
                "page_path": proj_page if proj_page.is_file() else None,
            }
        )

    stage_counts = Counter(str(r.get("stage", "hub")) for r in records)
    type_counts = Counter(str(r.get("type", "unknown")) for r in records)
    status_counts = Counter(str(r.get("status", "unknown")) for r in records)

    ff_records = [r for r in records if r.get("type") == "ff"]
    prod_records = [r for r in records if r.get("type") in {"ff", "runbook"}]
    milestone_records = sorted(
        [r for r in records if r.get("type") == "milestone"],
        key=lambda r: str(r.get("id", "")),
    )

    ff_by_month: Counter[str] = Counter()
    ff_by_system: Counter[str] = Counter()
    for r in ff_records:
        d = normalize_date(r.get("date"))
        if d is not None:
            ff_by_month[d.strftime("%Y-%m")] += 1
        ff_by_system[str(r.get("system", "n/a"))] += 1

    ttr_by_system: dict[str, list[float]] = defaultdict(list)
    all_ttr_vals: list[float] = []
    for r in prod_records:
        if r.get("status") not in {"resolved", "closed"}:
            continue
        sys_code = str(r.get("system", "n/a"))
        ttr = r.get("time_to_resolve")
        if isinstance(ttr, (int, float)) and not isinstance(ttr, bool):
            val = float(ttr)
            if val <= 0:
                continue
            ttr_by_system[sys_code].append(val)
            all_ttr_vals.append(val)

    avg_ttr = (sum(all_ttr_vals) / len(all_ttr_vals)) if all_ttr_vals else 0.0
    avg_ttr_n = len(all_ttr_vals)

    avg_items: list[tuple[str, int, float]] = []
    for sys_code in sorted(ttr_by_system.keys()):
        vals = ttr_by_system[sys_code]
        avg_items.append((sys_code, len(vals), sum(vals) / len(vals)))

    recurring = sorted(
        prod_records,
        key=lambda r: (-int(r.get("recurrence", 0)), str(r.get("id", ""))),
    )[:10]

    source_format_counts: Counter[str] = Counter()
    for r in prod_records:
        sf = str(r.get("source_format") or "unspecified")
        source_format_counts[sf] += 1

    rag_counts = Counter(str(r.get("rag_status", "unknown")) for r in milestone_records)
    milestones_at_risk = sum(
        1
        for ms in milestone_records
        if ms.get("rag_status") in {"amber", "red"} or ms.get("status") == "at-risk"
    )
    latest_month = max(ff_by_month.keys(), default="")

    return {
        "records": records,
        "system_pages": system_pages,
        "stage_counts": stage_counts,
        "type_counts": type_counts,
        "status_counts": status_counts,
        "ff_records": ff_records,
        "prod_records": prod_records,
        "milestone_records": milestone_records,
        "ff_by_month": ff_by_month,
        "ff_by_system": ff_by_system,
        "avg_items": avg_items,
        "avg_ttr": avg_ttr,
        "avg_ttr_n": avg_ttr_n,
        "recurring": recurring,
        "source_format_counts": source_format_counts,
        "rag_counts": rag_counts,
        "milestones_at_risk": milestones_at_risk,
        "latest_month": latest_month,
        "project_breakdown": project_breakdown,
    }


def update_hub_kpis(data: dict[str, Any]) -> list[Path]:
    updated_paths: list[Path] = []
    for hub_path, lang in ((HUB_EN, "en"), (HUB_ZH, "zh")):
        if not hub_path.exists():
            continue
        original = hub_path.read_text(encoding="utf-8")
        if KPI_BEGIN not in original or KPI_END not in original:
            continue
        kpi_html = render_kpi_strip(
            total_ff=len(data["ff_records"]),
            confirmed_runbooks=data["type_counts"].get("runbook", 0),
            latest_month=data["latest_month"],
            ff_this_month=data["ff_by_month"].get(data["latest_month"], 0) if data["latest_month"] else 0,
            avg_ttr=data["avg_ttr"],
            avg_ttr_n=data["avg_ttr_n"],
            milestones_at_risk=data["milestones_at_risk"],
            red_cnt=data["rag_counts"].get("red", 0),
            amber_cnt=data["rag_counts"].get("amber", 0),
            lang=lang,
        )
        updated = replace_marker_block(original, KPI_BEGIN, KPI_END, kpi_html, hub_path)
        if updated != original:
            hub_path.write_text(updated, encoding="utf-8")
        updated_paths.append(hub_path)
    return updated_paths


def build_mi(
    wiki_dir: Path = WIKI_DIR,
    mi_dir: Path | None = None,
    data_dir: Path | None = None,
) -> list[Path]:
    target_mi_dir = mi_dir if mi_dir is not None else (wiki_dir / "mi")
    data = collect_metrics(wiki_dir=wiki_dir, data_dir=data_dir)
    target_mi_dir.mkdir(parents=True, exist_ok=True)
    out_en = target_mi_dir / "index.md"
    out_zh = target_mi_dir / "index.zh.md"
    out_en.write_text(render_mi_markdown(data, lang="en", mi_dir=target_mi_dir), encoding="utf-8")
    out_zh.write_text(render_mi_markdown(data, lang="zh", mi_dir=target_mi_dir), encoding="utf-8")
    return [out_en, out_zh]


def main() -> int:
    outputs = build_mi()
    rels = ", ".join(p.relative_to(WIKI_DIR.parent).as_posix() for p in outputs)
    print(f"Generated confirmed-only MI dashboards (draft IDs and counts excluded): {rels}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
