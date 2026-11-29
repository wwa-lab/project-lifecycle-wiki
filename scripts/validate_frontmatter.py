"""Validate YAML front matter across wiki/**/*.md (excluding wiki/mi/)."""

from __future__ import annotations

import argparse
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
    merge_translation_meta,
    normalize_date,
    parse_frontmatter,
)
from _portal_config import DEFAULT_DATA_DIR, PortalConfigError, load_all
from _portal_model import (
    ALL_KNOWN_TYPES,
    DRAFT_STATUSES,
    LEARN_TYPES,
    NON_DRAFT_STATUSES,
    PROJECT_ARTIFACT_TYPES,
    PROJECT_LEVEL_STAGE,
    PUBLIC_CONTENT_TYPES,
    REUSE_TYPES,
    STAGE_KEYS,
    is_published,
)

ALLOWED_STAGES = set(STAGE_KEYS) | {PROJECT_LEVEL_STAGE}
ALLOWED_TYPES = set(ALL_KNOWN_TYPES)
ALLOWED_STATUSES = set(DRAFT_STATUSES | NON_DRAFT_STATUSES)

ALLOWED_SEVERITIES = {"P1", "P2", "P3", "P4"}
ALLOWED_RAG = {"green", "amber", "red"}
ALLOWED_SOURCE_FORMATS = {"eml", "msg", "pdf", "manual"}

HUB_REQUIRED = ("id", "title", "type", "date", "status", "tags")
STAGE_INDEX_REQUIRED = ("id", "title", "stage", "type", "system", "date", "status", "tags")
PROJECT_ARTIFACT_BASE_REQUIRED = ("id", "title", "type", "date", "status", "tags")
LEARN_REQUIRED = ("id", "title", "type", "date", "status", "tags", "topics")
REUSE_REQUIRED = ("id", "title", "type", "date", "status", "tags")
PROD_REQUIRED = ("severity", "root_cause", "time_to_resolve", "recurrence")
PROJECT_REQUIRED = ("owner", "planned_date", "actual_date", "rag_status", "risk")


def is_non_empty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def discover_system_codes(wiki_dir: Path = WIKI_DIR) -> set[str]:
    """Collect allowed system codes from canonical ``type: system`` pages under ``wiki_dir``."""
    codes: set[str] = set()
    for path in iter_wiki_markdown(skip_mi=True, include_translations=False, wiki_dir=wiki_dir):
        meta, _body, err = parse_frontmatter(path)
        if err or not meta:
            continue
        if meta.get("type") != "system":
            continue
        code = meta.get("system")
        if is_non_empty_str(code) and code.strip() != "n/a":
            codes.add(code.strip())
    return codes


def _validate_str_list(
    rel_label: str,
    meta: dict[str, Any],
    field: str,
    errors: list[str],
    *,
    allow_empty: bool = True,
    allowed_values: set[str] | None = None,
) -> list[str]:
    val = meta.get(field)
    if not isinstance(val, list) or not all(is_non_empty_str(item) for item in val):
        errors.append(f"{rel_label}: '{field}' must be a list of non-empty strings")
        return []
    cleaned = [item.strip() for item in val]
    if not allow_empty and len(cleaned) == 0:
        errors.append(f"{rel_label}: '{field}' must be a non-empty list of strings")
    if allowed_values is not None:
        for item in cleaned:
            if item not in allowed_values:
                errors.append(
                    f"{rel_label}: unknown value {item!r} in '{field}'; allowed={sorted(allowed_values)}"
                )
    return cleaned


