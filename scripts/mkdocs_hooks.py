"""MkDocs hooks for build-time draft exclusion, nav anchor normalization, render-time XSS escaping, page provenance, and legacy redirects."""

from __future__ import annotations

from dataclasses import dataclass
import html
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys
from typing import Any

from markupsafe import Markup, escape
from mkdocs.plugins import event_priority
from mkdocs.structure.nav import Link

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from _frontmatter import (  # noqa: E402
    date_to_str,
    default_counterpart,
    is_translation_file,
    normalize_date,
    parse_effective_frontmatter,
    parse_frontmatter,
    strip_control_chars,
)
from check_dlp import inspect as inspect_dlp
from offline_assets import rewrite_site_cdn_urls  # noqa: E402
from _portal_config import load_all  # noqa: E402
from _portal_model import (  # noqa: E402
    PROJECT_ARTIFACT_TYPES,
    PUBLIC_CONTENT_TYPES,
    is_published,
    sort_n01,
    type_label,
)

_CONTROL_CHAR_RE = re.compile(r"[\x00-\x1f\x7f-\x9f]")


@dataclass
class _ProvenanceCache:
    entries_by_id: dict[str, dict[str, Any]]
    used_by: dict[str, list[dict[str, Any]]]
    projects: dict[str, tuple[str, str]]
    scenarios_for: dict[str, list[tuple[str, str, str]]]


_PROVENANCE_CACHE_BY_DOCS: dict[str, _ProvenanceCache] = {}


def _clean_html(value: Any) -> str:
    cleaned = strip_control_chars(value if value is not None else "", preserve_newlines=False)
    return html.escape(cleaned, quote=True)


def _page_url_dir(wiki_rel: str) -> str:
    norm = PurePosixPath(wiki_rel.strip("/")).as_posix()
    if norm in ("index.md", "index.zh.md"):
        return ""
    if norm.endswith("/index.zh.md"):
        return norm[: -len("/index.zh.md")]
    if norm.endswith("/index.md"):
        return norm[: -len("/index.md")]
    if norm.endswith(".zh.md"):
        return norm[: -len(".zh.md")]
    if norm.endswith(".md"):
        return norm[: -len(".md")]
    return norm


def _rel_dir_href(from_wiki_rel: str, to_wiki_rel: str) -> str:
    from_dir = _page_url_dir(from_wiki_rel)
    to_dir = _page_url_dir(to_wiki_rel)
    rel = os.path.relpath(to_dir or ".", start=from_dir or ".")
    rel_posix = PurePosixPath(rel).as_posix()
    if rel_posix == ".":
        return "./"
    return rel_posix.rstrip("/") + "/"


