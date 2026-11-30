# AGENTS.md — Project Lifecycle Wiki (`prod-kb`)

This file is the **single source of truth** for all coding agents (GitHub Copilot, OpenCode, etc.) working in this repository.

## 1. Purpose & Data Policy (CRITICAL)

- **FAKE DATA ONLY (M0 POC):** Every system, person, team, ticket, hostname, email address, account ID, and company name in this repository is strictly fictional (`Example Corp`, `example.com`, `*.internal.example`, `OPG`/`NBS`/`ACL`, `Alex Example`, `Sam Sample`, `Pat Placeholder`, `INC-DEMO-*`, `ACCT-DEMO-*`).
- **NEVER** commit or introduce real company names, real bank/customer data, real hostnames/IPs, real credentials, tokens, `.env` files, or secrets.
- **Human-in-the-loop production boundary:** Agents **never** execute queries or changes against production systems. For production issues, agents only analyze wiki/code and propose **read-only suggested queries** for a human operator to execute and feed back.
- **Git safety:** Never add a git remote, never `git push`, and never publish unless explicitly approved.

### Intranet intake and deployment boundary

Keep original mail, operator feedback and attachments in a restricted working copy. New files under `inbox/` and `raw/` are Git-ignored. Existing fictional samples remain tracked in source history. Give site consumers access only to the verified `site/` artifact. Keep the checkout, intake store, drafts and build logs private. Set `PRODKB_SITE_URL` to the approved intranet base URL before building.

`bash scripts/build.sh` checks author inputs for credential signatures, network identifiers and copies of private files. The MkDocs post-build hook checks the `site/` artifact during that build. `bash scripts/publish.sh` (default `--dry-run`) reuses the verified `site/` and, with `--publish`, pushes it to `gh-pages` via git plumbing (temporary index, `commit-tree`, `--force-with-lease`); it does not run `mkdocs gh-deploy`, switch branches, or write the source worktree / `.git/index`. Identical trees are skipped. Run `.venv/bin/python scripts/check_dlp.py --site site` to repeat the artifact check. Human review covers embedded attachments, images and identifying information beyond these deterministic checks.

## 2. Architecture (Karpathy LLM-Wiki 3-Layer Model)

1. **`inbox/`** — Drop zone for incoming `.eml` / `.msg` / `.pdf` emails before ingestion.
2. **`raw/`** — **Immutable** source originals (emails, exported notices). Never edit or delete files in `raw/` after archiving.
3. **`wiki/`** — Agent-maintained, interlinked Markdown knowledge base with strict YAML front matter.
   - **7 SDLC Stages:**
     - `01-estimation` — Estimation / 估算
     - `02-discovery` — Discovery / Study
     - `03-build` — Build / Design & Code notes
     - `04-testing` — Testing / SIT & UAT
     - `05-deployment` — Deployment / Release & Cutover
     - `06-implementation` — Implementation / 实施
     - `07-maintenance` — 生产维护 (shared library: `systems/`, `runbooks/`, `ff/`)
   - **`projects/<id>/`** — Per-project workspaces (`milestones/`, `tasks/`, `reports/`). Cross-project delivery overview lives at `projects/index.md`.
   - **`mi/`** — **Generated** build-time Management Information (`scripts/build_mi.py` writes `mi/index.md` and `mi/index.zh.md`). Do not hand-edit `wiki/mi/`.
   - **Bilingual convention (`mkdocs-static-i18n` suffix mode):**
     - `page.md` is the **English default**; `page.zh.md` is the **Simplified Chinese** translation.
     - Both files must keep the **exact same `id`** in YAML front matter (enforced by `scripts/validate_frontmatter.py`).
     - Untranslated pages (individual runbooks, FF records, tasks, weekly reports) stay as a single `.md` file and fall back to default automatically (`fallback_to_default: true`).
