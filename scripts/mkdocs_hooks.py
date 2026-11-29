"""MkDocs hooks for prod-kb navigation anchor links and render-time XSS escaping."""

from __future__ import annotations

import re

from markupsafe import Markup, escape
from mkdocs.plugins import event_priority
from mkdocs.structure.nav import Link

_CONTROL_CHAR_RE = re.compile(r"[\x00-\x1f\x7f-\x9f]")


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
