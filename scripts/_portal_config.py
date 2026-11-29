"""Loader and strict validator for repository-level portal YAML configs.

Loads and validates the four single-source configuration files under ``data/``:
  - ``projects.yaml``
  - ``topics.yaml``
  - ``scenarios.yaml``
  - ``evidence.yaml``

Any missing file, malformed YAML, empty list, duplicate/invalid ID, illegal
``current_stage`` (never falls back to ``07-maintenance``), invalid
``defaults.weekly_report_project``, or invalid/inverted evidence date window
raises :class:`PortalConfigError` (or exits non-zero when run via
:func:`load_all_or_exit` / CLI ``main``).
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Any

import yaml

from _frontmatter import REPO_ROOT, normalize_date
from _portal_model import STAGE_KEYS, STAGE_KEY_SET

DEFAULT_DATA_DIR = REPO_ROOT / "data"
PROJECTS_FILE = "projects.yaml"
TOPICS_FILE = "topics.yaml"
SCENARIOS_FILE = "scenarios.yaml"
EVIDENCE_FILE = "evidence.yaml"

KEBAB_ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


class PortalConfigError(ValueError):
    """Raised when one or more portal configuration files fail validation."""

    def __init__(self, errors: list[str] | tuple[str, ...] | str) -> None:
        if isinstance(errors, str):
            error_tuple = (errors,)
        else:
            error_tuple = tuple(errors)
        self.errors: tuple[str, ...] = error_tuple
        summary = "\n".join(f"- {err}" for err in error_tuple)
        super().__init__(summary)


ConfigError = PortalConfigError


class _DataclassMapping(Mapping[str, Any]):
    """Read-only Mapping view over a dataclass instance's fields."""

    def __getitem__(self, key: str) -> Any:
        for f in fields(self):  # type: ignore[arg-type]
            if f.name == key:
                return getattr(self, key)
        raise KeyError(key)

    def __iter__(self) -> Iterator[str]:
        return (f.name for f in fields(self))  # type: ignore[arg-type]

    def __len__(self) -> int:
        return len(fields(self))  # type: ignore[arg-type]


def _pick_lang_label(name_en: str, name_zh: str, lang: str) -> str:
    if lang == "en":
        return name_en
    if lang == "zh":
        return name_zh
    raise ValueError(f"Unsupported language {lang!r}; expected 'en' or 'zh'")


@dataclass(frozen=True)
class ProjectConfig(_DataclassMapping):
    """Configuration entry for a single tracked project."""

    id: str
    name_en: str
    name_zh: str
    current_stage: str
    order: int

    def label(self, lang: str = "en") -> str:
        return _pick_lang_label(self.name_en, self.name_zh, lang)


@dataclass(frozen=True)
class ProjectDefaults(_DataclassMapping):
    """Repository-wide project defaults from ``projects.yaml``."""

    weekly_report_project: str


@dataclass(frozen=True)
class ProjectsConfig(_DataclassMapping):
    """Validated contents of ``projects.yaml``."""

    projects: tuple[ProjectConfig, ...]
    defaults: ProjectDefaults

    @property
    def project_ids(self) -> tuple[str, ...]:
        return tuple(p.id for p in self.projects)

    @property
    def by_id(self) -> dict[str, ProjectConfig]:
        return {p.id: p for p in self.projects}

    @property
    def weekly_report_project(self) -> str:
        return self.defaults.weekly_report_project


@dataclass(frozen=True)
class TopicConfig(_DataclassMapping):
    """Configuration entry for a learning & knowledge topic."""

    id: str
    name_en: str
    name_zh: str

    def label(self, lang: str = "en") -> str:
        return _pick_lang_label(self.name_en, self.name_zh, lang)


