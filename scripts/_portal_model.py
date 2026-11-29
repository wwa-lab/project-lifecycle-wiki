"""Shared domain model, publishing gate, sorting, and evidence calculations for prod-kb.

Pure-function module (reads no files from disk; reuses ``_frontmatter.normalize_date``)
shared across portal generators, navigation sync, front matter validation, and MkDocs hooks.

Public API
----------
Constants & Specs:
    StageSpec
    STAGES, STAGE_KEYS, STAGE_KEY_SET, STAGE_LABELS
    PROJECT_LEVEL_STAGE, PROJECT_LEVEL_LABEL
    BLOCK_PROJECT_ARTIFACTS, BLOCK_LEARN, BLOCK_REUSE
    PROJECT_ARTIFACT_TYPES, LEARN_TYPES, REUSE_TYPES, REUSE_METRIC_TYPES
    PUBLIC_CONTENT_TYPES, STRUCTURAL_TYPES, ALL_KNOWN_TYPES
    TYPE_LABELS
    DRAFT_TOKENS, DRAFT_STATUSES, NON_DRAFT_STATUSES

Dataclasses:
    PublishedWindowResult
    ReusedAssetEntry, ReusedAssetsResult
    LeadTimeEntry, ExcludedLeadTimeEntry, LeadTimeResult
    ProjectStageSummary

Functions:
    stage_label(stage_key, lang="en") -> str
    normalize_project_stage(stage) -> str
    type_label(doc_type, lang="en") -> str
    classify_block(meta) -> str | None
    is_published(meta) -> bool
    sort_key_n01(meta) -> tuple[int, int, str]
    sort_n01(items) -> list[Mapping[str, Any]]
    is_delivered_outcome(meta) -> bool
    filter_project_artifacts(items, project_id) -> list[Mapping[str, Any]]
    count_project_artifacts(items, project_id) -> int
    group_project_artifacts_by_stage(items, project_id, current_stage)
    compute_published_in_window(items, start, end) -> PublishedWindowResult
    compute_reused_assets(items, configured_projects, *, min_projects=2) -> ReusedAssetsResult
    compute_asset_project_associations(items, configured_projects) -> dict[str, dict[str, Any]]
    compute_lead_time_median(items, start, end) -> LeadTimeResult
    compute_project_stages(items, projects) -> list[ProjectStageSummary]
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from _frontmatter import normalize_date


@dataclass(frozen=True)
class StageSpec:
    """Immutable metadata for one of the seven fixed SDLC stages."""

    key: str
    number: str
    en: str
    zh: str


STAGES: tuple[StageSpec, ...] = (
    StageSpec("01-estimation", "01", "Estimation", "估算"),
    StageSpec("02-discovery", "02", "Discovery", "调研"),
    StageSpec("03-build", "03", "Build", "建设"),
    StageSpec("04-testing", "04", "Testing", "测试"),
    StageSpec("05-deployment", "05", "Deployment", "部署"),
    StageSpec("06-implementation", "06", "Implementation", "实施"),
    StageSpec("07-maintenance", "07", "Maintenance", "生产维护"),
)

STAGE_KEYS: tuple[str, ...] = tuple(stage.key for stage in STAGES)
STAGE_KEY_SET: frozenset[str] = frozenset(STAGE_KEYS)
STAGE_LABELS: dict[str, dict[str, str]] = {
    stage.key: {"en": stage.en, "zh": stage.zh} for stage in STAGES
}

PROJECT_LEVEL_STAGE = "project"
PROJECT_LEVEL_LABEL: dict[str, str] = {"en": "Project-level", "zh": "项目级"}

BLOCK_PROJECT_ARTIFACTS = "project-artifacts"
BLOCK_LEARN = "learn"
BLOCK_REUSE = "reuse"

PROJECT_ARTIFACT_TYPES: frozenset[str] = frozenset(
    {"runbook", "ff", "system", "milestone", "task", "report"}
)
LEARN_TYPES: frozenset[str] = frozenset({"study", "research-note", "reference"})
REUSE_TYPES: frozenset[str] = frozenset({"sop", "flow", "skill", "prompt"})
# BR-29 / N-03 / Q3: cross-project reuse metric only counts SOP and Skill.
REUSE_METRIC_TYPES: frozenset[str] = frozenset({"sop", "skill"})

PUBLIC_CONTENT_TYPES: frozenset[str] = (
    PROJECT_ARTIFACT_TYPES | LEARN_TYPES | REUSE_TYPES
)
STRUCTURAL_TYPES: frozenset[str] = frozenset({"stage-index", "hub"})
ALL_KNOWN_TYPES: frozenset[str] = PUBLIC_CONTENT_TYPES | STRUCTURAL_TYPES

TYPE_LABELS: dict[str, dict[str, str]] = {
    "runbook": {"en": "Runbook", "zh": "Runbook"},
    "ff": {"en": "FF", "zh": "FF"},
    "system": {"en": "System", "zh": "系统"},
    "milestone": {"en": "Milestone", "zh": "里程碑"},
    "task": {"en": "Task", "zh": "任务"},
    "report": {"en": "Report", "zh": "报告"},
    "study": {"en": "Study", "zh": "学习笔记"},
    "research-note": {"en": "Research note", "zh": "调研笔记"},
    "reference": {"en": "Reference", "zh": "收集资料"},
    "sop": {"en": "SOP", "zh": "SOP"},
    "flow": {"en": "Flow", "zh": "Flow"},
    "skill": {"en": "Skill", "zh": "Skill"},
    "prompt": {"en": "Prompt", "zh": "Prompt"},
}

DRAFT_TOKENS: frozenset[str] = frozenset(
    {"draft", "pending", "wip", "unpublished", "review"}
)
DRAFT_STATUSES: frozenset[str] = frozenset({"open"}) | DRAFT_TOKENS
NON_DRAFT_STATUSES: frozenset[str] = frozenset(
    {"in-progress", "planned", "resolved", "closed", "done", "at-risk"}
)


@dataclass(frozen=True)
class PublishedWindowResult:
    """Result of counting published items within an inclusive date window."""

    start: dt.date
    end: dt.date
    total_count: int
    total_items: list[Mapping[str, Any]]
    by_block_counts: dict[str, int]
    by_block_items: dict[str, list[Mapping[str, Any]]]
    missing_published_items: list[Mapping[str, Any]]


@dataclass(frozen=True)
class ReusedAssetEntry:
    """One SOP/Skill asset referenced by multiple configured projects."""

    id: str
    type: str
    item: Mapping[str, Any]
    projects: list[str]
    project_count: int
    referencing_items: list[Mapping[str, Any]]


@dataclass(frozen=True)
class ReusedAssetsResult:
    """Result of cross-project SOP/Skill reuse calculation (all time)."""

    count: int
    min_projects: int
    items: list[ReusedAssetEntry]


@dataclass(frozen=True)
class LeadTimeEntry:
    """One project artifact included in the received -> published lead time median."""

    id: str
    received: dt.date
    published: dt.date
    days: int
    item: Mapping[str, Any]


@dataclass(frozen=True)
class ExcludedLeadTimeEntry:
    """One published project artifact excluded from lead time median due to missing date(s)."""

    id: str
    reason: str
    item: Mapping[str, Any]


@dataclass(frozen=True)
class LeadTimeResult:
    """Result of received -> published lead time median over an inclusive window."""

    start: dt.date
    end: dt.date
    median_days: float | None
    included_count: int
    included_items: list[LeadTimeEntry]
    excluded_count: int
    excluded_items: list[ExcludedLeadTimeEntry]
    delivered_median_days: float | None = None
    delivered_count: int = 0
    delivered_items: list[LeadTimeEntry] = field(default_factory=list)


@dataclass(frozen=True)
class ProjectStageSummary:
    """Current stage and confirmed artifact count for one configured project."""

    project_id: str
    name_en: str
    name_zh: str
    current_stage: str
    stage_label_en: str
    stage_label_zh: str
    artifact_count: int
    artifacts: list[Mapping[str, Any]]


def _validate_lang(lang: str) -> str:
    if lang not in ("en", "zh"):
        raise ValueError(f"Unsupported language {lang!r}; expected 'en' or 'zh'")
    return lang


def stage_label(stage_key: str, lang: str = "en") -> str:
    """Return EN or ZH display label for one of the 7 stage keys or 'project'."""
    _validate_lang(lang)
    if stage_key == PROJECT_LEVEL_STAGE:
        return PROJECT_LEVEL_LABEL[lang]
    if stage_key not in STAGE_LABELS:
        raise KeyError(f"Unknown stage key: {stage_key!r}")
    return STAGE_LABELS[stage_key][lang]


def normalize_project_stage(stage: Any) -> str:
    """Map missing/non-7-stage values onto 'project' (project-level group)."""
    if isinstance(stage, str) and stage in STAGE_KEY_SET:
        return stage
    return PROJECT_LEVEL_STAGE


def type_label(doc_type: str, lang: str = "en") -> str:
    """Return EN or ZH display label for a known public content type."""
    _validate_lang(lang)
    if doc_type not in TYPE_LABELS:
        raise KeyError(f"Unknown content type: {doc_type!r}")
    return TYPE_LABELS[doc_type][lang]


def classify_block(meta: Mapping[str, Any]) -> str | None:
    """Classify a page into one of the 3 public blocks strictly by 'type'."""
    doc_type = meta.get("type")
    if doc_type in PROJECT_ARTIFACT_TYPES:
        return BLOCK_PROJECT_ARTIFACTS
    if doc_type in LEARN_TYPES:
        return BLOCK_LEARN
    if doc_type in REUSE_TYPES:
        return BLOCK_REUSE
    return None


def is_published(meta: Mapping[str, Any] | None) -> bool:
    """Return True if front matter passes the publishing gate (not a draft/pending item).

    Draft conditions (any holds => returns False):
      - ``draft`` is truthy (e.g. YAML bool ``True``, ``1``, or string ``"true"``/``"yes"``/``"1"``)
      - ``status`` is a string matching ``open`` or one of
        ``draft``, ``pending``, ``wip``, ``unpublished``, ``review`` (exact token match)
      - ``tags`` contains any token in ``draft``, ``pending``, ``wip``, ``unpublished``, ``review``
        (exact token match; supports list/tuple/set or single string)
    """
    if not meta:
        return True

    draft_val = meta.get("draft")
    if isinstance(draft_val, bool):
        if draft_val:
            return False
    elif isinstance(draft_val, str):
        if draft_val.strip().lower() in {"true", "yes", "1"}:
            return False
    elif bool(draft_val):
        return False

    status_val = meta.get("status")
    if isinstance(status_val, str) and status_val.strip().lower() in DRAFT_STATUSES:
        return False

    tags_val = meta.get("tags")
    if isinstance(tags_val, str):
        if tags_val.strip().lower() in DRAFT_TOKENS:
            return False
    elif isinstance(tags_val, (list, tuple, set, frozenset)):
        for tag in tags_val:
            if isinstance(tag, str) and tag.strip().lower() in DRAFT_TOKENS:
                return False

    return True


def sort_key_n01(meta: Mapping[str, Any]) -> tuple[int, int, str]:
    """Return N-01 sort key: valid ``date`` descending, same-day ``id`` ascending, missing date last."""
    parsed_date = normalize_date(meta.get("date"))
    doc_id = str(meta.get("id") or "")
    if parsed_date is not None:
        return (0, -parsed_date.toordinal(), doc_id)
    return (1, 0, doc_id)


def is_delivered_outcome(meta: Mapping[str, Any]) -> bool:
    """Return True for confirmed non-system deliverables with terminal status (done/closed/resolved)."""
    return meta.get("type") != "system" and meta.get("status") in {"done", "closed", "resolved"}


def sort_n01(items: Iterable[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    """Return a new list of items sorted according to N-01."""
    return sorted(items, key=sort_key_n01)


def filter_project_artifacts(
    items: Iterable[Mapping[str, Any]], project_id: str
) -> list[Mapping[str, Any]]:
    """Return published project artifacts belonging to ``project_id`` (including project-level)."""
    matched = [
        item
        for item in items
        if is_published(item)
        and item.get("type") in PROJECT_ARTIFACT_TYPES
        and item.get("project") == project_id
    ]
    return sort_n01(matched)


def count_project_artifacts(items: Iterable[Mapping[str, Any]], project_id: str) -> int:
    """Count confirmed project artifacts for ``project_id`` (including project-level)."""
    return len(filter_project_artifacts(items, project_id))


def group_project_artifacts_by_stage(
    items: Iterable[Mapping[str, Any]],
    project_id: str,
    current_stage: str,
) -> tuple[list[tuple[str, list[Mapping[str, Any]]]], list[Mapping[str, Any]]]:
    """Group a project's confirmed artifacts: current stage first, remaining 01..07, then project-level."""
    if current_stage not in STAGE_KEY_SET:
        raise ValueError(f"Invalid current_stage: {current_stage!r}")

    artifacts = filter_project_artifacts(items, project_id)
    by_stage: dict[str, list[Mapping[str, Any]]] = {key: [] for key in STAGE_KEYS}
    project_level: list[Mapping[str, Any]] = []

    for item in artifacts:
        stage = normalize_project_stage(item.get("stage"))
        if stage == PROJECT_LEVEL_STAGE:
            project_level.append(item)
        else:
            by_stage[stage].append(item)

    ordered_stages = [current_stage] + [k for k in STAGE_KEYS if k != current_stage]
    stage_groups = [(stage_key, by_stage[stage_key]) for stage_key in ordered_stages]
    return stage_groups, project_level


