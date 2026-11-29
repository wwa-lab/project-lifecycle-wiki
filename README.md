**English** | [简体中文](README.zh-CN.md)

# Project Lifecycle & Prod-Support LLM Wiki (`prod-kb`)

A static, offline-safe, bilingual (English / Simplified Chinese) **Project Lifecycle & Production-Support Knowledge Base** built with MkDocs Material, where coding agents turn raw materials into structured Markdown drafts, humans review and confirm every entry, and the build pipeline publishes only verified outcomes, learning notes, reusable assets, and auditable management evidence.

- **Live Demo (English):** <https://wwa-lab.github.io/project-lifecycle-wiki/>
- **Live Demo (简体中文):** <https://wwa-lab.github.io/project-lifecycle-wiki/zh/>

> **⚠️ FICTIONAL DEMO DATA ONLY & PRODUCTION SAFETY BOUNDARY**
>
> - **100% fictional POC data:** Every company, project, system, person, host, ticket, and account in this repository is synthetic (`Example Corp`, `@example.com`, `*.internal.example`, projects `beacon-ops` / `harbor-ledger`, systems `OPG` / `NBS` / `ACL` / `HLG`, and IDs such as `INC-DEMO-*`, `QRY-DEMO-*`, `ACCT-DEMO-*`, `TXN-EXAMPLE-*`). **No real company, customer, credential, secret, or production data is included.**
> - **Human-in-the-loop production boundary:** Coding agents **never** connect to, query, or modify production systems. For production inquiries, agents analyze the wiki and propose **read-only queries** that a human operator executes and feeds back as sanitized text.

---

## 1. Quick Start (ELI5)

### How the whole system works (in plain English)

Think of this repository as a **carefully run editorial workshop with a public showroom**:

1. **Raw materials (`inbox/` and chat notes)** — Messy `.eml` / `.msg` emails, `.pdf` reports, meeting notes, or production questions arrive in your incoming mail tray (`inbox/` or pasted into an agent chat).
2. **Agent organizes a draft (`wiki/` + `raw/`)** — Your coding agent acts like an editorial assistant. It puts a locked copy of the original file in the vault (`raw/`, never edited again) and writes a neat Markdown card in `wiki/` stamped **DRAFT** (`draft: true`, `status: open`, or a `draft` tag).
3. **You review & confirm (the human gate)** — You act as chief editor. You check the facts, fill in any `received` / `published` / `uses` metadata, and remove the draft markers (for example by changing `status` to `done` or `closed`, or running `scripts/close_runbook.py`).
4. **Local build (`bash scripts/build.sh`)** — The quality inspector and printing press checks every YAML field and link, **leaves every draft out of the showroom**, recalculates the management evidence tables, and generates the static site in `site/`.
5. **`git push` & publish (`scripts/publish.sh --publish`)** — Once committed and published, the static site goes live on `gh-pages`, showing **only human-reviewed, confirmed outcomes**.

### Run it locally in 4 commands

Prerequisites: Python 3 (`python3`) and Git. Always use a project-local virtual environment (never install packages globally or use `sudo`):

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
bash scripts/build.sh
.venv/bin/mkdocs serve
```

Then open in your browser:

- English site: `http://127.0.0.1:8000/`
- Chinese site: `http://127.0.0.1:8000/zh/`

### What `bash scripts/build.sh` does (6 steps)

| Step | Script | Purpose |
| --- | --- | --- |
| `[1/6]` | `.venv/bin/python scripts/weekly_report.py --only-if-empty` | Generates a weekly report in `wiki/project/reports/` only if none exists yet |
| `[2/6]` | `.venv/bin/python scripts/validate_frontmatter.py` | Validates `data/*.yaml` and all `wiki/**/*.md` front matter, IDs, dates, parity, and links |
| `[3/6]` | `.venv/bin/python scripts/build_portal.py` | Builds EN/ZH portal pages (Projects home, project detail pages, Learn, Reuse, Scenarios, Evidence) |
| `[4/6]` | `.venv/bin/python scripts/sync_nav.py` | Updates EN/ZH `mkdocs.yml` navigation (latest 20 Runbooks/FF), `07-maintenance/index*.md`, and latest report links |
| `[5/6]` | `.venv/bin/python scripts/build_mi.py` | Generates `wiki/mi/index.md` and `wiki/mi/index.zh.md` with offline inline SVG charts (drafts excluded) |
| `[6/6]` | `.venv/bin/mkdocs build --strict` | Runs strict MkDocs build into `site/`; `scripts/mkdocs_hooks.py` removes all drafts before rendering/indexing |

---