@dataclass(frozen=True)
class ScenarioConfig(_DataclassMapping):
    """Configuration entry for a scenario entry-point."""

    id: str
    name_en: str
    name_zh: str
    sop: tuple[str, ...]
    skills: tuple[str, ...]
    prompts: tuple[str, ...]
    examples: tuple[str, ...]
    steps_en: tuple[str, ...] = ()
    steps_zh: tuple[str, ...] = ()

    def label(self, lang: str = "en") -> str:
        return _pick_lang_label(self.name_en, self.name_zh, lang)

    def steps(self, lang: str = "en") -> tuple[str, ...]:
        if lang == "en":
            return self.steps_en
        if lang == "zh":
            return self.steps_zh
        raise ValueError(f"Unsupported language {lang!r}; expected 'en' or 'zh'")


@dataclass(frozen=True)
class EvidenceWindow(_DataclassMapping):
    """Inclusive date window from ``evidence.yaml``."""

    start: dt.date
    end: dt.date

    @property
    def start_iso(self) -> str:
        return self.start.isoformat()

    @property
    def end_iso(self) -> str:
        return self.end.isoformat()


@dataclass(frozen=True)
class PortalConfig(_DataclassMapping):
    """Combined validated portal configuration across all four YAML files."""

    projects: tuple[ProjectConfig, ...]
    defaults: ProjectDefaults
    topics: tuple[TopicConfig, ...]
    scenarios: tuple[ScenarioConfig, ...]
    evidence_window: EvidenceWindow

    @property
    def project_ids(self) -> tuple[str, ...]:
        return tuple(p.id for p in self.projects)

    @property
    def projects_by_id(self) -> dict[str, ProjectConfig]:
        return {p.id: p for p in self.projects}

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return tuple(t.id for t in self.topics)

    @property
    def topics_by_id(self) -> dict[str, TopicConfig]:
        return {t.id: t for t in self.topics}

    @property
    def scenario_ids(self) -> tuple[str, ...]:
        return tuple(s.id for s in self.scenarios)

    @property
    def scenarios_by_id(self) -> dict[str, ScenarioConfig]:
        return {s.id: s for s in self.scenarios}

    @property
    def weekly_report_project(self) -> str:
        return self.defaults.weekly_report_project

    @property
    def window(self) -> EvidenceWindow:
        return self.evidence_window


def _read_yaml_mapping(path: Path) -> tuple[dict[str, Any] | None, list[str]]:
    if not path.exists():
        return None, [f"{path}: missing required configuration file"]
    if not path.is_file():
        return None, [f"{path}: expected a regular file"]

    try:
        raw_text = path.read_text(encoding="utf-8")
    except OSError as exc:
        return None, [f"{path}: failed to read file: {exc}"]

    try:
        parsed = yaml.safe_load(raw_text)
    except (yaml.YAMLError, ValueError) as exc:
        return None, [f"{path}: invalid YAML ({exc})"]

    if not isinstance(parsed, dict):
        return None, [f"{path}: top-level YAML value must be a mapping"]

    return parsed, []


def _require_non_empty_str(
    mapping: Mapping[str, Any], key: str, ctx: str, errors: list[str]
) -> str | None:
    value = mapping.get(key)
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{ctx}: missing or empty string for '{key}'")
        return None
    return value.strip()


def _require_kebab_id(
    mapping: Mapping[str, Any],
    ctx: str,
    seen_ids: set[str],
    errors: list[str],
) -> str | None:
    raw = mapping.get("id")
    if not isinstance(raw, str) or not raw.strip():
        errors.append(f"{ctx}: missing or empty 'id'")
        return None
    val = raw.strip()
    if raw != val or not KEBAB_ID_RE.match(val):
        errors.append(
            f"{ctx}: invalid id {raw!r}; must be lowercase kebab-case matching {KEBAB_ID_RE.pattern}"
        )
        return None
    if val in seen_ids:
        errors.append(f"{ctx}: duplicate id {val!r}")
        return None
    seen_ids.add(val)
    return val


def _require_int_not_bool(
    mapping: Mapping[str, Any], key: str, ctx: str, errors: list[str]
) -> int | None:
    value = mapping.get(key)
    if isinstance(value, bool) or not isinstance(value, int):
        errors.append(f"{ctx}: '{key}' must be an integer, got {value!r}")
        return None
    return value