4. **Static Site (`site/` via MkDocs Material):** Built locally with `.venv/bin/mkdocs build --strict`, offline-safe (`theme.font: false`, system font stacks, inline SVG charts, no CDN/external URLs; Material CDN loaders are rewritten to local stubs), providing light/dark toggle, EN/ZH language switcher, and browser-local search across English and Chinese.

## 3. Front Matter Schema (Enforced by `scripts/validate_frontmatter.py`)

Every Markdown page under `wiki/` (except generated `wiki/mi/**`) must begin with valid YAML front matter.

### v1.1 portfolio, shelves and configuration

The first screen lists projects in configured order. The three shelves group project outcomes, learning and knowledge, and reusable assets. Stage indexes aggregate across projects. The maintenance incident label is **FF**.

| Registry | Maintained fields and consumers |
| --- | --- |
| `data/projects.yaml` | Each project has a stable `id`, `name_en`, `name_zh`, `current_stage` and `order`. Maintain current stage here. `defaults.weekly_report_project` selects the default report project and is the intake fallback for an unmatched system. Use `--project` to select another project explicitly. |
| `data/topics.yaml` | Topic IDs and bilingual names used by the learning shelf. |
| `data/scenarios.yaml` | Release, incident and research IDs, bilingual names, ordered `steps_en` and `steps_zh`, and ID lists in `sop`, `skills`, `prompts`, `examples`. Public lists filter out drafts. |
| `data/evidence.yaml` | `window.start` and `window.end` include both endpoints. Count distinct published IDs across the three shelves. Reuse counts SOPs and skills used by at least two configured projects across all time. Cycle time uses project outcomes in the window with both dates; delivered outcomes (excluding `type: system`) are highlighted alongside the documented all-counted reference. For even samples average the two middle values. |

- All three shelves require `id`, `title`, `type`, `date`, `status` and a list of `tags`. Each confirmed project outcome requires a configured `project`. Learning items require a nonempty list of registered `topics`. Optional `scenarios` lists use scenario IDs. Store reusable assets under `wiki/reuse/`. Optional `uses` lists reference canonical reusable asset IDs.
- `received` records intake and `published` records reviewed publication (YYYY-MM-DD). Check the intake timestamp against the original, especially when the extractor falls back to file modification time. Missing dates exclude the entry from the corresponding time-based metric. Never invent a date. Among confirmed project outcomes, closed/resolved/done non-system items are delivered. Other outcomes and all system ledgers count toward the complementary tracking subtotal.
- The public gate excludes `draft: true`, status `open`, and a draft token in status or tags (`draft`, `pending`, `wip`, `unpublished`, `review`). Finish human review of both language versions before local promotion. For FF, reports, learning items and assets use `.venv/bin/python scripts/promote_entry.py <ID> --received YYYY-MM-DD --published YYYY-MM-DD`; add `--project <id>` when routing an outcome and repeat `--uses <asset-id>` to record reviewed asset usage. Existing intake dates can be reused. This validates the library and updates local sources.
- A Chinese sibling can contain just its matching `id`, translated `title` and body. Add localized display labels when needed. Omitted workflow, classification, link, provenance and type-specific fields inherit from the primary file. Explicit `type`, `stage`, `system`, `project`, `date`, `received`, `published` and `uses` must agree with that file. The primary page counts once.

### Allowed Enum Values

- **`stage`**: `01-estimation | 02-discovery | 03-build | 04-testing | 05-deployment | 06-implementation | 07-maintenance | project`
- **`type`**: `runbook | ff | system | milestone | task | report | study | research-note | reference | sop | flow | skill | prompt | stage-index | hub`
- **`status`**: `open | draft | pending | wip | unpublished | review | in-progress | resolved | closed | planned | done | at-risk`
- **`severity`** (production): `P1 | P2 | P3 | P4`
- **`rag_status`** (project): `green | amber | red`
- **`date` / `planned_date` / `actual_date`**: `YYYY-MM-DD` (only `actual_date` may be `null`)

### Required Fields by Page Type