## 2. User Guide

### 2.1 How to read the site

The top navigation tabs give you five focused views (plus light/dark theme toggle, `English` / `简体中文` language switcher, and browser-local search):

- **Projects (`/` and `/zh/`):**
  - **Project cards** generated from `data/projects.yaml` (e.g., *Beacon Ops Platform*, *Harbor Ledger Migration*), each showing its current SDLC stage chip, 7-stage mini progress strip, all-time confirmed outcome count, and latest publication date.
  - **Right sidebar** with quick links to **Start by scenario**, **Library** (`Learning & knowledge` and `Reusable assets` totals), and a compact **Evidence for management** summary card.
  - A gate notice at the top reminds readers that drafts, open agent sessions, and raw inbox mail never appear on the site.
- **7-Stage Rail & Outcome Cabinet (`/projects/<project-id>/`):**
  - Displays a horizontal **7-stage SDLC rail**: `01 Estimation` → `02 Discovery` → `03 Build` → `04 Testing` → `05 Deployment` → `06 Implementation` → `07 Maintenance`, highlighting the project's `current_stage`.
  - Below the rail, confirmed outcomes are organized into stage cabinets: **the current stage appears first**, followed by the remaining stages `01`–`07`, and finally **Project-level** (`stage: project` or omitted, such as kick-off milestones). Items inside each cabinet sort by `date` descending, then `id` ascending.
  - Under the `Projects` menu, you can also browse the **SDLC Stages** reference pages (`01-estimation/` through `07-maintenance/`), **Delivery & MI** (`project/` milestones, tasks, weekly reports), and the **MI Dashboard** (`mi/`).
- **Learning & knowledge (`/learn/`):**
  - Organized by **topic** (from `data/topics.yaml`, e.g., `Batch`, `Operations`, `Release`, `Ledger`, `AI`) and cross-tagged with **scenarios** — not tied to a single project stage. Covers `study`, `research-note`, and `reference` pages.
- **Reusable assets (`/reuse/`):**
  - Grouped into four asset types: `SOP`, `Flow`, `Skill`, and `Prompt`.
  - Displays how many configured projects reference each asset (`used by N project(s)` for `SOP`/`Skill`, `linked to N project(s)` for `Flow`).
- **Scenarios (`/scenarios/` and `/scenarios/<id>/`):**
  - Task-oriented starting points (`Release`, `Incident`, `Research`) that bring together confirmed **SOP / Flow**, **Skill**, **Prompt**, **Confirmed project examples**, and **Related learning** on one screen.
- **Evidence (`/evidence/`):**
  - Management-facing accountability dashboard backed by expandable item-by-item proof tables (total published in window, cross-project SOP/Skill reuse, received-to-published median cycle time, and current project stages). AI usage, call counts, and token counts are intentionally not shown.

---

### 2.2 How to add content

> **Rule of thumb:** Never hand-edit auto-generated portal pages (`wiki/index*.md`, `wiki/projects/<id>*.md`, `wiki/learn/index*.md`, `wiki/reuse/index*.md`, `wiki/scenarios/*.md`, `wiki/evidence/index*.md`, `wiki/mi/index*.md`) or auto-generated marker blocks in `mkdocs.yml`, `wiki/07-maintenance/index*.md`, and `wiki/project/index*.md`. Edit the source data/content files below and run `bash scripts/build.sh`.

#### A. Add a new project (`data/projects.yaml`)

Add an entry under `projects:` in `data/projects.yaml`:

```yaml
defaults:
  weekly_report_project: beacon-ops

projects:
  - id: beacon-ops
    name_en: Beacon Ops Platform
    name_zh: 灯塔运维平台
    current_stage: 07-maintenance
    order: 1
  - id: ledger-archive        # lowercase kebab-case only (^[a-z0-9]+(?:-[a-z0-9]+)*$)
    name_en: Ledger Archive
    name_zh: 账本归档项目
    current_stage: 02-discovery  # required; one of the 7 stage keys (no fallback)
    order: 3
```

Then run `bash scripts/build.sh`. The portal generator automatically creates `wiki/projects/ledger-archive.md` and `.zh.md` and adds the project to the homepage and navigation. (Never add `current_stage` inside Markdown front matter — `validate_frontmatter.py` forbids it.)

#### B. Add a project outcome

You can add a project outcome either **manually** (for discovery reports, estimates, tasks, milestones, systems) or via **email/PDF ingestion**:

1. **Manual Markdown** (for example `wiki/projects/harbor-ledger/DSC-0004.md`):

   ```yaml
   ---
   id: DSC-0004
   title: "Settlement cutoff survey"
   nav_title: "结算截点调研"
   nav_title_en: "Settlement cutoff survey"
   project: harbor-ledger
   stage: 02-discovery
   type: report
   system: n/a
   date: 2026-11-28
   received: 2026-11-25
   published: 2026-11-28
   uses:
     - FLOW-0001
     - SKILL-0003
   status: done
   tags:
     - discovery
     - harbor-ledger
   links:
     - IDX-02-DISCOVERY
   ---
   ```

   If you want to keep it as a draft while working on it, set `status: open`, `draft: true`, and include `draft` in `tags:` (and omit `published` until confirmed).

2. **Mail / PDF ingestion** (for Stage 07 Runbooks and FF records):
   - Drop `.eml`, `.msg`, or `.pdf` files into `inbox/`.
   - Preview without writing or moving files:
     ```bash
     .venv/bin/python scripts/ingest_email.py inbox/<file> --dry-run
     ```
   - Ingest all files in `inbox/` (`--kind auto` auto-classifies `ff` vs `query`, extracts text to `inbox/processing/<stem>.txt`, creates a `status: open` + `draft` entry in `wiki/07-maintenance/ff/` or `runbooks/`, and moves the untouched original to `raw/`):
     ```bash
     .venv/bin/python scripts/ingest_email.py --all
     ```
   - To close a draft Query Runbook after a human runs the read-only checks and saves sanitized output (e.g., `inbox/processing/RB-0004-human-result.txt`):
     ```bash
     .venv/bin/python scripts/close_runbook.py RB-0005 \
       --result-file inbox/processing/RB-0004-human-result.txt \
       --resolution "Confirmed settlement batch cleared after cutoff window." \
       --ttr 1.0 \
       --root-cause "Synthetic cutoff window delay on opg-worker-01.internal.example"
     ```

#### C. Add a learning & knowledge item (`wiki/learn/`)

Create `wiki/learn/KN-NNNN.md` (and optional `KN-NNNN.zh.md`). Every `topics` value must exist in `data/topics.yaml` (add a new topic with `id`, `name_en`, `name_zh` to `data/topics.yaml` first if needed):

```yaml
---
id: KN-0006
title: "Idempotent batch retries"
nav_title: "幂等批处理重试"
nav_title_en: "Idempotent batch retries"
type: study           # study | research-note | reference
date: 2026-11-28
published: 2026-11-28
status: done
tags:
  - learn
  - batch
topics:               # required non-empty list, validated against data/topics.yaml
  - batch
scenarios:            # optional list, validated against data/scenarios.yaml
  - incident
---
```

#### D. Add a reusable asset (`wiki/reuse/` — SOP / Flow / Skill / Prompt)

Create `wiki/reuse/<SOP|FLOW|SKILL|PR>-NNNN.md` (and optional `.zh.md`):

```yaml
---
id: SOP-0003
title: "Cutover dry-run SOP"
nav_title: "割接演练 SOP"
nav_title_en: "Cutover dry-run SOP"
type: sop             # sop | flow | skill | prompt
date: 2026-11-28
published: 2026-11-28
status: done
tags:
  - reuse
  - sop
scenarios:
  - release
---
```

To record reuse across projects, list `SOP-0003` under `uses:` in confirmed project outcome pages.

#### E. Add a scenario (`data/scenarios.yaml`)

Add a scenario entry under `scenarios:` in `data/scenarios.yaml`:

```yaml
  - id: audit-prep          # lowercase kebab-case
    name_en: Audit Prep
    name_zh: 审计准备
    sop:                    # accepts type: sop or flow IDs
      - SOP-0001
    skills:                 # accepts type: skill IDs
      - SKILL-0003
    prompts:                # accepts type: prompt IDs
      - PR-0003
    examples:               # accepts confirmed project outcome IDs mapped to configured projects
      - DSC-0001
```

All four list keys (`sop`, `skills`, `prompts`, `examples`) are required in `data/scenarios.yaml` (use `[]` if empty). Any draft or missing ID referenced there is safely filtered out at build time and logged in `build_portal.py` stdout (`REPORT: Invalid/draft scenario references ...`).

---

### 2.3 Front matter reference

The authoritative schema is enforced by `scripts/validate_frontmatter.py` and `scripts/_portal_model.py`.

#### Content `type` values

| Block | Allowed `type` values |
| --- | --- |
| Project outcomes | `runbook`, `ff`, `system`, `milestone`, `task`, `report` |
| Learning & knowledge | `study`, `research-note`, `reference` |
| Reusable assets | `sop`, `flow`, `skill`, `prompt` |
| Structural pages | `stage-index`, `hub` |