def _parse_window(start: dt.date | str, end: dt.date | str) -> tuple[dt.date, dt.date]:
    start_date = normalize_date(start)
    end_date = normalize_date(end)
    if start_date is None or end_date is None:
        raise ValueError(f"Invalid window dates: start={start!r}, end={end!r}")
    if start_date > end_date:
        raise ValueError(
            f"Window start {start_date.isoformat()} must be <= end {end_date.isoformat()}"
        )
    return start_date, end_date


def _item_id(meta: Mapping[str, Any]) -> str:
    raw = meta.get("id")
    return raw.strip() if isinstance(raw, str) else ""


def _sort_published_window_items(
    items: Iterable[Mapping[str, Any]],
) -> list[Mapping[str, Any]]:
    def _key(meta: Mapping[str, Any]) -> tuple[int, str]:
        pub = normalize_date(meta.get("published"))
        ordinal = pub.toordinal() if pub is not None else 0
        return (-ordinal, str(meta.get("id") or ""))

    return sorted(items, key=_key)


def compute_published_in_window(
    items: Iterable[Mapping[str, Any]],
    start: dt.date | str,
    end: dt.date | str,
) -> PublishedWindowResult:
    """Compute evidence #1: published items in [start, end] inclusive across all 3 blocks + deduped total."""
    start_date, end_date = _parse_window(start, end)

    by_block_items: dict[str, list[Mapping[str, Any]]] = {
        BLOCK_PROJECT_ARTIFACTS: [],
        BLOCK_LEARN: [],
        BLOCK_REUSE: [],
    }
    by_block_seen_ids: dict[str, set[str]] = {
        BLOCK_PROJECT_ARTIFACTS: set(),
        BLOCK_LEARN: set(),
        BLOCK_REUSE: set(),
    }
    total_items: list[Mapping[str, Any]] = []
    total_seen_ids: set[str] = set()
    missing_published_items: list[Mapping[str, Any]] = []
    missing_seen_ids: set[str] = set()

    for item in items:
        if not is_published(item):
            continue
        block = classify_block(item)
        if block is None:
            continue

        doc_id = _item_id(item)
        pub_date = normalize_date(item.get("published"))
        if pub_date is None:
            if doc_id:
                if doc_id in missing_seen_ids:
                    continue
                missing_seen_ids.add(doc_id)
            missing_published_items.append(item)
            continue

        if start_date <= pub_date <= end_date:
            if not doc_id or doc_id not in by_block_seen_ids[block]:
                if doc_id:
                    by_block_seen_ids[block].add(doc_id)
                by_block_items[block].append(item)
            if not doc_id or doc_id not in total_seen_ids:
                if doc_id:
                    total_seen_ids.add(doc_id)
                total_items.append(item)

    sorted_by_block = {
        block: _sort_published_window_items(entries)
        for block, entries in by_block_items.items()
    }
    sorted_total = _sort_published_window_items(total_items)
    sorted_missing = sort_n01(missing_published_items)

    return PublishedWindowResult(
        start=start_date,
        end=end_date,
        total_count=len(sorted_total),
        total_items=sorted_total,
        by_block_counts={block: len(entries) for block, entries in sorted_by_block.items()},
        by_block_items=sorted_by_block,
        missing_published_items=sorted_missing,
    )


