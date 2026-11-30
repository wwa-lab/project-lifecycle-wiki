"""Shared YAML front matter utilities for prod-kb scripts."""

from __future__ import annotations

import datetime as dt
import html
import re
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
WIKI_DIR = REPO_ROOT / "wiki"
MI_DIR = WIKI_DIR / "mi"

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
CONFIGURED_LOCALES = ("en", "zh")
LOCALE_SUFFIX_RE = re.compile(r"\.(?:en|zh)\.md$")
CONTROL_CHAR_RE = re.compile(r"[\x00-\x1f\x7f-\x9f]")
INLINE_CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")
RAW_HTML_TAG_RE = re.compile(
    r"<\s*[/?!]\s*[A-Za-z]|<\s*[A-Za-z][A-Za-z0-9:-]*(?:\s|>|/|$)|<!--|-->",
    re.IGNORECASE,
)


INHERITABLE_TRANSLATION_KEYS: tuple[str, ...] = (
    "type",
    "stage",
    "system",
    "project",
    "date",
    "received",
    "published",
    "uses",
    "status",
    "tags",
    "topics",
    "scenarios",
    "links",
    "related",
    "severity",
    "root_cause",
    "time_to_resolve",
    "recurrence",
    "owner",
    "planned_date",
    "actual_date",
    "rag_status",
    "risk",
    "source_format",
    "source_file",
    "draft",
)


def is_translation_file(path: Path) -> bool:
    """Return True if path has a locale suffix such as '.zh.md'."""
    return bool(LOCALE_SUFFIX_RE.search(path.name))


def default_counterpart(path: Path) -> Path | None:
    """Return the default-language sibling path for a localized Markdown file."""
    if not is_translation_file(path):
        return None
    return path.with_name(LOCALE_SUFFIX_RE.sub(".md", path.name))


def merge_translation_meta(
    base_meta: dict[str, Any],
    trans_meta: dict[str, Any],
) -> dict[str, Any]:
    """Return effective metadata for a translation file by inheriting omitted keys from base_meta."""
    merged: dict[str, Any] = {
        k: base_meta[k] for k in INHERITABLE_TRANSLATION_KEYS if k in base_meta
    }
    merged.update(trans_meta)
    return merged


def parse_effective_frontmatter(path: Path) -> tuple[dict[str, Any] | None, str, str | None]:
    """Parse front matter and apply default-sibling metadata inheritance for translations."""
    meta, body, err = parse_frontmatter(path)
    if err is not None or meta is None:
        return meta, body, err
    if is_translation_file(path):
        counterpart = default_counterpart(path)
        if counterpart is not None and counterpart.is_file():
            base_meta, _base_body, base_err = parse_frontmatter(counterpart)
            if base_err is None and base_meta is not None:
                return merge_translation_meta(base_meta, meta), body, None
    return meta, body, None


def parse_frontmatter(path: Path) -> tuple[dict[str, Any] | None, str, str | None]:
    """Read YAML front matter and body from a Markdown file.

    Returns (meta_dict, body_text, error_message).
    """
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return None, text, "Missing opening '---' YAML front matter delimiter"

    lines = text.splitlines(keepends=True)
    if lines[0].strip() != "---":
        return None, text, "First line must be '---'"

    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return None, text, "Missing closing '---' YAML front matter delimiter"

    yaml_text = "".join(lines[1:end_idx])
    body = "".join(lines[end_idx + 1 :])
    try:
        data = yaml.safe_load(yaml_text)
    except yaml.YAMLError as exc:
        return None, body, f"Invalid YAML syntax: {exc}"

    if not isinstance(data, dict):
        return None, body, "Front matter must parse to a YAML mapping/dict"

    return data, body, None


def normalize_date(value: Any) -> dt.date | None:
    """Convert a YAML date or YYYY-MM-DD string into a datetime.date."""
    if value is None:
        return None
    if isinstance(value, dt.datetime):
        return None
    if isinstance(value, dt.date):
        return value
    if isinstance(value, str) and DATE_RE.match(value):
        try:
            return dt.date.fromisoformat(value)
        except ValueError:
            return None
    return None


def date_to_str(value: Any) -> str:
    """Format a normalized date as YYYY-MM-DD or '-' when absent."""
    d = normalize_date(value)
    return d.isoformat() if d is not None else "-"