#### Field specifications

| Field | Required on | Rules & allowed values |
| --- | --- | --- |
| `id` | All pages | Unique non-empty string across `wiki/` (e.g., `RB-0004`, `DSC-0001`, `KN-0001`, `SOP-0001`) |
| `title` | All pages | Non-empty string; must not contain control characters or raw HTML tags (`<...>`) |
| `type` | All pages | One of the 15 values in the table above |
| `date` | All pages | `YYYY-MM-DD` date |
| `status` | All pages | Draft: `open`, `draft`, `pending`, `wip`, `unpublished`, `review` · Confirmed: `in-progress`, `planned`, `resolved`, `closed`, `done`, `at-risk` |
| `tags` | All pages | YAML list of non-empty strings |
| `project` | Confirmed project outcomes | Required when `type` is a project outcome and the page passes the publish gate; must match an `id` in `data/projects.yaml` |
| `stage` | Stage indexes, recommended on outcomes | `01-estimation`, `02-discovery`, `03-build`, `04-testing`, `05-deployment`, `06-implementation`, `07-maintenance`, or `project` (legacy `01-budget` is rejected; `current_stage` is forbidden in page front matter) |
| `draft` | Optional | Boolean (`true` or `false`) |
| `received` | Optional | `YYYY-MM-DD`; for confirmed entries, `received` must not be later than `published` |
| `published` | Recommended on confirmed pages | `YYYY-MM-DD`; required for Management Evidence ① and ③ (`validate_frontmatter.py` logs any confirmed public page missing `published`) |
| `uses` | Optional | List of reusable asset IDs (e.g., `SOP-0001`, `SKILL-0001`, `FLOW-0001`) |
| `topics` | Learning & knowledge (`study`, `research-note`, `reference`) | Non-empty list of topic IDs defined in `data/topics.yaml` |
| `scenarios` | Optional | List of scenario IDs defined in `data/scenarios.yaml` |
| `links` or `related` | `hub`, `stage-index`, and all project outcomes | Non-empty list of valid existing page `id`s in `wiki/` (optional on Learning & Reuse pages) |
| `system` | `stage-index`, `runbook`, `ff`, `system` | Existing system code from a `type: system` page (`ACL`, `HLG`, `NBS`, `OPG`) or `n/a` |
| `severity`, `root_cause`, `time_to_resolve`, `recurrence` | `runbook`, `ff` | `severity`: `P1`–`P4` · `root_cause`: non-empty string · `time_to_resolve`: number ≥ `0` (hours) · `recurrence`: integer ≥ `1` |
| `owner`, `planned_date`, `actual_date`, `rag_status`, `risk` | `milestone`, `task` | `owner`: non-empty string · `planned_date`: `YYYY-MM-DD` · `actual_date`: `YYYY-MM-DD` or `null` · `rag_status`: `green \| amber \| red` · `risk`: non-empty string or `null` |
| `source_format`, `source_file` | Optional provenance | `source_format`: `eml \| msg \| pdf \| manual` · `source_file`: repo-relative path that exists on disk (unless `source_format: manual`) |
| `nav_title`, `nav_title_en` | Optional display | Short Chinese / English nav labels (no control characters or raw HTML tags) |

#### Bilingual `.zh.md` parity rules

Adding `<name>.zh.md` is optional (`fallback_to_default: true` serves the default `.md` page under `/zh/` when no translation exists). When `<name>.zh.md` **does** exist, `scripts/validate_frontmatter.py` requires:

- The default sibling `<name>.md` must exist (no orphan `.zh.md`).
- `id` must match the default `.md` file exactly.
- These 8 metadata fields must also match the default `.md` file: `type`, `stage`, `system`, `project`, `date`, `received`, `published`, `uses`.

---

### 2.4 Draft & publishing gate rules

The shared gate function `is_published(meta)` in `scripts/_portal_model.py` marks a page as a **draft (unpublished)** if **any** of the following three conditions holds:

1. `draft` is truthy (`draft: true`, `1`, or `"true"` / `"yes"` / `"1"`).
2. `status` matches `open`, `draft`, `pending`, `wip`, `unpublished`, or `review` (case-insensitive).
3. `tags` contains any token in `draft`, `pending`, `wip`, `unpublished`, or `review` (case-insensitive).

When a page is a draft:

- `scripts/mkdocs_hooks.py` (`on_files` at priority `100`, running strictly before `mkdocs-static-i18n` at `-100`) removes **both** the default `.md` and its `.zh.md` translation if either is unpublished.
- Draft pages are excluded from `build_portal.py`, `sync_nav.py`, `build_mi.py`, `weekly_report.py`, built HTML, `search/search_index.json`, `zh/search/search_index.json`, and `sitemap.xml`.

