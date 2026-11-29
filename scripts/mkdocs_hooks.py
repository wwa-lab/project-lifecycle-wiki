"""MkDocs hooks for build-time draft exclusion, nav anchor normalization, and render-time XSS escaping."""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

from markupsafe import Markup, escape
from mkdocs.plugins import event_priority
from mkdocs.structure.nav import Link

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from _frontmatter import default_counterpart, is_translation_file, parse_frontmatter  # noqa: E402
from _portal_model import is_published  # noqa: E402

_CONTROL_CHAR_RE = re.compile(r"[\x00-\x1f\x7f-\x9f]")


def _is_source_file_published(abs_src_path: str) -> bool:
    """Return True if a Markdown source file (and its canonical counterpart for translations) passes is_published."""
    src_path = Path(abs_src_path)
    if not src_path.is_file():
        return True

    meta, _body, err = parse_frontmatter(src_path)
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
    return files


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