def _extract_configured_project_ids(
    configured_projects: Iterable[str | Mapping[str, Any]],
) -> set[str]:
    project_ids: set[str] = set()
    for entry in configured_projects:
        if isinstance(entry, str):
            pid = entry.strip()
            if pid:
                project_ids.add(pid)
        elif isinstance(entry, Mapping):
            raw_id = entry.get("id")
            if isinstance(raw_id, str) and raw_id.strip():
                project_ids.add(raw_id.strip())
    return project_ids


def _extract_uses(meta: Mapping[str, Any]) -> list[str]:
    uses_val = meta.get("uses")
    if isinstance(uses_val, str):
        stripped = uses_val.strip()
        return [stripped] if stripped else []
    if isinstance(uses_val, (list, tuple, set, frozenset)):
        out: list[str] = []
        for entry in uses_val:
            if isinstance(entry, str) and entry.strip():
                out.append(entry.strip())
        return out
    return []


def compute_asset_project_associations(
    items: Iterable[Mapping[str, Any]],
    configured_projects: Iterable[str | Mapping[str, Any]],
) -> dict[str, dict[str, Any]]:
    """Map every published reusable asset id to its associated configured projects and referencing artifacts."""
    items_list = list(items)
    valid_projects = _extract_configured_project_ids(configured_projects)

    assets: dict[str, Mapping[str, Any]] = {}
    for item in items_list:
        if not is_published(item):
            continue
        if item.get("type") not in REUSE_TYPES:
            continue
        asset_id = _item_id(item)
        if asset_id and asset_id not in assets:
            assets[asset_id] = item

    refs_by_asset: dict[str, list[Mapping[str, Any]]] = {aid: [] for aid in assets}
    projects_by_asset: dict[str, set[str]] = {aid: set() for aid in assets}

    for item in items_list:
        if not is_published(item):
            continue
        if item.get("type") not in PROJECT_ARTIFACT_TYPES:
            continue
        project_id = item.get("project")
        if not isinstance(project_id, str) or project_id not in valid_projects:
            continue
        for used_id in _extract_uses(item):
            if used_id in assets:
                refs_by_asset[used_id].append(item)
                projects_by_asset[used_id].add(project_id)

    associations: dict[str, dict[str, Any]] = {}
    for asset_id, asset_item in assets.items():
        proj_list = sorted(projects_by_asset[asset_id])
        refs_sorted = sort_n01(refs_by_asset[asset_id])
        associations[asset_id] = {
            "item": asset_item,
            "projects": proj_list,
            "project_count": len(proj_list),
            "referencing_items": refs_sorted,
        }
    return associations


