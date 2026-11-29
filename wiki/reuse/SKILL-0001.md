---
id: SKILL-0001
title: "runbook-writer"
nav_title: "runbook-writer"
nav_title_en: "runbook-writer"
type: skill
date: 2026-11-06
published: 2026-11-06
status: done
tags:
  - reuse
  - skill
scenarios:
  - incident
---

# SKILL-0001: runbook-writer

> Fictional POC data (`Example Corp`). Agent skill contract for converting `inbox/` queries and incident records into structured, read-only Runbooks and closed-loop postmortems.

## 1. Trigger & Bound Repository Assets

- **Trigger:** When triaging an incoming query/incident under [SOP-0002](SOP-0002.md) or closing a draft Runbook after operator feedback.
- **Bound prompt templates:** `.github/prompts/new-query-case.prompt.md`, `.github/prompts/ingest-ff-mail.prompt.md`, `.github/prompts/close-runbook.prompt.md`.
- **Prompt snippet:** [PR-0001 (`Summarize an incident mail`)](PR-0001.md).
- **CLI scripts:** `scripts/ingest_email.py`, `scripts/close_runbook.py`, `scripts/promote_entry.py`, `scripts/validate_frontmatter.py`.

## 2. Input / Output Contract

- **Inputs:**
  - `.eml` / `.msg` / `.pdf` in `inbox/` (or normalized `.txt` in `inbox/processing/`).
  - Target `project` from `data/projects.yaml` and existing system ledger (`type: system`).
  - Optional sanitized operator query output in `inbox/processing/<RB-NNNN>-result.txt`.
- **Outputs:**
  - Draft or closed Markdown file with `type: runbook` (or `ff`), `project`, `stage: 07-maintenance`, `received`, `uses: [SOP-0002, SKILL-0001]`, `severity`, `root_cause`, `time_to_resolve`, `recurrence`, `source_format`, `source_file`.
  - Required Runbook sections: `Symptom / Business query`, `Investigation steps`, `Suggested queries (read-only, human executes)`, `Result fed back`, `Resolution`, `Prevention`, `Related`.

## 3. Execution Steps

```bash
# 1. Preview & ingest incoming query into draft Runbook
.venv/bin/python scripts/ingest_email.py inbox/<query-file> --kind query --dry-run
.venv/bin/python scripts/ingest_email.py inbox/<query-file> --kind query --project beacon-ops

# 2. After human runs read-only queries and saves inbox/processing/RB-NNNN-result.txt:
.venv/bin/python scripts/close_runbook.py RB-NNNN \
  --result-file inbox/processing/RB-NNNN-result.txt \
  --resolution "Verified replica lag cleared after bulk posting wave." \
  --ttr 1.25 --root-cause "ACL intraday read-replica lag"

# 3. Validate & build site with output gate
bash scripts/build.sh
```

## 4. Guardrails

- Propose **SELECT / read-only CLI** checks only — never `INSERT`/`UPDATE`/`DELETE` or live host SSH commands.
- Cite `raw/...` paths in backticks (never Markdown hyperlinks) so `mkdocs build --strict` passes.
- Do not hand-edit `mkdocs.yml` nav or `wiki/07-maintenance/index*.md` tables.

## 5. Confirmed Adoptions

- [RB-0004](../07-maintenance/runbooks/RB-0004.md) (`beacon-ops`) · [TSK-0021](../projects/harbor-ledger/TSK-0021.md) (`harbor-ledger`) · [KN-0002](../learn/KN-0002.md)
