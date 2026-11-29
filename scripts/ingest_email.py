"""Multi-format email/document ingestion script for prod-kb (M1: .eml, .msg, .pdf)."""

from __future__ import annotations

import argparse
import datetime as dt
import email
import email.parser
import email.policy
import email.utils
import html
import json
import os
import re
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import extract_msg
import pypdf
import yaml

from _frontmatter import (
    REPO_ROOT,
    WIKI_DIR,
    escape_md_inline,
    fenced_code_block,
    iter_wiki_markdown,
    md_code_span,
    parse_frontmatter,
    sanitize_title_text,
    strip_control_chars,
)
from _portal_config import load_projects
import sync_nav
import validate_frontmatter

INBOX_DIR = REPO_ROOT / "inbox"
PROCESSING_DIR = INBOX_DIR / "processing"
RAW_DIR = REPO_ROOT / "raw"
MAINTENANCE_DIR = WIKI_DIR / "07-maintenance"
DEFAULT_FF_DIR = MAINTENANCE_DIR / "ff"
DEFAULT_RB_DIR = MAINTENANCE_DIR / "runbooks"

FF_ID_RE = re.compile(r"^FF-(\d{4})-(\d{4})\.md$")
RB_ID_RE = re.compile(r"^RB-(\d{4})\.md$")
FF_SUBJECT_RE = re.compile(
    r"(?:\[\s*FF\b|\bFF\s+Reviewed\b|\bFirefighting\b|\bPostmortem\b|\bRCA\b"
    r"|\[\s*Incident\b|\bIncident\s+(?:Review|Report|Summary|Postmortem|Recurrence)\b)",
    re.IGNORECASE,
)
QUERY_SUBJECT_RE = re.compile(
    r"(?:\[\s*(?:Business\s+)?Query\b|\bBusiness\s+Query\b)",
    re.IGNORECASE,
)
FF_BODY_HEADER_RE = re.compile(
    r"(?im)^\s*(?:\[[^\]]*firefighting[^\]]*\]|firefighting\s+summary\b|incident\s+id\s*:|ff\s+status\s*:)"
)
SEVERITY_RE = re.compile(r"\b(P[1-4])\b", re.IGNORECASE)
ROOT_CAUSE_RE = re.compile(r"(?im)^root\s*cause\s*:\s*(.*)$")
TTR_RE = re.compile(
    r"(?:resolved\s+in|ttr|time\s+to\s+resolve|duration\s*/\s*time\s+to\s+resolve)\s*[:\-]?\s*"
    r"(\d+(?:\.\d+)?)\s*(hours?|hrs?|h|minutes?|mins?|m)\b",
    re.IGNORECASE,
)
PDF_HEADER_RE = re.compile(r"^(Subject|From|Date)\s*:\s*(.*)$", re.IGNORECASE)
PDF_META_DATE_RE = re.compile(r"^(?:D:)?(\d{4})(\d{2})(\d{2})")
WORD_TOKEN_RE = re.compile(r"[a-z0-9]{2,}|[\u4e00-\u9fff]+")

# Minimum token Jaccard similarity to auto-link same-system FF/RB pages in front matter.
RELATED_JACCARD_THRESHOLD = 0.15
# Minimum root_cause token Jaccard similarity to treat a same-system FF as recurring.
ROOT_CAUSE_JACCARD_THRESHOLD = 0.30

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "demo", "during", "for",
    "from", "has", "in", "into", "is", "it", "of", "on", "or", "the", "to",
    "was", "were", "with", "ff", "runbook", "draft", "query", "tbd", "todo",
    "incident", "issue", "problem", "system", "fake", "data", "poc",
}


@dataclass
class ExtractedEmail:
    source_path: Path
    fmt: str
    subject: str
    sender: str
    date_str: str
    body: str
    attachments: list[str] = field(default_factory=list)


def strip_html_tags(raw_html: str) -> str:
    text = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", raw_html)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    text = html.unescape(text)
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in text.splitlines()]
    return "\n".join(ln for ln in lines if ln).strip()


def mtime_date_str(path: Path) -> str:
    ts = path.stat().st_mtime
    return dt.date.fromtimestamp(ts).isoformat()