**Checklist to promote a draft to published:**

1. Review the content for accuracy and confirm zero real company/customer data.
2. Remove `draft: true` (or set `draft: false`) and remove `draft` (or other draft tokens) from `tags:`.
3. Set `status:` to an approved non-draft status (`done`, `closed`, `resolved`, `in-progress`, `planned`, or `at-risk`).
4. Ensure `project:` is set (for project outcomes) and add `published: YYYY-MM-DD` (and `received: YYYY-MM-DD` where applicable, with `received <= published`).
5. Run `bash scripts/build.sh` and confirm zero errors and zero warnings.

---

### 2.5 How Management Evidence numbers are calculated

The Evidence page (`wiki/evidence/index.md` and `.zh.md`) and the homepage Evidence box are computed deterministically by `scripts/_portal_model.py` and `scripts/build_portal.py` using the date window in `data/evidence.yaml`:

```yaml
window:
  start: 2026-11-01
  end: 2026-11-30
```

| Metric | Scope & Formula | Important Rules |
| --- | --- | --- |
| **① Published in window** | Counts confirmed (`is_published`) pages across **all 3 public blocks** (Project outcomes + Learning & knowledge + Reusable assets) where `window.start <= published <= window.end`, deduplicated by `id` | **Window is inclusive of both `start` and `end`.** Entries without a `published` date are excluded (never inferred from `date`). Note: homepage project cards show **all-time project outcomes only**, so those per-project numbers differ from this in-window 3-block total. |
| **② SOP / Skill reused by ≥2 projects** | Counts confirmed reusable assets whose `uses:` references come from **≥ 2 distinct configured projects** in `data/projects.yaml` | **All-time** (not restricted to the `evidence.yaml` window). Counts **`type: sop` and `type: skill` only** — `flow` and `prompt` are explicitly excluded from this metric (`REUSE_METRIC_TYPES = {"sop", "skill"}`). |
| **③ Received → published (median)** | Cycle time in days `(published - received).days` across confirmed **project outcomes** with `published` inside `[window.start, window.end]` (inclusive) and a valid `received` date | **Median rule:** for an odd count, takes the middle value; for an even count, takes the average of the two middle values (e.g., `(4 + 6) / 2 = 5`, displayed as whole integer when `.is_integer()` or 1 decimal place, and `—` when empty). Entries missing `received` or `published` are listed in the *"Not counted"* audit table without estimation. |
| **④ Where each project is now** | Lists each project in `data/projects.yaml` (sorted by `order`) with its `current_stage` and all-time confirmed outcome count | `current_stage` comes strictly from `data/projects.yaml` (no fallback to `07-maintenance`). |

---

### 2.6 Common errors & fixes

| Error symptom | Cause | How to fix |
| --- | --- | --- |
| `confirmed project artifact missing required 'project' field (Q1)` or `unknown 'project'` | A published project outcome has no `project` field or uses an ID not in `data/projects.yaml` | Add `project: <id>` matching `data/projects.yaml`, or register the new project in `data/projects.yaml` |
| `'current_stage' is forbidden in page front matter` | `current_stage` was placed inside a Markdown file | Remove `current_stage` from the page front matter; maintain it only in `data/projects.yaml` |
| `stage '01-budget' has been renamed to '01-estimation'` | Legacy stage name used | Change `stage: 01-budget` to `stage: 01-estimation` |
| `'received' (...) must not be later than 'published' (...) (Q-I)` | `received > published` on a published item | Fix the `received` or `published` date so `received <= published` |
| `unknown value '...' in 'topics'` / `'scenarios'` / `'system'` | Reference to an unregistered ID | Add the topic/scenario to `data/topics.yaml` / `data/scenarios.yaml`, or add a `type: system` page |
| `translation '...' must match default page` or `orphan translation` | `.zh.md` is missing its `.md` sibling or differs in `id` or one of the 8 parity fields | Keep `id`, `type`, `stage`, `system`, `project`, `date`, `received`, `published`, and `uses` identical across `.md` and `.zh.md` |
| `'links' points to unknown id '...'` | A `links` or `related` ID does not exist in `wiki/` | Fix the typo or create the target page |
| `mkdocs build --strict` fails with a broken link warning pointing to an FF/Runbook/doc | A **confirmed** page has a Markdown hyperlink `[text](...)` pointing to an excluded **draft** page or a file in `raw/` | Remove links to drafts from confirmed pages (or publish the target first); cite `raw/` files using backticks (`` `raw/file.eml` ``), never `[...](...)` |
| `Target already exists in raw/ (immutable)` | `ingest_email.py` found a file with the same name already in `raw/` | Do not overwrite `raw/`; rename the incoming file in `inbox/` with a unique date/slug prefix |
| `Publish refused: git remote 'origin' is not configured` or `HEAD is unborn` | Running `scripts/publish.sh --publish` without a remote or initial commit | Use `bash scripts/publish.sh` (dry-run) locally, or commit changes and configure a remote (only when approved) |

