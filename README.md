# Prod-Support LLM Wiki (`prod-kb`) — M1 POC

> **⚠️ FAKE DATA ONLY NOTICE**
>
> This repository is an **M1 Proof-of-Concept** built exclusively with **fictional data** (`Example Corp`, `@example.com`, fictional systems `OPG` / `NBS` / `ACL`, and synthetic IDs such as `INC-DEMO-*`, `QRY-DEMO-*`, and `ACCT-DEMO-*`). No real company, bank, customer, hostname, credential, or production data is included.

## Overview

`prod-kb` implements an agent-maintained **LLM Wiki** covering the 7 SDLC stages plus project tracking and build-time Management Information (MI), rendered into a static site with **MkDocs Material** and browser-local search.

M1 adds multi-format ingestion (`.eml`, Outlook `.msg`, `.pdf`) with automatic system/related-page linking, normalized text extraction (`inbox/processing/`), immutable `raw/` archiving, and Scenario A runbook closure (`scripts/close_runbook.py`).

See [AGENTS.md](AGENTS.md) for the authoritative governance rules, front matter schema, and workflows.

## Local Setup

Create a project-local virtual environment (never install packages globally or use `sudo`):

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## M1 Ingest & Runbook Closure Usage

Generate clearly fictional `.msg` and `.pdf` test inputs into `.tmp-samples/` (default, avoiding `raw/` filename clashes in `inbox/`; pass `--out inbox` only when testing new non-clashing names):

```bash
.venv/bin/python scripts/dev/make_fake_samples.py
```

Ingest one file or batch-ingest `inbox/`:

```bash
# Preview without writing or moving
.venv/bin/python scripts/ingest_email.py inbox/<file> --dry-run

# Ingest all files in inbox/ (auto-classifies ff vs query, extracts to inbox/processing/, moves originals to raw/)
.venv/bin/python scripts/ingest_email.py --all
```

Close a draft runbook once a human operator feeds back read-only query results:

```bash
.venv/bin/python scripts/close_runbook.py RB-0004 \
  --result-file inbox/processing/RB-0004-human-result.txt \
  --resolution "Confirmed replica lag cleared; added read-only lag check." \
  --ttr 1.25 \
  --root-cause "ACL read-replica lag delayed daily customer statement export"
```

## Build & Verify

Run the full validation, MI generation, weekly report generation, nav sync, and strict MkDocs build:

```bash
bash scripts/build.sh
```

Individual scripts (execution order of `scripts/build.sh`):

```bash
.venv/bin/python scripts/weekly_report.py --week-ending 2026-11-27
.venv/bin/python scripts/sync_nav.py --nav-limit 20
.venv/bin/python scripts/validate_frontmatter.py
.venv/bin/python scripts/build_mi.py
.venv/bin/mkdocs build --strict
```

## UI, Dark Mode, Language Switch & Nav Trimming

- **Offline-safe design system (`wiki/assets/stylesheets/extra.css`):** Uses system Latin and CJK font stacks (`theme.font: false` — no Google Fonts or external CDNs), dense tabular-numeral operational tables with sticky headers, semantic WCAG AA pills for status/RAG/severity, a build-time KPI strip on the hub, and static inline SVG charts on the MI dashboard (`scripts/build_mi.py`).
- **Light / Dark theme toggle:** Configured in `mkdocs.yml` (`default` light slate / `slate` dark ops theme) with a one-click toggle button in the header.
- **EN / ZH language switch:** Powered by `mkdocs-static-i18n` (`docs_structure: suffix`, `fallback_to_default: true`). English (`*.md`) is the default at `/` and Simplified Chinese (`*.zh.md`) is served under `/zh/`. Untranslated runbooks, FF entries, tasks, and reports automatically fall back to the default page.
  - To translate any page to Simplified Chinese, create a sibling `<name>.zh.md` file with the exact same `id` in YAML front matter, translate the body, and run `bash scripts/build.sh`.
- **Sidebar nav trimming (`--nav-limit`, default `20`):** `scripts/sync_nav.py` lists only the latest 20 Runbooks and latest 20 FF entries (by `date` desc, then `id`) in the sidebar navigation for both English and Chinese, followed by a link to the full tables on `07-maintenance/index.md` (and `/zh/07-maintenance/`). Systems, milestones, tasks, and reports remain complete in the sidebar. Override with `.venv/bin/python scripts/sync_nav.py --nav-limit N`.

