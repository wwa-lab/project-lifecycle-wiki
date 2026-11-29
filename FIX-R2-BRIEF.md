# Fix Brief — Code Review Round 2 (final fix round)

Source: `reviews/round-2.md`. Do not edit `reviews/round-1.md` or `reviews/round-2.md`.
Same hard rules as FIX-R1-BRIEF.md: stay in this directory, fake data only, no pip/network/sudo, no git remote/commit/push, no real gh-deploy, never modify existing files in `raw/`, do not leave test files in `inbox/` or `raw/`.

## Must fix (major)
- **R2-01** Stored XSS via front matter `title` / `nav_title` / `nav_title_en` and `mkdocs.yml` nav labels (MkDocs/Material render them unescaped into `<title>`, `.md-header__topic`, and the sidebar nav).
  Verified manually: an ingested email with subject `[FF] OPG <script>alert(1)</script> [click](http://evil.example) | pipe` produced a raw `<script>alert(1)</script>` in `<title>`, the header topic and the nav of the built site.
  Fix in depth: (a) in `ingest_email.py` (and anything else that derives titles: `weekly_report.py`, `close_runbook.py`, `short_nav_title`) strip/neutralise `<`, `>` and control characters when deriving `title`/`nav_title`, and truncate AFTER sanitising; (b) `sync_nav.py` must sanitise nav labels it writes to `mkdocs.yml`; (c) `scripts/mkdocs_hooks.py` adds `on_nav` / `on_page_context` (or equivalent) hooks that HTML-escape nav item titles and page titles at render time, without mutating source files and without double-escaping normal text like `&`; (d) `validate_frontmatter.py` rejects raw HTML tags in `title`/`nav_title`/`nav_title_en`.
- **R2-02** `close_runbook.py` section matching must be fence-aware (ignore `## ` lines inside ``` / ~~~ fences of the same char and ≥ length).
- **R2-03** `escape_md_text()` / `escape_md_inline()` must also neutralise `{` `}` (attr_list) and a leading `#`; review other Markdown extensions enabled in `mkdocs.yml` (attr_list, md_in_html, pymdownx.*) for similar bypasses.
- Extend `scripts/dev/test_escaping.py` to cover R2-01 (build-level check: generate a page with the hostile subject in a TEMP copy of the repo or temp docs dir, run a strict mkdocs build there, and assert no raw `<script` / `<img` / `<iframe` / `javascript:` href appears anywhere in the built HTML for that page, incl. `<title>`, header and nav), R2-02 and R2-03 payloads. Clean up all temp dirs.

## Also fix (minor, if quota/time allows — majors first)
- R2-04 (bring the 4 older RB/FF pages to the current format, preserving curated content), R2-07 (contrast), R2-08 (sync_server frontend error/timer), R2-10 (TTR filter = status in resolved/closed; parity check; remove unused selector or emit lang).
- R2-05, R2-06, R2-09: document in README "Known limitations" if not fixed.

## Acceptance (run yourself)
1. `bash scripts/build.sh` exit 0, `mkdocs build --strict` zero warnings.
2. `bash scripts/publish.sh --dry-run` exit 0, no push, inbox not moved; `bash scripts/publish.sh --publish` refuses (no remote).
3. `.venv/bin/python scripts/dev/test_escaping.py` PASS including the new build-level XSS check.
4. `git remote -v` empty; raw/ unchanged; no `*.bak*`.
Finish with a table: ID | status | what changed (file:line), plus acceptance results.
