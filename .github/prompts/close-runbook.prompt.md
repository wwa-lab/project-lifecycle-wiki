---
mode: agent
description: "Scenario A (Phase 2): Close an open draft Runbook (RB-NNNN) across beacon-ops or projects/<id>/ using human-fed read-only query results and final resolution."
---

Follow `AGENTS.md` strictly (FAKE DATA ONLY, agent NEVER touches production).

## Steps
1. Save the sanitized read-only query results provided by the human operator into `inbox/processing/<RB-NNNN>-result.txt`.
2. Run `scripts/close_runbook.py` (locates `RB-NNNN.md` under `wiki/07-maintenance/runbooks/` or `wiki/projects/<project-id>/runbooks/`):
   ```bash
   .venv/bin/python scripts/close_runbook.py RB-NNNN \
     --result-file inbox/processing/<RB-NNNN>-result.txt \
     --resolution "<final resolution summary>" \
     --ttr <hours> \
     --root-cause "<verified root cause>" \
     [--received YYYY-MM-DD] \
     [--uses <asset-id>]
   ```
   This fills `## Result fed back` and `## Resolution`, sets `status: closed`, removes `draft` and review tokens, records `uses`/`received`, syncs `.zh.md` sibling metadata if present, and validates front matter atomically.
3. Update `## Investigation steps`, `## Suggested queries (read-only, human executes)`, or `## Prevention` in the runbook file if additional details were discovered, and verify both EN/ZH versions before promoting if needed via `.venv/bin/python scripts/promote_entry.py RB-NNNN --received YYYY-MM-DD --published YYYY-MM-DD`.
4. Do not hand-edit `mkdocs.yml` or generated portal/maintenance blocks; run `bash scripts/build.sh` (which validates metadata, builds portal/MI, runs strict MkDocs, and runs `check_dlp.py` + `scripts/dev/verify_build_output.py`).
