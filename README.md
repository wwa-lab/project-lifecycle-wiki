# Project Lifecycle Collaboration KB (`prod-kb`)

[简体中文说明](README.zh-CN.md)

This is a project knowledge website: you drop an email or file into an inbox, and after a person reviews it, it becomes a page you can browse (project progress, incident notes, how-tos, and so on). Everything in this repo is fictional practice data, not a real production system.

> **100% Fictional Data POC:** All systems (`OPG`, `NBS`, `ACL`, `HLG`), projects (`beacon-ops`, `harbor-ledger`), people (`Alex Example`, `Sam Sample`, `Pat Placeholder`, `@example.com`), tickets (`INC-DEMO-*`), and account IDs (`ACCT-DEMO-*`) are strictly fictional. Agents never execute production commands—only read-only suggested queries for human operators.

## Quick Start

If this clone has no `.venv` yet, do **Environment, build pipeline & authoring** below first. Day to day there are three jobs.

### 1. Look at the site

```bash
open https://wwa-lab.github.io/project-lifecycle-wiki/
```

- **What it does:** Opens the published English site in your browser. Chinese is the same URL plus `/zh/`.
- **What you should see:** The portfolio home, a **Process log** item in the nav, and pages for projects, learning, and reusable assets.
- **If it fails:** Check your network. To preview a local build, run job 3's `bash scripts/build.sh`, then `.venv/bin/python -m http.server 8000 --directory site`, and open <http://127.0.0.1:8000/>. If the build fails, the terminal will say whether `.venv` is missing or a DLP / validation check broke.

### 2. Drop in a file: draft → review → promote

Put a `.eml`, `.msg`, or `.pdf` in `inbox/`, then run these in order.

**Preview (no files written, original not moved)**

```bash
.venv/bin/python scripts/ingest_email.py inbox/your-file.eml --dry-run
```

- **What it does:** Parses the file and prints the draft Markdown to the terminal.
- **What you should see:** A page marked `draft` (an incident `FF-*` or a query runbook `RB-*`).
- **If it fails:** Confirm the file is under `inbox/` and the suffix is supported. If Python cannot import the scripts, finish environment setup first.

**Create the draft**

```bash
.venv/bin/python scripts/ingest_email.py inbox/your-file.eml
```

- **What it does:** Archives the original in `raw/` and writes bilingual draft pages under `wiki/`.
- **What you should see:** The script prints the new path and ID. Drafts stay out of the public nav and search; that is expected.
- **If it fails:** Read the error (often a duplicate ingest or a validation check). Do not manually delete originals in `inbox/` or `raw/`.

**Review**

Open the new `wiki/` page (and its `.zh.md` sibling), check the wording and the redacted excerpt, then save. No extra command.

**Promote**

For incidents or knowledge entries:

```bash
.venv/bin/python scripts/promote_entry.py FF-YYYY-NNNN --received YYYY-MM-DD --published YYYY-MM-DD
```

For a query runbook that already has a human result file, use `scripts/close_runbook.py` instead (see **Standard Agent & Operator Workflows** below).

- **What it does:** Clears the draft flag and records received / published dates, so the page can enter the nav and the site.
- **What you should see:** Confirmation that the ID was promoted and both languages passed validation.
- **If it fails:** Check the ID, the `YYYY-MM-DD` dates, and whether an unredacted email excerpt is still in the page. Then run job 3 so the site updates.

### 3. Build and publish

```bash
bash scripts/build.sh
```

- **What it does:** Runs the 7-step pipeline (including the process-log page and DLP) and writes `site/`.
- **What you should see:** A final line `Build pipeline completed successfully.`
- **If it fails:** The terminal names the failed step. Fix that before building again; do not publish.

```bash
bash scripts/publish.sh
```