def iter_wiki_markdown(
    skip_mi: bool = True,
    include_translations: bool = False,
    wiki_dir: Path | None = None,
) -> list[Path]:
    """Return sorted Markdown files under wiki_dir, optionally skipping generated trees and translations.

    When skip_mi is True (default), skip wiki/mi/ and wiki/process/runs/ (build-generated
    scorecard copies). wiki/process/index.md remains included so its front matter is validated.
    """
    target_wiki = wiki_dir if wiki_dir is not None else WIKI_DIR
    mi_dir = target_wiki / "mi"
    process_runs_dir = target_wiki / "process" / "runs"
    files: list[Path] = []
    if not target_wiki.exists():
        return files
    for path in sorted(target_wiki.rglob("*.md")):
        if skip_mi and mi_dir in path.parents:
            continue
        if skip_mi and process_runs_dir in path.parents:
            continue
        if not include_translations and is_translation_file(path):
            continue
        files.append(path)
    return files


def strip_control_chars(value: Any, *, preserve_newlines: bool = False) -> str:
    """Strip ASCII/C1 control characters from untrusted text."""
    text = str(value).replace("\r\n", "\n").replace("\r", "\n")
    if preserve_newlines:
        return INLINE_CONTROL_CHAR_RE.sub("", text)
    text = re.sub(r"[\n\t]", " ", text)
    text = CONTROL_CHAR_RE.sub("", text)
    return " ".join(text.split())


def sanitize_title_text(value: Any) -> str:
    """Strip control characters and neutralise angle brackets for YAML/nav titles."""
    cleaned = strip_control_chars(value, preserve_newlines=False)
    cleaned = re.sub(r"[<>]", " ", cleaned)
    return " ".join(cleaned.split())


def escape_md_text(value: Any) -> str:
    """Escape HTML, attr_list, and Markdown metacharacters while preserving newlines."""
    normalized = strip_control_chars(value, preserve_newlines=True)
    lines = normalized.split("\n")
    out: list[str] = []
    for ln in lines:
        s = ln.replace("\\", "\\\\")
        s = html.escape(s, quote=False)
        for ch in ("[", "]", "|", "{", "}", "*", "_", "`", "!"):
            s = s.replace(ch, "\\" + ch)
        s = re.sub(r"^([ \t]*)#", r"\1\\#", s)
        s = re.sub(r"^([ \t]*)\?(?=\?\?)", r"\1&#63;", s)
        s = re.sub(r"^([ \t]*)~(?=~~)", r"\1&#126;", s)
        s = re.sub(r"^([ \t]*)(-+)\s*$", r"\1\\\2", s)
        s = re.sub(r"^([ \t]*)(=+)\s*$", lambda m: f"{m.group(1)}&#61;{m.group(2)[1:]}", s)
        out.append(s)
    return "\n".join(out)


def escape_md_inline(value: Any) -> str:
    """Collapse whitespace/newlines and escape HTML/Markdown inline & table metacharacters."""
    collapsed = strip_control_chars(value, preserve_newlines=False)
    return escape_md_text(collapsed)


def md_code_span(value: Any) -> str:
    """Wrap collapsed single-line text in an inline Markdown code span safely."""
    collapsed = " ".join(str(value).split())
    if not collapsed:
        return "``"
    max_run = max((len(m) for m in re.findall(r"`+", collapsed)), default=0)
    fence = "`" * (max_run + 1)
    if collapsed.startswith(("`", " ")) or collapsed.endswith(("`", " ")):
        return f"{fence} {collapsed} {fence}"
    return f"{fence}{collapsed}{fence}"


def fenced_code_block(
    text: str,
    lang: str = "text",
    empty_placeholder: str = "(empty)",
) -> str:
    """Render arbitrary untrusted text inside a fenced code block with dynamic fence length."""
    normalized = str(text).replace("\r\n", "\n").replace("\r", "\n").strip("\n")
    body = normalized if normalized.strip() else empty_placeholder
    max_run = max((len(m) for m in re.findall(r"`+", body)), default=0)
    fence = "`" * max(3, max_run + 1)
    return f"{fence}{lang}\n{body}\n{fence}"
