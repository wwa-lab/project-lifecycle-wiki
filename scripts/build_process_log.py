"""Generate the published process-record page and scorecard copies from wiki/log.md + docs/agent-runs/."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
import sys
from typing import Any

import yaml

from _frontmatter import REPO_ROOT, WIKI_DIR, parse_frontmatter

AGENT_RUNS_DIR = REPO_ROOT / "docs" / "agent-runs"
CATALOG_PATH = AGENT_RUNS_DIR / "catalog.yaml"
PROCESS_DIR = WIKI_DIR / "process"
LOG_EN = WIKI_DIR / "log.md"
LOG_ZH = WIKI_DIR / "log.zh.md"

HEADING_RE = re.compile(r"^## \[(\d{4}-\d{2}-\d{2})\]\s+", re.MULTILINE)
SCORE_RE = re.compile(r"\*\*总分\*\*[：:]\s*\*\*(\d+)\s*/\s*100\*\*")
REVIEW_DATE_RE = re.compile(r"\*\*评审时间\*\*[：:]\s*(\d{4}-\d{2}-\d{2})")
P0_RE = re.compile(r"\[P0\]")
FOLDER_DATE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})")
SCORECARD_NAME_RE = re.compile(r"^scorecard-.*\.md$", re.IGNORECASE)

# Full Pages URLs would trip wiki/ DLP (allow-list applies to site/ and root README only).
PAGES_PREFIXES = (
    "https://wwa-lab.github.io/project-lifecycle-wiki/",
    "https://wwa-lab.github.io/project-lifecycle-wiki",
)


@dataclass
class AgentRun:
    source: Path
    rel_source: str
    date: str
    title: str
    title_zh: str
    reviewer: str
    model: str
    score: str
    p0_count: int
    dest_rel: str


def sanitize_for_wiki(text: str) -> str:
    for prefix in PAGES_PREFIXES:
        text = text.replace(prefix, "/")
    return text


def _write_if_changed(path: Path, content: str) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not content.endswith("\n"):
        content += "\n"
    if path.is_file() and path.read_text(encoding="utf-8") == content:
        return False
    path.write_text(content, encoding="utf-8")
    return True


def parse_log_entries(path: Path) -> list[str]:
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8")
    meta, body, err = parse_frontmatter(path)
    source = body if err is None else text
    chunks = re.split(r"(?=^## \[)", source, flags=re.MULTILINE)
    entries = [chunk.strip() for chunk in chunks if chunk.strip().startswith("## [")]
    return entries


def rewrite_scorecard_refs(text: str, published: dict[str, str], *, from_dir: Path) -> str:
    """Turn backtick docs/agent-runs/... paths into wiki links when a published copy exists."""

    def repl(match: re.Match[str]) -> str:
        raw = match.group(1).strip()
        rel = raw.replace("\\", "/")
        if rel.startswith("docs/agent-runs/"):
            key = rel[len("docs/agent-runs/") :]
        else:
            return match.group(0)
        dest = published.get(key)
        if not dest:
            return match.group(0)
        dest_path = WIKI_DIR / dest
        try:
            href = Path(dest_path).relative_to(from_dir).as_posix()
        except ValueError:
            href = dest
        label = Path(key).name
        return f"[{label}]({href})"

    return re.sub(r"`(docs/agent-runs/[^`]+)`", repl, text)


def _load_catalog(catalog_path: Path = CATALOG_PATH) -> list[dict[str, Any]]:
    if not catalog_path.is_file():
        return []
    data = yaml.safe_load(catalog_path.read_text(encoding="utf-8")) or {}
    runs = data.get("runs") if isinstance(data, dict) else None
    return [row for row in (runs or []) if isinstance(row, dict) and row.get("source")]


def _parse_score(text: str) -> str:
    match = SCORE_RE.search(text)
    return f"{match.group(1)} / 100" if match else "—"


def _parse_p0(text: str) -> int:
    return len(P0_RE.findall(text))


def _parse_title(text: str, fallback: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped[2:].strip().strip("`")
    return fallback


def _folder_date(rel: str) -> str:
    first = Path(rel).parts[0] if rel else ""
    match = FOLDER_DATE_RE.match(first)
    return match.group(1) if match else ""


def collect_agent_runs(*, agent_runs_dir: Path = AGENT_RUNS_DIR) -> list[AgentRun]:
    catalog = {str(row["source"]).replace("\\", "/"): row for row in _load_catalog(agent_runs_dir / "catalog.yaml")}
    files = sorted(
        p
        for p in agent_runs_dir.rglob("*.md")
        if p.is_file() and SCORECARD_NAME_RE.match(p.name)
    )
    runs: list[AgentRun] = []
    seen: set[str] = set()
    for path in files:
        rel = path.relative_to(agent_runs_dir).as_posix()
        seen.add(rel)
        text = path.read_text(encoding="utf-8")
        meta = catalog.get(rel, {})
        date = str(meta.get("date") or "").strip()
        if not date:
            reviewed = REVIEW_DATE_RE.search(text)
            date = reviewed.group(1) if reviewed else _folder_date(rel) or "1970-01-01"
        title = str(meta.get("title") or "").strip() or _parse_title(text, path.stem)
        title_zh = str(meta.get("title_zh") or "").strip() or title
        reviewer = str(meta.get("reviewer") or "").strip() or "—"
        model = str(meta.get("model") or "").strip()
        score = str(meta.get("score") or "").strip() or _parse_score(text)
        p0 = int(meta["p0"]) if meta.get("p0") is not None else _parse_p0(text)
        dest_rel = f"process/runs/{rel}"
        runs.append(
            AgentRun(
                source=path,
                rel_source=rel,
                date=date,
                title=title,
                title_zh=title_zh,
                reviewer=reviewer,
                model=model,
                score=score,
                p0_count=p0,
                dest_rel=dest_rel,
            )
        )
    missing = [src for src in catalog if src not in seen]
    if missing:
        raise FileNotFoundError(
            "catalog.yaml references missing scorecards: " + ", ".join(missing)
        )
    runs.sort(key=lambda row: (row.date, row.title), reverse=True)
    return runs


def reviewer_model(run: AgentRun) -> str:
    if run.reviewer and run.model:
        return f"{run.reviewer} / {run.model}"
    return run.reviewer or run.model or "—"


def md_cell(value: str) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ").strip()



_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")


def relocate_wiki_links(text: str) -> str:
    """Rewrite log-page wiki links so they resolve from wiki/process/index.md."""

    def repl(match: re.Match[str]) -> str:
        label, href = match.group(1), match.group(2).strip()
        if href.startswith(("#", "/", "http://", "https://", "mailto:", "tel:", "runs/")):
            return match.group(0)
        if href.startswith("../"):
            return match.group(0)
        return f"[{label}](../{href})"

    return _MD_LINK_RE.sub(repl, text)


def render_process_page(
    *,
    lang: str,
    entries: list[str],
    runs: list[AgentRun],
    published: dict[str, str],
) -> str:
    zh = lang == "zh"
    title = "过程记录" if zh else "Process log"
    nav_title = title
    nav_title_en = "Process log"
    intro = (
        "本页由构建脚本从只追加的 [`wiki/log.md`](../log.md)（新条目在前）"
        "和 `docs/agent-runs/` 生成，请勿手改。打分卡原文在 `docs/agent-runs/`，此处发布经过清洗的副本。"
        if zh
        else "This page is generated at build time from the append-only source "
        "[`wiki/log.md`](../log.md) (newest entries first) and from `docs/agent-runs/`. "
        "Do not hand-edit it. Scorecards are published from sanitized copies of the files in `docs/agent-runs/`."
    )
    runs_heading = "Agent 评审记录" if zh else "Agent runs"
    log_heading = "过程条目" if zh else "Process entries"
    empty_runs = "暂无打分卡。" if zh else "No agent-run scorecards found."
    empty_log = "暂无过程日志条目。" if zh else "No process-log entries found."
    col_date = "日期" if zh else "Date"
    col_reviewer = "评审 / 模型" if zh else "Reviewer / model"
    col_score = "分数" if zh else "Score"
    col_p0 = "P0"
    col_link = "打分卡" if zh else "Scorecard"
    info_title = "构建时生成" if zh else "Generated at build time"

    lines = [
        "---",
        "id: HUB-PROCESS",
        f'title: "{title}"',
        f'nav_title: "{nav_title}"',
        f'nav_title_en: "{nav_title_en}"',
        "type: hub",
        "date: 2026-11-30",
        "status: in-progress",
        "tags:",
        "  - log",
        "  - process",
        "links:",
        "  - HUB-ROOT",
        "  - LOG-WIKI",
        "source_format: manual",
        "---",
        "<!-- AUTO-GENERATED by scripts/build_process_log.py — DO NOT HAND-EDIT / 自动生成，勿手改 -->",
        "",
        f"# {title}",
        "",
        f'!!! info "{info_title}"',
        f"    {intro}",
        "",
        f"## {runs_heading}",
        "",
    ]
    if not runs:
        lines.append(empty_runs)
        lines.append("")
    else:
        lines.append(f"| {col_date} | {col_reviewer} | {col_score} | {col_p0} | {col_link} |")
        lines.append("| --- | --- | ---: | ---: | --- |")
        for run in runs:
            href = Path(run.dest_rel).relative_to("process").as_posix()
            label = run.title_zh if zh else run.title
            link = f"[{md_cell(label)}]({href})"
            lines.append(
                f"| {md_cell(run.date)} | {md_cell(reviewer_model(run))} | "
                f"{md_cell(run.score)} | {run.p0_count} | {link} |"
            )
        lines.append("")

    lines.append(f"## {log_heading}")
    lines.append("")
    if not entries:
        lines.append(empty_log)
        lines.append("")
    else:
        from_dir = PROCESS_DIR
        for entry in entries:
            relocated = relocate_wiki_links(entry)
            lines.append(rewrite_scorecard_refs(relocated, published, from_dir=from_dir))
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def write_scorecard_pages(runs: list[AgentRun]) -> dict[str, str]:
    published: dict[str, str] = {}
    for run in runs:
        dest = WIKI_DIR / run.dest_rel
        body = sanitize_for_wiki(run.source.read_text(encoding="utf-8")).lstrip("\n")
        banner = (
            "---\n"
            "search:\n"
            "  exclude: true\n"
            "hide:\n"
            "  - navigation\n"
            "---\n"
            "<!-- AUTO-GENERATED by scripts/build_process_log.py from "
            f"docs/agent-runs/{run.rel_source} — DO NOT HAND-EDIT -->\n\n"
        )
        content = banner + body
        if not content.endswith("\n"):
            content += "\n"
        _write_if_changed(dest, content)
        published[run.rel_source] = run.dest_rel
    return published


def prune_stale_scorecards(published: dict[str, str]) -> None:
    runs_root = PROCESS_DIR / "runs"
    if not runs_root.is_dir():
        return
    keep = {WIKI_DIR / rel for rel in published.values()}
    for path in runs_root.rglob("*.md"):
        if path not in keep:
            path.unlink()


def build_process_log(*, repo_root: Path = REPO_ROOT) -> None:
    global AGENT_RUNS_DIR, CATALOG_PATH, PROCESS_DIR, LOG_EN, LOG_ZH, WIKI_DIR
    # Allow tests to pass a temp repo by relying on default paths; tests call helpers directly.
    runs = collect_agent_runs()
    published = write_scorecard_pages(runs)
    prune_stale_scorecards(published)
    entries_en = list(reversed(parse_log_entries(LOG_EN)))
    entries_zh = list(reversed(parse_log_entries(LOG_ZH)))
    if not entries_zh:
        entries_zh = entries_en
    _write_if_changed(
        PROCESS_DIR / "index.md",
        render_process_page(lang="en", entries=entries_en, runs=runs, published=published),
    )
    _write_if_changed(
        PROCESS_DIR / "index.zh.md",
        render_process_page(lang="zh", entries=entries_zh, runs=runs, published=published),
    )


def main(argv: list[str] | None = None) -> int:
    build_process_log()
    print("Generated process-record pages: wiki/process/index.md, wiki/process/index.zh.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