---

### 2.7 Publishing (`scripts/publish.sh`)

Company GitHub Actions are not used; publishing runs from your machine with safe defaults:

- **Dry-run (default, safe):**

  ```bash
  bash scripts/publish.sh
  # equivalent to: bash scripts/publish.sh --dry-run
  ```

  Previews `inbox/` via `ingest_email.py --all --dry-run` (without moving files or writing to `raw/`), runs `bash scripts/build.sh`, and outputs `site/` without pushing.

- **Live publish (explicit opt-in):**

  ```bash
  bash scripts/publish.sh --publish
  # optional: bash scripts/publish.sh --publish --remote origin
  ```

  Requires `--publish` (or `PRODKB_CONFIRM_PUBLISH=yes`), an existing git remote, and at least one commit (`HEAD`). It ingests `inbox/`, runs `bash scripts/build.sh --no-site-build`, and runs `.venv/bin/mkdocs gh-deploy --clean --strict --remote-name <remote> --remote-branch gh-pages`.

- **Local Sync UI & macOS launcher:**
  - Web UI: `.venv/bin/python scripts/sync_server.py` → open `http://127.0.0.1:8770` (binds to loopback only; **Dry-run** by default; **Publish** requires typing `PUBLISH`).
  - macOS double-click launcher: `同步知识库.command` in the repo root (runs dry-run first and prompts for `PUBLISH` only in an interactive terminal when a remote + `HEAD` exist).
  - Concurrency protection: `.publish.lock/` prevents overlapping runs and automatically recovers stale locks from dead PIDs.
- **Enabling GitHub Pages:** In your repository **Settings → Pages → Build and deployment**, select **Deploy from a branch**, branch **`gh-pages`**, folder **`/ (root)`**. For internal company GitHub Enterprise repos, set Pages visibility to **Private / Internal**.
- **Optional site audit script:** Run `.venv/bin/python scripts/dev/verify_build_output.py` after `bash scripts/build.sh` to run HTML-level checks across `site/` and `site/zh/` (zero leaked drafts, stage order, link integrity, and independent recalculation of all 4 Evidence metrics).

---

## 3. Daily Workflow with Agents & Prompt Examples

### Standard collaboration loop (VS Code / Paseo)

1. **Provide raw material:** Drop `.eml` / `.msg` / `.pdf` into `inbox/`, or paste sanitized notes into your VS Code agent (Copilot / Claude Code / Codex / OpenCode) or Paseo (`agy`).
2. **Agent creates a draft:** The agent reads `AGENTS.md`, generates a properly structured Markdown page in `wiki/` with draft markers (`status: open`, `draft: true`, `draft` tag), and archives any `inbox/` original to `raw/`.
3. **Human review (and production execution if needed):** You review the generated draft, run any suggested **read-only** queries yourself in production, feed back sanitized results, and mark the item confirmed (`published`, non-draft `status`, remove `draft` markers).
4. **Build, inspect & ship:** Run `bash scripts/build.sh` and preview with `.venv/bin/mkdocs serve`, then `git add`, `git commit`, `git push`, and (when ready) `bash scripts/publish.sh --publish`.

Built-in prompt templates live in `.github/prompts/`:
- `ingest-ff-mail.prompt.md` — Ingest a Firefighting notice into `wiki/07-maintenance/ff/`
- `new-query-case.prompt.md` — Triage a business query into a draft Runbook with read-only human queries
- `close-runbook.prompt.md` — Close a draft Runbook via `scripts/close_runbook.py`
- `weekly-report.prompt.md` — Update milestone/task front matter and generate the weekly report

### Ready-to-use prompt examples

**Example 1 — Turn raw meeting/discovery notes into a draft project outcome**
> Read `AGENTS.md` and `data/projects.yaml`. Using these sanitized discovery notes for project `harbor-ledger` (received `2026-11-28`, using `FLOW-0001` and `SKILL-0003`), create a bilingual **draft** discovery report `DSC-0004` (`wiki/projects/harbor-ledger/DSC-0004.md` and `.zh.md`) under stage `02-discovery`. Keep `status: open`, `draft: true`, and `draft` in `tags`. Run `bash scripts/build.sh` and verify the draft does not appear in `site/`.