def compute_reused_assets(
    items: Iterable[Mapping[str, Any]],
    configured_projects: Iterable[str | Mapping[str, Any]],
    *,
    min_projects: int = 2,
) -> ReusedAssetsResult:
    """Compute evidence #2: published SOP/Skill assets reused by >= min_projects configured projects (all time)."""
    if min_projects < 1:
        raise ValueError(f"min_projects must be >= 1, got {min_projects}")

    associations = compute_asset_project_associations(items, configured_projects)
    reused_entries: list[ReusedAssetEntry] = []

    for asset_id, info in associations.items():
        asset_item = info["item"]
        asset_type = asset_item.get("type")
        if asset_type not in REUSE_METRIC_TYPES:
            continue
        if info["project_count"] >= min_projects:
            reused_entries.append(
                ReusedAssetEntry(
                    id=asset_id,
                    type=str(asset_type),
                    item=asset_item,
                    projects=info["projects"],
                    project_count=info["project_count"],
                    referencing_items=info["referencing_items"],
                )
            )

    reused_entries.sort(key=lambda entry: (-entry.project_count, entry.id))
    return ReusedAssetsResult(
        count=len(reused_entries),
        min_projects=min_projects,
        items=reused_entries,
    )


def _calc_median(entries: list[LeadTimeEntry]) -> float | None:
    if not entries:
        return None
    day_values = sorted(entry.days for entry in entries)
    mid = len(day_values) // 2
    if len(day_values) % 2 == 1:
        return float(day_values[mid])
    return (day_values[mid - 1] + day_values[mid]) / 2.0


