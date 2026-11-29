---
mode: agent
description: "Scenario A (Phase 2): Close an open draft Runbook (RB-NNNN) using human-fed read-only query results and final resolution."
---

Follow `AGENTS.md` strictly (FAKE DATA ONLY, agent NEVER touches production).

## Steps
1. Save the sanitized read-only query results provided by the human operator into `inbox/processing/<RB-NNNN>-result.txt`.
2. Run `scripts/close_runbook.py`:
   ```bash
   .venv/bin/python scripts/close_runbook.py RB-NNNN \
     --result-file inbox/processing/<RB-NNNN>-result.txt \
     --resolution "<final resolution summary>" \
     --ttr <hours> \
     --root-cause "<verified root cause>"
   ```
   This fills `## Result fed back` and `## Resolution`, sets `status: closed`, removes the `draft` tag, updates `time_to_resolve` / `root_cause`, and validates front matter.
3. Update `## Investigation steps`, `## Suggested queries (read-only, human executes)`, or `## Prevention` in `wiki/07-maintenance/runbooks/RB-NNNN.md` if additional details were discovered.
4. Do not hand-edit `mkdocs.yml` or `wiki/07-maintenance/index*.md` (`scripts/close_runbook.py` runs `scripts/sync_nav.py` automatically); run `bash scripts/build.sh` and verify zero errors and zero warnings.