def parse_date_string(raw: Any, fallback_path: Path) -> str:
    if isinstance(raw, dt.datetime):
        return raw.date().isoformat()
    if isinstance(raw, dt.date):
        return raw.isoformat()
    if isinstance(raw, str) and raw.strip():
        text = raw.strip()
        m_iso = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", text)
        if m_iso:
            try:
                return dt.date.fromisoformat(m_iso.group(1)).isoformat()
            except ValueError:
                pass
        try:
            parsed = email.utils.parsedate_to_datetime(text)
            if parsed is not None:
                return parsed.date().isoformat()
        except (TypeError, ValueError):
            pass
        m_pdf = PDF_META_DATE_RE.match(text)
        if m_pdf:
            try:
                return dt.date(int(m_pdf.group(1)), int(m_pdf.group(2)), int(m_pdf.group(3))).isoformat()
            except ValueError:
                pass
    return mtime_date_str(fallback_path)


def extract_eml(src: Path) -> ExtractedEmail:
    try:
        with src.open("rb") as fh:
            msg = email.parser.BytesParser(policy=email.policy.default).parse(fh)
    except Exception as exc:
        raise ValueError(f"Failed to parse .eml file {src}: {exc}") from exc

    subject = str(msg.get("Subject") or src.stem).strip()
    sender = str(msg.get("From") or "unknown@example.com").strip()
    date_str = parse_date_string(msg.get("Date"), src)

    body = ""
    if msg.is_multipart():
        plain = msg.get_body(preferencelist=("plain",))
        if plain is not None:
            content = plain.get_content()
            body = content.strip() if isinstance(content, str) else ""
        if not body:
            html_part = msg.get_body(preferencelist=("html",))
            if html_part is not None:
                content = html_part.get_content()
                if isinstance(content, str):
                    body = strip_html_tags(content)
    else:
        content = msg.get_content()
        if isinstance(content, str):
            body = strip_html_tags(content) if msg.get_content_subtype() == "html" else content.strip()

    attachments: list[str] = []
    if msg.is_multipart():
        for part in msg.iter_attachments():
            fname = part.get_filename()
            if fname:
                attachments.append(str(fname))

    return ExtractedEmail(
        source_path=src,
        fmt="eml",
        subject=subject or src.stem,
        sender=sender or "unknown@example.com",
        date_str=date_str,
        body=body,
        attachments=attachments,
    )


def extract_msg_file(src: Path) -> ExtractedEmail:
    msg = None
    try:
        msg = extract_msg.openMsg(str(src))
        subject = (msg.subject or src.stem).strip()
        sender = (msg.sender or "").strip()
        if not sender:
            name = (msg.getStringStream("__substg1.0_0C1A") or "").strip()
            addr = (
                msg.getStringStream("__substg1.0_0C1F")
                or msg.getStringStream("__substg1.0_5D01")
                or ""
            ).strip()
            if name and addr:
                sender = f"{name} <{addr}>"
            else:
                sender = name or addr or "unknown@example.com"
        elif "<" not in sender and "@" not in sender:
            addr = (
                msg.getStringStream("__substg1.0_0C1F")
                or msg.getStringStream("__substg1.0_5D01")
                or ""
            ).strip()
            if addr:
                sender = f"{sender} <{addr}>"

        date_str = parse_date_string(msg.date, src)
        body = (msg.body or "").strip()
        if not body and getattr(msg, "htmlBody", None):
            html_raw = msg.htmlBody
            if isinstance(html_raw, bytes):
                html_raw = html_raw.decode("utf-8", errors="replace")
            body = strip_html_tags(str(html_raw))

        attachments: list[str] = []
        for att in getattr(msg, "attachments", None) or []:
            att_name = getattr(att, "longFilename", None) or getattr(att, "shortFilename", None)
            attachments.append(str(att_name or "unnamed-attachment"))

        return ExtractedEmail(
            source_path=src,
            fmt="msg",
            subject=subject or src.stem,
            sender=sender,
            date_str=date_str,
            body=body,
            attachments=attachments,
        )
    except Exception as exc:
        raise ValueError(f"Failed to parse .msg file {src}: {exc}") from exc
    finally:
        if msg is not None:
            try:
                msg.close()
            except Exception:
                pass