**Example 2 — Triage a production query & close the Runbook loop**
> Follow `.github/prompts/new-query-case.prompt.md`: preview and ingest `inbox/<query-file>` with `scripts/ingest_email.py --kind query`, search `wiki/07-maintenance/` for related clues, and populate `## Investigation steps` plus **read-only** SQL/CLI checks clearly marked for human execution. Once I paste the sanitized results into `inbox/processing/RB-XXXX-result.txt`, close it using `scripts/close_runbook.py` and run `bash scripts/build.sh`.

**Example 3 — Confirm & publish a reviewed draft**
> I have reviewed `wiki/projects/harbor-ledger/DSC-0003.md` (and `.zh.md`). Confirm it for publication by setting `status: done`, removing `draft: true` and the `draft` tag, setting `received: 2026-11-27` and `published: 2026-11-29` on both EN and ZH files, and running `bash scripts/build.sh` plus `.venv/bin/python scripts/dev/verify_build_output.py`.

**Example 4 — Add a reusable SOP/Skill/Prompt or learning note and wire it to a scenario**
> Add a new confirmed learning note `KN-0006` under `wiki/learn/` for topic `ops` and scenario `incident`, or add a reusable `SOP-0003` under `wiki/reuse/` and add it to the `release` scenario in `data/scenarios.yaml`. Run `bash scripts/build.sh` and confirm no `REPORT: Invalid/draft scenario references` warnings appear.

---

## 4. Repository Layout

```text
.
├── AGENTS.md                  # Master governance rules, front matter schema & agent workflows
├── README.md                  # English documentation (default)
├── README.zh-CN.md            # Simplified Chinese documentation
├── mkdocs.yml                 # MkDocs Material config (EN/ZH nav blocks auto-managed by sync_nav.py)
├── requirements.txt           # Python dependencies for local .venv
├── 同步知识库.command          # macOS double-click dry-run / confirmed publish launcher
├── .github/
│   ├── copilot-instructions.md
│   └── prompts/               # Reusable agent workflows (FF ingest, query triage, close runbook, weekly report)
├── data/                      # Single-source portal YAML registries
│   ├── projects.yaml          # Configured projects, current_stage, display order, weekly_report_project
│   ├── topics.yaml            # Allowed learning & knowledge topic IDs
│   ├── scenarios.yaml         # Scenario entry points (sop, skills, prompts, examples)
│   └── evidence.yaml          # Inclusive reporting window (start, end) for Management Evidence
├── inbox/                     # Drop zone for incoming .eml / .msg / .pdf files
│   └── processing/            # Normalized extracted .txt files & human query feedback
├── raw/                       # Immutable archive of original source files (never edit or overwrite)
├── scripts/                   # Build, validation, portal, ingest & publish tooling
│   ├── build.sh               # 6-step full validation & strict build pipeline
│   ├── publish.sh             # Safe dry-run (default) / explicit gh-deploy publisher
│   ├── sync_server.py         # Local loopback web UI (127.0.0.1:8770) for dry-run / publish
│   ├── validate_frontmatter.py# Schema, date, link, parity & gate validator
│   ├── build_portal.py        # Generates EN/ZH portal pages & Management Evidence
│   ├── sync_nav.py            # Syncs mkdocs.yml nav, 07-maintenance tables & latest report links
│   ├── build_mi.py            # Generates wiki/mi/index*.md with inline SVG charts
│   ├── ingest_email.py        # Multi-format (.eml/.msg/.pdf) ingester
│   ├── close_runbook.py       # Closes draft Runbooks with sanitized human feedback
│   ├── weekly_report.py       # Generates weekly .md / .email.txt / .html reports
│   ├── mkdocs_hooks.py        # Draft exclusion hook (on_files priority 100), anchor fix & XSS escaping
│   ├── _frontmatter.py        # Shared YAML front matter & safe Markdown utilities
│   ├── _portal_config.py      # Strict loader/validator for data/*.yaml
│   ├── _portal_model.py       # Shared publishing gate, stage rail & evidence calculations
│   └── dev/                   # Fictional sample generator, unit/e2e tests & verify_build_output.py
└── wiki/                      # MkDocs docs_dir (EN default *.md + optional *.zh.md translations)
    ├── index.md / .zh.md      # [Auto-generated] Projects overview hub
    ├── projects/              # [Auto-generated <id>*.md] + per-project outcome folders (e.g. harbor-ledger/)
    ├── 01-estimation/ .. 06-implementation/  # SDLC stage index placeholders (v1)
    ├── 07-maintenance/        # Primary ops workspace: index*.md, systems/, runbooks/, ff/
    ├── project/               # Delivery tracking: index*.md, milestones/, tasks/, reports/
    ├── learn/                 # [Auto-generated index*.md] + KN-*.md topic notes
    ├── reuse/                 # [Auto-generated index*.md] + SOP-*.md, FLOW-*.md, SKILL-*.md, PR-*.md
    ├── scenarios/             # [Auto-generated index*.md & <scenario>*.md]
    ├── evidence/              # [Auto-generated index*.md] Management Evidence dashboard
    ├── mi/                    # [Auto-generated index*.md] Build-time MI charts & tables
    └── assets/stylesheets/    # Offline-safe custom CSS (extra.css)
```