def _build_provenance_cache(docs_dir: Path) -> _ProvenanceCache:
    """Scan confirmed public entries and optional portal configs under docs_dir/.."""
    entries_by_id: dict[str, dict[str, Any]] = {}
    mi_dir = docs_dir / "mi"

    for path in sorted(docs_dir.rglob("*.md")):
        if mi_dir in path.parents or is_translation_file(path):
            continue
        meta, _body, err = parse_frontmatter(path)
        if err is not None or meta is None:
            continue
        doc_id = str(meta.get("id") or "").strip()
        if not doc_id or meta.get("type") not in PUBLIC_CONTENT_TYPES or not is_published(meta):
            continue

        title_en = str(meta.get("nav_title_en") or meta.get("title") or doc_id).strip()
        title_zh = str(meta.get("nav_title") or title_en).strip()
        zh_sibling = path.with_name(f"{path.stem}.zh.md")
        if zh_sibling.is_file():
            z_meta, _z_body, z_err = parse_frontmatter(zh_sibling)
            if z_err is None and z_meta is not None:
                title_zh = str(z_meta.get("nav_title") or z_meta.get("title") or title_zh).strip()

        uses_list: list[str] = []
        raw_uses = meta.get("uses")
        if isinstance(raw_uses, list):
            for u in raw_uses:
                if isinstance(u, str) and u.strip():
                    uses_list.append(u.strip())

        rec = {
            "id": doc_id,
            "type": str(meta.get("type") or ""),
            "project": str(meta.get("project") or "").strip(),
            "status": str(meta.get("status") or "").strip(),
            "received": meta.get("received"),
            "published": meta.get("published"),
            "date": meta.get("date"),
            "owner": str(meta.get("owner") or "").strip(),
            "source_format": str(meta.get("source_format") or "").strip().lower(),
            "source_file": str(meta.get("source_file") or "").strip(),
            "uses": uses_list,
            "title_en": title_en,
            "title_zh": title_zh,
            "rel_md": path.relative_to(docs_dir).as_posix(),
        }
        entries_by_id[doc_id] = rec

    used_by: dict[str, list[dict[str, Any]]] = {}
    for rec in entries_by_id.values():
        for asset_id in rec["uses"]:
            if asset_id in entries_by_id:
                used_by.setdefault(asset_id, []).append(rec)
    for asset_id, refs in used_by.items():
        used_by[asset_id] = sort_n01(refs)

    projects: dict[str, tuple[str, str]] = {}
    scenarios_for: dict[str, list[tuple[str, str, str]]] = {}
    data_dir = docs_dir.parent / "data"
    if (data_dir / "projects.yaml").is_file() and (data_dir / "scenarios.yaml").is_file():
        try:
            cfg = load_all(data_dir)
            for proj in cfg.projects:
                projects[proj.id] = (proj.name_en, proj.name_zh)
            for sc in cfg.scenarios:
                for ref_id in (*sc.sop, *sc.skills, *sc.prompts, *sc.examples):
                    if ref_id in entries_by_id:
                        scenarios_for.setdefault(ref_id, []).append((sc.id, sc.name_en, sc.name_zh))
        except Exception:
            # Keep hook resilient in minimal/temp MkDocs test repos.
            pass

    return _ProvenanceCache(
        entries_by_id=entries_by_id,
        used_by=used_by,
        projects=projects,
        scenarios_for=scenarios_for,
    )


def _is_source_file_published(abs_src_path: str) -> bool:
    """Return True if a Markdown source file (and its canonical counterpart for translations) passes is_published."""
    src_path = Path(abs_src_path)
    if not src_path.is_file():
        return True

    meta, _body, err = parse_effective_frontmatter(src_path)
    if err is None and meta is not None and not is_published(meta):
        return False

    if is_translation_file(src_path):
        counterpart = default_counterpart(src_path)
        if counterpart is not None and counterpart.is_file():
            base_meta, _base_body, base_err = parse_frontmatter(counterpart)
            if base_err is None and base_meta is not None and not is_published(base_meta):
                return False

    return True


@event_priority(100)
def on_config(config):
    """Allow intranet/CI environments to override site_url via PRODKB_SITE_URL."""
    override_url = os.environ.get("PRODKB_SITE_URL", "").strip()
    if override_url:
        config["site_url"] = override_url.rstrip("/") + "/"
    return config


@event_priority(100)
def on_files(files, config):
    """Exclude unpublished/draft Markdown files (EN & ZH pairs) before mkdocs-static-i18n runs.

    Runs at priority 100 (strictly before mkdocs-static-i18n's on_files at -100) so
    draft pages never enter EN or ZH site outputs, search indexes, or sitemap.xml.
    """
    for f in list(files):
        src_uri = (getattr(f, "src_uri", None) or getattr(f, "src_path", "") or "").replace("\\", "/")
        if not src_uri.endswith(".md"):
            continue
        if src_uri == "mi/index.md" or src_uri.startswith("mi/"):
            continue
        abs_path = getattr(f, "abs_src_path", None)
        if not abs_path:
            continue
        if not _is_source_file_published(abs_path):
            files.remove(f)

    docs_dir_raw = config.get("docs_dir") if hasattr(config, "get") else None
    if docs_dir_raw:
        docs_dir = Path(docs_dir_raw).resolve()
        _PROVENANCE_CACHE_BY_DOCS[str(docs_dir)] = _build_provenance_cache(docs_dir)
    return files