def pdf_page_text_with_breaks(page: Any) -> str:
    """Extract PDF text keeping line breaks and paragraph gaps.

    pypdf's plain extract_text() keeps line breaks but drops blank lines between
    paragraphs. Here text fragments are grouped by baseline (y); a vertical gap
    clearly larger than the normal line pitch becomes an empty line (paragraph break).
    Falls back to plain extract_text() if no positioned fragments are found.
    """
    frags: list[tuple[float, float, str]] = []

    def visitor(text: str, cm: Any, tm: Any, _font: Any, _size: Any) -> None:
        if text and text.strip():
            x = float(tm[4]) * float(cm[0]) + float(cm[4])
            y = float(tm[5]) * float(cm[3]) + float(cm[5])
            frags.append((y, x, text.replace("\n", "")))

    plain = page.extract_text(visitor_text=visitor) or ""
    if not frags:
        return plain
    rows: dict[float, list[tuple[float, str]]] = {}
    for y, x, t in frags:
        key = round(y, 0)
        rows.setdefault(key, []).append((x, t))
    ys = sorted(rows, reverse=True)
    gaps = [ys[i] - ys[i + 1] for i in range(len(ys) - 1)]
    pitch = sorted(gaps)[len(gaps) // 2] if gaps else 0.0
    out: list[str] = []
    for i, y in enumerate(ys):
        if i and pitch and (ys[i - 1] - y) > pitch * 1.5:
            out.append("")
        out.append("".join(t for _x, t in sorted(rows[y])).rstrip())
    return "\n".join(out)


def extract_pdf(src: Path) -> ExtractedEmail:
    try:
        reader = pypdf.PdfReader(str(src))
        pages_text = [pdf_page_text_with_breaks(page) for page in reader.pages]
        raw_text = "\n".join(pages_text).strip()
        meta = reader.metadata or {}
    except Exception as exc:
        raise ValueError(f"Failed to parse .pdf file {src}: {exc}") from exc

    subject = ""
    sender = ""
    date_header = ""
    body_lines: list[str] = []
    scanning_headers = True
    first_non_empty = ""

    for line in raw_text.splitlines():
        stripped = line.strip()
        if stripped and not first_non_empty:
            first_non_empty = stripped
        if scanning_headers:
            if not stripped:
                continue
            m = PDF_HEADER_RE.match(stripped)
            if m:
                key = m.group(1).lower()
                val = m.group(2).strip()
                if key == "subject" and not subject:
                    subject = val
                elif key == "from" and not sender:
                    sender = val
                elif key == "date" and not date_header:
                    date_header = val
                continue
            # Allow a single banner line (e.g. "[FAKE DATA POC]") before header lines if none seen yet.
            if not (subject or sender or date_header) and len(body_lines) < 2 and stripped.startswith("["):
                body_lines.append(line)
                continue
            scanning_headers = False
        body_lines.append(line)

    if not subject:
        subject = first_non_empty or src.stem
    if not sender:
        sender = "unknown@example.com"

    if date_header:
        date_str = parse_date_string(date_header, src)
    else:
        meta_date = meta.get("/CreationDate") or meta.get("/ModDate")
        date_str = parse_date_string(str(meta_date) if meta_date else None, src)

    body = "\n".join(body_lines).strip() or raw_text
    return ExtractedEmail(
        source_path=src,
        fmt="pdf",
        subject=subject,
        sender=sender,
        date_str=date_str,
        body=body,
        attachments=[],
    )


def extract_source(src: Path) -> ExtractedEmail:
    suffix = src.suffix.lower()
    if suffix == ".eml":
        return extract_eml(src)
    if suffix == ".msg":
        return extract_msg_file(src)
    if suffix == ".pdf":
        return extract_pdf(src)
    raise ValueError(f"Unsupported extension '{suffix}' (supported: .eml, .msg, .pdf)")


def write_normalised_txt(extracted: ExtractedEmail) -> Path:
    PROCESSING_DIR.mkdir(parents=True, exist_ok=True)
    out_path = PROCESSING_DIR / f"{extracted.source_path.stem}.txt"
    att_text = ", ".join(extracted.attachments) if extracted.attachments else "none"
    content = "\n".join(
        [
            f"Source: {extracted.source_path.as_posix()}",
            f"Format: {extracted.fmt}",
            f"Subject: {extracted.subject}",
            f"From: {extracted.sender}",
            f"Date: {extracted.date_str}",
            f"Attachments: {att_text}",
            "",
            "---",
            "",
            extracted.body,
            "",
        ]
    )
    out_path.write_text(content, encoding="utf-8")
    return out_path


def infer_system(text: str, systems: list[dict[str, Any]]) -> tuple[str, str]:
    for sys_rec in systems:
        code = sys_rec["system"]
        sys_id = sys_rec["id"]
        title = sys_rec["title"]
        if code and re.search(rf"\b{re.escape(code)}\b", text, re.IGNORECASE):
            return code, sys_id
        clean_title = re.sub(r"\s*\([^)]*\)\s*", " ", title).strip()
        if clean_title and clean_title.lower() in text.lower():
            return code, sys_id
        if title and title.lower() in text.lower():
            return code, sys_id
    return "n/a", "IDX-07-MAINTENANCE"


def infer_kind(kind_arg: str, subject: str, body: str) -> str:
    if kind_arg in {"ff", "query"}:
        return kind_arg
    if QUERY_SUBJECT_RE.search(subject) and not FF_SUBJECT_RE.search(subject):
        return "query"
    if FF_SUBJECT_RE.search(subject):
        return "ff"
    top_lines = "\n".join([ln for ln in body.splitlines() if ln.strip()][:10])
    if FF_BODY_HEADER_RE.search(top_lines):
        return "ff"
    return "query"


def infer_severity(text: str) -> str:
    m = SEVERITY_RE.search(text)
    return m.group(1).upper() if m else "P3"


def infer_root_cause(body: str) -> str:
    lines = body.splitlines()
    for idx, line in enumerate(lines):
        m = ROOT_CAUSE_RE.match(line.strip())
        if m:
            val = m.group(1).strip()
            if val:
                return val
            for next_line in lines[idx + 1 :]:
                nxt = next_line.strip()
                if nxt:
                    return nxt
    return "TBD"


def infer_ttr(text: str) -> float:
    m = TTR_RE.search(text)
    if not m:
        return 0.0
    val = float(m.group(1))
    unit = m.group(2).lower()
    if unit.startswith("m"):
        return round(val / 60.0, 2)
    return round(val, 2)


def tokenize(text: str, exclude: set[str] | None = None) -> set[str]:
    excl = STOPWORDS | (exclude or set())
    tokens = {t for t in WORD_TOKEN_RE.findall(text.lower()) if t not in excl}
    return tokens


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def load_existing_maintenance_pages() -> list[dict[str, Any]]:
    pages: list[dict[str, Any]] = []
    for path in iter_wiki_markdown():
        meta, _body, err = parse_frontmatter(path)
        if not err and meta:
            pages.append({**meta, "_path": path})
    return pages


def find_related_and_recurrence(
    kind: str,
    system_code: str,
    sys_link: str,
    subject: str,
    root_cause: str,
    body: str,
    existing_pages: list[dict[str, Any]],
) -> tuple[list[str], int, list[str]]:
    links: list[str] = [sys_link]
    exclude_tokens = {system_code.lower()} if system_code != "n/a" else set()
    query_tokens = tokenize(f"{subject} {root_cause} {body}", exclude=exclude_tokens)
    new_rc_tokens = tokenize(root_cause, exclude=exclude_tokens) if root_cause != "TBD" else set()

    related_ids: list[str] = []
    rc_match_ffs: list[dict[str, Any]] = []

    for page in existing_pages:
        ptype = page.get("type")
        if ptype not in {"ff", "runbook"}:
            continue
        if system_code != "n/a" and page.get("system") != system_code:
            continue
        if system_code == "n/a":
            continue

        page_tags = " ".join(str(t) for t in (page.get("tags") or []))
        page_rc = str(page.get("root_cause", ""))
        page_tokens = tokenize(
            f"{page.get('title', '')} {page_rc} {page_tags}",
            exclude=exclude_tokens,
        )

        score = jaccard(query_tokens, page_tokens)
        rc_score = 0.0
        if new_rc_tokens and page_rc and page_rc.upper() != "TBD":
            existing_rc_tokens = tokenize(page_rc, exclude=exclude_tokens)
            rc_score = jaccard(new_rc_tokens, existing_rc_tokens)

        if score >= RELATED_JACCARD_THRESHOLD or rc_score >= ROOT_CAUSE_JACCARD_THRESHOLD:
            pid = str(page["id"])
            if pid not in related_ids:
                related_ids.append(pid)
            if ptype == "ff" and rc_score >= ROOT_CAUSE_JACCARD_THRESHOLD:
                rc_match_ffs.append(page)

    for pid in sorted(related_ids):
        if pid not in links:
            links.append(pid)

    recurrence = 1
    bump_suggestions: list[str] = []
    if kind == "ff" and rc_match_ffs:
        max_rec = max(int(p.get("recurrence", 1)) for p in rc_match_ffs)
        recurrence = max_rec + 1
        bump_suggestions = sorted(str(p["id"]) for p in rc_match_ffs)

    return links, recurrence, bump_suggestions


def next_ff_id(out_dir: Path, year: int, reserved_ids: set[str] | None = None) -> str:
    max_seq = 0
    if out_dir.exists():
        for p in out_dir.iterdir():
            m = FF_ID_RE.match(p.name)
            if m and int(m.group(1)) == year:
                max_seq = max(max_seq, int(m.group(2)))
    if reserved_ids:
        for rid in reserved_ids:
            m = FF_ID_RE.match(f"{rid}.md")
            if m and int(m.group(1)) == year:
                max_seq = max(max_seq, int(m.group(2)))
    return f"FF-{year}-{max_seq + 1:04d}"


def next_rb_id(out_dir: Path, reserved_ids: set[str] | None = None) -> str:
    max_seq = 0
    if out_dir.exists():
        for p in out_dir.iterdir():
            m = RB_ID_RE.match(p.name)
            if m:
                max_seq = max(max_seq, int(m.group(1)))
    if reserved_ids:
        for rid in reserved_ids:
            m = RB_ID_RE.match(f"{rid}.md")
            if m:
                max_seq = max(max_seq, int(m.group(1)))
    return f"RB-{max_seq + 1:04d}"


def short_nav_title(subject: str, max_len: int = 24) -> str:
    """Draft short nav label: sanitise first, drop leading [tags] and trailing (IDs), then truncate."""
    sanitized = sanitize_title_text(subject)
    t = re.sub(r"^(\s*\[[^\]]*\]\s*)+", "", sanitized)
    t = re.sub(r"\s*\([^)]*\)\s*$", "", t).strip() or sanitized or "draft"
    return t if len(t) <= max_len else t[: max_len - 1].rstrip() + "…"


def qstr(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def single_line(value: str) -> str:
    return strip_control_chars(value, preserve_newlines=False)


def build_related_markdown(
    out_file: Path,
    links: list[str],
    existing_pages: list[dict[str, Any]],
) -> list[str]:
    id_to_path = {str(p["id"]): p["_path"] for p in existing_pages if "_path" in p}
    id_to_title = {str(p["id"]): str(p.get("title", p["id"])) for p in existing_pages}
    lines: list[str] = []
    for pid in links:
        target = id_to_path.get(pid)
        if target is not None:
            rel = Path(os.path.relpath(target, out_file.parent)).as_posix()
            title_txt = escape_md_inline(id_to_title.get(pid, pid))
            lines.append(f"- [{escape_md_inline(pid)} — {title_txt}]({rel})")
        else:
            lines.append(f"- {md_code_span(pid)}")
    return lines


def render_draft_markdown(
    doc_id: str,
    kind: str,
    out_file: Path,
    extracted: ExtractedEmail,
    system_code: str,
    severity: str,
    root_cause: str,
    ttr: float,
    recurrence: int,
    links: list[str],
    existing_pages: list[dict[str, Any]],
    project: str,
    source_rel: str | None = None,
    redact_excerpt: bool = False,
) -> str:
    raw_rel = source_rel or f"raw/{extracted.source_path.name}"
    subject_clean = (
        sanitize_title_text(extracted.subject)
        or sanitize_title_text(extracted.source_path.stem)
        or doc_id
    )
    sender_clean = single_line(extracted.sender)
    root_cause_clean = single_line(root_cause) or "TBD"

    tags = [kind]
    if system_code != "n/a":
        tags.append(system_code.lower())
    tags.append("draft")

    fm_lines = [
        "---",
        f"id: {doc_id}",
        f"title: {qstr(subject_clean)}",
        f"nav_title: {qstr(short_nav_title(subject_clean))}",
        "stage: 07-maintenance",
        f"type: {'ff' if kind == 'ff' else 'runbook'}",
        f"system: {system_code}",
        f"date: {extracted.date_str}",
        f"received: {extracted.date_str}",
        f"project: {project}",
        "status: open",
        "tags:",
        *[f"  - {t}" for t in tags],
        "links:",
        *[f"  - {lid}" for lid in links],
        f"severity: {severity}",
        f"root_cause: {qstr(root_cause_clean)}",
        f"time_to_resolve: {ttr}",
        f"recurrence: {recurrence}",
        f"source_format: {extracted.fmt}",
        f"source_file: {qstr(raw_rel)}",
        "---",
        "",
        f"# {doc_id}: {escape_md_inline(subject_clean)}",
        "",
        f"- **Source archive:** {md_code_span(raw_rel)} (format: {md_code_span(extracted.fmt)})",
        f"- **From:** {escape_md_inline(sender_clean)}",
        f"- **Date:** {md_code_span(extracted.date_str)}",
        f"- **System:** {md_code_span(system_code)} | **Severity:** {md_code_span(severity)}",
    ]
    if extracted.attachments:
        att_spans = ", ".join(md_code_span(a) for a in extracted.attachments)
        fm_lines.append(f"- **Attachments:** {att_spans}")

    related_lines = build_related_markdown(out_file, links, existing_pages)
    if redact_excerpt:
        body_fence = fenced_code_block(
            f"TODO (human): Summarize sanitized facts from archived {raw_rel} (raw body withheld by --redact-excerpt).",
            lang="text",
        )
    else:
        body_fence = fenced_code_block(extracted.body, lang="text", empty_placeholder="(empty body)")

    if kind == "ff":
        body_lines = [
            *fm_lines,
            "",
            "## Summary",
            "",
            f"- **Root cause:** {escape_md_inline(root_cause_clean)}",
            f"- **TTR:** `{ttr}h` | **Recurrence:** `{recurrence}`",
            "",
            "## Original email excerpt",
            "",
            body_fence,
            "",
            "## Related",
            "",
            *related_lines,
            "",
        ]
    else:
        body_lines = [
            *fm_lines,
            "",
            "## Symptom / Business query",
            "",
            f"Business query / troubleshooting request from {escape_md_inline(sender_clean)} (source archive {md_code_span(raw_rel)}):",
            "",
            body_fence,
            "",
            "## Investigation steps",
            "",
            f"1. TODO (human): Inspect logs, metrics, and historical incidents for system {md_code_span(system_code)}.",
            "2. TODO (human): Run the read-only queries below in production and feed sanitized outputs back into this Runbook.",
            "",
            "## Suggested queries (read-only, human executes)",
            "",
            '!!! note "Safety boundary: read-only human execution only"',
            "    Agents never connect to or mutate production systems. TODO (human): Review and execute read-only SQL / CLI queries below.",
            "",
            "```text",
            "TODO (human): Add read-only query commands for human operator execution.",
            "```",
            "",
            "## Result fed back",
            "",
            "TODO (human): Paste sanitized read-only query outputs fed back by the operator.",
            "",
            "## Resolution",
            "",
            "TODO (human): Record final resolution steps via `scripts/close_runbook.py`.",
            "",
            "## Prevention",
            "",
            "TODO (human): Document follow-up preventive controls or project task links.",
            "",
            "## Related",
            "",
            *related_lines,
            "",
        ]

    return "\n".join(body_lines)


def process_one(
    src: Path,
    kind_arg: str,
    dry_run: bool,
    no_move: bool,
    explicit_id: str | None = None,
    out_dir_override: Path | None = None,
    reserved_ids: set[str] | None = None,
    project: str | None = None,
    redact_excerpt: bool = False,
) -> int:
    if not src.exists() or not src.is_file():
        print(f"ERROR: Input file not found: {src}", file=sys.stderr)
        return 1

    suffix = src.suffix.lower()
    if suffix not in {".eml", ".msg", ".pdf"}:
        print(
            f"ERROR: Unsupported file extension '{suffix}' for {src}. Supported: .eml, .msg, .pdf",
            file=sys.stderr,
        )
        return 1

    raw_target = RAW_DIR / src.name
    if not dry_run and not no_move and raw_target.exists():
        print(
            f"ERROR: Target already exists in raw/ (immutable): {raw_target}. Aborting without changes.",
            file=sys.stderr,
        )
        return 1

    try:
        extracted = extract_source(src)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    existing_pages = load_existing_maintenance_pages()

    cfg = load_projects()
    systems = [p for p in existing_pages if p.get("type") == "system"
               and (not project or p.get("project") == project)]
    combined = f"{extracted.subject}\n{extracted.body}"
    kind = infer_kind(kind_arg, extracted.subject, extracted.body)
    system_code, sys_link = infer_system(combined, systems)
    if project is None:
        project = next((p.get("project") for p in systems if p["id"] == sys_link), None)
        project = project or cfg.weekly_report_project
    if project not in cfg.by_id:
        print("ERROR: Choose a configured --project", file=sys.stderr)
        return 1
    severity = infer_severity(combined)
    root_cause = infer_root_cause(extracted.body)
    ttr = infer_ttr(combined)

    links, recurrence, bump_suggestions = find_related_and_recurrence(
        kind=kind,
        system_code=system_code,
        sys_link=sys_link,
        subject=extracted.subject,
        root_cause=root_cause,
        body=extracted.body,
        existing_pages=existing_pages,
    )

    year = int(extracted.date_str[:4])
    if out_dir_override is not None:
        out_dir = out_dir_override
    elif project == cfg.weekly_report_project:
        out_dir = DEFAULT_FF_DIR if kind == "ff" else DEFAULT_RB_DIR
    else:
        out_dir = WIKI_DIR / "projects" / project / ("ff" if kind == "ff" else "runbooks")

    occupied = {p["id"] for p in existing_pages} | (reserved_ids or set())
    if explicit_id in occupied:
        print("ERROR: ID already exists", file=sys.stderr)
        return 1
    if explicit_id:
        doc_id = explicit_id
    elif kind == "ff":
        doc_id = next_ff_id(out_dir, year, reserved_ids=occupied)
    else:
        doc_id = next_rb_id(out_dir, reserved_ids=occupied)

    if reserved_ids is not None:
        reserved_ids.add(doc_id)

    out_file = out_dir / f"{doc_id}.md"
    if not dry_run and out_file.exists():
        print(f"ERROR: Target wiki page already exists: {out_file}", file=sys.stderr)
        return 1

    if no_move:
        try:
            src.resolve().relative_to(REPO_ROOT.resolve())
        except ValueError:
            if not dry_run:
                print(
                    f"ERROR: --no-move source file must reside inside repository root ({src}).",
                    file=sys.stderr,
                )
                return 1
    source_rel = f"raw/{src.name}"

    draft_md = render_draft_markdown(
        doc_id=doc_id,
        kind=kind,
        out_file=out_file,
        extracted=extracted,
        system_code=system_code,
        severity=severity,
        root_cause=root_cause,
        ttr=ttr,
        recurrence=recurrence,
        links=links,
        existing_pages=existing_pages,
        source_rel=source_rel,
        project=project,
        redact_excerpt=redact_excerpt,
    )

    # Validate generated YAML front matter before printing dry-run output or writing/moving files.
    fm_parts = draft_md.split("\n---\n", 1)
    if not draft_md.startswith("---\n") or len(fm_parts) != 2:
        print(f"ERROR: Generated draft markdown has malformed front matter delimiters for {doc_id}", file=sys.stderr)
        return 1
    try:
        parsed_meta = yaml.safe_load(fm_parts[0][4:])
    except yaml.YAMLError as exc:
        print(f"ERROR: Generated front matter is invalid YAML for {doc_id}: {exc}", file=sys.stderr)
        return 1
    if not isinstance(parsed_meta, dict):
        print(f"ERROR: Generated front matter did not parse to a dict for {doc_id}", file=sys.stderr)
        return 1
    try:
        rel_out = out_file.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
    except ValueError:
        rel_out = out_file.as_posix()
    allowed_systems = validate_frontmatter.discover_system_codes() | {"n/a"}
    fm_errors = validate_frontmatter.validate_record(
        rel_out,
        parsed_meta,
        allowed_systems=allowed_systems,
        check_source_exists=False,
    )
    if fm_errors:
        print(f"ERROR: Generated front matter validation failed for {doc_id}:", file=sys.stderr)
        for msg in fm_errors:
            print(f"  - {msg}", file=sys.stderr)
        return 1

    if dry_run:
        print(draft_md)
        print("---")
        print(
            f"[DRY-RUN SUMMARY] source={src.as_posix()} format={extracted.fmt} kind={kind} "
            f"id={doc_id} target={out_file.as_posix()} links={links} raw={raw_target.as_posix()}"
        )
        if bump_suggestions:
            print(
                f"NOTE: Recurring root cause detected against {', '.join(bump_suggestions)}. "
                f"Consider updating recurrence={recurrence} on those older pages."
            )
        return 0

    processing_txt = write_normalised_txt(extracted)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file.write_text(draft_md, encoding="utf-8")

    moved_to = "(not moved: --no-move)"
    if not no_move:
        RAW_DIR.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(raw_target))
        moved_to = raw_target.relative_to(REPO_ROOT).as_posix()

    if bump_suggestions:
        print(
            f"NOTE: Recurring root cause matches {', '.join(bump_suggestions)}; "
            f"set {doc_id} recurrence={recurrence}. Please review and bump older page(s) manually if desired."
        )

    print(
        f"Ingested: source={src.as_posix()} | format={extracted.fmt} | kind={kind} | "
        f"id={doc_id} | page={out_file.relative_to(REPO_ROOT).as_posix()} | "
        f"txt={processing_txt.relative_to(REPO_ROOT).as_posix()} | "
        f"links={links} | raw={moved_to}"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Ingest .eml, .msg, or .pdf into prod-kb (draft FF or Runbook) and archive to raw/."
    )
    parser.add_argument("input_file", nargs="?", type=Path, help="Path to .eml, .msg, or .pdf file")
    parser.add_argument(
        "--all",
        action="store_true",
        help="Process every file directly under inbox/ (skipping .gitkeep and inbox/processing/)",
    )
    parser.add_argument(
        "--kind",
        choices=["auto", "ff", "query"],
        default="auto",
        help="Target document type (default: auto)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print draft markdown to stdout without writing files or moving originals",
    )
    parser.add_argument(
        "--no-move",
        action="store_true",
        help="Write processing text and wiki page without moving original to raw/",
    )
    parser.add_argument("--id", dest="explicit_id", help="Explicit ID (single-file mode only)")
    parser.add_argument("--project", help="Configured project ID (default: infer from system)")
    parser.add_argument(
        "--redact-excerpt",
        action="store_true",
        help="Replace the raw email body excerpt with a sanitized placeholder in the wiki draft",
    )
    parser.add_argument("--out-dir", type=Path, help="Override output directory (single-file mode only)")
    args = parser.parse_args()

    if args.all and args.input_file is not None:
        print("ERROR: Specify either an input file or --all, not both.", file=sys.stderr)
        return 1
    if not args.all and args.input_file is None:
        print("ERROR: Provide an input file path or pass --all.", file=sys.stderr)
        return 1
    if args.all and (args.explicit_id or args.out_dir):
        print("ERROR: --id and --out-dir cannot be combined with --all.", file=sys.stderr)
        return 1

    if args.all:
        if not INBOX_DIR.exists():
            print(f"ERROR: inbox directory not found: {INBOX_DIR}", file=sys.stderr)
            return 1
        candidates = sorted(
            p
            for p in INBOX_DIR.iterdir()
            if p.is_file() and p.name != ".gitkeep" and not p.name.startswith(".")
        )
        if not candidates:
            print("No files to ingest in inbox/.")
            return 0
        rc = 0
        succeeded = 0
        reserved_ids: set[str] = set()
        for item in candidates:
            res = process_one(
                src=item,
                kind_arg=args.kind,
                dry_run=args.dry_run,
                no_move=args.no_move,
                reserved_ids=reserved_ids,
                project=args.project,
                redact_excerpt=args.redact_excerpt,
            )
            if res != 0:
                rc = res
            else:
                succeeded += 1
        if not args.dry_run and succeeded > 0:
            sync_nav.sync_all()
        return rc

    res = process_one(
        src=args.input_file,
        kind_arg=args.kind,
        dry_run=args.dry_run,
        no_move=args.no_move,
        explicit_id=args.explicit_id,
        out_dir_override=args.out_dir,
        project=args.project,
        redact_excerpt=args.redact_excerpt,
    )
    if not args.dry_run and res == 0:
        sync_nav.sync_all()
    return res


if __name__ == "__main__":
    raise SystemExit(main())