- **Reduced set (`type: hub`)**:
  - `id` (unique string, e.g., `HUB-ROOT`), `title`, `type`, `date`, `status`, `tags` (list), `links` (or `related`, list of valid page IDs). `stage` and `system` are optional on `hub`.
- **Common set (`stage-index`, `system`, `report`, and base for `runbook`/`ff`/`milestone`/`task`)**:
  - `id` (unique string, e.g. `RB-0001`, `FF-2026-0001`, `SYS-OPG`, `MS-01`, `TSK-001`, `RPT-2026-11-27`, `IDX-07-MAINTENANCE`)
  - `title` (string)
  - `stage` (required on stage indexes, optional on outcomes, one of the 7 stages or `project`)
  - `type` (enum above)
  - `system` (registered on a canonical system page, or `n/a`. Required on stage indexes, systems, FF and runbooks)
  - `date` (`YYYY-MM-DD`)
  - `status` (enum above)
  - `tags` (YAML list of strings)
  - `links` or `related` (YAML list of existing page `id` values)
- **Production extra fields (required when `type` is `runbook` or `ff`)**:
  - `severity` (`P1..P4`)
  - `root_cause` (non-empty string)
  - `time_to_resolve` (non-negative number, hours)
  - `recurrence` (integer >= 1)
- **Project extra fields (required when `type` is `milestone` or `task`)**:
  - `owner` (non-empty string)
  - `planned_date` (`YYYY-MM-DD`)
  - `actual_date` (`YYYY-MM-DD` or `null`)
  - `rag_status` (`green | amber | red`)
  - `risk` (string or `null`)

- **Optional ingest provenance fields (any page, primarily `runbook` / `ff`)**:
  - `source_format` (`eml | msg | pdf | manual`)
  - `source_file` (non-empty string, e.g. `"raw/example.msg"`)

- **Optional display fields (any page)**:
  - `nav_title` — short Chinese label (≈ 4–12 characters, e.g. `"OPG 连接池耗尽"`) used by `scripts/sync_nav.py` for the Chinese nav (`languages[zh].nav`) and `wiki/07-maintenance/index.zh.md` tables instead of the long `title`. The ingester writes a draft value from the subject; replace it with a short Chinese label when reviewing a draft.
  - `nav_title_en` — optional short English label (non-empty string, ≤ 40 chars) used by `scripts/sync_nav.py` for the English nav and `wiki/07-maintenance/index.md` tables; when omitted, `sync_nav.py` strips leading `[tags]` and trailing `(IDs)` from `title`.
  - `source_format: manual` marks pages written by hand without an archived original in `raw/`.

### Generated pages and sections

`scripts/build_portal.py` writes both language versions of the portfolio homepage, project cabinets, stage 01–06 indexes, shelf indexes, scenario pages and evidence page. Edit registry data, canonical entries or the generator when these views need to change.

`scripts/sync_nav.py` maintains the English and Chinese navigation in `mkdocs.yml`. On the maintenance index it owns the `SYSTEMS`, `RUNBOOKS` and `FF` marker blocks. On the project overview it owns `LATEST_REPORT`, `MILESTONES` and `TASKS`. Preserve the marker pairs in both languages. `scripts/build_mi.py` owns the MI dashboard. `scripts/build_process_log.py` owns `wiki/process/` (newest-first process-record page plus sanitized scorecard copies under `wiki/process/runs/`). Do not hand-edit those generated files.

### Linking Rules

- Every ID listed in `links` or `related` must correspond to an existing page `id` in `wiki/`.
- Markdown hyperlinks inside `wiki/` must target files inside `wiki/` only (use backticks like `` `raw/example.eml` `` when citing `raw/` files so `mkdocs build --strict` has zero broken-link warnings).

## 4. Standard Agent Workflows

