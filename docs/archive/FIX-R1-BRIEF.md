# Fix Brief — Code Review Round 1 (fix ALL findings F-01..F-16)

Source of findings: `reviews/round-1.md` (read it fully; it has file:line, why, and suggested fix for each).
Leo approved fixing all 16. Do not touch `reviews/round-1.md`.

## Hard rules (unchanged)
- Work ONLY inside this directory. Fake data only. No sudo, no global installs, **do not run pip** (the `.venv` already has `jieba` 0.42.1; add `jieba>=0.42` to `requirements.txt`). No network commands.
- Never add a git remote, never commit, never push, never run `mkdocs gh-deploy` for real. Never modify existing files in `raw/`.
- Backup `.bak*` files were already moved out of `wiki/` and `scripts/` to `../prod-kb-backups/` (F-14 partly done). Make sure no `*.bak*` remains under `wiki/` or `scripts/`, and add `*.bak*` to `.gitignore` and to mkdocs `exclude_docs`.

## Key requirements per finding (in addition to round-1.md's suggested fixes)
- **F-01** Chinese search: with jieba installed Material pre-segments Chinese; also configure a CJK-aware `plugins.search.separator` that still passes `--strict`. Acceptance: `site/zh/search/search_index.json` (or the built index used by /zh/) contains `连接池` as a searchable token/term so that a query for 连接池 matches at least one runbook/FF page.
- **F-02 + F-13** Escape untrusted text: email subject/sender/attachments/root_cause/body and `close_runbook.py --result-file` text must not be able to inject HTML or Markdown links. Render email bodies and operator results in fenced `text` code blocks (fence longer than any backtick run in the text); escape `<`, `>`, `&`, `[`, `]`, `|` (and newlines in table cells) in headings, bullets and generated tables in `ingest_email.py`, `close_runbook.py`, `build_mi.py`, `weekly_report.py`, `sync_nav.py` tables. YAML front matter values must stay valid (quote/escape). Add a small regression test script `scripts/dev/test_escaping.py` that builds a fake injection email (subject `<script>alert(1)</script> [x](http://evil.example) | pipe`, body with `<img src=https://evil.example/x.png>` and a markdown link) in a temp dir, runs the ingest renderer in dry-run, and asserts no raw `<script`, `<img` or unescaped link survives in the generated Markdown/HTML. Do not leave the test email in inbox/ or raw/.
- **F-03** Dark-mode RAG chart labels: introduce `--kb-bar-label-fg` (light: #ffffff; dark: a dark ink) or darken dark-mode bar fills, so every label/bar pair meets WCAG AA 4.5:1 in both themes. State the computed contrast ratios in your summary.
- **F-04** Average TTR (overall, per system, KPI strip, MI tables/charts, hub) excludes `status: open` items, items tagged `draft`, and `time_to_resolve <= 0`. Show the sample count n used.
- **F-05** Reorder `scripts/build.sh`: generate first (weekly_report → sync_nav), then validate_frontmatter, then build_mi (so MI counts include generated pages), then `mkdocs build --strict`. Keep `publish.sh` banner text consistent.
- **F-06** Publishing safety:
  - `publish.sh` must NEVER push unless BOTH a remote exists AND an explicit `--publish` flag (or `PRODKB_CONFIRM_PUBLISH=yes`) is given. Default = dry-run always. `--dry-run` stays supported.
  - In dry-run, ingest must not move files out of `inbox/` (run ingest with `--dry-run`, or skip ingest with a clear message) — make the behaviour explicit in the log.
  - Handle no-commit repos: if `git rev-parse HEAD` fails, refuse to publish with a clear message (do not use `{sha}` then).
  - Avoid the redundant second strict build where possible (e.g. `gh-deploy --dirty` or document why).
  - `sync_server.py`: the page offers **演练（Dry-run）** by default and a separate **发布** button that requires an explicit confirm step (a `confirm()` plus a typed confirmation word, e.g. type `PUBLISH`), sent as an extra header/body field; the server rejects publish requests without it and also when no remote exists. `同步知识库.command` runs dry-run by default and asks for typed confirmation before a real publish (only when a TTY is attached).
- **F-07** Stage-07 active highlight must actually render (put the class on the card `<li>` or use a wrapper/`:has()` selector that works), and put base `grid-template-columns` on `.grid.cards` (Material uses `display: contents` on the ul).
- **F-08** Right-aligned/nowrap rules must match what Python-Markdown emits (`style="text-align: right;"`), e.g. `[style*="text-align: right"]`.
- **F-09** Apply CJK typography rules to Chinese text on English fallback pages too (e.g. `:lang(zh)` on elements, add `lang="zh"` wrappers in generated Chinese sections, or apply CJK-safe rules globally: no italics for CJK, no negative tracking on headings containing CJK).
- **F-10** Validator: flag orphan `*.zh.md` without a default sibling; check type/stage/system parity between `.md` and `.zh.md`; only treat configured locales (en, zh) as translation suffixes; validate `system` against `systems/*.md` codes + `n/a`; check `source_file` exists on disk; reject empty `links: []` if links are required (or document).
- **F-11** `sync_server.py`: `errors="replace"`, try/except/finally so state always ends as success/failed, bounded log buffer.
- **F-12** `--kind auto`: smarter FF classification (e.g. subject markers like `[FF`, `Firefighting`, `FF Reviewed`, not any occurrence of "incident"); batch `--dry-run` must allocate distinct IDs; `make_fake_samples.py` must default to a scratch dir (not inbox/) or generate non-clashing names, and README must match.
- **F-13** also: fix `colspan` in `weekly_report.py` HTML tables; "Latest weekly report" link in hub/project index must be generated (latest file), not hardcoded.
- **F-14** As above (.bak removal + ignore/exclude).
- **F-15** Update `.github/prompts/*.prompt.md` and `copilot-instructions.md` (list close-runbook prompt; never hand-edit generated blocks; use scripts). Fix `design-ref/SKILL.md` / `SOURCE.txt` reference to the missing `upstream-SKILL.md` (update the notice to state upstream URL instead, do not fetch anything).
- **F-16** `close_runbook.py`: accept `RB-0004` or a path (normalize to name), assert `type == runbook`, validate before writing (write atomically); `.publish.lock` stores PID and recovers stale locks; `.command` guards `read` with `[[ -t 0 ]]`.

## Acceptance (run yourself; fix until all pass)
1. `bash scripts/build.sh` → exit 0, `mkdocs build --strict` zero warnings.
2. `bash scripts/publish.sh --dry-run` and `bash scripts/publish.sh` (no flags) → exit 0, both dry-run, no push attempted, inbox files not moved.
3. `bash scripts/publish.sh --publish` → refuses (no remote) with a clear message, non-zero or clean exit, no git changes.
4. `.venv/bin/python scripts/dev/test_escaping.py` → passes.
5. Search index for `/zh/` matches 连接池.
6. MI average TTR excludes open/draft/zero items (print new overall and per-system values in your summary).
7. No `*.bak*` under `wiki/` or `scripts/`; `git remote -v` empty.
Finish with a per-finding table: ID | status (fixed / partially / not fixed) | what changed (file:line).
