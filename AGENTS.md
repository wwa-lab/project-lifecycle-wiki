# AGENTS.md — Production-Support & Project LLM Wiki (`prod-kb`)

This file is the **single source of truth** for all coding agents (GitHub Copilot, OpenCode, etc.) working in this repository.

## 1. Purpose & Data Policy (CRITICAL)

- **FAKE DATA ONLY (M0 POC):** Every system, person, team, ticket, hostname, email address, account ID, and company name in this repository is strictly fictional (`Example Corp`, `example.com`, `*.internal.example`, `OPG`/`NBS`/`ACL`, `Alex Example`, `Sam Sample`, `Pat Placeholder`, `INC-DEMO-*`, `ACCT-DEMO-*`).
- **NEVER** commit or introduce real company names, real bank/customer data, real hostnames/IPs, real credentials, tokens, `.env` files, or secrets.
- **Human-in-the-loop production boundary:** Agents **never** execute queries or changes against production systems. For production issues, agents only analyze wiki/code and propose **read-only suggested queries** for a human operator to execute and feed back.
- **Git safety:** Never add a git remote, never `git push`, and never publish unless explicitly approved.

### Intranet intake and deployment boundary

Keep original mail, operator feedback and attachments in a restricted working copy. New files under `inbox/` and `raw/` are Git-ignored. Existing fictional samples remain tracked in source history. Give site consumers access only to the verified `site/` artifact. Keep the checkout, intake store, drafts and build logs private. Set `PRODKB_SITE_URL` to the approved intranet base URL before building.

`bash scripts/build.sh` checks author inputs for credential signatures, network identifiers and copies of private files. The MkDocs post-build hook checks deployment output, including the rebuild during deployment. Run `.venv/bin/python scripts/check_dlp.py --site site` to repeat the artifact check. Human review covers embedded attachments, images and identifying information beyond these deterministic checks.

## 2. Architecture (Karpathy LLM-Wiki 3-Layer Model)

1. **`inbox/`** — Drop zone for incoming `.eml` / `.msg` / `.pdf` emails before ingestion.
2. **`raw/`** — **Immutable** source originals (emails, exported notices). Never edit or delete files in `raw/` after archiving.
3. **`wiki/`** — Agent-maintained, interlinked Markdown knowledge base with strict YAML front matter.
   - **7 SDLC Stages:**
     - `01-estimation` — Estimation / 估算 (placeholder in v1)
     - `02-discovery` — Discovery / Study (placeholder in v1)
     - `03-build` — Build / Design & Code notes (placeholder in v1)
     - `04-testing` — Testing / SIT & UAT (placeholder in v1)
     - `05-deployment` — Deployment / Release & Cutover (placeholder in v1)
     - `06-implementation` — Implementation / 实施 (placeholder in v1)
     - `07-maintenance` — 生产维护 (v1 primary stage: `systems/`, `runbooks/`, `ff/`)
   - **`project/`** — Project tracking (`milestones/`, `tasks/`, `reports/`).
   - **`mi/`** — **Generated** build-time Management Information (`scripts/build_mi.py` writes `mi/index.md` and `mi/index.zh.md`). Do not hand-edit `wiki/mi/`.
   - **Bilingual convention (`mkdocs-static-i18n` suffix mode):**
     - `page.md` is the **English default**; `page.zh.md` is the **Simplified Chinese** translation.
     - Both files must keep the **exact same `id`** in YAML front matter (enforced by `scripts/validate_frontmatter.py`).
     - Untranslated pages (individual runbooks, FF records, tasks, weekly reports) stay as a single `.md` file and fall back to default automatically (`fallback_to_default: true`).
4. **Static Site (`site/` via MkDocs Material):** Built locally with `.venv/bin/mkdocs build --strict`, offline-safe (`theme.font: false`, system font stacks, inline SVG charts, no CDN/external URLs), providing light/dark toggle, EN/ZH language switcher, and browser-local search across English and Chinese.

## 3. Front Matter Schema (Enforced by `scripts/validate_frontmatter.py`)

Every Markdown page under `wiki/` (except generated `wiki/mi/**`) must begin with valid YAML front matter.

### Allowed Enum Values

- **`stage`**: `01-estimation | 02-discovery | 03-build | 04-testing | 05-deployment | 06-implementation | 07-maintenance | project`
- **`type`**: `runbook | ff | system | milestone | task | report | stage-index | hub`
- **`status`**: `open | in-progress | resolved | closed | planned | done | at-risk`
- **`severity`** (production): `P1 | P2 | P3 | P4`
- **`rag_status`** (project): `green | amber | red`
- **`date` / `planned_date` / `actual_date`**: `YYYY-MM-DD` (only `actual_date` may be `null`)

### Required Fields by Page Type

- **Reduced set (`type: hub`)**:
  - `id` (unique string, e.g., `HUB-ROOT`), `title`, `type`, `date`, `status`, `tags` (list), `links` (or `related`, list of valid page IDs). `stage` and `system` are optional on `hub`.
- **Common set (`stage-index`, `system`, `report`, and base for `runbook`/`ff`/`milestone`/`task`)**:
  - `id` (unique string, e.g. `RB-0001`, `FF-2026-0001`, `SYS-OPG`, `MS-01`, `TSK-001`, `RPT-2026-11-27`, `IDX-07-MAINTENANCE`)
  - `title` (string)
  - `stage` (one of the 7 stages or `project`)
  - `type` (enum above)
  - `system` (fictional system code `OPG`, `NBS`, `ACL`, or `n/a`)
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