## Local Preview

Serve the static site locally with live reload and browser-local search:

```bash
.venv/bin/mkdocs serve
```

Then open `http://127.0.0.1:8000` in your browser.

## Repository Layout

- `AGENTS.md` — Master rules, front matter schema, and agent workflows
- `.github/` — Copilot instructions and `.prompt.md` workflow prompts
- `inbox/` — Drop zone for incoming `.eml` / `.msg` / `.pdf` files (`inbox/processing/` holds normalized extracted `.txt` and operator feedback)
- `raw/` — Immutable archived source originals (`.eml`, `.msg`, `.pdf`)
- `wiki/` — Interlinked Markdown pages (`01-estimation` .. `07-maintenance`, `project/`, generated `mi/`)
- `scripts/` — Validation, MI aggregation, weekly report export, multi-format ingester, runbook closer, dev sample generator, and `build.sh`
- `mkdocs.yml` — MkDocs Material configuration

## Publish & Sync (no GitHub Actions)

Company GitHub Actions are not used; the site is published from your machine by script.

- **One command (dry-run by default):** `bash scripts/publish.sh` (or `--dry-run`) previews `inbox/` (`ingest_email.py --all --dry-run`, never moving files) and runs `scripts/build.sh`
  (weekly report → sync_nav → validate → MI → `mkdocs build --strict`) without pushing anything.
- **Explicit publish:** `bash scripts/publish.sh --publish` (or `PRODKB_CONFIRM_PUBLISH=yes`) is required to ingest `inbox/` and run `mkdocs gh-deploy` to the
  `gh-pages` branch of the `origin` remote (other remote: `--remote NAME`). It refuses cleanly if no remote exists or the repository has no `HEAD` commit yet (this POC has none — do not add one at home).
- **Sync button:** `.venv/bin/python scripts/sync_server.py` → open http://127.0.0.1:8770 → click **演练（Dry-run）** by default; the **发布（Publish）** button is disabled unless a remote and `HEAD` commit exist, and requires typing `PUBLISH` in a confirmation prompt.
  The server binds to 127.0.0.1 only and accepts only loopback `Host` headers plus custom request headers, so other websites cannot trigger it.
- **Double-click:** `同步知识库.command` in the repo root runs dry-run first and, only in an interactive terminal when a remote + commit exist, prompts for `PUBLISH` before deploying.
- Concurrent runs are blocked by a lock directory `.publish.lock` (stores PID for automatic stale-lock recovery).

### Enabling internal GitHub Pages from `gh-pages` (company GitHub Enterprise)

1. Push the repository to the company GitHub Enterprise (with approval), e.g. `git remote add origin <company-repo-url>`.
2. Ensure changes are committed (`HEAD` exists), then run `bash scripts/publish.sh --publish` once — this creates and pushes the `gh-pages` branch.
3. In the repo: **Settings → Pages → Build and deployment → Source: "Deploy from a branch"**,
   Branch: **`gh-pages`**, folder **`/ (root)`** → Save.
4. Set **visibility to internal/private** (Enterprise option "Private/Internal" Pages) so only company users can read it.
5. The URL appears on the same Settings → Pages screen. Later syncs only need `scripts/publish.sh --publish` or the 同步页面.

> `gh-pages` contains only the built HTML. Never publish customer-sensitive data; follow the AGENTS.md safety rules.

## Known Limitations

- **Shared EN/ZH search index (`mkdocs-static-i18n`):** With `reconfigure_search: true` in `mkdocs.yml`, `site/search/search_index.json` merges English and Chinese entries into a single index and deduplicates untranslated fallback pages (`RB-*`, `FF-*`, `SYS-*`, `MS-*`, `TSK-*`, `weekly-*`) to their root `/` URLs. Searching from `/zh/` and clicking a fallback hit navigates to the root `/` page shell rather than `/zh/...`, and translated index pages can appear alongside English ones in search results.
- **Dry-run site build scope (`scripts/publish.sh --dry-run`):** `ingest_email.py --dry-run` validates generated YAML front matter and schema before any live write or move to `raw/`, whereas `publish.sh --dry-run` runs `scripts/build.sh` against the existing `wiki/` files on disk rather than staging previewed `inbox/` drafts into a temporary MkDocs build.