def _build_collab_bar_html(
    rec: dict[str, Any],
    src_uri: str,
    is_zh: bool,
    cache: _ProvenanceCache,
) -> str:
    """Build a compact Human+Agent provenance and bidirectional usage strip for a confirmed page."""
    type_lbl = type_label(rec["type"], "zh" if is_zh else "en")
    is_manual_only = rec.get("source_format") == "manual" and not rec.get("uses")
    if is_manual_only:
        badge_txt = "人工编撰 · 审核已确认" if is_zh else "Human authored · Reviewed"
        badge_cls = "kb-collab-bar__badge kb-collab-bar__badge--manual"
    else:
        badge_txt = "AI 辅助起草 · 人工审核确认" if is_zh else "AI-assisted draft · Human reviewed"
        badge_cls = "kb-collab-bar__badge"
    status = rec["status"]
    slug = re.sub(r"[^a-z0-9-]+", "-", status.lower()).strip("-") or "unknown"

    meta_parts: list[str] = [
        f'<span class="{badge_cls}">{_clean_html(badge_txt)}</span>',
        f'<span class="portal-ty">{_clean_html(type_lbl)}</span>',
    ]
    if status:
        meta_parts.append(f'<span class="portal-st portal-st--{_clean_html(slug)}">{_clean_html(status)}</span>')

    proj_id = rec["project"]
    if proj_id and proj_id in cache.projects:
        p_en, p_zh = cache.projects[proj_id]
        p_href = _rel_dir_href(src_uri, f"projects/{proj_id}.md")
        p_lbl = "项目" if is_zh else "Project"
        meta_parts.append(
            f'<span class="kb-collab-bar__item">{_clean_html(p_lbl)}: '
            f'<a href="{_clean_html(p_href)}">{_clean_html(p_zh if is_zh else p_en)}</a></span>'
        )

    rec_d = normalize_date(rec["received"])
    pub_d = normalize_date(rec["published"])
    date_d = normalize_date(rec["date"])
    if rec_d is not None and pub_d is not None and pub_d >= rec_d:
        days = (pub_d - rec_d).days
        cycle_txt = (
            f"周期：{rec_d.isoformat()} → {pub_d.isoformat()}（{days} 天）"
            if is_zh
            else f"Cycle: {rec_d.isoformat()} → {pub_d.isoformat()} ({days}d)"
        )
    elif pub_d is not None:
        if rec["type"] in PROJECT_ARTIFACT_TYPES:
            cycle_txt = (
                f"发布：{pub_d.isoformat()}（未记录 received 日期）"
                if is_zh
                else f"Published: {pub_d.isoformat()} (received not recorded)"
            )
        else:
            cycle_txt = f"发布：{pub_d.isoformat()}" if is_zh else f"Published: {pub_d.isoformat()}"
    elif date_d is not None:
        cycle_txt = f"日期：{date_d.isoformat()}" if is_zh else f"Date: {date_d.isoformat()}"
    else:
        cycle_txt = ""
    if cycle_txt:
        meta_parts.append(f'<span class="kb-collab-bar__item">{_clean_html(cycle_txt)}</span>')

    if rec["owner"]:
        owner_lbl = "负责人" if is_zh else "Owner"
        meta_parts.append(
            f'<span class="kb-collab-bar__item">{_clean_html(owner_lbl)}: <code>{_clean_html(rec["owner"])}</code></span>'
        )
    if rec["source_file"]:
        src_lbl = "原文归档" if is_zh else "Archived source"
        meta_parts.append(
            f'<span class="kb-collab-bar__item">{_clean_html(src_lbl)}: <code>{_clean_html(rec["source_file"])}</code></span>'
        )

    link_rows: list[str] = []

    confirmed_uses = [cache.entries_by_id[uid] for uid in rec["uses"] if uid in cache.entries_by_id]
    if confirmed_uses:
        lbl = "引用资产" if is_zh else "Uses assets"
        anchors = ", ".join(
            f'<a href="{_clean_html(_rel_dir_href(src_uri, u["rel_md"]))}">'
            f'{_clean_html(u["id"])} {_clean_html(u["title_zh"] if is_zh else u["title_en"])}</a>'
            for u in confirmed_uses
        )
        link_rows.append(f'<div class="kb-collab-bar__links"><span>{_clean_html(lbl)}:</span> {anchors}</div>')

    reverse_refs = cache.used_by.get(rec["id"], [])
    if reverse_refs:
        lbl = f"被 {len(reverse_refs)} 项成果复用" if is_zh else f"Used by ({len(reverse_refs)})"
        anchors = ", ".join(
            f'<a href="{_clean_html(_rel_dir_href(src_uri, u["rel_md"]))}">'
            f'{_clean_html(u["id"])} {_clean_html(u["title_zh"] if is_zh else u["title_en"])}</a>'
            for u in reverse_refs
        )
        link_rows.append(f'<div class="kb-collab-bar__links"><span>{_clean_html(lbl)}:</span> {anchors}</div>')

    scen_refs = cache.scenarios_for.get(rec["id"], [])
    if scen_refs:
        lbl = "关联场景" if is_zh else "Scenarios"
        seen_s: set[str] = set()
        scen_anchors: list[str] = []
        for sid, s_en, s_zh in scen_refs:
            if sid in seen_s:
                continue
            seen_s.add(sid)
            s_href = _rel_dir_href(src_uri, f"scenarios/{sid}.md")
            scen_anchors.append(
                f'<a href="{_clean_html(s_href)}">{_clean_html(s_zh if is_zh else s_en)}</a>'
            )
        link_rows.append(
            f'<div class="kb-collab-bar__links"><span>{_clean_html(lbl)}:</span> {", ".join(scen_anchors)}</div>'
        )

    inner = f'<div class="kb-collab-bar__row">{"".join(meta_parts)}</div>'
    if link_rows:
        inner += "".join(link_rows)
    return f'<div class="kb-collab-bar" data-kb-provenance="{_clean_html(rec["id"])}">{inner}</div>'


