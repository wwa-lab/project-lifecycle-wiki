---
mode: agent
description: "Scenario A: Triage a production business query (.eml/.msg/.pdf), create a draft Runbook, propose read-only human-executed queries, and close via scripts/close_runbook.py."
---

Follow `AGENTS.md` strictly (FAKE DATA ONLY, agent NEVER touches production).

## Steps
1. Ingest the business query from `inbox/` as a draft runbook (choose `--project <project-id>` if not targeting the default project; add `--redact-excerpt` if excerpt sanitization is desired):
   ```bash
   .venv/bin/python scripts/ingest_email.py inbox/<filename> --kind query [--project <project-id>] [--redact-excerpt] --dry-run
   .venv/bin/python scripts/ingest_email.py inbox/<filename> --kind query [--project <project-id>] [--redact-excerpt]
   ```
   This writes normalized text to `inbox/processing/<stem>.txt`, creates `RB-NNNN.md` (`status: open`, `draft` tag) in `wiki/07-maintenance/runbooks/` or `wiki/projects/<project-id>/runbooks/`, and archives the original to `raw/`.
2. Search `wiki/` (systems, runbooks, FF entries, and `wiki/projects/*/`) for related symptoms, known root causes, and system context.
3. Refine `## Investigation steps` and `## Suggested queries (read-only, human executes)` in `RB-NNNN.md` — explicitly label every SQL/CLI command as **read-only** for the human operator to execute in production.
4. Wait for the human operator to execute the queries and save sanitized findings (`inbox/processing/<RB-NNNN>-result.txt`).
5. Close the runbook via `scripts/close_runbook.py` (see `.github/prompts/close-runbook.prompt.md`, optionally passing `--uses SKILL-0001 --received YYYY-MM-DD`), promote if needed via `scripts/promote_entry.py`, and run `bash scripts/build.sh`.
