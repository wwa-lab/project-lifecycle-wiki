---
mode: agent
description: "Scenario C: Update milestone/task front matter across project or projects/<id>/ and generate the weekly status report (Markdown, Outlook text, and standalone HTML)."
---

Follow `AGENTS.md` strictly (FAKE DATA ONLY).

## Steps
1. Review recent updates from the user and inspect canonical milestones and tasks for `--project <project-id>` across `wiki/project/` and `wiki/projects/<project-id>/`.
2. Update each changed milestone or task's YAML front matter (`status`, `actual_date`, `planned_date`, `rag_status`, `risk`, `date`, and body notes). Note that Chinese `.zh.md` siblings inherit metadata automatically when only `id`, `title`, optional `nav_title`, and body are kept.
3. Run the weekly report generator for the selected project and target week-ending Friday:
   ```bash
   .venv/bin/python scripts/weekly_report.py --project <project-id> --week-ending YYYY-MM-DD
   ```
   Newly generated reports set `received` alongside `date` and `published`.
4. Do not hand-edit generated blocks in `wiki/index*.md`, `wiki/project/index*.md`, `wiki/projects/*.md`, `wiki/mi/`, or `mkdocs.yml`.
5. Review and promote new reports as needed with `scripts/promote_entry.py`, then run `bash scripts/build.sh` to validate front matter, rebuild portal/MI, run DLP checks, build strict MkDocs, and verify output via `scripts/dev/verify_build_output.py`.
6. Report the paths of the three generated outputs:
   - `wiki/projects/<project-id>/reports/weekly-<project-id>-YYYY-MM-DD.md`
   - `wiki/projects/<project-id>/reports/weekly-<project-id>-YYYY-MM-DD.email.txt`
   - `wiki/projects/<project-id>/reports/weekly-<project-id>-YYYY-MM-DD.html`

For an existing historical report, `weekly_report.py` preserves its existing ID and filename stem.
