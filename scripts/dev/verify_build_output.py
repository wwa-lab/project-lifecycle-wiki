"""Build-output verification and evidence recalculation for prod-kb (H-11).

Uses Python stdlib HTML parsing alongside repo config/model helpers to inspect both
EN (`site/`) and ZH (`site/zh/`) generated sites end to end:
  1. Zero draft IDs anywhere in `site/` (HTML, search indexes, sitemap.xml, mi/)
  2. First stage renamed cleanly to Estimation / 估算 and all 7 stages in exact order
  3. Zero occurrences of `消防` in HTML; ZH FF badge renders as `FF`
  4. Zero AI usage / token / call-count KPIs
  5. Zero write/edit controls (draggable, forms inside .portal-page, approval buttons)
  6. Full HTML-parsed recalculation of all 4 Management Evidence metrics (PO Q-F, Q-H, Q-I)
  7. Gate notices, EN/ZH count parity, and portal relative link resolution
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import html
from html.parser import HTMLParser
import os
from pathlib import Path
import re
import statistics
import sys
from typing import Any
from urllib.parse import unquote
import xml.etree.ElementTree as ET

import yaml

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _frontmatter import date_to_str, parse_frontmatter  # noqa: E402
from mkdocs_hooks import legacy_project_move_redirects  # noqa: E402
from offline_assets import check_offline_assets  # noqa: E402
from _portal_config import load_all  # noqa: E402
from _portal_model import (  # noqa: E402
    BLOCK_LEARN,
    BLOCK_PROJECT_ARTIFACTS,
    BLOCK_REUSE,
    PUBLIC_CONTENT_TYPES,
    STAGES,
    classify_block,
    compute_asset_project_associations,
    is_delivered_outcome,
    is_published,
    normalize_date,
)

EXPECTED_MIN_DRAFTS = frozenset(
    {
        "FF-2026-0006",
        "FF-2026-0007",
        "RB-0005",
        "DSC-0003",
        "KN-0005",
        "SKILL-0004",
        "PR-0004",
    }
)

QI_PROTOTYPE_EXCLUDED = frozenset(
    {
        "FF-2026-0002",
        "FF-2026-0003",
        "FF-2026-0004",
        "FF-2026-0005",
        "RB-0001",
        "RB-0002",
        "RB-0003",
    }
)

AI_DISCLAIMER_WHITELIST = (
    "不展示 AI 使用量、调用次数或 token",
    "AI usage, call counts and tokens are deliberately not shown",
)

AI_KPI_RE = re.compile(
    r"(AI\s*使用量|AI\s*调用次数|token\s*数|\bAI\s+usage\b|\btoken\s+count\b|\btokens\s+used\b|\bcall\s+counts\b)",
    re.IGNORECASE,
)

BUDGET_STAGE_RE = re.compile(r"(?:01[\s_-]*(?:budget|预算)|Stage[\s:]+Budget)", re.IGNORECASE)
WRITE_BUTTON_RE = re.compile(r"(approve|reject|change\s+status|审批|驳回|改状态)", re.IGNORECASE)
DRAFT_COUNT_LEAK_RE = re.compile(
    r"(待处理\s*/\s*草稿|待处理草稿|门闩隔离计数|未通过发布门闩的草稿条目|status=open\s*或\s*draft\s*标签|"
    r"Open\s+Drafts|Gated\s+Draft|gated\s+draft/open\s+items|status=open\s+or\s+tagged\s+draft)",
    re.IGNORECASE,
)


class _TableIntegrityParser(HTMLParser):
    """Collect thead and tbody effective column widths (accounting for colspan) per HTML <table>."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tables: list[dict[str, Any]] = []
        self._stack: list[dict[str, Any]] = []

    def handle_starttag(self, tag: str, attrs_list: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attrs = {k.lower(): (v if v is not None else "") for k, v in attrs_list}
        if t == "table":
            self._stack.append(
                {
                    "id": attrs.get("data-ev-table", ""),
                    "section": None,
                    "thead": [],
                    "tbody": [],
                    "cur_row": None,
                }
            )
        elif self._stack:
            cur = self._stack[-1]
            if t in ("thead", "tbody"):
                cur["section"] = t
            elif t == "tr":
                cur["cur_row"] = []
            elif t in ("th", "td") and cur["cur_row"] is not None:
                try:
                    cs = max(1, int(attrs.get("colspan") or 1))
                except ValueError:
                    cs = 1
                cur["cur_row"].append(cs)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if not self._stack:
            return
        cur = self._stack[-1]
        if t == "tr" and cur["cur_row"] is not None:
            span_sum = sum(cur["cur_row"])
            if cur["section"] == "thead":
                cur["thead"].append(span_sum)
            elif cur["section"] == "tbody":
                cur["tbody"].append(span_sum)
            cur["cur_row"] = None
        elif t in ("thead", "tbody"):
            cur["section"] = None
        elif t == "table":
            self.tables.append(self._stack.pop())


def check_html_table_integrity(html_text: str, rel_site: str) -> list[str]:
    """Verify every HTML <table> has matching thead and tbody effective column counts."""
    parser = _TableIntegrityParser()
    parser.feed(html_text)
    parser.close()

    table_errors: list[str] = []
    for idx, tbl in enumerate(parser.tables, start=1):
        thead_rows = tbl["thead"]
        tbody_rows = tbl["tbody"]
        if not thead_rows:
            continue
        label = tbl["id"] or f"#{idx}"
        thead_cols = thead_rows[0]
        if thead_cols <= 0 or any(h != thead_cols for h in thead_rows):
            table_errors.append(
                f"Inconsistent <thead> column counts in {rel_site} (table={label}): {thead_rows}"
            )
            continue
        for row_idx, body_cols in enumerate(tbody_rows, start=1):
            if body_cols != thead_cols:
                table_errors.append(
                    f"Table column count mismatch in {rel_site} "
                    f"(table={label}, row={row_idx}): thead={thead_cols} != tbody={body_cols}"
                )
    return table_errors


def _clean_text(parts: list[str]) -> str:
    return " ".join("".join(parts).split()).strip()


class PortalHTMLParser(HTMLParser):
    """Stdlib DOM-lite extractor for generated portal & evidence HTML pages."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.draggable_true: list[str] = []
        self.outside_forms: list[dict[str, str]] = []
        self.outside_bad_buttons: list[str] = []
        self.portal_controls: list[str] = []
        self.portal_gates: list[str] = []
        self.portal_links: list[str] = []
        self.project_cards: list[dict[str, Any]] = []
        self.home_ev: dict[str, Any] = {"text": "", "dt": [], "dd": [], "dd_classes": []}
        self.home_lib: list[tuple[str, str]] = []
        self.rail_steps: list[dict[str, Any]] = []
        self.cabinet_groups: list[dict[str, Any]] = []
        self.details_metrics: dict[str, dict[str, Any]] = {}
        self.tables: dict[str, list[list[dict[str, Any]]]] = {}
        self.big_reuse: dict[str, Any] | None = None
        self.big_median: str | None = None
        self.big_median_delivered: str | None = None
        self.nav_texts: list[str] = []

        self._portal_depth = 0
        self._div_depth_stack: list[bool] = []
        self._in_nav = 0

        self._cur_gate: list[str] | None = None
        self._cur_card: dict[str, Any] | None = None
        self._card_in_h3 = False
        self._card_in_chip = False
        self._card_in_count_b = False
        self._card_in_mini = False
        self._card_mini_li: list[str] | None = None
        self._card_mini_attrs: dict[str, str] = {}

        self._in_home_ev = False
        self._home_ev_depth = 0
        self._home_ev_parts: list[str] = []
        self._in_ev_dt = False
        self._in_ev_dd = False
        self._ev_cell_parts: list[str] = []

        self._in_home_lib = False
        self._home_lib_depth = 0
        self._lib_a_href: str | None = None
        self._lib_a_parts: list[str] = []

        self._in_rail = False
        self._cur_rail_step: dict[str, Any] | None = None
        self._rail_parts: list[str] = []

        self._cur_group: dict[str, Any] | None = None
        self._in_gh = False
        self._gh_parts: list[str] = []
        self._in_group_items = False
        self._cur_li: dict[str, Any] | None = None
        self._cur_li_span: str | None = None
        self._cur_li_parts: list[str] = []

        self._cur_details_key: str | None = None
        self._in_details_summary = False
        self._in_ev_num = False
        self._ev_num_parts: list[str] = []

        self._cur_table_key: str | None = None
        self._in_tbody = False
        self._cur_row: list[dict[str, Any]] | None = None
        self._cur_td_parts: list[str] | None = None
        self._cur_td_links: list[str] = []

        self._in_big_reuse = False
        self._big_reuse_count: int | None = None
        self._big_reuse_parts: list[str] = []
        self._in_big_median = False

        self._in_button = False
        self._button_parts: list[str] = []
        self._nav_link_parts: list[str] | None = None
        self._nav_tag: str = ""

    def handle_starttag(self, tag: str, attrs_list: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attrs = {k.lower(): (v if v is not None else "") for k, v in attrs_list}
        classes = set(attrs.get("class", "").split())

        if attrs.get("draggable", "").lower() == "true":
            self.draggable_true.append(t)

        if t == "nav" or "md-nav" in classes:
            self._in_nav += 1
        elif self._in_nav > 0 and (t == "a" or (t == "label" and "md-nav__link" in classes)):
            self._nav_link_parts = []
            self._nav_tag = t

        is_portal_root = False
        if t == "div":
            if self._portal_depth == 0 and "portal-page" in classes:
                is_portal_root = True
                self._portal_depth = 1
            elif self._portal_depth > 0:
                self._portal_depth += 1
            self._div_depth_stack.append(is_portal_root)

        in_portal = self._portal_depth > 0

        if in_portal and t in {"form", "input", "textarea", "select", "button"}:
            self.portal_controls.append(t)
        elif not in_portal:
            if t == "form":
                self.outside_forms.append(attrs)
            elif t == "button":
                self._in_button = True
                self._button_parts = [attrs.get("aria-label", ""), attrs.get("title", "")]

        if in_portal and t == "a" and attrs.get("href"):
            self.portal_links.append(attrs["href"])

        if in_portal and t == "p" and "portal-gate" in classes:
            self._cur_gate = []

        if in_portal and t == "a" and "portal-pcard" in classes:
            self._cur_card = {
                "href": attrs.get("href", ""),
                "title": "",
                "stage_chip": "",
                "count": None,
                "mini": [],
            }
        elif self._cur_card is not None:
            if t == "h3":
                self._card_in_h3 = True
                self._card_parts = []
            elif t == "span" and "portal-chip-cur" in classes:
                self._card_in_chip = True
                self._card_parts = []
            elif t == "b":
                self._card_in_count_b = True
                self._card_parts = []
            elif t == "ol" and "portal-mini" in classes:
                self._card_in_mini = True
            elif self._card_in_mini and t == "li":
                self._card_mini_li = []
                self._card_mini_attrs = attrs

        if in_portal and t == "div" and "portal-ev" in classes:
            self._in_home_ev = True
            self._home_ev_depth = self._portal_depth
        elif self._in_home_ev:
            if t == "dt":
                self._in_ev_dt = True
                self._ev_cell_parts = []
            elif t == "dd":
                self._in_ev_dd = True
                self._ev_cell_parts = []
                self.home_ev["dd_classes"].append(attrs.get("class", ""))

        if in_portal and t == "div" and "portal-lib" in classes:
            self._in_home_lib = True
            self._home_lib_depth = self._portal_depth
        elif self._in_home_lib and t == "a":
            self._lib_a_href = attrs.get("href", "")
            self._lib_a_parts = []

        if in_portal and t == "ol" and "portal-rail" in classes:
            self._in_rail = True
        elif self._in_rail and t == "span" and "portal-rail__step" in classes:
            self._cur_rail_step = {
                "title": attrs.get("title", ""),
                "is_cur": "is-cur" in classes,
                "aria_current": attrs.get("aria-current", ""),
                "text": "",
            }
            self._rail_parts = []

        if in_portal and t == "section" and "portal-group" in classes:
            self._cur_group = {"heading": "", "is_current": "portal-group--current" in classes, "items": []}
        elif self._cur_group is not None:
            if t == "h2" and "portal-gh" in classes:
                self._in_gh = True
                self._gh_parts = []
            elif t == "ul" and "portal-items" in classes:
                self._in_group_items = True
            elif self._in_group_items and t == "li":
                self._cur_li = {"id": "", "ty": "", "dt": "", "text": ""}
                self._cur_li_parts = []
            elif self._cur_li is not None and t == "span":
                if "portal-id" in classes:
                    self._cur_li_span = "id"
                    self._cur_li_parts = []
                elif "portal-ty" in classes:
                    self._cur_li_span = "ty"
                    self._cur_li_parts = []
                elif "portal-dt" in classes:
                    self._cur_li_span = "dt"
                    self._cur_li_parts = []

        if in_portal and t == "details" and "data-ev-metric" in attrs:
            self._cur_details_key = attrs["data-ev-metric"]
            self.details_metrics[self._cur_details_key] = {"num": None}
        elif self._cur_details_key and t == "summary":
            self._in_details_summary = True
        elif self._in_details_summary and t == "span" and "portal-ev-num" in classes:
            self._in_ev_num = True
            self._ev_num_parts = []

        if in_portal and t == "table" and "data-ev-table" in attrs:
            self._cur_table_key = attrs["data-ev-table"]
            self.tables.setdefault(self._cur_table_key, [])
        elif self._cur_table_key:
            if t == "tbody":
                self._in_tbody = True
            elif self._in_tbody and t == "tr":
                self._cur_row = []
            elif self._cur_row is not None and t == "td":
                self._cur_td_parts = []
                self._cur_td_links = []
            elif self._cur_td_parts is not None and t == "a" and attrs.get("href"):
                self._cur_td_links.append(attrs["href"])

        if in_portal and t == "div" and "data-ev-reuse-count" in attrs:
            self._in_big_reuse = True
            self._big_reuse_count = int(attrs["data-ev-reuse-count"])
            self._big_reuse_parts = []
        if in_portal and "data-ev-median-delivered" in attrs:
            self.big_median_delivered = attrs["data-ev-median-delivered"]
        if in_portal and "data-ev-median" in attrs:
            self._in_big_median = True
            self.big_median = attrs["data-ev-median"]

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()

        if self._in_button and t == "button":
            btn_txt = _clean_text(self._button_parts)
            if WRITE_BUTTON_RE.search(btn_txt):
                self.outside_bad_buttons.append(btn_txt)
            self._in_button = False

        if self._nav_link_parts is not None and t == self._nav_tag:
            txt = _clean_text(self._nav_link_parts)
            if txt:
                self.nav_texts.append(txt)
            self._nav_link_parts = None
            self._nav_tag = ""
        elif self._in_nav > 0 and t == "nav":
            self._in_nav -= 1

        if self._cur_gate is not None and t == "p":
            self.portal_gates.append(_clean_text(self._cur_gate))
            self._cur_gate = None

        if self._cur_card is not None:
            if self._card_in_h3 and t == "h3":
                self._cur_card["title"] = _clean_text(self._card_parts)
                self._card_in_h3 = False
            elif self._card_in_chip and t == "span":
                self._cur_card["stage_chip"] = _clean_text(self._card_parts)
                self._card_in_chip = False
            elif self._card_in_count_b and t == "b":
                self._cur_card["count"] = int(_clean_text(self._card_parts))
                self._card_in_count_b = False
            elif self._card_in_mini and t == "li" and self._card_mini_li is not None:
                self._cur_card["mini"].append(
                    {
                        "num": _clean_text(self._card_mini_li),
                        "title": self._card_mini_attrs.get("title", ""),
                        "aria_current": self._card_mini_attrs.get("aria-current", ""),
                    }
                )
                self._card_mini_li = None
            elif self._card_in_mini and t == "ol":
                self._card_in_mini = False
            elif t == "a" and not self._card_in_mini:
                self.project_cards.append(self._cur_card)
                self._cur_card = None

        if self._in_home_ev:
            if self._in_ev_dt and t == "dt":
                self.home_ev["dt"].append(_clean_text(self._ev_cell_parts))
                self._in_ev_dt = False
            elif self._in_ev_dd and t == "dd":
                self.home_ev["dd"].append(_clean_text(self._ev_cell_parts))
                self._in_ev_dd = False

        if self._in_home_lib and self._lib_a_href is not None and t == "a":
            self.home_lib.append((self._lib_a_href, _clean_text(self._lib_a_parts)))
            self._lib_a_href = None

        if self._in_rail:
            if self._cur_rail_step is not None and t == "span" and not self._rail_step_nested_open(tag):
                pass
            if t == "ol":
                self._in_rail = False

        if self._cur_group is not None:
            if self._in_gh and t == "h2":
                self._cur_group["heading"] = _clean_text(self._gh_parts)
                self._in_gh = False
            elif self._cur_li is not None:
                if self._cur_li_span and t == "span":
                    self._cur_li[self._cur_li_span] = _clean_text(self._cur_li_parts)
                    self._cur_li_span = None
                elif t == "li":
                    self._cur_li["text"] = _clean_text(self._cur_li_parts)
                    self._cur_group["items"].append(self._cur_li)
                    self._cur_li = None
            elif self._in_group_items and t == "ul":
                self._in_group_items = False
            elif t == "section":
                self.cabinet_groups.append(self._cur_group)
                self._cur_group = None

        if self._cur_rail_step is not None and t == "li":
            self._cur_rail_step["text"] = _clean_text(self._rail_parts)
            self.rail_steps.append(self._cur_rail_step)
            self._cur_rail_step = None

        if self._cur_details_key:
            if self._in_ev_num and t == "span":
                self.details_metrics[self._cur_details_key]["num"] = int(_clean_text(self._ev_num_parts))
                self._in_ev_num = False
            elif self._in_details_summary and t == "summary":
                self._in_details_summary = False
            elif t == "details":
                self._cur_details_key = None

        if self._cur_table_key:
            if self._cur_td_parts is not None and t == "td":
                if self._cur_row is not None:
                    self._cur_row.append(
                        {"text": _clean_text(self._cur_td_parts), "links": list(self._cur_td_links)}
                    )
                self._cur_td_parts = None
            elif self._in_tbody and self._cur_row is not None and t == "tr":
                # Ignore empty placeholder rows like <td colspan="4">None</td>
                if len(self._cur_row) > 1:
                    self.tables[self._cur_table_key].append(self._cur_row)
                self._cur_row = None
            elif t == "tbody":
                self._in_tbody = False
            elif t == "table":
                self._cur_table_key = None

        if t == "div":
            if self._in_big_reuse:
                self.big_reuse = {
                    "count": self._big_reuse_count,
                    "text": _clean_text(self._big_reuse_parts),
                }
                self._in_big_reuse = False
            if self._in_home_ev and self._portal_depth == self._home_ev_depth:
                self.home_ev["text"] = _clean_text(self._home_ev_parts)
                self._in_home_ev = False
            if self._in_home_lib and self._portal_depth == self._home_lib_depth:
                self._in_home_lib = False
            if self._div_depth_stack:
                self._div_depth_stack.pop()
            if self._portal_depth > 0:
                self._portal_depth -= 1

    def _rail_step_nested_open(self, _tag: str) -> bool:
        return True

    def handle_data(self, data: str) -> None:
        if self._in_button:
            self._button_parts.append(data)
        if self._nav_link_parts is not None:
            self._nav_link_parts.append(data)
        if self._cur_gate is not None:
            self._cur_gate.append(data)
        if self._card_in_h3 or self._card_in_chip or self._card_in_count_b:
            self._card_parts.append(data)
        if self._card_mini_li is not None:
            self._card_mini_li.append(data)
        if self._in_home_ev:
            self._home_ev_parts.append(data)
            if self._in_ev_dt or self._in_ev_dd:
                self._ev_cell_parts.append(data)
        if self._lib_a_href is not None:
            self._lib_a_parts.append(data)
        if self._cur_rail_step is not None:
            self._rail_parts.append(data)
        if self._in_gh:
            self._gh_parts.append(data)
        if self._cur_li_span is not None:
            self._cur_li_parts.append(data)
        if self._in_ev_num:
            self._ev_num_parts.append(data)
        if self._cur_td_parts is not None:
            self._cur_td_parts.append(data)
        if self._in_big_reuse:
            self._big_reuse_parts.append(data)


def _parse_html(path: Path) -> PortalHTMLParser:
    parser = PortalHTMLParser()
    parser.feed(path.read_text(encoding="utf-8"))
    parser.close()
    return parser


def _parse_median_num(text: str) -> float:
    m = re.search(r"([0-9]+(?:\.[0-9]+)?)", text)
    if not m:
        raise ValueError(f"Could not parse median number from {text!r}")
    return float(m.group(1))


def _strip_tags(html_text: str) -> str:
    no_script = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", html_text)
    return html.unescape(re.sub(r"<[^>]+>", " ", no_script))


def _load_repo_entries(wiki_dir: Path) -> tuple[dict[str, Path], list[dict[str, Any]]]:
    draft_entries: dict[str, Path] = {}
    published_entries: list[dict[str, Any]] = []
    for p in sorted(wiki_dir.rglob("*.md")):
        meta, _body, err = parse_frontmatter(p)
        if err is not None or meta is None:
            continue
        doc_id = str(meta.get("id") or "").strip()
        if not is_published(meta):
            if doc_id:
                draft_entries.setdefault(doc_id, p)
            continue
        if p.name.endswith(".zh.md") or p.is_relative_to(wiki_dir / "mi"):
            continue
        if meta.get("type") in PUBLIC_CONTENT_TYPES:
            rec = dict(meta)
            rec["rel_wiki"] = p.relative_to(wiki_dir).as_posix()
            published_entries.append(rec)
    return draft_entries, published_entries



LEGACY_WEEKLY_REPORT_SLUG = "weekly-2026-11-27"
LEGACY_WEEKLY_REPORT_REDIRECT_SPECS: tuple[tuple[str, str], ...] = (
    (
        f"project/reports/{LEGACY_WEEKLY_REPORT_SLUG}/index.html",
        f"projects/beacon-ops/reports/{LEGACY_WEEKLY_REPORT_SLUG}/",
    ),
    (
        f"zh/project/reports/{LEGACY_WEEKLY_REPORT_SLUG}/index.html",
        f"zh/projects/beacon-ops/reports/{LEGACY_WEEKLY_REPORT_SLUG}/",
    ),
    (
        f"project/reports/{LEGACY_WEEKLY_REPORT_SLUG}.html",
        f"projects/beacon-ops/reports/{LEGACY_WEEKLY_REPORT_SLUG}.html",
    ),
)
LEGACY_WEEKLY_REPORT_TXT = (
    f"projects/beacon-ops/reports/{LEGACY_WEEKLY_REPORT_SLUG}.email.txt",
    f"project/reports/{LEGACY_WEEKLY_REPORT_SLUG}.email.txt",
)
_LEGACY_WEEKLY_LOCATION_MARK = "project/reports/" + LEGACY_WEEKLY_REPORT_SLUG


def check_legacy_weekly_report_redirects(site_dir: Path, expected_base: str) -> list[str]:
    """Require post-build stubs for the pre-move weekly report URLs, excluded from sitemap/search."""
    errors: list[str] = []
    new_page = site_dir / "projects" / "beacon-ops" / "reports" / LEGACY_WEEKLY_REPORT_SLUG / "index.html"
    if not new_page.is_file():
        return errors

    expected_base = (expected_base or "").rstrip("/") + "/"
    for dest_rel, target_rel in LEGACY_WEEKLY_REPORT_REDIRECT_SPECS:
        dest = site_dir / dest_rel
        if not dest.is_file():
            errors.append(f"Missing legacy weekly report redirect stub: {dest_rel}")
            continue
        text = dest.read_text(encoding="utf-8")
        target_url = expected_base + target_rel.lstrip("/")
        if "noindex" not in text:
            errors.append(f"Legacy redirect {dest_rel} is missing a noindex robots meta tag")
        if "http-equiv" not in text or "refresh" not in text or target_rel not in text:
            errors.append(f"Legacy redirect {dest_rel} is missing a meta refresh to {target_url}")
        if 'rel="canonical"' not in text or target_rel not in text:
            errors.append(f"Legacy redirect {dest_rel} is missing a canonical link to {target_url}")
        if "location.replace(" not in text or target_rel not in text:
            errors.append(f"Legacy redirect {dest_rel} is missing location.replace to {target_url}")

    src_rel, dest_rel = LEGACY_WEEKLY_REPORT_TXT
    src = site_dir / src_rel
    dest = site_dir / dest_rel
    if src.is_file() and not dest.is_file():
        errors.append(f"Missing legacy weekly report email copy: {dest_rel}")
    elif src.is_file() and dest.is_file() and src.read_bytes() != dest.read_bytes():
        errors.append(f"Legacy weekly report email copy {dest_rel} does not match {src_rel}")

    sitemap = site_dir / "sitemap.xml"
    if sitemap.is_file():
        sm_txt = sitemap.read_text(encoding="utf-8")
        if _LEGACY_WEEKLY_LOCATION_MARK in sm_txt:
            errors.append("sitemap.xml must not include legacy /project/reports/weekly-2026-11-27 URLs")

    for search_rel in ("search/search_index.json", "zh/search/search_index.json"):
        search_path = site_dir / search_rel
        if not search_path.is_file():
            continue
        try:
            payload = json.loads(search_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"Invalid JSON in {search_rel}: {exc}")
            continue
        docs = payload.get("docs") if isinstance(payload, dict) else None
        locations = [
            str(doc.get("location") or "")
            for doc in (docs or [])
            if isinstance(doc, dict)
        ]
        if any(_LEGACY_WEEKLY_LOCATION_MARK in loc for loc in locations):
            errors.append(f"{search_rel} must not index legacy /project/reports/weekly-2026-11-27 URLs")
    return errors



def check_legacy_project_move_redirects(site_dir: Path, expected_base: str, *, wiki_dir: Path | None = None) -> list[str]:
    """Require post-build stubs for old /project/ overview, milestone and task URLs."""
    errors: list[str] = []
    new_overview = site_dir / "projects" / "index.html"
    if not new_overview.is_file():
        return errors

    expected_base = (expected_base or "").rstrip("/") + "/"
    specs = [(dest, target) for dest, target, _lang in legacy_project_move_redirects(wiki_dir)]
    for dest_rel, target_rel in specs:
        if target_rel.endswith("/"):
            present = (site_dir / target_rel / "index.html").is_file()
        else:
            present = (site_dir / target_rel).is_file()
        if not present:
            continue
        dest = site_dir / dest_rel
        if not dest.is_file():
            errors.append(f"Missing legacy project redirect stub: {dest_rel}")
            continue
        text = dest.read_text(encoding="utf-8")
        target_url = expected_base + target_rel.lstrip("/")
        if "noindex" not in text:
            errors.append(f"Legacy redirect {dest_rel} is missing a noindex robots meta tag")
        if "http-equiv" not in text or "refresh" not in text or target_rel not in text:
            errors.append(f"Legacy redirect {dest_rel} is missing a meta refresh to {target_url}")
        if 'rel="canonical"' not in text or target_rel not in text:
            errors.append(f"Legacy redirect {dest_rel} is missing a canonical link to {target_url}")
        if "location.replace(" not in text or target_rel not in text:
            errors.append(f"Legacy redirect {dest_rel} is missing location.replace to {target_url}")

    legacy_marks = ("project/milestones/", "project/tasks/", "project/index")
    sitemap = site_dir / "sitemap.xml"
    if sitemap.is_file():
        sm_txt = sitemap.read_text(encoding="utf-8")
        if any(mark in sm_txt for mark in legacy_marks):
            errors.append("sitemap.xml must not include legacy /project/ milestone, task or overview URLs")

    for search_rel in ("search/search_index.json", "zh/search/search_index.json"):
        search_path = site_dir / search_rel
        if not search_path.is_file():
            continue
        try:
            payload = json.loads(search_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"Invalid JSON in {search_rel}: {exc}")
            continue
        docs = payload.get("docs") if isinstance(payload, dict) else None
        locations = [
            str(doc.get("location") or "")
            for doc in (docs or [])
            if isinstance(doc, dict)
        ]
        if any(any(mark in loc for mark in legacy_marks) for loc in locations):
            errors.append(f"{search_rel} must not index legacy /project/ milestone, task or overview URLs")
    return errors



def check_process_record_pages(site_dir: Path, wiki_dir: Path | None = None) -> list[str]:
    """The generated process-record page must exist, list log entries newest-first, and link scorecards when sources exist."""
    errors: list[str] = []
    en = site_dir / "process" / "index.html"
    zh = site_dir / "zh" / "process" / "index.html"
    if not en.is_file():
        errors.append("Missing process-record page: process/index.html")
        return errors
    if not zh.is_file():
        errors.append("Missing process-record page: zh/process/index.html")
    en_html = en.read_text(encoding="utf-8", errors="replace")
    if "Process log" not in en_html:
        errors.append("process/index.html is missing the Process log heading")
    if "Agent runs" not in en_html:
        errors.append("process/index.html is missing the Agent runs table")
    if "0e13297" in en_html and "e437fb0" in en_html:
        if en_html.find("0e13297") > en_html.find("e437fb0"):
            errors.append("process/index.html log entries are not newest-first")
    agent_runs = None
    if wiki_dir is not None:
        agent_runs = wiki_dir.resolve().parent / "docs" / "agent-runs"
    if agent_runs is not None and agent_runs.is_dir() and any(agent_runs.rglob("scorecard-*.md")):
        for marker in ("69 / 100", "85 / 100", "89 / 100"):
            if marker not in en_html:
                errors.append(f"process/index.html is missing score {marker}")
        scorecard = (
            site_dir / "process" / "runs" / "2026-11-30-carbon" / "scorecard-carbon-r2" / "index.html"
        )
        if not scorecard.is_file():
            errors.append("Missing published scorecard page for Carbon round 2")
    if zh.is_file():
        zh_html = zh.read_text(encoding="utf-8", errors="replace")
        if "过程记录" not in zh_html:
            errors.append("zh/process/index.html is missing the 过程记录 heading")
    return errors


def verify_build_output(site_dir: Path, data_dir: Path, wiki_dir: Path) -> tuple[list[str], dict[str, Any]]:
    errors: list[str] = []
    cfg = load_all(data_dir)
    draft_entries, published_entries = _load_repo_entries(wiki_dir)
    pub_by_id = {str(e["id"]): e for e in published_entries}

    missing_expected = EXPECTED_MIN_DRAFTS - set(draft_entries)
    if missing_expected:
        errors.append(f"Expected draft IDs missing from wiki scan: {sorted(missing_expected)}")

    all_site_files = sorted(p for p in site_dir.rglob("*") if p.is_file())
    all_html_files = [p for p in all_site_files if p.suffix == ".html"]

    # 1. Whole site/ scan for draft IDs (HTML, search_index.json, sitemap.xml, mi/)
    draft_ids_sorted = sorted(draft_entries)
    if draft_ids_sorted:
        draft_re = re.compile("|".join(re.escape(i) for i in draft_ids_sorted))
        for fpath in all_site_files:
            rel = fpath.relative_to(site_dir).as_posix()
            # Review scorecards may quote historical draft IDs; they are excluded from search.
            if "/process/runs/" in f"/{rel}":
                continue
            txt = fpath.read_bytes().decode("utf-8", errors="ignore")
            m = draft_re.search(txt)
            if m:
                errors.append(f"Draft ID {m.group(0)!r} found in site/{rel}")

    for required_meta_file in (
        site_dir / "search" / "search_index.json",
        site_dir / "sitemap.xml",
        site_dir / "mi" / "index.html",
        site_dir / "zh" / "mi" / "index.html",
        site_dir / "process" / "index.html",
        site_dir / "zh" / "process" / "index.html",
    ):
        if not required_meta_file.is_file():
            errors.append(f"Missing expected site file: {required_meta_file}")

    # Validate sitemap.xml structure and absolute site_url prefix
    sitemap_file = site_dir / "sitemap.xml"
    if sitemap_file.is_file():
        expected_site_url = os.environ.get("PRODKB_SITE_URL", "").strip()
        if not expected_site_url:
            mkdocs_cfg_path = wiki_dir.resolve().parent / "mkdocs.yml"
            if mkdocs_cfg_path.is_file():
                mk_cfg = yaml.safe_load(mkdocs_cfg_path.read_text(encoding="utf-8")) or {}
                expected_site_url = str(mk_cfg.get("site_url") or "").strip()
        if not expected_site_url:
            errors.append("mkdocs.yml is missing 'site_url' (causes live sitemap 404)")
        else:
            expected_base = expected_site_url.rstrip("/") + "/"
            try:
                sm_root = ET.fromstring(sitemap_file.read_text(encoding="utf-8"))
            except ET.ParseError as exc:
                errors.append(f"Invalid XML in sitemap.xml: {exc}")
            else:
                locs = [
                    (el.text or "").strip()
                    for el in sm_root.iter()
                    if el.tag.endswith("loc") and (el.text or "").strip()
                ]
                if not locs:
                    errors.append("sitemap.xml contains zero <loc> URLs")
                else:
                    bad_locs = [loc for loc in locs if not loc.startswith(expected_base)]
                    if bad_locs:
                        errors.append(
                            f"sitemap.xml <loc> URLs do not start with {expected_base!r}: {bad_locs[:3]}"
                        )
                    if expected_base not in locs:
                        errors.append(f"sitemap.xml missing EN root URL {expected_base!r}")
                    if f"{expected_base}zh/" not in locs:
                        errors.append(f"sitemap.xml missing ZH root URL {expected_base + 'zh/'!r}")
    search_idx_file = site_dir / "search" / "search_index.json"
    if search_idx_file.is_file():
        search_txt = search_idx_file.read_text(encoding="utf-8")
        if '"zh/' not in search_txt:
            errors.append("Combined search_index.json missing zh/ entries")
    zh_search = site_dir / "zh" / "search" / "search_index.json"
    if zh_search.is_file() and draft_ids_sorted:
        zh_s_txt = zh_search.read_text(encoding="utf-8")
        m_zh = draft_re.search(zh_s_txt)
        if m_zh:
            errors.append(f"Draft ID {m_zh.group(0)!r} found in zh/search/search_index.json")

    redirect_base = ""
    override_url = os.environ.get("PRODKB_SITE_URL", "").strip()
    if override_url:
        redirect_base = override_url
    else:
        mkdocs_cfg_path = wiki_dir.resolve().parent / "mkdocs.yml"
        if mkdocs_cfg_path.is_file():
            mk_cfg = yaml.safe_load(mkdocs_cfg_path.read_text(encoding="utf-8")) or {}
            redirect_base = str(mk_cfg.get("site_url") or "").strip()
    errors.extend(check_legacy_weekly_report_redirects(site_dir, redirect_base))
    errors.extend(check_legacy_project_move_redirects(site_dir, redirect_base, wiki_dir=wiki_dir))
    errors.extend(check_process_record_pages(site_dir, wiki_dir=wiki_dir))
    errors.extend(check_offline_assets(site_dir, redirect_base))

    for lang_prefix in ("", "zh"):
        base = site_dir / lang_prefix if lang_prefix else site_dir
        for did, dpath in sorted(draft_entries.items()):
            rel_no_ext = dpath.relative_to(wiki_dir).as_posix()[:-3]
            if rel_no_ext.endswith(".zh"):
                rel_no_ext = rel_no_ext[:-3]
            if (base / rel_no_ext).exists():
                errors.append(f"Built draft page directory exists for {did}: {base / rel_no_ext}")

    # Collect public portal HTML paths (EN & ZH)
    portal_rels = [
        "index.html",
        *(f"projects/{p.id}/index.html" for p in cfg.projects),
        "learn/index.html",
        "reuse/index.html",
        "scenarios/index.html",
        *(f"scenarios/{s.id}/index.html" for s in cfg.scenarios),
        "evidence/index.html",
    ]
    portal_htmls: dict[str, dict[str, Path]] = {"en": {}, "zh": {}}
    for lang, prefix in (("en", site_dir), ("zh", site_dir / "zh")):
        for rel in portal_rels:
            hp = prefix / rel
            if not hp.is_file():
                errors.append(f"Missing portal HTML file ({lang}): {hp}")
            else:
                portal_htmls[lang][rel] = hp

    # Public pages (including MI) must NOT expose draft counts or draft inventory; 2/3/4 across all HTML
    for hp in all_html_files:
        raw_html = hp.read_text(encoding="utf-8")
        rel_site = hp.relative_to(site_dir).as_posix()
        is_process_scorecard = "/process/runs/" in f"/{rel_site}"

        # Check 1b: No draft count/inventory wording anywhere in site HTML (including MI)
        # Review scorecards may quote historical draft-leak wording; they are excluded from search.
        if not is_process_scorecard:
            m_draft_leak = DRAFT_COUNT_LEAK_RE.search(_strip_tags(raw_html))
            if m_draft_leak:
                errors.append(f"Draft count/inventory wording {m_draft_leak.group(0)!r} found in {rel_site}")

        # Check 2: No 01 Budget / 01 预算 stage names
        if BUDGET_STAGE_RE.search(raw_html):
            errors.append(f"Legacy 01 Budget stage string found in {rel_site}")

        # Check 3: Zero "消防" in HTML
        if "消防" in raw_html:
            errors.append(f"Forbidden '消防' found in {rel_site}")

        # Check 4: Zero AI usage KPI metrics (strip explicit whitelist disclaimers first)
        cleaned = _strip_tags(raw_html)
        for phrase in AI_DISCLAIMER_WHITELIST:
            cleaned = cleaned.replace(phrase, "")
        m_ai = AI_KPI_RE.search(cleaned)
        if m_ai:
            errors.append(f"Forbidden AI metric term {m_ai.group(0)!r} found in {rel_site}")

        # Check 4b: Every <table> in site/ must have matching thead/tbody effective column widths
        errors.extend(check_html_table_integrity(raw_html, rel_site))

    # Check 1c: MI pages must aggregate confirmed-only metrics (zero open status pills, zero draft counts)
    confirmed_non_mi_count = 0
    for p in sorted(wiki_dir.rglob("*.md")):
        if p.name.endswith(".zh.md") or p.is_relative_to(wiki_dir / "mi") or p.is_relative_to(wiki_dir / "process" / "runs"):
            continue
        m_meta, _m_body, m_err = parse_frontmatter(p)
        if m_err is None and m_meta is not None and is_published(m_meta):
            confirmed_non_mi_count += 1

    for mi_rel, expected_label in (
        ("mi/index.html", "Confirmed Wiki Pages"),
        ("zh/mi/index.html", "已确认页面总数"),
    ):
        mi_hp = site_dir / mi_rel
        if mi_hp.is_file():
            mi_raw = mi_hp.read_text(encoding="utf-8")
            if "kb-status-open" in mi_raw:
                errors.append(f"MI page {mi_rel} exposed 'open' status pill (draft leak)")
            if expected_label not in mi_raw:
                errors.append(f"MI page {mi_rel} missing confirmed-only summary label {expected_label!r}")
            mi_text = _strip_tags(mi_raw)
            m_total = re.search(rf"{re.escape(expected_label)}[^:：]*[:：]\s*(\d+)", mi_text)
            if not m_total:
                errors.append(f"MI page {mi_rel} missing confirmed page total after {expected_label!r}")
            elif int(m_total.group(1)) != confirmed_non_mi_count:
                errors.append(
                    f"MI page {mi_rel} total {m_total.group(1)} != confirmed non-MI count {confirmed_non_mi_count}"
                )

    # Check 1 (public old KPI), Check 3 (ZH FF tag), Check 5 (no write controls), Check 7 (gates & links)
    parsed_cache: dict[Path, PortalHTMLParser] = {}
    for lang in ("en", "zh"):
        for rel, hp in portal_htmls[lang].items():
            raw_html = hp.read_text(encoding="utf-8")
            if "待处理" in raw_html or "Open Drafts" in raw_html:
                errors.append(f"Old draft KPI wording found in portal page ({lang}) {rel}")
            doc = _parse_html(hp)
            parsed_cache[hp] = doc

            if not doc.portal_gates:
                errors.append(f"Missing .portal-gate notice in ({lang}) {rel}")
            if doc.draggable_true:
                errors.append(f"Found draggable=true in ({lang}) {rel}: {doc.draggable_true}")
            if doc.portal_controls:
                errors.append(f"Found interactive/form control in .portal-page ({lang}) {rel}: {doc.portal_controls}")
            for frm in doc.outside_forms:
                is_search = frm.get("name") == "search" or "md-search__form" in frm.get("class", "")
                is_palette = frm.get("data-md-component") == "palette"
                if not is_search and not is_palette:
                    errors.append(f"Unexpected non-search/palette <form> in ({lang}) {rel}: {frm}")
            if doc.outside_bad_buttons:
                errors.append(f"Found forbidden write/approval button in ({lang}) {rel}: {doc.outside_bad_buttons}")

            # Check 7: every relative href inside .portal-page resolves inside site_dir
            for href in doc.portal_links:
                if href.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                href_clean = unquote(href.split("#", 1)[0])
                if not href_clean:
                    continue
                target = (hp.parent / href_clean).resolve()
                if not str(target).startswith(str(site_dir.resolve())):
                    errors.append(f"Portal link escapes site_dir in ({lang}) {rel}: {href}")
                elif not ((target.is_dir() and (target / "index.html").is_file()) or target.is_file()):
                    errors.append(f"Broken relative link in ({lang}) {rel}: {href} -> {target}")

    # Check 2b: Stage rail order (EN & ZH) and nav stage order
    expected_en_stages = [f"{s.number} {s.en}" for s in STAGES]
    expected_zh_stages = [f"{s.number} {s.zh}" for s in STAGES]
    for lang, expected_stages in (("en", expected_en_stages), ("zh", expected_zh_stages)):
        for p in cfg.projects:
            doc = parsed_cache.get(portal_htmls[lang].get(f"projects/{p.id}/index.html"))
            if doc is None:
                continue
            rail_titles = [s["title"] for s in doc.rail_steps]
            if rail_titles != expected_stages:
                errors.append(f"Stage rail mismatch in ({lang}) {p.id}: {rail_titles} != {expected_stages}")

        home_doc = parsed_cache.get(portal_htmls[lang].get("index.html"))
        if home_doc is not None:
            last_idx = -1
            for st_lbl in expected_stages:
                matches = [i for i, txt in enumerate(home_doc.nav_texts) if txt == st_lbl or txt.startswith(st_lbl)]
                if not matches or matches[-1] <= last_idx:
                    errors.append(f"Nav missing or out-of-order stage {st_lbl!r} in ({lang})")
                    break
                last_idx = matches[-1]

    # Check 3b: ZH FF badge renders literally as "FF"
    zh_beacon = parsed_cache.get(portal_htmls["zh"].get("projects/beacon-ops/index.html"))
    if zh_beacon is not None:
        ff_items = [
            it
            for grp in zh_beacon.cabinet_groups
            for it in grp["items"]
            if it["id"].startswith("FF-")
        ]
        if not ff_items:
            errors.append("Expected FF items in zh beacon-ops cabinet")
        for it in ff_items:
            if it["ty"] != "FF":
                errors.append(f"ZH FF badge mismatch on {it['id']}: got {it['ty']!r}, expected 'FF'")

    # Check 6 & Check 7b: Evidence recalculation (EN & ZH) + EN/ZH parity
    win = cfg.evidence_window
    assoc = compute_asset_project_associations(published_entries, cfg.project_ids)
    expected_in_win_outcomes = {
        str(e["id"]): e
        for e in published_entries
        if classify_block(e) == BLOCK_PROJECT_ARTIFACTS
        and (pub_d := normalize_date(e.get("published"))) is not None
        and win.start <= pub_d <= win.end
    }

    ev_summary_by_lang: dict[str, dict[str, Any]] = {}
    for lang in ("en", "zh"):
        ev_hp = portal_htmls[lang].get("evidence/index.html")
        home_hp = portal_htmls[lang].get("index.html")
        if not ev_hp or not home_hp:
            continue
        ev_doc = parsed_cache[ev_hp]
        home_doc = parsed_cache[home_hp]

        # Metric ①
        block_ids: dict[str, list[str]] = {}
        for mkey in ("total", "outcomes", "learn", "reuse", "delivered", "tracking"):
            disp_num = ev_doc.details_metrics.get(mkey, {}).get("num")
            rows = ev_doc.tables.get(mkey, [])
            if disp_num != len(rows):
                errors.append(f"Evidence ① ({lang}) {mkey} displayed={disp_num} != rows={len(rows)}")
            ids_here: list[str] = []
            for row in rows:
                rid = row[0]["text"]
                pub_str = row[3]["text"]
                ids_here.append(rid)
                pub_d = normalize_date(pub_str)
                if pub_d is None or not (win.start <= pub_d <= win.end):
                    errors.append(f"Evidence ① ({lang}) {mkey} row {rid} date {pub_str!r} outside {win.start_iso}..{win.end_iso}")
            block_ids[mkey] = ids_here

        delivered_ids = {rid for rid, item in expected_in_win_outcomes.items()
                         if item.get("type") != "system" and item.get("status") in {"done", "closed", "resolved"}}
        for key, expected in (("delivered", delivered_ids), ("tracking", expected_in_win_outcomes.keys() - delivered_ids)):
            if sorted(block_ids[key]) != sorted(expected):
                errors.append(f"Evidence ({lang}) incorrect {key} breakdown")

        union_ids = set(block_ids["outcomes"]) | set(block_ids["learn"]) | set(block_ids["reuse"])
        if set(block_ids["total"]) != union_ids or len(block_ids["total"]) != len(union_ids):
            errors.append(
                f"Evidence ① ({lang}) total ({len(block_ids['total'])}) != union ({len(union_ids)})"
            )
        if len(home_doc.home_ev["dd"]) < 5:
            errors.append(f"Homepage ({lang}) .portal-ev missing summary dd items: {home_doc.home_ev}")
        else:
            home_pub_total = int(re.search(r"\d+", home_doc.home_ev["dd"][0]).group(0))  # type: ignore[union-attr]
            if home_pub_total != len(block_ids["total"]):
                errors.append(f"Homepage ({lang}) published total {home_pub_total} != evidence ① {len(block_ids['total'])}")
            sub_nums = [int(x) for x in re.findall(r"\d+", home_doc.home_ev["dd"][1])]
            expected_sub = [len(block_ids["outcomes"]), len(block_ids["learn"]), len(block_ids["reuse"])]
            if sub_nums != expected_sub:
                errors.append(f"Homepage ({lang}) subcounts {sub_nums} != evidence ① {expected_sub}")

        # Metric ②
        all_time_tok = "all time" if lang == "en" else "不限区间"
        if not ev_doc.big_reuse:
            errors.append(f"Evidence ② ({lang}) missing big reuse count")
            reuse_cnt_disp = -1
        else:
            reuse_cnt_disp = int(ev_doc.big_reuse["count"])
            if all_time_tok not in ev_doc.big_reuse["text"]:
                errors.append(f"Evidence ② ({lang}) missing {all_time_tok!r}")
        if all_time_tok not in home_doc.home_ev["text"]:
            errors.append(f"Homepage ({lang}) .portal-ev missing {all_time_tok!r}")
        if len(home_doc.home_ev["dd"]) >= 3:
            home_reuse_num = int(re.search(r"\d+", home_doc.home_ev["dd"][2]).group(0))  # type: ignore[union-attr]
            if home_reuse_num != reuse_cnt_disp:
                errors.append(f"Homepage ({lang}) reuse count {home_reuse_num} != evidence ② {reuse_cnt_disp}")

        reuse_rows = ev_doc.tables.get("reused-assets", [])
        if len(reuse_rows) != reuse_cnt_disp:
            errors.append(f"Evidence ② ({lang}) count {reuse_cnt_disp} != rows {len(reuse_rows)}")
        reused_asset_ids: list[str] = []
        for row in reuse_rows:
            aid = row[0]["text"].split()[0]
            reused_asset_ids.append(aid)
            proj_cnt_cell = int(row[1]["text"])
            entry_links_txt = row[2]["text"]
            entry_ids = [x.strip() for x in entry_links_txt.split(",") if x.strip()]
            repo_asset = pub_by_id.get(aid)
            if not repo_asset or repo_asset.get("type") not in {"sop", "skill"}:
                errors.append(f"Evidence ② ({lang}) invalid reused asset type for {aid}: {repo_asset}")
            if proj_cnt_cell < 2:
                errors.append(f"Evidence ② ({lang}) asset {aid} project count {proj_cnt_cell} < 2")
            distinct_projects = {
                str(pub_by_id[eid].get("project")) for eid in entry_ids if eid in pub_by_id
            }
            if len(distinct_projects) < 2 or proj_cnt_cell != len(distinct_projects):
                errors.append(
                    f"Evidence ② ({lang}) asset {aid} referencing projects {distinct_projects} vs cell {proj_cnt_cell}"
                )
            if assoc.get(aid, {}).get("project_count") != proj_cnt_cell:
                errors.append(f"Evidence ② ({lang}) asset {aid} mismatch with repo association")

        # Metric ③
        inc_rows = ev_doc.tables.get("lead-time-included", [])
        exc_rows = ev_doc.tables.get("lead-time-excluded", [])
        inc_days: list[int] = []
        delivered_days: list[int] = []
        inc_ids: set[str] = set()
        for row in inc_rows:
            eid = row[0]["text"]
            rec_d = dt.date.fromisoformat(row[1]["text"])
            pub_d = dt.date.fromisoformat(row[2]["text"])
            days_val = int(row[3]["text"])
            calc_days = (pub_d - rec_d).days
            if days_val < 0 or calc_days < 0:
                errors.append(f"Evidence ③ ({lang}) NEGATIVE days on {eid}: html={days_val}, calc={calc_days}")
            if days_val != calc_days:
                errors.append(f"Evidence ③ ({lang}) {eid} days {days_val} != {calc_days}")
            if not (win.start <= pub_d <= win.end):
                errors.append(f"Evidence ③ ({lang}) {eid} published {pub_d} outside window")
            inc_days.append(days_val)
            repo_e = pub_by_id.get(eid)
            if repo_e is not None and is_delivered_outcome(repo_e):
                delivered_days.append(days_val)
            inc_ids.add(eid)

        recalc_med = float(statistics.median(inc_days)) if inc_days else 0.0
        recalc_delivered_med = float(statistics.median(delivered_days)) if delivered_days else 0.0
        if ev_doc.big_median_delivered is None:
            errors.append(f"Evidence ③ ({lang}) missing big delivered median")
        else:
            disp_deliv_med = _parse_median_num(ev_doc.big_median_delivered)
            if abs(disp_deliv_med - recalc_delivered_med) > 1e-9:
                errors.append(
                    f"Evidence ③ ({lang}) delivered median displayed={disp_deliv_med} != recalc={recalc_delivered_med}"
                )
        if ev_doc.big_median is None:
            errors.append(f"Evidence ③ ({lang}) missing all-counted reference median")
            disp_med = -1.0
        else:
            disp_med = _parse_median_num(ev_doc.big_median)
            if abs(disp_med - recalc_med) > 1e-9:
                errors.append(f"Evidence ③ ({lang}) all-counted median displayed={disp_med} != recalc={recalc_med}")
        if len(home_doc.home_ev["dd"]) >= 5:
            home_deliv_med = _parse_median_num(home_doc.home_ev["dd"][3])
            if abs(home_deliv_med - recalc_delivered_med) > 1e-9:
                errors.append(
                    f"Homepage ({lang}) delivered median {home_deliv_med} != evidence ③ {recalc_delivered_med}"
                )
            ref_part = home_doc.home_ev["dd"][4].split("·")[-1]
            home_ref_med = _parse_median_num(ref_part)
            if abs(home_ref_med - recalc_med) > 1e-9:
                errors.append(
                    f"Homepage ({lang}) all-counted reference median {home_ref_med} != evidence ③ {recalc_med}"
                )

        exc_ids: set[str] = set()
        for row in exc_rows:
            eid = row[0]["text"]
            pub_d = normalize_date(row[1]["text"])
            if pub_d is None or not (win.start <= pub_d <= win.end):
                errors.append(f"Evidence ③ ({lang}) excluded {eid} date {row[1]['text']!r} outside window")
            repo_e = pub_by_id.get(eid)
            if not repo_e:
                errors.append(f"Evidence ③ ({lang}) excluded {eid} missing in repo")
            else:
                if normalize_date(repo_e.get("received")) is not None and normalize_date(repo_e.get("published")) is not None:
                    errors.append(f"Evidence ③ ({lang}) excluded {eid} actually has both dates in repo!")
            exc_ids.add(eid)

        if inc_ids & exc_ids:
            errors.append(f"Evidence ③ ({lang}) overlapping included/excluded IDs: {sorted(inc_ids & exc_ids)}")
        if (inc_ids | exc_ids) != set(expected_in_win_outcomes):
            errors.append(
                f"Evidence ③ ({lang}) included|excluded mismatch: "
                f"extra={sorted((inc_ids | exc_ids) - set(expected_in_win_outcomes))}, "
                f"missing={sorted(set(expected_in_win_outcomes) - (inc_ids | exc_ids))}"
            )
        # Q-I check: none of the 7 Q-I items may appear in included, and any in window must be in excluded
        leaked_qi = inc_ids & QI_PROTOTYPE_EXCLUDED
        if leaked_qi:
            errors.append(f"Evidence ③ ({lang}) Q-I items leaked into included: {sorted(leaked_qi)}")
        expected_qi_in_win = set(expected_in_win_outcomes) & QI_PROTOTYPE_EXCLUDED
        if not expected_qi_in_win.issubset(exc_ids):
            errors.append(
                f"Evidence ③ ({lang}) Q-I in-window items missing from excluded: {sorted(expected_qi_in_win - exc_ids)}"
            )

        # Metric ④ + BR-10 equality (evidence ④ == card == cabinet items)
        proj_stage_rows = ev_doc.tables.get("project-stages", [])
        if len(proj_stage_rows) != len(cfg.projects):
            errors.append(f"Evidence ④ ({lang}) row count {len(proj_stage_rows)} != projects {len(cfg.projects)}")
        ev_proj_counts: dict[str, tuple[str, int]] = {}
        card_by_id = {c["href"].strip("/").split("/")[-1]: c for c in home_doc.project_cards}
        for row in proj_stage_rows:
            if len(row) != 5:
                errors.append(f"Evidence ④ ({lang}) expected 5 columns, got {len(row)}: {row}")
                continue
            href = row[0]["links"][0]
            pid = href.strip("/").split("/")[-1]
            stage_text = row[1]["text"]
            cnt_val = int(row[2]["text"])
            deliv_val = int(row[3]["text"])
            track_val = int(row[4]["text"])
            if deliv_val + track_val != cnt_val:
                errors.append(
                    f"Evidence ④ ({lang}) {pid} delivered ({deliv_val}) + tracking ({track_val}) != total ({cnt_val})"
                )
            ev_proj_counts[pid] = (stage_text, cnt_val)

            proj_cfg = cfg.projects_by_id.get(pid)
            if proj_cfg is None:
                errors.append(f"Evidence ④ ({lang}) unknown project {pid!r}")
                continue
            sp = next(s for s in STAGES if s.key == proj_cfg.current_stage)
            expected_stage_lbl = f"{sp.number} {sp.zh if lang == 'zh' else sp.en}"
            if stage_text != expected_stage_lbl:
                errors.append(f"Evidence ④ ({lang}) {pid} stage {stage_text!r} != {expected_stage_lbl!r}")

            card = card_by_id.get(pid)
            proj_doc = parsed_cache.get(portal_htmls[lang].get(f"projects/{pid}/index.html"))
            cabinet_cnt = sum(len(g["items"]) for g in proj_doc.cabinet_groups) if proj_doc else -1
            card_cnt = card["count"] if card else -1
            if not (cnt_val == card_cnt == cabinet_cnt):
                errors.append(
                    f"BR-10 mismatch ({lang}) {pid}: ev4={cnt_val}, card={card_cnt}, cabinet={cabinet_cnt}"
                )

        ev_summary_by_lang[lang] = {
            "pub_total": len(block_ids["total"]),
            "pub_outcomes": len(block_ids["outcomes"]),
            "pub_learn": len(block_ids["learn"]),
            "pub_reuse": len(block_ids["reuse"]),
            "reused_count": reuse_cnt_disp,
            "reused_ids": reused_asset_ids,
            "delivered_median_days": recalc_delivered_med,
            "delivered_included_count": len(delivered_days),
            "median_days": recalc_med,
            "included_count": len(inc_rows),
            "included_days": sorted(inc_days),
            "excluded_count": len(exc_rows),
            "projects": ev_proj_counts,
            "project_count": len(home_doc.project_cards),
            "learn_items": sum(len(g["items"]) for g in parsed_cache[portal_htmls[lang]["learn/index.html"]].cabinet_groups),
            "reuse_items": sum(len(g["items"]) for g in parsed_cache[portal_htmls[lang]["reuse/index.html"]].cabinet_groups),
            "scenarios_count": len(parsed_cache[portal_htmls[lang]["scenarios/index.html"]].project_cards),
        }

    # Check 7b: Strict EN == ZH parity across counts
    en_s = ev_summary_by_lang.get("en", {})
    zh_s = ev_summary_by_lang.get("zh", {})
    for key in (
        "pub_total",
        "pub_outcomes",
        "pub_learn",
        "pub_reuse",
        "reused_count",
        "reused_ids",
        "delivered_median_days",
        "delivered_included_count",
        "median_days",
        "included_count",
        "excluded_count",
        "project_count",
        "learn_items",
        "reuse_items",
        "scenarios_count",
    ):
        if en_s.get(key) != zh_s.get(key):
            errors.append(f"EN/ZH parity mismatch for {key}: EN={en_s.get(key)!r} != ZH={zh_s.get(key)!r}")
    for pid in cfg.project_ids:
        en_cnt = en_s.get("projects", {}).get(pid, (None, None))[1]
        zh_cnt = zh_s.get("projects", {}).get(pid, (None, None))[1]
        if en_cnt != zh_cnt:
            errors.append(f"EN/ZH parity mismatch for project {pid} count: EN={en_cnt} != ZH={zh_cnt}")

    summary = {
        "draft_ids": draft_ids_sorted,
        "site_files_scanned": len(all_site_files),
        "html_files_scanned": len(all_html_files),
        "window": f"{win.start_iso}..{win.end_iso}",
        "en": en_s,
        "zh": zh_s,
    }
    return errors, summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify built EN & ZH site outputs and recalculate evidence metrics.")
    parser.add_argument("--site", type=Path, default=Path("site"))
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--wiki", type=Path, default=Path("wiki"))
    args = parser.parse_args(argv)

    errors, summary = verify_build_output(args.site, args.data, args.wiki)
    print(f"Draft IDs scanned ({len(summary['draft_ids'])}): {', '.join(summary['draft_ids'])}")
    print(
        f"Site files scanned: {summary['site_files_scanned']} total "
        f"({summary['html_files_scanned']} HTML + search indexes + sitemap.xml + MI)"
    )
    en = summary["en"]
    if en:
        deliv_str = (
            str(int(en["delivered_median_days"]))
            if float(en["delivered_median_days"]).is_integer()
            else f"{en['delivered_median_days']:.1f}"
        )
        med_str = str(int(en["median_days"])) if float(en["median_days"]).is_integer() else f"{en['median_days']:.1f}"
        print(
            f"Evidence recalculation ({summary['window']}): "
            f"① total={en['pub_total']} (outcomes={en['pub_outcomes']}, learn={en['pub_learn']}, reuse={en['pub_reuse']}) | "
            f"② reused={en['reused_count']} ({', '.join(en['reused_ids'])}, all time) | "
            f"③ delivered_median={deliv_str}d (n={en['delivered_included_count']}), all_counted_ref={med_str}d (included={en['included_count']} days={en['included_days']}, excluded_in_win={en['excluded_count']}, min_days={min(en['included_days']) if en['included_days'] else 0}) | "
            f"④ projects={en['projects']}"
        )
        print(
            f"EN/ZH parity verified: projects={en['project_count']}, learn={en['learn_items']}, "
            f"reuse={en['reuse_items']}, scenarios={en['scenarios_count']}"
        )

    if errors:
        print(f"VERIFY FAILED ({len(errors)} error(s)):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print("PASS: verify_build_output.py verified EN & ZH site outputs, draft exclusion, and recalculated evidence metrics.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