def _inject_after_h1(markdown: str, html_block: str) -> str:
    lines = markdown.splitlines(keepends=True)
    in_fence = False
    for idx, line in enumerate(lines):
        stripped = line.lstrip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if not in_fence and re.match(r"^#\s+\S", line):
            before = "".join(lines[: idx + 1]).rstrip("\n")
            after = "".join(lines[idx + 1 :]).lstrip("\n")
            if after:
                return f"{before}\n\n{html_block}\n\n{after}"
            return f"{before}\n\n{html_block}\n"
    return f"{html_block}\n\n{markdown}"


def on_page_markdown(markdown: str, page, config, files):
    """Inject Human+Agent provenance and bidirectional reuse links on confirmed detail pages."""
    src_uri = (getattr(page.file, "src_uri", None) or getattr(page.file, "src_path", "") or "").replace("\\", "/")
    if not src_uri.endswith(".md") or src_uri == "mi/index.md" or src_uri.startswith("mi/"):
        return markdown

    abs_src = getattr(page.file, "abs_src_path", None)
    if not abs_src:
        return markdown
    src_path = Path(abs_src)
    if not src_path.is_file():
        return markdown

    meta, _body, err = parse_effective_frontmatter(src_path)
    if err is not None or meta is None:
        return markdown
    if is_translation_file(src_path):
        page.meta.update(meta)
    if meta.get("type") not in PUBLIC_CONTENT_TYPES or not is_published(meta):
        return markdown

    docs_dir = Path(config["docs_dir"]).resolve()
    cache = _PROVENANCE_CACHE_BY_DOCS.get(str(docs_dir))
    if cache is None:
        cache = _build_provenance_cache(docs_dir)
        _PROVENANCE_CACHE_BY_DOCS[str(docs_dir)] = cache

    doc_id = str(meta.get("id") or "").strip()
    rec = cache.entries_by_id.get(doc_id)
    if rec is None:
        return markdown

    plugins_cfg = config.get("plugins") if hasattr(config, "get") else None
    i18n_plugin = plugins_cfg.get("i18n") if plugins_cfg and hasattr(plugins_cfg, "get") else None
    i18n_lang = getattr(i18n_plugin, "current_language", None) if i18n_plugin is not None else None

    theme_cfg = config.get("theme") if hasattr(config, "get") else None
    theme_lang = None
    if theme_cfg is not None:
        try:
            theme_lang = theme_cfg["language"]
        except (KeyError, TypeError):
            theme_lang = getattr(theme_cfg, "language", None)

    locale = i18n_lang or theme_lang or getattr(page.file, "locale", None) or "en"
    is_zh = str(locale).startswith("zh")

    bar_html = _build_collab_bar_html(rec, src_uri, is_zh=is_zh, cache=cache)
    return _inject_after_h1(markdown, bar_html)


def _escape_title(value: object) -> object:
    """HTML-escape a title string into Markup once without double-escaping."""
    if not isinstance(value, str):
        return value
    if isinstance(value, Markup):
        return value
    cleaned = re.sub(r"[\r\n\t]", " ", value)
    cleaned = _CONTROL_CHAR_RE.sub("", cleaned)
    return escape(cleaned)