def validate_record(
    rel_path: str,
    meta: dict[str, Any],
    allowed_systems: set[str] | None = None,
    check_source_exists: bool = False,
    *,
    configured_projects: set[str] | None = None,
    configured_topics: set[str] | None = None,
    configured_scenarios: set[str] | None = None,
    repo_root: Path | None = None,
    missing_sources: list[str] | None = None,
) -> list[str]:
    """Validate a single front matter dictionary and return error messages."""
    errors: list[str] = []
    raw_id = meta.get("id")
    doc_id = raw_id.strip() if is_non_empty_str(raw_id) else rel_path
    rel_label = f"{rel_path} ({doc_id})" if doc_id != rel_path else rel_path
    doc_type = meta.get("type")

    if not is_non_empty_str(doc_type) or doc_type not in ALLOWED_TYPES:
        errors.append(
            f"{rel_label}: invalid or missing 'type' ({doc_type!r}); allowed={sorted(ALLOWED_TYPES)}"
        )
        return errors

    if "current_stage" in meta:
        errors.append(
            f"{rel_label}: 'current_stage' is forbidden in page front matter; "
            "maintain project stages only in data/projects.yaml"
        )

    if doc_type == "hub":
        required_fields = HUB_REQUIRED
        require_links = True
    elif doc_type == "stage-index":
        required_fields = STAGE_INDEX_REQUIRED
        require_links = True
    elif doc_type in LEARN_TYPES:
        required_fields = LEARN_REQUIRED
        require_links = False
    elif doc_type in REUSE_TYPES:
        required_fields = REUSE_REQUIRED
        require_links = False
    else:
        required_fields = PROJECT_ARTIFACT_BASE_REQUIRED
        require_links = True

    for field in required_fields:
        if field not in meta:
            errors.append(f"{rel_label}: missing required field '{field}'")

    if doc_type in {"runbook", "ff", "system"} and "system" not in meta:
        errors.append(f"{rel_label}: missing required field 'system'")

    if require_links and "links" not in meta and "related" not in meta:
        errors.append(f"{rel_label}: missing required link list ('links' or 'related')")

    if "id" in meta and not is_non_empty_str(meta["id"]):
        errors.append(f"{rel_label}: 'id' must be a non-empty string")
    if "title" in meta and not is_non_empty_str(meta["title"]):
        errors.append(f"{rel_label}: 'title' must be a non-empty string")

    if "draft" in meta and meta["draft"] is not None and not isinstance(meta["draft"], bool):
        errors.append(f"{rel_label}: 'draft' must be a boolean (got {meta['draft']!r})")

    if "stage" in meta and meta["stage"] is not None:
        stage_val = meta["stage"]
        if stage_val not in ALLOWED_STAGES:
            if isinstance(stage_val, str) and stage_val.strip() == "01-budget":
                errors.append(
                    f"{rel_label}: stage '01-budget' has been renamed to '01-estimation'; "
                    f"update 'stage' to '01-estimation' (allowed={sorted(ALLOWED_STAGES)})"
                )
            else:
                errors.append(
                    f"{rel_label}: invalid 'stage' ({stage_val!r}); allowed={sorted(ALLOWED_STAGES)}"
                )

    if "system" in meta and meta["system"] is not None:
        sys_val = meta["system"]
        if not is_non_empty_str(sys_val):
            errors.append(f"{rel_label}: 'system' must be a non-empty string (or 'n/a')")
        elif allowed_systems is not None and sys_val not in allowed_systems:
            errors.append(
                f"{rel_label}: unknown 'system' ({sys_val!r}); allowed={sorted(allowed_systems)}"
            )

    if "date" in meta and normalize_date(meta["date"]) is None:
        errors.append(f"{rel_label}: 'date' must be YYYY-MM-DD (got {meta['date']!r})")

    rec_date = None
    if "received" in meta and meta["received"] is not None:
        rec_date = normalize_date(meta["received"])
        if rec_date is None:
            errors.append(f"{rel_label}: 'received' must be YYYY-MM-DD (got {meta['received']!r})")

    pub_date = None
    if "published" in meta and meta["published"] is not None:
        pub_date = normalize_date(meta["published"])
        if pub_date is None:
            errors.append(f"{rel_label}: 'published' must be YYYY-MM-DD (got {meta['published']!r})")

    published_item = is_published(meta)

    # PO 21:55 Q-I: confirmed items must not have received later than published.
    if published_item and rec_date is not None and pub_date is not None and rec_date > pub_date:
        errors.append(
            f"{rel_label}: 'received' ({rec_date.isoformat()}) must not be later than "
            f"'published' ({pub_date.isoformat()}) (Q-I)"
        )

    # PO 20:50 Q1: confirmed project artifacts must map to a configured project.
    if doc_type in PROJECT_ARTIFACT_TYPES and published_item and configured_projects is not None:
        proj_val = meta.get("project")
        if not is_non_empty_str(proj_val):
            errors.append(
                f"{rel_label}: confirmed project artifact missing required 'project' field (Q1)"
            )
        elif proj_val.strip() not in configured_projects:
            errors.append(
                f"{rel_label}: unknown 'project' {proj_val!r}; must be in data/projects.yaml "
                f"{sorted(configured_projects)} (Q1)"
            )
    elif "project" in meta and meta["project"] is not None:
        proj_val = meta["project"]
        if not is_non_empty_str(proj_val):
            errors.append(f"{rel_label}: 'project' must be a non-empty string")
        elif configured_projects is not None and published_item and proj_val.strip() not in configured_projects:
            errors.append(
                f"{rel_label}: unknown 'project' {proj_val!r}; must be in data/projects.yaml "
                f"{sorted(configured_projects)}"
            )

    if "status" in meta and meta["status"] not in ALLOWED_STATUSES:
        errors.append(
            f"{rel_label}: invalid 'status' ({meta['status']!r}); allowed={sorted(ALLOWED_STATUSES)}"
        )

    if "tags" in meta:
        tags = meta["tags"]
        if not isinstance(tags, list) or not all(is_non_empty_str(t) for t in tags):
            errors.append(f"{rel_label}: 'tags' must be a list of non-empty strings")

    if doc_type in LEARN_TYPES:
        if "topics" in meta:
            _validate_str_list(
                rel_label,
                meta,
                "topics",
                errors,
                allow_empty=False,
                allowed_values=configured_topics,
            )
    elif "topics" in meta and meta["topics"] is not None:
        _validate_str_list(
            rel_label,
            meta,
            "topics",
            errors,
            allow_empty=True,
            allowed_values=configured_topics,
        )

    if "scenarios" in meta and meta["scenarios"] is not None:
        _validate_str_list(
            rel_label,
            meta,
            "scenarios",
            errors,
            allow_empty=True,
            allowed_values=configured_scenarios,
        )

    if "uses" in meta and meta["uses"] is not None:
        _validate_str_list(rel_label, meta, "uses", errors, allow_empty=True)

    for link_key in ("links", "related"):
        if link_key in meta:
            val = meta[link_key]
            if not isinstance(val, list) or not all(is_non_empty_str(x) for x in val):
                errors.append(f"{rel_label}: '{link_key}' must be a list of ID strings")
            elif require_links and len(val) == 0:
                errors.append(f"{rel_label}: '{link_key}' must be a non-empty list of ID strings")

    if doc_type in {"runbook", "ff"}:
        for field in PROD_REQUIRED:
            if field not in meta:
                errors.append(f"{rel_label}: missing production field '{field}'")
        if "severity" in meta and meta["severity"] not in ALLOWED_SEVERITIES:
            errors.append(
                f"{rel_label}: invalid 'severity' ({meta['severity']!r}); allowed={sorted(ALLOWED_SEVERITIES)}"
            )
        if "root_cause" in meta and not is_non_empty_str(meta["root_cause"]):
            errors.append(f"{rel_label}: 'root_cause' must be a non-empty string")
        if "time_to_resolve" in meta:
            ttr = meta["time_to_resolve"]
            if not is_number(ttr) or ttr < 0:
                errors.append(
                    f"{rel_label}: 'time_to_resolve' must be a non-negative number (got {ttr!r})"
                )
        if "recurrence" in meta:
            rec = meta["recurrence"]
            if not is_int(rec) or rec < 1:
                errors.append(
                    f"{rel_label}: 'recurrence' must be an integer >= 1 (got {rec!r})"
                )

    if doc_type in {"milestone", "task"}:
        for field in PROJECT_REQUIRED:
            if field not in meta:
                errors.append(f"{rel_label}: missing project field '{field}'")
        if "owner" in meta and not is_non_empty_str(meta["owner"]):
            errors.append(f"{rel_label}: 'owner' must be a non-empty string")
        if "planned_date" in meta and normalize_date(meta["planned_date"]) is None:
            errors.append(
                f"{rel_label}: 'planned_date' must be YYYY-MM-DD (got {meta['planned_date']!r})"
            )
        if "actual_date" in meta and meta["actual_date"] is not None:
            if normalize_date(meta["actual_date"]) is None:
                errors.append(
                    f"{rel_label}: 'actual_date' must be YYYY-MM-DD or null (got {meta['actual_date']!r})"
                )
        if "rag_status" in meta and meta["rag_status"] not in ALLOWED_RAG:
            errors.append(
                f"{rel_label}: invalid 'rag_status' ({meta['rag_status']!r}); allowed={sorted(ALLOWED_RAG)}"
            )
        if "risk" in meta and meta["risk"] is not None and not is_non_empty_str(meta["risk"]):
            errors.append(f"{rel_label}: 'risk' must be a non-empty string or null")

    if "source_format" in meta:
        sf = meta["source_format"]
        if not is_non_empty_str(sf) or sf not in ALLOWED_SOURCE_FORMATS:
            errors.append(
                f"{rel_label}: invalid 'source_format' ({sf!r}); allowed={sorted(ALLOWED_SOURCE_FORMATS)}"
            )

    if "source_file" in meta:
        sf = meta["source_file"]
        if not is_non_empty_str(sf):
            errors.append(f"{rel_label}: 'source_file' must be a non-empty string")
        else:
            sf_clean = sf.strip()
            if Path(sf_clean).is_absolute():
                errors.append(f"{rel_label}: 'source_file' escapes repository root ({sf!r})")
            else:
                root = (repo_root or REPO_ROOT).resolve()
                sf_path = (root / sf_clean).resolve()
                try:
                    sf_rel = sf_path.relative_to(root).as_posix()
                except ValueError:
                    errors.append(f"{rel_label}: 'source_file' escapes repository root ({sf!r})")
                else:
                    if not sf_rel.startswith("raw/") or sf_rel == "raw":
                        errors.append(f"{rel_label}: 'source_file' must stay under 'raw/' ({sf!r})")
                    elif meta.get("source_format") != "manual" and not sf_path.is_file():
                        if check_source_exists:
                            errors.append(f"{rel_label}: 'source_file' does not exist on disk ({sf!r})")
                        elif missing_sources is not None:
                            missing_sources.append(f"{doc_id} ({sf_rel})")

    if "nav_title" in meta and not is_non_empty_str(meta["nav_title"]):
        errors.append(f"{rel_label}: 'nav_title' (optional short nav label) must be a non-empty string")

    if "nav_title_en" in meta and not is_non_empty_str(meta["nav_title_en"]):
        errors.append(
            f"{rel_label}: 'nav_title_en' (optional short English nav label) must be a non-empty string"
        )

    for title_key in ("title", "nav_title", "nav_title_en"):
        val = meta.get(title_key)
        if is_non_empty_str(val):
            if CONTROL_CHAR_RE.search(val):
                errors.append(f"{rel_label}: '{title_key}' must not contain control characters")
            if RAW_HTML_TAG_RE.search(val):
                errors.append(f"{rel_label}: '{title_key}' must not contain raw HTML tags ({val!r})")

    return errors


