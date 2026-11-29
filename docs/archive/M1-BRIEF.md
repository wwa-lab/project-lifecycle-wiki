# M1 Brief — Scenario A + B ingest (prod-kb)

M0 is complete and passing (`bash scripts/build.sh` → validate → MI → weekly report → `mkdocs build --strict`, zero warnings).
Read `M0-BRIEF.md`, `AGENTS.md` and the existing scripts first. Plan reference: `PLAN-v0.2.html`, section 13, row "M1 场景 A + B":
1) Scenario A: go from a sample email to a closed-loop runbook (3–5 samples);
2) Scenario B: parse PDF / `.msg` / `.eml` from `inbox/` into the KB, linking to existing pages, originals moved to `raw/`;
3) MI page summarises FF per month, by system, recurring issues Top 10, average time to resolve (already exists — keep it working and include newly ingested pages).

## Hard rules (unchanged from M0)
- Work ONLY inside this directory. FAKE DATA ONLY: fictional systems (OPG / NBS / ACL or new clearly fictional ones), fictional people, `@example.com`, `Example Corp`. No real bank/company names, hostnames, IPs, account numbers.
- No sudo, no global installs, no network commands. The project `.venv` ALREADY has `extract-msg`, `pypdf`, `reportlab` installed (plus mkdocs-material, PyYAML). Do NOT run pip. Add these to `requirements.txt` (`extract-msg>=0.48`, `pypdf>=4`, `reportlab>=4` — reportlab under a "dev/sample generation" comment).
- Never add a git remote, never commit, never push.
- Never modify files already in `raw/` (immutable). Never overwrite an existing file in `raw/`; on name clash, stop with an error.

## Deliverables

### 1. `scripts/ingest_email.py` — real multi-format ingest
CLI:
```
.venv/bin/python scripts/ingest_email.py inbox/<file> [--kind ff|query] [--dry-run] [--no-move]
.venv/bin/python scripts/ingest_email.py --all [--kind auto]     # process every file in inbox/ (skip .gitkeep and inbox/processing/)
```
- Formats: `.eml` (stdlib `email`), `.msg` (`extract_msg`: subject, sender, date, body; attachments listed by name only), `.pdf` (`pypdf` text extraction; take subject/from/date from header lines like `Subject:` / `From:` / `Date:` if present, else title = first non-empty line, date = PDF metadata or file mtime).
- Write the normalised extracted text to `inbox/processing/<original-stem>.txt` (header block with source file, format, subject, from, date, then body). Add `inbox/processing/` to `.gitignore`? NO — keep it tracked-able but excluded from the site (it is outside `wiki/` anyway).
- `--kind auto` (default): classify as `ff` if subject/body contains "FF" / "Firefighting" / "Incident" style markers, otherwise `query`.
- `ff` → draft page `wiki/07-maintenance/ff/FF-YYYY-NNNN.md` (next free id for that year).
  `query` → draft runbook `wiki/07-maintenance/runbooks/RB-NNNN.md` (next free id) with sections:
  *Symptom / Business query*, *Investigation steps*, *Suggested queries (read-only, human executes)*, *Result fed back*, *Resolution*, *Prevention*, *Related* — unknown sections get a clear `TODO (human)` placeholder; agent never runs production actions.
- Front matter must be complete and valid per `validate_frontmatter.py` (all common + production fields). Drafts: `status: open`, tag `draft`, `time_to_resolve` from text if parsable (e.g. "resolved in 1.5 hours", "TTR: 45 min") else `0`, `recurrence` computed (see linking), `severity` from P1–P4 in text else `P3`, `root_cause` from a "Root cause:" line else `TBD`.
- Linking to existing pages: `system` inferred from known system codes AND by scanning `wiki/07-maintenance/systems/*.md` front matter (id/system/title) rather than a hard-coded list; add the `SYS-*` id to `links`. Find related existing FF/RB pages by same system + keyword overlap on title/root_cause/tags (simple token Jaccard, threshold documented); add their ids to `links`. If a related FF has the same root cause tokens, set `recurrence` = 1 + max(recurrence of related) and print a note suggesting the human bumps the older page (do not edit older pages automatically).
- The page body cites the archived original in backticks: `` `raw/<filename>` `` (no markdown link into raw/, so `--strict` stays clean), plus a short summary and the extracted body in a quoted block.
- After writing the page, move the original from `inbox/` to `raw/` (unless `--no-move` or `--dry-run`). `--dry-run` prints the draft to stdout and writes nothing.
- Print a final summary: source, format, kind, new page path, id, links, raw path.
- Clear non-zero exit + message on unsupported extension, unreadable file, or raw/ name clash.