> **Never hand-edit auto-generated targets:** `wiki/index*.md`, `wiki/projects/<project-id>*.md`, `wiki/learn/index*.md`, `wiki/reuse/index*.md`, `wiki/scenarios/*.md`, `wiki/evidence/index*.md`, `wiki/mi/index*.md`, the generated `nav:` / `# BEGIN GENERATED:ZH_NAV` blocks in `mkdocs.yml`, and the `<!-- BEGIN GENERATED:... -->` blocks in `wiki/07-maintenance/index*.md` and `wiki/project/index*.md`.

---

## 5. FAQ

**1. Why isn't my new Markdown page showing up on the website?**
Check the publishing gate (`scripts/_portal_model.py:is_published`). Any page with `draft: true`, `status: open` / `draft` / `pending` / `wip` / `unpublished` / `review`, or any of those words in `tags:` is excluded from the built site, navigation, and search index. Also make sure you ran `bash scripts/build.sh` after editing so `build_portal.py` and `sync_nav.py` pick up the page.

**2. Why does a project card's outcome count differ from Management Evidence ① ("Published in window")?**
They answer two different questions:
- **Homepage project card count** counts **all-time** confirmed **project outcomes** (`runbook`, `ff`, `system`, `milestone`, `task`, `report`) for that project.
- **Management Evidence ①** counts confirmed items across **all 3 public blocks** (project outcomes + learning & knowledge + reusable assets), deduplicated by `id`, restricted to `published` dates inside the inclusive `data/evidence.yaml` window.

**3. Why aren't `Flow` and `Prompt` counted in Management Evidence ② ("SOP / Skill reused by ≥2 projects")?**
By design (`REUSE_METRIC_TYPES = {"sop", "skill"}` in `scripts/_portal_model.py`), cross-project reuse evidence strictly tracks `sop` and `skill` assets referenced in the `uses:` field of confirmed project outcomes across 2+ configured projects. `Flow` and `Prompt` still appear on `/reuse/` and `/scenarios/`.

**4. Why doesn't the Evidence page show AI call counts, token usage, or prompt counts?**
It is intentionally outcome-based: management evidence measures reviewed, published deliverables, reusable asset adoption, and material-to-publication lead times — never vanity AI telemetry.

**5. Do I have to translate every page into both English and Chinese?**
No. `mkdocs-static-i18n` is configured with `fallback_to_default: true`. Single-language `.md` pages (such as individual Runbooks, FF notes, or tasks) are automatically served on `/zh/` as a fallback. When you do add a `<name>.zh.md` translation, keep `id` and the 8 parity metadata fields identical to `<name>.md`.

**6. Can this run completely offline or inside an air-gapped / enterprise network?**
Yes. `mkdocs.yml` sets `theme.font: false` (system Latin/CJK font stacks, zero Google Fonts or external CDNs), `scripts/build_mi.py` embeds inline `<svg>` charts, MkDocs search runs purely in the browser, and `scripts/publish.sh` deploys directly from your local machine without GitHub Actions.

**7. Known limitation: searching from `/zh/` for an untranslated fallback page**
Because `mkdocs.yml` sets `reconfigure_search: true` on `mkdocs-static-i18n`, `site/search/search_index.json` merges English and Chinese entries into a single index and deduplicates untranslated fallback pages (`RB-*`, `FF-*`, `SYS-*`, `MS-*`, `TSK-*`, `weekly-*`) to their root `/` URLs. Clicking a fallback search hit while on `/zh/` opens the `/` page rather than `/zh/...`.

**8. Can a coding agent connect to production databases or run commands for me?**
No. Agents only read repository files, run local build/validation scripts, and write **read-only suggested queries** clearly marked for human execution. A human operator always runs production checks and pastes back sanitized results.