def _require_str_list(
    mapping: Mapping[str, Any], key: str, ctx: str, errors: list[str]
) -> tuple[str, ...]:
    if key not in mapping:
        errors.append(f"{ctx}: missing required list '{key}'")
        return ()
    raw = mapping[key]
    if not isinstance(raw, list):
        errors.append(f"{ctx}: '{key}' must be a list of strings, got {type(raw).__name__}")
        return ()
    result: list[str] = []
    for idx, entry in enumerate(raw):
        if not isinstance(entry, str) or not entry.strip():
            errors.append(f"{ctx}: '{key}[{idx}]' must be a non-empty string, got {entry!r}")
            continue
        result.append(entry.strip())
    return tuple(result)


def _optional_str_list(
    mapping: Mapping[str, Any], key: str, ctx: str, errors: list[str]
) -> tuple[str, ...]:
    if key not in mapping or mapping[key] is None:
        return ()
    return _require_str_list(mapping, key, ctx, errors)


def _validate_projects_doc(path: Path) -> tuple[ProjectsConfig | None, list[str]]:
    doc, errors = _read_yaml_mapping(path)
    if doc is None:
        return None, errors

    raw_projects = doc.get("projects")
    if not isinstance(raw_projects, list) or len(raw_projects) == 0:
        errors.append(f"{path}: 'projects' must be a non-empty list")
        return None, errors

    seen_ids: set[str] = set()
    parsed_entries: list[tuple[int, int, ProjectConfig]] = []
    allowed_stages_display = ", ".join(STAGE_KEYS)

    for idx, entry in enumerate(raw_projects):
        ctx = f"{path}: projects[{idx}]"
        if not isinstance(entry, dict):
            errors.append(f"{ctx}: entry must be a mapping")
            continue

        pid = _require_kebab_id(entry, ctx, seen_ids, errors)
        name_en = _require_non_empty_str(entry, "name_en", ctx, errors)
        name_zh = _require_non_empty_str(entry, "name_zh", ctx, errors)
        order = _require_int_not_bool(entry, "order", ctx, errors)

        raw_stage = entry.get("current_stage")
        stage: str | None = None
        if not isinstance(raw_stage, str) or not raw_stage.strip():
            errors.append(
                f"{ctx}: missing or empty 'current_stage'; allowed stages: [{allowed_stages_display}]"
            )
        else:
            candidate = raw_stage.strip()
            if candidate not in STAGE_KEY_SET:
                errors.append(
                    f"{ctx}: invalid current_stage {raw_stage!r}; "
                    f"no fallback allowed — must be one of [{allowed_stages_display}]"
                )
            else:
                stage = candidate

        if pid is not None and name_en is not None and name_zh is not None and stage is not None and order is not None:
            parsed_entries.append(
                (
                    order,
                    idx,
                    ProjectConfig(
                        id=pid,
                        name_en=name_en,
                        name_zh=name_zh,
                        current_stage=stage,
                        order=order,
                    ),
                )
            )

    raw_defaults = doc.get("defaults")
    default_project: str | None = None
    if not isinstance(raw_defaults, dict):
        errors.append(f"{path}: missing or invalid 'defaults' mapping")
    else:
        default_project = _require_non_empty_str(
            raw_defaults, "weekly_report_project", f"{path}: defaults", errors
        )
        if default_project is not None and default_project not in seen_ids:
            errors.append(
                f"{path}: defaults.weekly_report_project {default_project!r} "
                f"must match one of configured project ids {sorted(seen_ids)}"
            )

    if errors or default_project is None:
        return None, errors

    parsed_entries.sort(key=lambda pair: (pair[0], pair[1]))
    projects = tuple(item[2] for item in parsed_entries)
    return ProjectsConfig(projects=projects, defaults=ProjectDefaults(default_project)), []