def compute_lead_time_median(
    items: Iterable[Mapping[str, Any]],
    start: dt.date | str,
    end: dt.date | str,
) -> LeadTimeResult:
    """Compute evidence #3: median (published - received).days for project artifacts published in [start, end]."""
    start_date, end_date = _parse_window(start, end)

    included: list[LeadTimeEntry] = []
    excluded: list[ExcludedLeadTimeEntry] = []

    for item in items:
        if not is_published(item):
            continue
        if item.get("type") not in PROJECT_ARTIFACT_TYPES:
            continue

        doc_id = _item_id(item)
        pub_date = normalize_date(item.get("published"))
        rec_date = normalize_date(item.get("received"))

        if pub_date is None:
            reason = "missing_both" if rec_date is None else "missing_published"
            excluded.append(ExcludedLeadTimeEntry(id=doc_id, reason=reason, item=item))
            continue

        if start_date <= pub_date <= end_date:
            if rec_date is None:
                excluded.append(
                    ExcludedLeadTimeEntry(id=doc_id, reason="missing_received", item=item)
                )
            else:
                days = (pub_date - rec_date).days
                included.append(
                    LeadTimeEntry(
                        id=doc_id,
                        received=rec_date,
                        published=pub_date,
                        days=days,
                        item=item,
                    )
                )

    included.sort(key=lambda entry: (-entry.published.toordinal(), entry.id))
    excluded.sort(key=lambda entry: sort_key_n01(entry.item))

    median_days = _calc_median(included)
    delivered = [entry for entry in included if is_delivered_outcome(entry.item)]
    delivered_median_days = _calc_median(delivered)

    return LeadTimeResult(
        start=start_date,
        end=end_date,
        median_days=median_days,
        included_count=len(included),
        included_items=included,
        excluded_count=len(excluded),
        excluded_items=excluded,
        delivered_median_days=delivered_median_days,
        delivered_count=len(delivered),
        delivered_items=delivered,
    )