def _normalize_nav_items(items: list) -> None:
    for item in items:
        if isinstance(item.title, str):
            item.title = _escape_title(item.title)
        if isinstance(item, Link):
            url = item.url or ""
            if url.startswith("/07-maintenance/#") or url.startswith("/zh/07-maintenance/#"):
                item.url = url.lstrip("/")
        elif getattr(item, "children", None):
            _normalize_nav_items(item.children)


def on_nav(nav, config, files):
    """Normalize 07-maintenance anchor links and HTML-escape nav titles at render time."""
    _normalize_nav_items(nav.items)
    return nav


@event_priority(-100)
def on_page_context(context, page, config, nav):
    """HTML-escape page titles in template context without mutating source files.

    Runs at priority -100 (after Material search indexes raw page metadata) so
    Jinja2 templates (base.html, header.html, footer.html) render safe Markup
    without double-escaping '&' or letting '| striptags' unescape '<script>'.
    """
    if isinstance(page.meta, dict):
        page.meta = dict(page.meta)
        if isinstance(page.meta.get("title"), str):
            page.meta["title"] = _escape_title(page.meta["title"])
        if isinstance(page.meta.get("subtitle"), str):
            page.meta["subtitle"] = _escape_title(page.meta["subtitle"])

    if isinstance(page.title, str):
        page.title = _escape_title(page.title)

    # Material base.html uses `{{ page.title | striptags }}` when page.meta.title is absent,
    # and Jinja2 striptags unescapes HTML entities back into raw tags. Populate meta.title
    # with escaped Markup for non-homepages so base.html renders it safely without striptags.
    if not getattr(page, "is_homepage", False) and isinstance(page.meta, dict) and not page.meta.get("title"):
        if page.title:
            page.meta["title"] = _escape_title(page.title)

    for rel_attr in ("previous_page", "next_page"):
        rel_page = getattr(page, rel_attr, None)
        if rel_page is not None and isinstance(getattr(rel_page, "title", None), str):
            rel_page.title = _escape_title(rel_page.title)

    return context



# Legacy weekly-report URLs published before reports moved under wiki/projects/<id>/reports/.
# Stubs are written in on_post_build so they never enter MkDocs nav, search, or sitemap.xml.
LEGACY_WEEKLY_REPORT_PAGE = "weekly-2026-11-27"
LEGACY_WEEKLY_REPORT_REDIRECTS: tuple[tuple[str, str, str], ...] = (
    # dest relative to site/, target path relative to site_url, html lang
    (
        f"project/reports/{LEGACY_WEEKLY_REPORT_PAGE}/index.html",
        f"projects/beacon-ops/reports/{LEGACY_WEEKLY_REPORT_PAGE}/",
        "en",
    ),
    (
        f"zh/project/reports/{LEGACY_WEEKLY_REPORT_PAGE}/index.html",
        f"zh/projects/beacon-ops/reports/{LEGACY_WEEKLY_REPORT_PAGE}/",
        "zh",
    ),
    (
        f"project/reports/{LEGACY_WEEKLY_REPORT_PAGE}.html",
        f"projects/beacon-ops/reports/{LEGACY_WEEKLY_REPORT_PAGE}.html",
        "en",
    ),
)
LEGACY_WEEKLY_REPORT_TXT_COPY = (
    f"projects/beacon-ops/reports/{LEGACY_WEEKLY_REPORT_PAGE}.email.txt",
    f"project/reports/{LEGACY_WEEKLY_REPORT_PAGE}.email.txt",
)


def _absolute_site_url(site_url: str, rel_path: str) -> str:
    base = (site_url or "").strip().rstrip("/") + "/"
    return base + rel_path.lstrip("/")