- **What it does:** Builds again, fetches and compares `origin/gh-pages`, and stops. The default is `--dry-run` (**no push**). You can also double-click `同步知识库.command` at the repo root (same dry-run default; it only publishes if you type `PUBLISH`).
- **What you should see:** `Mode: DRY-RUN`, then either a skip (identical tree) or a note that a push would happen only with `--publish`.
- **If it fails:** Get `build.sh` green first and confirm `origin` exists. The live publish command is `bash scripts/publish.sh --publish`; run that only with explicit approval.

---

## Key Capabilities

The site is an agent-maintained knowledge base on the Karpathy LLM-Wiki layout (`inbox/` → immutable `raw/` → linked `wiki/` → static `site/`), built with MkDocs Material (`mkdocs-static-i18n` EN/ZH) for offline-safe intranet use.


- **Portfolio-First Bilingual Portal (`EN` / `中文`):**
  - **Portfolio Home:** Lists configured projects (`data/projects.yaml`) in order with current stage across all 7 fixed SDLC stages (`01 Estimation` → `07 Maintenance`), active risk/block jumps, and latest published items.
  - **Three Shelves:**
    1. **Project Outcomes** across `01`–`07` stage cabinets and per-project workspaces (`wiki/projects/<id>/`).
    2. **Learning & Knowledge** (`wiki/learn/`), organized by topics registered in `data/topics.yaml`.
    3. **Reusable Assets** (`wiki/reuse/`), covering SOPs, Flows, Skills, and Prompts (`SOP-*`, `FLOW-*`, `SKILL-*`, `PR-*`).
  - **Scenarios (`wiki/scenarios/`):** Step-by-step Playbooks for **Release**, **Incident**, and **Research** workflows with auto-linked confirmed SOP/Skill/Prompt/Example pills.
  - **Management Evidence (`wiki/evidence/`):** Inclusive time-window audit (`data/evidence.yaml`) showing:
    - **① Total published items** split across shelves, with indented `↳ Of which:` rows separating **Delivered / closed** vs **Tracking / ledger** project outcomes. Counts are recalculated on every build from the inclusive window in `data/evidence.yaml` (see `wiki/evidence/`).
    - **② Reused assets** (SOPs & Skills used across `>= 2` configured projects, all-time).
    - **③ Cycle-time median:** highlights **delivered / closed non-system outcomes**, and also keeps the **all-counted outcomes median** (including `type: system` ledgers) as a reference. Current figures live on the Evidence page, not in this README.
    - **④ Project stage & outcome breakdown** (5 columns: Project, Current stage, Confirmed outcomes, Delivered/closed, Tracking/ledger).
  - **Process log (`wiki/process/`):** a newest-first site page generated at build time from `wiki/log.md` and `docs/agent-runs/` (with published scorecard copies).
- **Closed-Loop Operations & Multi-Project Ingest:**
  - `scripts/ingest_email.py` extracts `.eml`, `.msg`, and `.pdf` from `inbox/`, archives originals immutably into `raw/`, detects recurrence against existing FF/Runbook pages, routes to default or `--project <id>` directories, optionally redacts excerpt bodies (`--redact-excerpt`), and creates reviewable drafts (`draft` badge/token).
  - `scripts/close_runbook.py` discovers `RB-NNNN.md` across `wiki/07-maintenance/runbooks/` and `wiki/projects/*/runbooks/`, populates human-fed results and resolution, clears draft tokens, records `--uses` and `--received`, syncs any `.zh.md` sibling metadata, and validates atomically.
  - `scripts/promote_entry.py` promotes reviewed entries (setting `--received`, `--published`, optional `--project`, and `--uses`), and verifies both languages before publication.
- **Draft Gate, DLP & Output Verification:**
  - Public portal pages, nav (`sync_nav.py`), MI (`build_mi.py`), search indexes, and sitemaps exclude `draft: true`, `status: open`, and draft/review tokens.
  - Provenance bar distinguishes `source_format: manual` (without `uses`) as **Human authored · Reviewed** from email/asset-assisted **AI-assisted draft · Human reviewed**.
  - Deterministic DLP checks (`scripts/check_dlp.py`) scan source Markdown, config, root `mkdocs.yml` / `*.md`, and built `site/` artifacts (including author `.js`/`.css` and vendor `.js`/`.css` credential scanning, with semver exemptions).

