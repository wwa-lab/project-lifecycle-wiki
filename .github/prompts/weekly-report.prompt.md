---
mode: agent
description: "Scenario C: Update milestone/task front matter and generate the weekly status report (Markdown, Outlook text, and standalone HTML)."
---

Follow `AGENTS.md` strictly (FAKE DATA ONLY).

## Steps
1. Review recent updates from the user and inspect canonical milestones and tasks for the selected project throughout `wiki/`.
2. Update each changed milestone or task's YAML front matter (`status`, `actual_date`, `planned_date`, `rag_status`, `risk`, `date`, and body notes).
3. Run the weekly report generator for the target Friday/week-ending date:
   ```bash
   .venv/bin/python scripts/weekly_report.py --project <project-id> --week-ending YYYY-MM-DD
   ```
4. Do not hand-edit `wiki/index*.md`, `wiki/project/index*.md`, or `mkdocs.yml` nav (`scripts/sync_nav.py` updates latest-report links and navigation automatically).
5. Run `bash scripts/build.sh` to validate front matter, refresh `wiki/mi/index.md`, and verify `mkdocs build --strict` passes with zero warnings.
6. Report the paths of the three generated outputs:
   - `wiki/project/reports/weekly-<project-id>-YYYY-MM-DD.md`
   - `wiki/project/reports/weekly-<project-id>-YYYY-MM-DD.email.txt`
   - `wiki/project/reports/weekly-<project-id>-YYYY-MM-DD.html`

For an existing historical report, use the paths printed by the generator.