def compute_project_stages(
    items: Iterable[Mapping[str, Any]],
    projects: Iterable[Mapping[str, Any]],
) -> list[ProjectStageSummary]:
    """Compute evidence #4: each configured project's current stage and confirmed artifact count."""
    items_list = list(items)
    indexed_projects = list(enumerate(projects))
    indexed_projects.sort(
        key=lambda pair: (
            0 if pair[1].get("order") is not None else 1,
            pair[1].get("order") if pair[1].get("order") is not None else pair[0],
            pair[0],
        )
    )

    summaries: list[ProjectStageSummary] = []
    for _idx, proj in indexed_projects:
        pid = str(proj.get("id") or "").strip()
        if not pid:
            raise ValueError(f"Configured project missing non-empty 'id': {proj!r}")
        current_stage = str(proj.get("current_stage") or "").strip()
        if current_stage not in STAGE_KEY_SET:
            raise ValueError(
                f"Configured project {pid!r} has invalid current_stage: {current_stage!r}"
            )
        artifacts = filter_project_artifacts(items_list, pid)
        summaries.append(
            ProjectStageSummary(
                project_id=pid,
                name_en=str(proj.get("name_en") or pid),
                name_zh=str(proj.get("name_zh") or pid),
                current_stage=current_stage,
                stage_label_en=stage_label(current_stage, "en"),
                stage_label_zh=stage_label(current_stage, "zh"),
                artifact_count=len(artifacts),
                artifacts=artifacts,
            )
        )

    return summaries
