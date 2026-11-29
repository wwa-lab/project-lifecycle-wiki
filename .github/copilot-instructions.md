# Copilot Instructions

Read and follow [AGENTS.md](../AGENTS.md) as the **single source of truth** for this repository.

Quick reminders:
- **Fake data only:** Use only fictional systems (`OPG`, `NBS`, `ACL`), fictional people (`@example.com`), and synthetic IDs (`INC-DEMO-*`, `ACCT-DEMO-*`). Never introduce real company/customer data or secrets.
- **Human executes production:** Never execute or attempt to connect to production systems; only suggest read-only queries for a human to run.
- **Immutable `raw/`:** Never modify archived originals in `raw/`.
- **Validate & build:** After any wiki or script change, run `bash scripts/build.sh` and ensure `mkdocs build --strict` passes with zero warnings.
- **Never hand-edit generated blocks:** Do not manually edit `wiki/mi/`, `mkdocs.yml` nav blocks, `wiki/07-maintenance/index*.md` tables, `wiki/index*.md` KPI/latest-report blocks, or `wiki/project/index*.md` latest-report blocks; let `scripts/build.sh` (`weekly_report.py`, `sync_nav.py`, `build_mi.py`) regenerate them.
- **Reusable prompts:** See `.github/prompts/` for `ingest-ff-mail.prompt.md`, `new-query-case.prompt.md`, `close-runbook.prompt.md`, and `weekly-report.prompt.md`.