def render_legacy_redirect_html(target_url: str, *, lang: str = "en") -> str:
    """Static redirect stub: meta refresh, canonical, and JS location.replace."""
    safe_attr = html.escape(target_url, quote=True)
    safe_text = html.escape(target_url)
    js_url = json.dumps(target_url, ensure_ascii=True)
    if lang == "zh":
        title = "页面已迁移"
        lead = "本页已迁移至"
    else:
        title = "This page has moved"
        lead = "This page has moved to"
    return (
        "<!DOCTYPE html>\n"
        f'<html lang="{html.escape(lang, quote=True)}">\n'
        "<head>\n"
        '  <meta charset="utf-8">\n'
        f"  <title>{html.escape(title)}</title>\n"
        '  <meta name="robots" content="noindex, nofollow">\n'
        f'  <meta http-equiv="refresh" content="0; url={safe_attr}">\n'
        f'  <link rel="canonical" href="{safe_attr}">\n'
        f"  <script>location.replace({js_url});</script>\n"
        "</head>\n"
        f'<body>\n  <p>{lead} <a href="{safe_attr}">{safe_text}</a>.</p>\n</body>\n'
        "</html>\n"
    )


def write_legacy_weekly_report_redirects(site_dir: Path, site_url: str) -> list[Path]:
    """Emit post-build redirect stubs and keep a copy of the .email.txt at the old path.

    Only writes a stub when the corresponding new target already exists in site_dir.
    """
    written: list[Path] = []
    site_dir = Path(site_dir)
    for dest_rel, target_rel, lang in LEGACY_WEEKLY_REPORT_REDIRECTS:
        if target_rel.endswith("/"):
            present = (site_dir / target_rel / "index.html").is_file()
        else:
            present = (site_dir / target_rel).is_file()
        if not present:
            continue
        dest = site_dir / dest_rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(
            render_legacy_redirect_html(_absolute_site_url(site_url, target_rel), lang=lang),
            encoding="utf-8",
        )
        written.append(dest)

    src_rel, dest_rel = LEGACY_WEEKLY_REPORT_TXT_COPY
    src = site_dir / src_rel
    if src.is_file():
        dest = site_dir / dest_rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(src.read_bytes())
        written.append(dest)
    return written


def legacy_project_move_redirects(wiki_dir: Path | None = None) -> list[tuple[str, str, str]]:
    """Old singular /project/ URLs → wiki/projects/ after the 2026-11-30 merge."""
    wiki = Path(wiki_dir) if wiki_dir is not None else (_SCRIPTS_DIR.parent / "wiki")
    redirects: list[tuple[str, str, str]] = [
        ("project/index.html", "projects/", "en"),
        ("zh/project/index.html", "zh/projects/", "zh"),
    ]
    for kind in ("milestones", "tasks"):
        folder = wiki / "projects" / "beacon-ops" / kind
        if not folder.is_dir():
            continue
        for md in sorted(folder.glob("*.md")):
            if md.name.endswith(".zh.md"):
                continue
            stem = md.stem
            redirects.extend(
                [
                    (f"project/{kind}/{stem}/index.html", f"projects/beacon-ops/{kind}/{stem}/", "en"),
                    (f"zh/project/{kind}/{stem}/index.html", f"zh/projects/beacon-ops/{kind}/{stem}/", "zh"),
                    (f"project/{kind}/{stem}.html", f"projects/beacon-ops/{kind}/{stem}.html", "en"),
                ]
            )
    return redirects


def write_legacy_project_move_redirects(site_dir: Path, site_url: str, *, wiki_dir: Path | None = None) -> list[Path]:
    """Emit post-build redirect stubs for moved milestone/task/overview URLs."""
    written: list[Path] = []
    site_dir = Path(site_dir)
    for dest_rel, target_rel, lang in legacy_project_move_redirects(wiki_dir):
        if target_rel.endswith("/"):
            present = (site_dir / target_rel / "index.html").is_file()
        else:
            present = (site_dir / target_rel).is_file()
        if not present:
            continue
        dest = site_dir / dest_rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(
            render_legacy_redirect_html(_absolute_site_url(site_url, target_rel), lang=lang),
            encoding="utf-8",
        )
        written.append(dest)
    return written


@event_priority(-100)
def on_post_build(config):

    """Check the final artifact after a strict MkDocs build."""
    from mkdocs.exceptions import PluginError

    site_dir = Path(config.site_dir)
    site_url = str(config.get("site_url") or "").strip()
    write_legacy_weekly_report_redirects(site_dir, site_url)
    write_legacy_project_move_redirects(site_dir, site_url)
    rewrite_site_cdn_urls(site_dir, site_url)

    errors = list(inspect_dlp(_SCRIPTS_DIR.parent, site_dir))
    if errors:
        raise PluginError("\n".join(f"DLP blocked {path}: {reason}" for path, reason in errors))
