---
mode: agent
description: "Scenario B: Ingest a reviewed Firefighting (FF) file (.eml/.msg/.pdf) from inbox/ into wiki/07-maintenance/ff/ and archive the original to raw/."
---

Follow `AGENTS.md` strictly (FAKE DATA ONLY, immutable `raw/`, never overwrite existing `raw/` files).

## Steps
1. List files in `inbox/` (ignore `.gitkeep` and `inbox/processing/`) to identify the FF file (`.eml`, `.msg`, or `.pdf`).
2. Preview the extraction and auto-linked draft first:
   ```bash
   .venv/bin/python scripts/ingest_email.py inbox/<filename> --kind ff --dry-run
   ```
3. Run the ingester (or batch ingest all pending files with `--all`):
   ```bash
   .venv/bin/python scripts/ingest_email.py inbox/<filename> --kind ff
   # or: .venv/bin/python scripts/ingest_email.py --all
   ```
   This writes normalized extracted text to `inbox/processing/<stem>.txt`, creates `wiki/07-maintenance/ff/FF-YYYY-NNNN.md` with complete front matter (`source_format`, `source_file`, `SYS-*` and related `FF-*`/`RB-*` links, computed `recurrence`), and moves the original to `raw/` (failing cleanly on name clash).
4. Review the generated FF page (refine `root_cause`, `time_to_resolve`, or update older recurring FF pages if suggested by the ingester), and cite the archived original only in backticks (`` `raw/<filename>` ``). Never hand-edit `mkdocs.yml` nav or `wiki/07-maintenance/index*.md` tables (`scripts/sync_nav.py` updates them automatically).
5. Run `bash scripts/build.sh` and verify zero errors and zero warnings.