### Ingest (Scenario B — Multi-Format Mail/PDF to Knowledge Base)
1. Drop incoming `.eml`, `.msg`, or `.pdf` files into `inbox/`.
2. Preview or ingest with `scripts/ingest_email.py`:
   - Single file: `.venv/bin/python scripts/ingest_email.py inbox/<file> [--project <configured-id>] [--kind auto|ff|query] [--redact-excerpt] [--dry-run] [--no-move]`
   - Batch inbox: `.venv/bin/python scripts/ingest_email.py --all [--project <configured-id>] [--kind auto]` (skips `.gitkeep` and `inbox/processing/`)
3. The ingester extracts normalized text into `inbox/processing/<original-stem>.txt`, scans canonical system, FF and runbook records across the library (token Jaccard similarity), computes `recurrence` (suggesting manual updates to older FF pages when root cause matches), and creates a `status: open` + `draft`-tagged entry under `wiki/07-maintenance/{ff,runbooks}/` for the default project or `wiki/projects/<project>/{ff,runbooks}/` when `--project` selects another configured project.
4. Originals are moved from `inbox/` to `raw/` without modification. **`raw/` is strictly immutable**: never edit existing files and never overwrite on name clash (the ingester exits non-zero before writing anything if `raw/<filename>` already exists).
5. Run `bash scripts/build.sh` to sync nav (capped at latest 20 Runbooks and 20 FF entries by default via `scripts/sync_nav.py --nav-limit 20`, with full tables on `07-maintenance/index.md` and `index.zh.md`), validate front matter, regenerate MI/reports, and rebuild the site.

### Query & Closed-Loop Runbook (Scenario A: Draft → Closed)
1. Ingest the business query email/PDF (`.venv/bin/python scripts/ingest_email.py inbox/<file> [--project <configured-id>] --kind query`) to create a draft `RB-NNNN.md` (`status: open`, tag `draft`) with all 7 required sections and archive the original to `raw/`.
2. Search `wiki/` (systems, runbooks, FF entries) for clues, then refine `Investigation steps` and **read-only** `Suggested queries (read-only, human executes)` explicitly marked for **human execution**. Agents never execute production commands.
3. Once the human operator feeds back sanitized read-only results (saved e.g. in `inbox/processing/<RB-NNNN>-result.txt`), close the draft via:
   `.venv/bin/python scripts/close_runbook.py RB-NNNN --result-file <txt> --resolution "<text>" [--ttr <hours>] [--root-cause "<text>"] [--received YYYY-MM-DD] [--uses <asset-id>]`
   This locates `RB-NNNN.md` across `wiki/` (including project subtrees), sets `status: closed`, removes draft tokens from `status`/`tags`, updates any existing `.zh.md` sibling metadata, populates `Result fed back` and `Resolution`, and re-validates front matter atomically.
4. Run `bash scripts/build.sh`.

### Weekly Report (Scenario C)
1. Update front matter (`status`, `actual_date`, `planned_date`, `rag_status`, `risk`) in project milestones and tasks (across `wiki/projects/<id>/`).
2. Run `.venv/bin/python scripts/weekly_report.py --project <configured-id> --week-ending YYYY-MM-DD`. Newly generated reports include `received` alongside `date` and `published`.
3. Run `bash scripts/build.sh` and verify the Markdown, email text and HTML files under `wiki/projects/<project>/reports/` with stem `weekly-<project>-<date>`. Regenerating a historical report preserves its existing ID and filename.

### Lint & Build Verification
Always run before finishing any change:
```bash
bash scripts/build.sh
```
The build checks DLP, preserves existing weekly reports, validates metadata, regenerates portal pages, synchronizes navigation, builds MI, runs strict MkDocs with the output-isolation hook, and verifies published HTML and evidence parity with `scripts/dev/verify_build_output.py`. Clean checkouts report absent gitignored `raw/` attachments as `REPORT` diagnostics; run `.venv/bin/python scripts/validate_frontmatter.py --require-raw` on the intake machine to require every `source_file` on disk. To enable the optional local pre-commit check (DLP, staged draft excerpt check, unit tests), run `git config core.hooksPath scripts/hooks`.