### 2. Fake sample generator: `scripts/dev/make_fake_samples.py`
Creates clearly fictional inputs into `inbox/` (or a `--out` dir):
- `2026-11-24-ff-nbs-semaphore-recurrence.msg` (FF, system NBS, mentions P2, root cause, TTR) — a REAL Outlook `.msg` (OLE Compound File). `extract_msg` cannot write, so implement a minimal **MS-CFB v3 writer** in pure Python (512-byte sectors, FAT, directory entries, mini-stream for streams < 4096 bytes) that writes the MAPI streams `__substg1.0_0037001F` (subject), `__substg1.0_0C1A001F` (sender name), `__substg1.0_0C1F001F` (sender email), `__substg1.0_1000001F` (body), `__substg1.0_001A001F` (message class `IPM.Note`), and `__properties_version1.0` (with PR_CLIENT_SUBMIT_TIME 0x00390040 / PR_MESSAGE_DELIVERY_TIME 0x0E060040 as FILETIME), all strings UTF-16-LE. Verify by reading it back with `extract_msg.openMsg()` inside the script (assert subject/body match). If a fully correct writer proves impossible, report exactly why — do NOT fake a `.msg` by renaming another format.
- `2026-11-25-query-acl-statement-delay.msg` (business query, system ACL) — second `.msg` for scenario A.
- `2026-11-26-ff-opg-dns-cache-incident.pdf` (FF, OPG, P3) via `reportlab`, with `Subject:/From:/Date:` header lines and body; include a Chinese line using reportlab's built-in CID font `STSong-Light` so CJK extraction is exercised.
- `2026-11-27-query-opg-refund-status.pdf` (business query, OPG) for scenario A.
All content clearly fictional and labelled "FAKE DATA POC".

### 3. Scenario A closed loop
- `scripts/close_runbook.py RB-NNNN --result-file <txt> --resolution "<text>" [--ttr <hours>] [--root-cause "<text>"]`: appends the human-fed result into *Result fed back*, fills *Resolution*, sets `status: closed`, removes `draft` tag, sets `time_to_resolve` / `root_cause` if given. Keep all other front matter. Validate afterwards.
- Run the full loop on the two new query samples so the repo ends with **5 runbooks** (3 existing + 2 new), at least one of the new ones closed via `close_runbook.py` (use a small fake result text in `inbox/processing/`).

### 4. Scenario B
- Ingest the two FF samples (one `.msg`, one `.pdf`) so the repo ends with **7 FF entries**, originals in `raw/`, linked to SYS-* and related FF/RB pages.

### 5. Docs / prompts / MI
- Update `.github/prompts/ingest-ff-mail.prompt.md` and `new-query-case.prompt.md` to use the real commands (remove the M1 TODO text). Add `.github/prompts/close-runbook.prompt.md`.
- Update `AGENTS.md` (ingest workflow, inbox/processing, raw immutability, draft → closed lifecycle) and `README.md` (M1 usage).
- MI: make sure new pages appear; add an "Ingest source formats" table (count of pages by original format eml/msg/pdf, derived from a new optional front matter field `source_format` written by the ingester; validator must accept it as optional with enum `eml|msg|pdf|manual`). Add a "Draft / open items" list on the MI page linking open drafts.
- Validator: keep strict; allow optional `source_format` and `source_file`.

## Acceptance (run yourself, fix until all pass)
1. `.venv/bin/python scripts/dev/make_fake_samples.py` creates the 4 files; the `.msg` files round-trip through `extract_msg`.
2. `.venv/bin/python scripts/ingest_email.py --all` ingests all 4; `inbox/` is left with only `.gitkeep` and `processing/`; 4 originals now in `raw/`; 4 `.txt` files in `inbox/processing/`.
3. `close_runbook.py` closes one new runbook.
4. `bash scripts/build.sh` exit 0, `mkdocs build --strict` zero warnings.
5. `site/mi/index.html` shows 7 FF, the source-format table, and the drafts list.
6. Re-running ingest on a file whose name already exists in raw/ fails cleanly (test with `--dry-run` off on a copy; then clean up the copy).
7. `git remote -v` prints nothing.
Finish with a short summary: files created/changed, acceptance results, and any limitation.