### Generated Marker Blocks (Never Hand-Edit)

Never hand-edit content inside these auto-generated marker blocks (the build pipeline overwrites them):
- `wiki/index.md` & `wiki/index.zh.md`: `<!-- KPI:BEGIN -->` … `<!-- KPI:END -->` (managed by `scripts/build_mi.py`) and `<!-- BEGIN GENERATED:LATEST_REPORT -->` … `<!-- END GENERATED:LATEST_REPORT -->` (managed by `scripts/sync_nav.py`)
- `wiki/project/index.md` & `wiki/project/index.zh.md`: `<!-- BEGIN GENERATED:LATEST_REPORT -->` … `<!-- END GENERATED:LATEST_REPORT -->` (managed by `scripts/sync_nav.py`)
- `wiki/07-maintenance/index.md` & `wiki/07-maintenance/index.zh.md`: `<!-- BEGIN GENERATED:RUNBOOKS -->` … `<!-- END GENERATED:RUNBOOKS -->` and `<!-- BEGIN GENERATED:FF -->` … `<!-- END GENERATED:FF -->` (managed by `scripts/sync_nav.py`)
- `mkdocs.yml`: `# BEGIN GENERATED:ZH_NAV` … `# END GENERATED:ZH_NAV` and the top-level `nav:` block (managed by `scripts/sync_nav.py`)

### Linking Rules

- Every ID listed in `links` or `related` must correspond to an existing page `id` in `wiki/`.
- Markdown hyperlinks inside `wiki/` must target files inside `wiki/` only (use backticks like `` `raw/example.eml` `` when citing `raw/` files so `mkdocs build --strict` has zero broken-link warnings).

## 4. Standard Agent Workflows

### Ingest (Scenario B — Multi-Format Mail/PDF to Knowledge Base)
1. Drop incoming `.eml`, `.msg`, or `.pdf` files into `inbox/`.
2. Preview or ingest with `scripts/ingest_email.py`:
   - Single file: `.venv/bin/python scripts/ingest_email.py inbox/<file> [--kind auto|ff|query] [--dry-run] [--no-move]`
   - Batch inbox: `.venv/bin/python scripts/ingest_email.py --all [--kind auto]` (skips `.gitkeep` and `inbox/processing/`)
3. The ingester extracts normalized text into `inbox/processing/<original-stem>.txt`, dynamically scans `wiki/07-maintenance/systems/*.md` and related `FF-*` / `RB-*` pages (token Jaccard similarity), computes `recurrence` (suggesting manual updates to older FF pages when root cause matches), and creates a `status: open` + `draft`-tagged entry in `wiki/07-maintenance/ff/FF-YYYY-NNNN.md` or `wiki/07-maintenance/runbooks/RB-NNNN.md`.
4. Originals are moved from `inbox/` to `raw/` without modification. **`raw/` is strictly immutable**: never edit existing files and never overwrite on name clash (the ingester exits non-zero before writing anything if `raw/<filename>` already exists).
5. Run `bash scripts/build.sh` to sync nav (capped at latest 20 Runbooks and 20 FF entries by default via `scripts/sync_nav.py --nav-limit 20`, with full tables on `07-maintenance/index.md` and `index.zh.md`), validate front matter, regenerate MI/reports, and rebuild the site.

### Query & Closed-Loop Runbook (Scenario A: Draft → Closed)
1. Ingest the business query email/PDF (`.venv/bin/python scripts/ingest_email.py inbox/<file> --kind query`) to create a draft `RB-NNNN.md` (`status: open`, tag `draft`) with all 7 required sections and archive the original to `raw/`.
2. Search `wiki/` (systems, runbooks, FF entries) for clues, then refine `Investigation steps` and **read-only** `Suggested queries (read-only, human executes)` explicitly marked for **human execution**. Agents never execute production commands.
3. Once the human operator feeds back sanitized read-only results (saved e.g. in `inbox/processing/<RB-NNNN>-result.txt`), close the draft via:
   `.venv/bin/python scripts/close_runbook.py RB-NNNN --result-file <txt> --resolution "<text>" [--ttr <hours>] [--root-cause "<text>"]`
   This updates `status: closed`, removes the `draft` tag, populates `Result fed back` and `Resolution`, and re-validates front matter.
4. Run `bash scripts/build.sh`.

### Weekly Report (Scenario C)
1. Update front matter (`status`, `actual_date`, `planned_date`, `rag_status`, `risk`) in `wiki/project/milestones/*.md` and `wiki/project/tasks/*.md`.
2. Run `.venv/bin/python scripts/weekly_report.py --week-ending YYYY-MM-DD`.
3. Run `bash scripts/build.sh` and verify `weekly-<date>.md`, `weekly-<date>.email.txt`, and `weekly-<date>.html`.

### Lint & Build Verification
Always run before finishing any change:
```bash
bash scripts/build.sh
```
This executes:
1. `.venv/bin/python scripts/weekly_report.py`
2. `.venv/bin/python scripts/sync_nav.py`
3. `.venv/bin/python scripts/validate_frontmatter.py`
4. `.venv/bin/python scripts/build_mi.py`
5. `.venv/bin/mkdocs build --strict`
