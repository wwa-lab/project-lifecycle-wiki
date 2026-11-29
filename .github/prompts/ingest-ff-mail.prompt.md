---
mode: agent
description: "Scenario B: Ingest a reviewed Firefighting (FF) file (.eml/.msg/.pdf) from inbox/ into wiki/07-maintenance/ff/ or wiki/projects/<id>/ff/ and archive the original to raw/."
---

Follow `AGENTS.md` strictly (FAKE DATA ONLY, immutable `raw/`, never overwrite existing `raw/` files).

## Steps
1. List files in `inbox/` (ignore `.gitkeep` and `inbox/processing/`) to identify the FF file (`.eml`, `.msg`, or `.pdf`), and select `--project <project-id>` from `data/projects.yaml` when not routing to the default project.
2. Preview extraction, project routing, and auto-linked draft first:
   ```bash
   .venv/bin/python scripts/ingest_email.py inbox/<filename> --kind ff [--project <project-id>] [--redact-excerpt] --dry-run
   ```
3. Run the ingester (or batch ingest with `--all`):
   ```bash
   .venv/bin/python scripts/ingest_email.py inbox/<filename> --kind ff [--project <project-id>] [--redact-excerpt]
   # or: .venv/bin/python scripts/ingest_email.py --all [--project <project-id>]
   ```
   This writes normalized text to `inbox/processing/<stem>.txt`, creates a `draft`-tagged `FF-YYYY-NNNN.md` under `wiki/07-maintenance/ff/` (default project) or `wiki/projects/<project-id>/ff/`, links `SYS-*`/`FF-*`/`RB-*`, sets `received` / `nav_title`, and archives the original to `raw/` (failing cleanly on name clash).
4. Review the generated FF page (refine `root_cause`, `time_to_resolve`, `nav_title`, sanitize excerpts before promoting, cite the archived original only in backticks `` `raw/<filename>` ``), and promote after human review:
   ```bash
   .venv/bin/python scripts/promote_entry.py FF-YYYY-NNNN --received YYYY-MM-DD --published YYYY-MM-DD [--project <project-id>] [--uses <asset-id>]
   ```
5. Never hand-edit `mkdocs.yml` nav or generated portal/maintenance blocks; run `bash scripts/build.sh` (plus `.venv/bin/python scripts/validate_frontmatter.py --require-raw` on the intake machine) and confirm DLP + `verify_build_output.py` pass.