def _normalized_parity_value(meta: dict[str, Any], key: str) -> Any:
    if key in ("date", "received", "published"):
        raw = meta.get(key)
        if raw is None:
            return None
        parsed = normalize_date(raw)
        return parsed.isoformat() if parsed is not None else raw
    if key == "uses":
        raw_uses = meta.get("uses")
        if raw_uses is None:
            return []
        if isinstance(raw_uses, list):
            return [str(x).strip() for x in raw_uses]
        return raw_uses
    return meta.get(key)


def validate_directory(
    wiki_dir: Path = WIKI_DIR,
    data_dir: Path = DEFAULT_DATA_DIR,
    *,
    require_raw: bool = False,
) -> int:
    try:
        cfg = load_all(data_dir)
    except PortalConfigError as exc:
        print(f"ERROR: Portal configuration validation failed:\n{exc}", file=sys.stderr)
        return 1

    configured_projects = set(cfg.project_ids)
    configured_topics = set(cfg.topic_ids)
    configured_scenarios = set(cfg.scenario_ids)

    files = iter_wiki_markdown(skip_mi=True, include_translations=True, wiki_dir=wiki_dir)
    if not files:
        print(f"ERROR: No markdown files found under {wiki_dir}", file=sys.stderr)
        return 1

    repo_root = wiki_dir.resolve().parent
    default_files = [p for p in files if not is_translation_file(p)]
    translation_files = [p for p in files if is_translation_file(p)]

    allowed_systems = discover_system_codes(wiki_dir=wiki_dir) | {"n/a"}

    errors: list[str] = []
    seen_ids: dict[str, str] = {}
    reuse_ids: set[str] = set()
    default_path_ids: dict[Path, str] = {}
    default_path_meta: dict[Path, dict[str, Any]] = {}
    pending_links: list[tuple[str, str, str]] = []
    pending_uses: list[tuple[str, str]] = []
    missing_published_ids: list[str] = []
    missing_raw_sources: list[str] = []

    for path in default_files:
        rel_path = path.relative_to(wiki_dir.parent).as_posix()
        meta, _body, parse_err = parse_frontmatter(path)
        if parse_err is not None or meta is None:
            errors.append(f"{rel_path}: {parse_err}")
            continue

        errors.extend(
            validate_record(
                rel_path,
                meta,
                allowed_systems=allowed_systems,
                check_source_exists=require_raw,
                configured_projects=configured_projects,
                configured_topics=configured_topics,
                configured_scenarios=configured_scenarios,
                repo_root=repo_root,
                missing_sources=missing_raw_sources,
            )
        )

        doc_id = meta.get("id")
        if is_non_empty_str(doc_id):
            doc_id = doc_id.strip()
            if doc_id in seen_ids:
                errors.append(
                    f"{rel_path}: duplicate id '{doc_id}' (already defined in {seen_ids[doc_id]})"
                )
            else:
                seen_ids[doc_id] = rel_path
                default_path_ids[path] = doc_id
                default_path_meta[path] = meta
                if meta.get("type") in REUSE_TYPES and path.is_relative_to(wiki_dir / "reuse"):
                    reuse_ids.add(doc_id)

        if (
            meta.get("type") in PUBLIC_CONTENT_TYPES
            and is_published(meta)
            and normalize_date(meta.get("published")) is None
        ):
            missing_published_ids.append(doc_id if is_non_empty_str(doc_id) else rel_path)

        for link_key in ("links", "related"):
            link_list = meta.get(link_key)
            if isinstance(link_list, list):
                for target in link_list:
                    if is_non_empty_str(target):
                        pending_links.append((rel_path, link_key, target.strip()))

        uses_list = meta.get("uses")
        if isinstance(uses_list, list):
            for target in uses_list:
                if is_non_empty_str(target):
                    pending_uses.append((rel_path, target.strip()))

    parity_keys = ("type", "stage", "system", "project", "date", "received", "published", "uses")
    for path in translation_files:
        rel_path = path.relative_to(wiki_dir.parent).as_posix()
        counterpart = default_counterpart(path)
        if counterpart is None or not counterpart.exists():
            expected = counterpart.relative_to(wiki_dir.parent).as_posix() if counterpart else "unknown"
            errors.append(
                f"{rel_path}: orphan translation missing default-language sibling '{expected}'"
            )
            continue

        meta, _body, parse_err = parse_frontmatter(path)
        if parse_err is not None or meta is None:
            errors.append(f"{rel_path}: {parse_err}")
            continue

        for req_trans_key in ("id", "title"):
            if req_trans_key not in meta or not is_non_empty_str(meta.get(req_trans_key)):
                errors.append(
                    f"{rel_path}: translation missing required '{req_trans_key}' field"
                )

        doc_id = meta.get("id")
        if counterpart in default_path_meta:
            base_meta = default_path_meta[counterpart]
            expected_id = default_path_ids.get(counterpart)
            if expected_id and is_non_empty_str(doc_id) and doc_id.strip() != expected_id:
                errors.append(
                    f"{rel_path}: translation 'id' ({doc_id!r}) must match default page '{expected_id}'"
                )
            for parity_key in parity_keys:
                if parity_key not in meta:
                    continue
                trans_val = _normalized_parity_value(meta, parity_key)
                base_val = _normalized_parity_value(base_meta, parity_key)
                if trans_val != base_val:
                    errors.append(
                        f"{rel_path}: translation '{parity_key}' ({trans_val!r}) "
                        f"must match default page ({base_val!r})"
                    )
            effective_meta = merge_translation_meta(base_meta, meta)
        else:
            effective_meta = meta
            if is_non_empty_str(doc_id):
                doc_id = doc_id.strip()
                if doc_id in seen_ids:
                    errors.append(
                        f"{rel_path}: duplicate id '{doc_id}' (already defined in {seen_ids[doc_id]})"
                    )
                else:
                    seen_ids[doc_id] = rel_path

        errors.extend(
            validate_record(
                rel_path,
                effective_meta,
                allowed_systems=allowed_systems,
                check_source_exists=require_raw,
                configured_projects=configured_projects,
                configured_topics=configured_topics,
                configured_scenarios=configured_scenarios,
                repo_root=repo_root,
                missing_sources=missing_raw_sources,
            )
        )

        for link_key in ("links", "related"):
            link_list = effective_meta.get(link_key)
            if isinstance(link_list, list):
                for target in link_list:
                    if is_non_empty_str(target):
                        pending_links.append((rel_path, link_key, target.strip()))

        uses_list = effective_meta.get("uses")
        if isinstance(uses_list, list):
            for target in uses_list:
                if is_non_empty_str(target):
                    pending_uses.append((rel_path, target.strip()))

    for rel_path, link_key, target_id in pending_links:
        if target_id not in seen_ids:
            errors.append(
                f"{rel_path}: '{link_key}' points to unknown id '{target_id}'"
            )

    for rel_path, target_id in pending_uses:
        if target_id not in seen_ids:
            errors.append(
                f"{rel_path}: 'uses' points to unknown id '{target_id}'"
            )
        elif target_id not in reuse_ids:
            errors.append(
                f"{rel_path}: 'uses' target '{target_id}' is not a reusable asset "
                f"(type must be in {sorted(REUSE_TYPES)})"
            )

    if missing_published_ids:
        print(
            f"REPORT: Confirmed entries missing 'published' date ({len(missing_published_ids)}): "
            + ", ".join(missing_published_ids)
        )

    dedup_missing_raw = list(dict.fromkeys(missing_raw_sources))
    if dedup_missing_raw:
        print(
            f"REPORT: Referenced local raw/ source files absent on disk (gitignored / local-only) "
            f"({len(dedup_missing_raw)}): " + ", ".join(dedup_missing_raw)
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


def main(argv: list[str] | None = None) -> int:
    if argv is None:
        return validate_directory(wiki_dir=WIKI_DIR, data_dir=DEFAULT_DATA_DIR)

    parser = argparse.ArgumentParser(
        description="Validate YAML front matter across wiki/**/*.md (excluding wiki/mi/)."
    )
    parser.add_argument(
        "--wiki",
        type=Path,
        default=WIKI_DIR,
        help=f"Wiki markdown root directory (default: {WIKI_DIR})",
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=DEFAULT_DATA_DIR,
        help=f"Portal YAML configuration directory (default: {DEFAULT_DATA_DIR})",
    )
    parser.add_argument(
        "--require-raw",
        action="store_true",
        default=False,
        help="Fail if any non-manual raw/ source_file is missing on disk (for local ingest machines).",
    )
    args = parser.parse_args(argv)
    return validate_directory(wiki_dir=args.wiki, data_dir=args.data, require_raw=args.require_raw)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
