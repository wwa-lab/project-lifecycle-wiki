---
id: SKILL-0002
title: "release-notes"
nav_title: "release-notes"
nav_title_en: "release-notes"
type: skill
date: 2026-11-07
published: 2026-11-07
status: done
tags:
  - reuse
  - skill
scenarios:
  - release
---

# SKILL-0002: release-notes

> Fictional POC data (`Example Corp`). Agent skill contract for compiling release-night checklists, milestone RAG summaries, and multi-project weekly reports.

## 1. Trigger & Bound Repository Assets

- **Trigger:** When preparing a project release readiness pack under [SOP-0001](SOP-0001.md) or weekly delivery status reports.
- **Bound prompt template:** `.github/prompts/weekly-report.prompt.md`.
- **Prompt snippet:** [PR-0002 (`Draft a release checklist`)](PR-0002.md).
- **CLI scripts:** `scripts/weekly_report.py`, `scripts/validate_frontmatter.py`, `scripts/build.sh`.

## 2. Input / Output Contract

- **Inputs:** Confirmed `milestone` and `task` pages scoped by `project:` (e.g., `beacon-ops` or `harbor-ledger`), plus target `--week-ending YYYY-MM-DD`.
- **Outputs:**
  - Per-project weekly bundle under `wiki/projects/<project>/reports/` (`weekly-<project>-<date>.md`, `.email.txt`, `.html`) with `id: RPT-<PROJECT>-<date>`, `project`, `published`, and `links` to included milestones/tasks.
  - Release readiness checklist highlighting open `amber`/`red` risks, synthetic test gates, and rollback owner.

## 3. Execution Steps

```bash
# 1. Inspect project milestones/tasks and update status, actual_date, rag_status, risk
# 2. Generate project-isolated weekly report bundle
.venv/bin/python scripts/weekly_report.py --project harbor-ledger --week-ending 2026-11-27

# 3. Run full validation, portal build, and output verification
bash scripts/build.sh
```

## 4. Guardrails

- Never fabricate `actual_date` or suppress `at-risk` / `red` milestone flags (surface them explicitly in risk tables and homepage risk summaries).
- Never overwrite another project's weekly report — always pass `--project <project-id>`.

## 5. Confirmed References

- [RB-0002](../07-maintenance/runbooks/RB-0002.md) · [RPT-2026-11-27](../projects/beacon-ops/reports/weekly-2026-11-27.md) · [KN-0003](../learn/KN-0003.md)