def _validate_topics_doc(path: Path) -> tuple[tuple[TopicConfig, ...], list[str]]:
    doc, errors = _read_yaml_mapping(path)
    if doc is None:
        return (), errors

    raw_topics = doc.get("topics")
    if not isinstance(raw_topics, list) or len(raw_topics) == 0:
        errors.append(f"{path}: 'topics' must be a non-empty list")
        return (), errors

    seen_ids: set[str] = set()
    topics: list[TopicConfig] = []

    for idx, entry in enumerate(raw_topics):
        ctx = f"{path}: topics[{idx}]"
        if not isinstance(entry, dict):
            errors.append(f"{ctx}: entry must be a mapping")
            continue

        tid = _require_kebab_id(entry, ctx, seen_ids, errors)
        name_en = _require_non_empty_str(entry, "name_en", ctx, errors)
        name_zh = _require_non_empty_str(entry, "name_zh", ctx, errors)
        if tid is not None and name_en is not None and name_zh is not None:
            topics.append(TopicConfig(id=tid, name_en=name_en, name_zh=name_zh))

    if errors:
        return (), errors
    return tuple(topics), []


def _validate_scenarios_doc(path: Path) -> tuple[tuple[ScenarioConfig, ...], list[str]]:
    doc, errors = _read_yaml_mapping(path)
    if doc is None:
        return (), errors

    raw_scenarios = doc.get("scenarios")
    if not isinstance(raw_scenarios, list) or len(raw_scenarios) == 0:
        errors.append(f"{path}: 'scenarios' must be a non-empty list")
        return (), errors

    seen_ids: set[str] = set()
    scenarios: list[ScenarioConfig] = []

    for idx, entry in enumerate(raw_scenarios):
        ctx = f"{path}: scenarios[{idx}]"
        if not isinstance(entry, dict):
            errors.append(f"{ctx}: entry must be a mapping")
            continue

        sid = _require_kebab_id(entry, ctx, seen_ids, errors)
        name_en = _require_non_empty_str(entry, "name_en", ctx, errors)
        name_zh = _require_non_empty_str(entry, "name_zh", ctx, errors)
        sop = _require_str_list(entry, "sop", ctx, errors)
        skills = _require_str_list(entry, "skills", ctx, errors)
        prompts = _require_str_list(entry, "prompts", ctx, errors)
        examples = _require_str_list(entry, "examples", ctx, errors)
        steps_en = _optional_str_list(entry, "steps_en", ctx, errors)
        steps_zh = _optional_str_list(entry, "steps_zh", ctx, errors)

        if sid is not None and name_en is not None and name_zh is not None:
            scenarios.append(
                ScenarioConfig(
                    id=sid,
                    name_en=name_en,
                    name_zh=name_zh,
                    sop=sop,
                    skills=skills,
                    prompts=prompts,
                    examples=examples,
                    steps_en=steps_en,
                    steps_zh=steps_zh,
                )
            )

    if errors:
        return (), errors
    return tuple(scenarios), []


def _validate_evidence_doc(path: Path) -> tuple[EvidenceWindow | None, list[str]]:
    doc, errors = _read_yaml_mapping(path)
    if doc is None:
        return None, errors

    raw_window = doc.get("window")
    if not isinstance(raw_window, dict):
        errors.append(f"{path}: missing or invalid 'window' mapping")
        return None, errors

    raw_start = raw_window.get("start")
    raw_end = raw_window.get("end")
    start_date = normalize_date(raw_start)
    end_date = normalize_date(raw_end)

    if start_date is None:
        errors.append(
            f"{path}: invalid window.start {raw_start!r}; expected YYYY-MM-DD date"
        )
    if end_date is None:
        errors.append(
            f"{path}: invalid window.end {raw_end!r}; expected YYYY-MM-DD date"
        )
    if start_date is not None and end_date is not None and start_date > end_date:
        errors.append(
            f"{path}: window.start ({start_date.isoformat()}) must be <= window.end ({end_date.isoformat()})"
        )

    if errors or start_date is None or end_date is None:
        return None, errors
    return EvidenceWindow(start=start_date, end=end_date), []


