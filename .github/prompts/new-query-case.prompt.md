---
mode: agent
description: "Scenario A: Triage a production business query (.eml/.msg/.pdf), create a draft Runbook, propose read-only human-executed queries, and close the loop via scripts/close_runbook.py."
---

Follow `AGENTS.md` strictly (FAKE DATA ONLY, agent NEVER touches production).

## Steps
1. Ingest the business query from `inbox/` as a draft runbook:
   ```bash
   .venv/bin/python scripts/ingest_email.py inbox/<filename> --kind query --dry-run
   .venv/bin/python scripts/ingest_email.py inbox/<filename> --kind query
   ```
   This writes normalized text to `inbox/processing/<stem>.txt`, creates `wiki/07-maintenance/runbooks/RB-NNNN.md` (`status: open`, `draft` tag) with all 7 required sections, and archives the original to `raw/`.
2. Search `wiki/07-maintenance/systems/`, `wiki/07-maintenance/runbooks/`, and `wiki/07-maintenance/ff/` for related symptoms, known root causes, and system context.
3. Refine `## Investigation steps` and `## Suggested queries (read-only, human executes)` in `RB-NNNN.md` — explicitly label every SQL/CLI command as **read-only** for the human operator to execute in production.
4. Wait for the human operator to execute the queries and save/paste sanitized findings (`inbox/processing/<RB-NNNN>-result.txt`).
5. Close the runbook using `scripts/close_runbook.py` (see `.github/prompts/close-runbook.prompt.md`), never hand-edit generated `mkdocs.yml` nav or `wiki/07-maintenance/index*.md` blocks, and run `bash scripts/build.sh` to validate and rebuild.
