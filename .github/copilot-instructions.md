# Copilot Instructions

Read and follow [AGENTS.md](../AGENTS.md) as the **single source of truth** for this repository.

Quick reminders:
- **Fake data only:** Use only fictional systems (`OPG`, `NBS`, `ACL`, `HLG`), fictional people (`@example.com`), and synthetic IDs (`INC-DEMO-*`, `ACCT-DEMO-*`). Never introduce real company/customer data or secrets.
- **Human executes production:** Never execute or attempt to connect to production systems; only suggest read-only queries for a human to run.
- **Immutable `raw/`:** Never modify archived originals in `raw/`.
- **Inherited `.zh.md` metadata:** A Chinese sibling only needs its matching `id`, translated `title`, optional display labels (`nav_title`), and body; workflow, link, and type fields inherit from the primary `.md` page.
- **Promote & verify:** Use `scripts/promote_entry.py` after reviewing drafts, keep `PRODKB_SITE_URL` configured for intranet builds, run `bash scripts/build.sh`, and run `.venv/bin/python scripts/validate_frontmatter.py --require-raw` on the intake machine.
- **Never hand-edit generated blocks:** Do not manually edit `wiki/mi/`, `mkdocs.yml` nav blocks, `wiki/index*.md`, `wiki/projects/*.md`, stage `01`–`06` indexes, `wiki/{learn,reuse,scenarios,evidence}/index*.md`, `wiki/07-maintenance/index*.md` tables, or `wiki/projects/index*.md` generated blocks; let `scripts/build.sh` (`weekly_report.py`, `build_portal.py`, `sync_nav.py`, `build_mi.py`) regenerate them.
- **Reusable prompts:** See `.github/prompts/` for `ingest-ff-mail.prompt.md`, `new-query-case.prompt.md`, `close-runbook.prompt.md`, and `weekly-report.prompt.md` (aligned with `wiki/reuse/PR-*.md`).
