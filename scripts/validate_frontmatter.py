"""Validate YAML front matter across wiki/**/*.md (excluding wiki/mi/)."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from _frontmatter import (
    CONTROL_CHAR_RE,
    RAW_HTML_TAG_RE,
    REPO_ROOT,
    WIKI_DIR,
    default_counterpart,
    is_translation_file,
    iter_wiki_markdown,
    normalize_date,
    parse_frontmatter,
)

ALLOWED_STAGES = {
    "01-estimation",
    "02-discovery",
    "03-build",
    "04-testing",
    "05-deployment",
    "06-implementation",
    "07-maintenance",
    "project",
}

ALLOWED_TYPES = {
    "runbook",
    "ff",
    "system",
    "milestone",
    "task",
    "report",
    "stage-index",
    "hub",
}

ALLOWED_STATUSES = {
    "open",
    "in-progress",
    "resolved",
    "closed",
    "planned",
    "done",
    "at-risk",
}

ALLOWED_SEVERITIES = {"P1", "P2", "P3", "P4"}
ALLOWED_RAG = {"green", "amber", "red"}
ALLOWED_SOURCE_FORMATS = {"eml", "msg", "pdf", "manual"}

COMMON_REQUIRED = ("id", "title", "stage", "type", "system", "date", "status", "tags")
HUB_REQUIRED = ("id", "title", "type", "date", "status", "tags")
PROD_REQUIRED = ("severity", "root_cause", "time_to_resolve", "recurrence")
PROJECT_REQUIRED = ("owner", "planned_date", "actual_date", "rag_status", "risk")


def is_non_empty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def discover_system_codes() -> set[str]:
    """Collect allowed system codes from wiki/07-maintenance/systems/*.md."""
    codes: set[str] = set()
    systems_dir = WIKI_DIR / "07-maintenance" / "systems"
    if not systems_dir.exists():
        return codes
    for path in sorted(systems_dir.glob("*.md")):
        if is_translation_file(path):
            continue
        meta, _body, err = parse_frontmatter(path)
        if err or not meta:
            continue
        code = meta.get("system")
        if is_non_empty_str(code) and code != "n/a":
            codes.add(code.strip())
    return codes


def validate_record(
    rel_path: str,
    meta: dict[str, Any],
    allowed_systems: set[str] | None = None,
    check_source_exists: bool = True,
) -> list[str]:
    """Validate a single front matter dictionary and return error messages."""
    errors: list[str] = []
    doc_type = meta.get("type")

    if not is_non_empty_str(doc_type) or doc_type not in ALLOWED_TYPES:
        errors.append(
            f"{rel_path}: invalid or missing 'type' ({doc_type!r}); allowed={sorted(ALLOWED_TYPES)}"
        )
        return errors

    required_fields = HUB_REQUIRED if doc_type == "hub" else COMMON_REQUIRED
    for field in required_fields:
        if field not in meta:
            errors.append(f"{rel_path}: missing required field '{field}'")

    # links or related must be present and non-empty
    if "links" not in meta and "related" not in meta:
        errors.append(f"{rel_path}: missing required link list ('links' or 'related')")

    if "id" in meta and not is_non_empty_str(meta["id"]):
        errors.append(f"{rel_path}: 'id' must be a non-empty string")
    if "title" in meta and not is_non_empty_str(meta["title"]):
        errors.append(f"{rel_path}: 'title' must be a non-empty string")

    if "stage" in meta and meta["stage"] not in ALLOWED_STAGES:
        stage_val = meta["stage"]
        if isinstance(stage_val, str) and stage_val.strip() == "01-budget":
            errors.append(
                f"{rel_path}: stage '01-budget' has been renamed to '01-estimation'; "
                f"update 'stage' to '01-estimation' (allowed={sorted(ALLOWED_STAGES)})"
            )
        else:
            errors.append(
                f"{rel_path}: invalid 'stage' ({stage_val!r}); allowed={sorted(ALLOWED_STAGES)}"
            )

    if "system" in meta:
        sys_val = meta["system"]
        if not is_non_empty_str(sys_val):
            errors.append(f"{rel_path}: 'system' must be a non-empty string (or 'n/a')")
        elif allowed_systems is not None and sys_val not in allowed_systems:
            errors.append(
                f"{rel_path}: unknown 'system' ({sys_val!r}); allowed={sorted(allowed_systems)}"
            )

    if "date" in meta and normalize_date(meta["date"]) is None:
        errors.append(f"{rel_path}: 'date' must be YYYY-MM-DD (got {meta['date']!r})")

    if "status" in meta and meta["status"] not in ALLOWED_STATUSES:
        errors.append(
            f"{rel_path}: invalid 'status' ({meta['status']!r}); allowed={sorted(ALLOWED_STATUSES)}"
        )

    if "tags" in meta:
        tags = meta["tags"]
        if not isinstance(tags, list) or not all(is_non_empty_str(t) for t in tags):
            errors.append(f"{rel_path}: 'tags' must be a list of non-empty strings")

    has_non_empty_links = False
    for link_key in ("links", "related"):
        if link_key in meta:
            val = meta[link_key]
            if not isinstance(val, list) or not all(is_non_empty_str(x) for x in val):
                errors.append(f"{rel_path}: '{link_key}' must be a list of ID strings")
            elif len(val) == 0:
                errors.append(f"{rel_path}: '{link_key}' must be a non-empty list of ID strings")
            else:
                has_non_empty_links = True
    if ("links" in meta or "related" in meta) and not has_non_empty_links:
        # Already reported on the empty list above.
        pass

    if doc_type in {"runbook", "ff"}:
        for field in PROD_REQUIRED:
            if field not in meta:
                errors.append(f"{rel_path}: missing production field '{field}'")
        if "severity" in meta and meta["severity"] not in ALLOWED_SEVERITIES:
            errors.append(
                f"{rel_path}: invalid 'severity' ({meta['severity']!r}); allowed={sorted(ALLOWED_SEVERITIES)}"
            )
        if "root_cause" in meta and not is_non_empty_str(meta["root_cause"]):
            errors.append(f"{rel_path}: 'root_cause' must be a non-empty string")
        if "time_to_resolve" in meta:
            ttr = meta["time_to_resolve"]
            if not is_number(ttr) or ttr < 0:
                errors.append(
                    f"{rel_path}: 'time_to_resolve' must be a non-negative number (got {ttr!r})"
                )
        if "recurrence" in meta:
            rec = meta["recurrence"]
            if not is_int(rec) or rec < 1:
                errors.append(
                    f"{rel_path}: 'recurrence' must be an integer >= 1 (got {rec!r})"
                )

    if doc_type in {"milestone", "task"}:
        for field in PROJECT_REQUIRED:
            if field not in meta:
                errors.append(f"{rel_path}: missing project field '{field}'")
        if "owner" in meta and not is_non_empty_str(meta["owner"]):
            errors.append(f"{rel_path}: 'owner' must be a non-empty string")
        if "planned_date" in meta and normalize_date(meta["planned_date"]) is None:
            errors.append(
                f"{rel_path}: 'planned_date' must be YYYY-MM-DD (got {meta['planned_date']!r})"
            )
        if "actual_date" in meta and meta["actual_date"] is not None:
            if normalize_date(meta["actual_date"]) is None:
                errors.append(
                    f"{rel_path}: 'actual_date' must be YYYY-MM-DD or null (got {meta['actual_date']!r})"
                )
        if "rag_status" in meta and meta["rag_status"] not in ALLOWED_RAG:
            errors.append(
                f"{rel_path}: invalid 'rag_status' ({meta['rag_status']!r}); allowed={sorted(ALLOWED_RAG)}"
            )
        if "risk" in meta and meta["risk"] is not None and not is_non_empty_str(meta["risk"]):
            errors.append(f"{rel_path}: 'risk' must be a non-empty string or null")

    if "source_format" in meta:
        sf = meta["source_format"]
        if not is_non_empty_str(sf) or sf not in ALLOWED_SOURCE_FORMATS:
            errors.append(
                f"{rel_path}: invalid 'source_format' ({sf!r}); allowed={sorted(ALLOWED_SOURCE_FORMATS)}"
            )

    if "source_file" in meta:
        sf = meta["source_file"]
        if not is_non_empty_str(sf):
            errors.append(f"{rel_path}: 'source_file' must be a non-empty string")
        else:
            repo_root = REPO_ROOT.resolve()
            sf_path = (repo_root / sf).resolve()
            try:
                sf_path.relative_to(repo_root)
            except ValueError:
                errors.append(f"{rel_path}: 'source_file' escapes repository root ({sf!r})")
            else:
                if check_source_exists and meta.get("source_format") != "manual" and not sf_path.is_file():
                    errors.append(f"{rel_path}: 'source_file' does not exist on disk ({sf!r})")

    if "nav_title" in meta and not is_non_empty_str(meta["nav_title"]):
        errors.append(f"{rel_path}: 'nav_title' (optional short nav label) must be a non-empty string")

    if "nav_title_en" in meta and not is_non_empty_str(meta["nav_title_en"]):
        errors.append(
            f"{rel_path}: 'nav_title_en' (optional short English nav label) must be a non-empty string"
        )

    for title_key in ("title", "nav_title", "nav_title_en"):
        val = meta.get(title_key)
        if is_non_empty_str(val):
            if CONTROL_CHAR_RE.search(val):
                errors.append(f"{rel_path}: '{title_key}' must not contain control characters")
            if RAW_HTML_TAG_RE.search(val):
                errors.append(f"{rel_path}: '{title_key}' must not contain raw HTML tags ({val!r})")

    return errors


def main() -> int:
    files = iter_wiki_markdown(skip_mi=True, include_translations=True)
    if not files:
        print("ERROR: No markdown files found under wiki/", file=sys.stderr)
        return 1

    default_files = [p for p in files if not is_translation_file(p)]
    translation_files = [p for p in files if is_translation_file(p)]

    allowed_systems = discover_system_codes() | {"n/a"}

    errors: list[str] = []
    seen_ids: dict[str, str] = {}
    default_path_ids: dict[Path, str] = {}
    default_path_meta: dict[Path, dict[str, Any]] = {}
    pending_links: list[tuple[str, str, str]] = []

    for path in default_files:
        rel_path = path.relative_to(WIKI_DIR.parent).as_posix()
        meta, _body, parse_err = parse_frontmatter(path)
        if parse_err is not None or meta is None:
            errors.append(f"{rel_path}: {parse_err}")
            continue

        errors.extend(validate_record(rel_path, meta, allowed_systems=allowed_systems))

        doc_id = meta.get("id")
        if is_non_empty_str(doc_id):
            if doc_id in seen_ids:
                errors.append(
                    f"{rel_path}: duplicate id '{doc_id}' (already defined in {seen_ids[doc_id]})"
                )
            else:
                seen_ids[doc_id] = rel_path
                default_path_ids[path] = doc_id
                default_path_meta[path] = meta

        for link_key in ("links", "related"):
            link_list = meta.get(link_key)
            if isinstance(link_list, list):
                for target in link_list:
                    if is_non_empty_str(target):
                        pending_links.append((rel_path, link_key, target))

    for path in translation_files:
        rel_path = path.relative_to(WIKI_DIR.parent).as_posix()
        counterpart = default_counterpart(path)
        if counterpart is None or not counterpart.exists():
            expected = counterpart.relative_to(WIKI_DIR.parent).as_posix() if counterpart else "unknown"
            errors.append(
                f"{rel_path}: orphan translation missing default-language sibling '{expected}'"
            )
            continue

        meta, _body, parse_err = parse_frontmatter(path)
        if parse_err is not None or meta is None:
            errors.append(f"{rel_path}: {parse_err}")
            continue

        errors.extend(validate_record(rel_path, meta, allowed_systems=allowed_systems))

        doc_id = meta.get("id")
        if counterpart in default_path_meta:
            base_meta = default_path_meta[counterpart]
            expected_id = default_path_ids.get(counterpart)
            if expected_id and is_non_empty_str(doc_id) and doc_id != expected_id:
                errors.append(
                    f"{rel_path}: translation 'id' ({doc_id!r}) must match default page '{expected_id}'"
                )
            for parity_key in ("type", "stage", "system"):
                if meta.get(parity_key) != base_meta.get(parity_key):
                    errors.append(
                        f"{rel_path}: translation '{parity_key}' ({meta.get(parity_key)!r}) "
                        f"must match default page ({base_meta.get(parity_key)!r})"
                    )
        elif is_non_empty_str(doc_id):
            if doc_id in seen_ids:
                errors.append(
                    f"{rel_path}: duplicate id '{doc_id}' (already defined in {seen_ids[doc_id]})"
                )
            else:
                seen_ids[doc_id] = rel_path

        for link_key in ("links", "related"):
            link_list = meta.get(link_key)
            if isinstance(link_list, list):
                for target in link_list:
                    if is_non_empty_str(target):
                        pending_links.append((rel_path, link_key, target))

    for rel_path, link_key, target_id in pending_links:
        if target_id not in seen_ids:
            errors.append(
                f"{rel_path}: '{link_key}' points to unknown id '{target_id}'"
            )

    if errors:
        print(f"Front matter validation FAILED ({len(errors)} error(s)):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(
        f"Front matter validation PASSED: {len(files)} pages checked, "
        f"{len(seen_ids)} unique IDs, {len(pending_links)} link references verified."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