def load_projects(path: Path | str | None = None) -> ProjectsConfig:
    """Load and validate ``projects.yaml``."""
    target = Path(path) if path is not None else DEFAULT_DATA_DIR / PROJECTS_FILE
    result, errors = _validate_projects_doc(target)
    if errors or result is None:
        raise PortalConfigError(errors)
    return result


def load_topics(path: Path | str | None = None) -> tuple[TopicConfig, ...]:
    """Load and validate ``topics.yaml``."""
    target = Path(path) if path is not None else DEFAULT_DATA_DIR / TOPICS_FILE
    result, errors = _validate_topics_doc(target)
    if errors:
        raise PortalConfigError(errors)
    return result


def load_scenarios(path: Path | str | None = None) -> tuple[ScenarioConfig, ...]:
    """Load and validate ``scenarios.yaml``."""
    target = Path(path) if path is not None else DEFAULT_DATA_DIR / SCENARIOS_FILE
    result, errors = _validate_scenarios_doc(target)
    if errors:
        raise PortalConfigError(errors)
    return result


def load_evidence(path: Path | str | None = None) -> EvidenceWindow:
    """Load and validate ``evidence.yaml``."""
    target = Path(path) if path is not None else DEFAULT_DATA_DIR / EVIDENCE_FILE
    result, errors = _validate_evidence_doc(target)
    if errors or result is None:
        raise PortalConfigError(errors)
    return result


def load_all(data_dir: Path | str | None = None) -> PortalConfig:
    """Load and strictly validate all four portal config files under ``data_dir``."""
    base = Path(data_dir) if data_dir is not None else DEFAULT_DATA_DIR

    projects_cfg, proj_errors = _validate_projects_doc(base / PROJECTS_FILE)
    topics_cfg, topic_errors = _validate_topics_doc(base / TOPICS_FILE)
    scenarios_cfg, scen_errors = _validate_scenarios_doc(base / SCENARIOS_FILE)
    evidence_cfg, evid_errors = _validate_evidence_doc(base / EVIDENCE_FILE)

    all_errors = [*proj_errors, *topic_errors, *scen_errors, *evid_errors]
    if all_errors or projects_cfg is None or evidence_cfg is None:
        raise PortalConfigError(all_errors)

    return PortalConfig(
        projects=projects_cfg.projects,
        defaults=projects_cfg.defaults,
        topics=topics_cfg,
        scenarios=scenarios_cfg,
        evidence_window=evidence_cfg,
    )


def load_all_or_exit(data_dir: Path | str | None = None) -> PortalConfig:
    """Load all portal configs or print validation errors to stderr and exit 1."""
    try:
        return load_all(data_dir)
    except PortalConfigError as exc:
        print(f"ERROR: Portal configuration validation failed:\n{exc}", file=sys.stderr)
        sys.exit(1)


def main(argv: list[str] | None = None) -> int:
    """CLI entry point to validate all portal configuration files."""
    parser = argparse.ArgumentParser(
        description="Load and strictly validate data/*.yaml portal configuration files."
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=DEFAULT_DATA_DIR,
        help=f"Directory containing projects/topics/scenarios/evidence YAML files (default: {DEFAULT_DATA_DIR})",
    )
    args = parser.parse_args(argv)

    try:
        cfg = load_all(args.data)
    except PortalConfigError as exc:
        print(f"ERROR: Portal configuration validation failed:\n{exc}", file=sys.stderr)
        return 1

    print(
        f"Portal config OK ({args.data}): "
        f"projects={len(cfg.projects)}, topics={len(cfg.topics)}, "
        f"scenarios={len(cfg.scenarios)}, "
        f"window={cfg.evidence_window.start_iso}..{cfg.evidence_window.end_iso}, "
        f"weekly_report_project={cfg.weekly_report_project}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