---

## Environment, build pipeline & authoring

### 1. Environment Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.lock
```

**Offline / Intranet Wheelhouse Installation:**

```bash
python3 -m venv .venv
.venv/bin/pip install --no-index --find-links /path/to/wheelhouse -r requirements.lock
```

Optional local Git pre-commit guard (runs DLP source scan, checks staged Markdown drafts for unredacted `Original email excerpt` blocks, and runs `scripts/dev` unit tests):

```bash
git config core.hooksPath scripts/hooks
```

### 2. Full Validation & Static Build (`7` Pipeline Steps + DLP)

Set your intranet base URL before building (defaults to `mkdocs.yml` `site_url` if unset):

```bash
export PRODKB_SITE_URL="https://kb.internal.example/prod-kb/"
bash scripts/build.sh
```

`bash scripts/build.sh` runs:
- **Pre-check:** `.venv/bin/python scripts/check_dlp.py` on author/source files.
- **[1/7]** `scripts/weekly_report.py`: regenerates current weekly reports while preserving existing historical reports.
- **[2/7]** `scripts/build_process_log.py` then `scripts/validate_frontmatter.py`: generates the bilingual process-record pages under `wiki/process/` from `wiki/log.md` and `docs/agent-runs/`, then validates YAML schema, enums, bilingual sibling inheritance/consistency, and ID link targets. Missing gitignored `raw/` attachments report as `REPORT` info on clean clones; run `.venv/bin/python scripts/validate_frontmatter.py --require-raw` on the intake workstation to enforce local file presence.
- **[3/7]** `scripts/build_portal.py`: renders bilingual portfolio, project cabinets, cross-project stage `01`–`06` views, shelves, scenarios, and evidence tables.
- **[4/7]** `scripts/sync_nav.py`: syncs EN/ZH navigation (including confirmed `learn/*`, `reuse/*`, process log, and stage reports) and `07-maintenance` / `projects` summary tables.
- **[5/7]** `scripts/build_mi.py`: generates confirmed-only `wiki/mi/index*.md` dashboards (including per-project breakdown).
- **[6/7]** `.venv/bin/mkdocs build --strict`: compiles EN & ZH site into `site/` and triggers `scripts/mkdocs_hooks.py` (`on_post_build` DLP scan plus CDN-loader rewrite to local stubs).
- **[7/7]** `scripts/dev/verify_build_output.py`: verifies draft exclusion, process-record pages, no external runtime assets, `<table>` thead/tbody column counts, recalculated evidence metrics, and EN/ZH parity.

### 3. Bilingual Authoring Convention (`.zh.md` Inheritance)

Under `mkdocs-static-i18n` suffix mode:
- `page.md` is the canonical English primary page; `page.zh.md` is its Simplified Chinese sibling.
- **No manual duplication of metadata is required:** a `.zh.md` file only needs its matching `id`, translated `title`, optional short `nav_title` / display fields, and translated Markdown body.
- Omitted workflow, classification, link, provenance, and type-specific fields (`type`, `stage`, `system`, `project`, `date`, `received`, `published`, `uses`, `status`, `severity`, `root_cause`, etc.) automatically inherit from the primary `.md` page. Any fields explicitly repeated in `.zh.md` must match the primary file.

---

## Standard Agent & Operator Workflows

### Scenario A: Business Query → Closed-Loop Runbook

```bash
# 1. Preview & ingest query (.eml/.msg/.pdf) into draft RB-NNNN
.venv/bin/python scripts/ingest_email.py inbox/<file> --kind query [--project <project-id>] [--redact-excerpt] --dry-run
.venv/bin/python scripts/ingest_email.py inbox/<file> --kind query [--project <project-id>] [--redact-excerpt]

# 2. Refine investigation steps & read-only SQL/CLI queries (human executes in prod)
# 3. After human feeds sanitized results into inbox/processing/<RB-NNNN>-result.txt:
.venv/bin/python scripts/close_runbook.py RB-NNNN \
  --result-file inbox/processing/<RB-NNNN>-result.txt \
  --resolution "<verified fix>" \
  --ttr <hours> \
  --root-cause "<verified root cause>" \
  [--received YYYY-MM-DD] \
  [--uses SKILL-0001]

bash scripts/build.sh
```

### Scenario B: Incident / Firefighting (`FF`) Mail Ingestion & Promotion

```bash
.venv/bin/python scripts/ingest_email.py inbox/<file> --kind ff [--project <project-id>] [--redact-excerpt]
# Review EN/ZH content & sanitize excerpts, then promote:
.venv/bin/python scripts/promote_entry.py FF-YYYY-NNNN \
  --received YYYY-MM-DD \
  --published YYYY-MM-DD \
  [--project <project-id>] \
  [--uses SOP-0002]
bash scripts/build.sh
```

### Scenario C: Project Weekly Status Report

```bash
# Update milestone/task statuses, then generate weekly report under wiki/projects/<project-id>/reports/ (.md, .email.txt, .html):
.venv/bin/python scripts/weekly_report.py --project <project-id> --week-ending YYYY-MM-DD
bash scripts/build.sh
```

### Intranet Publishing (`scripts/publish.sh`)

`bash scripts/publish.sh` always runs the full `bash scripts/build.sh` pipeline first (including DLP and output verification) before deploying **only** the verified `site/` output directory, keeping `inbox/`, `raw/`, drafts, and source history private. The default is `--dry-run` (build, fetch `origin/gh-pages`, compare trees, push nothing). `--publish` writes a `gh-pages` commit with git plumbing (`git write-tree` / `git commit-tree` / `git push --force-with-lease`) so the source worktree and `.git/index` stay untouched; identical trees are skipped. Do not use `mkdocs gh-deploy`. On a Mac you can also double-click `同步知识库.command` (dry-run first; type `PUBLISH` only to deploy). The published site is self-contained: `theme.font: false`, no analytics/repo widgets, and Material CDN loaders (ResizeObserver / mermaid) are rewritten to local stubs during the build.

---

## Repository Layout

```text
.
├── 同步知识库.command           # Double-click: publish.sh --dry-run; type PUBLISH to deploy
├── AGENTS.md                   # Single source of truth for agents & schemas
├── mkdocs.yml                  # MkDocs Material + static-i18n EN/ZH config
├── requirements.lock           # Pinned Python dependencies (offline install ready)
├── data/                       # Registry YAML (projects, topics, scenarios, evidence)
├── docs/archive/               # Archived M0/M1/Fix briefs and v0.2 HTML prototype
├── docs/agent-runs/            # Agent scorecards and run indexes
├── docs/retro/                 # Engineering retros
├── .github/
│   ├── copilot-instructions.md
│   └── prompts/                # Reusable agent prompt workflows
├── inbox/                      # Unprocessed incoming .eml / .msg / .pdf (+ processing/)
├── raw/                        # Immutable archived originals (new drops gitignored)
├── scripts/
│   ├── build.sh                # Master 7-step validation, generation & strict build
│   ├── publish.sh              # Full build + safe site/ publication wrapper
│   ├── publish_gh_pages.sh     # Git-plumbing gh-pages deploy (temp index, force-with-lease)
│   ├── build_process_log.py    # Generates wiki/process/ from log.md and docs/agent-runs/
│   ├── offline_assets.py       # Rewrites Material CDN loaders; scans site/ for external URLs
│   ├── ingest_email.py         # Multi-format mail/PDF extractor & draft router
│   ├── close_runbook.py        # Closed-loop runbook resolver & sibling sync
│   ├── promote_entry.py        # Draft-to-public promotion helper
│   ├── weekly_report.py        # Weekly .md / .email.txt / .html generator
│   ├── validate_frontmatter.py # Schema, link, inheritance & --require-raw validator
│   ├── build_portal.py         # Portal, project cabinets, stage 01-06 & evidence views
│   ├── sync_nav.py             # EN/ZH navigation & maintenance/project summaries
│   ├── build_mi.py             # Confirmed-only MI dashboard (including project breakdown)
│   ├── mkdocs_hooks.py         # Provenance bar, isolation guards, CDN rewrite & post-build DLP
│   ├── check_dlp.py            # Source & site/ DLP scanner (--site site)
│   ├── check_precommit.py      # Pre-commit DLP, draft-excerpt & test guard
│   ├── hooks/pre-commit        # Optional Git hook (git config core.hooksPath scripts/hooks)
│   ├── sync_server.py          # Optional local 127.0.0.1 UI for dry-run / publish
│   └── dev/                    # Unit, escaping, E2E & verify_build_output tests
└── wiki/                       # Managed Markdown KB (01..07, projects, process, learn, reuse, scenarios, evidence, mi, log.md)
```

---


## Where results are

- **Knowledge (reviewed wiki pages):** `wiki/` and the live site <https://wwa-lab.github.io/project-lifecycle-wiki/> (Chinese: <https://wwa-lab.github.io/project-lifecycle-wiki/zh/>).
- **Process log (what the agent just did):** the published newest-first view is [`wiki/process/index.md`](wiki/process/index.md) (live: <https://wwa-lab.github.io/project-lifecycle-wiki/process/>). The append-only source is [`wiki/log.md`](wiki/log.md).
- **Scorecards and review-loop artifacts:** [`docs/agent-runs/`](docs/agent-runs/) (also linked from the process page).
- **Retros:** [`docs/retro/`](docs/retro/).
- **`reviews/`** holds the 2026-11-29 code reviews (`round-1.md` … `round-3.md`). Those are not the later Carbon 69→85→89 scorecards.

## Testing & Verification

```bash
# Run full unit & integration test suite
.venv/bin/python -m unittest discover -s scripts/dev -p 'test_*.py'
.venv/bin/python scripts/dev/test_escaping.py

# Verify built site/ output directly (drafts, table columns, EN/ZH & evidence parity)
.venv/bin/python scripts/dev/verify_build_output.py --site site --data data --wiki wiki

# Run DLP checks explicitly
.venv/bin/python scripts/check_dlp.py
.venv/bin/python scripts/check_dlp.py --site site

# Enforce local raw/ file presence on intake machine
.venv/bin/python scripts/validate_frontmatter.py --require-raw
```

---

## FAQ

1. **Why is a newly ingested email not visible on the website?**
   All ingested entries start with `status: open` and the `draft` tag. Public portal pages, nav, MI, search, and sitemap strictly exclude drafts until reviewed and promoted with `scripts/close_runbook.py` or `scripts/promote_entry.py`.
2. **Why did `validate_frontmatter.py` print `REPORT: Referenced local raw/ source files absent on disk`?**
   New files in `raw/` are `.gitignore`d so real intake emails stay out of shared git history. Clean clones still pass `build.sh` cleanly with this informational `REPORT`; use `--require-raw` on the intake machine to verify disk presence.
3. **Why does Evidence ③ show two cycle-time numbers?**
   One median is delivered/closed project outcomes only (excluding open `type: system` ledger pages). The other keeps the all-counted reference, including those ledgers. Look at `wiki/evidence/` (or the built Evidence page) for the current window's figures; they are recalculated on every build and are not hard-coded here.
4. **How does search work for English and Chinese pages?**
   Both English (`/` → `search/search_index.json`) and Chinese (`/zh/` → `zh/search/search_index.json`, built with `jieba` Chinese tokenization) generate browser-local offline search indexes; untranslated English pages automatically fall back into the `/zh/` tree.
