---
id: LOG-WIKI
title: Process log
nav_title: Process log
nav_title_en: Process log
type: hub
date: 2026-11-30
status: in-progress
tags:
  - log
  - process
links:
  - HUB-ROOT
source_format: manual
---

# Process log

Append-only record of agent actions. Newest entries go at the bottom. Grep with `^## \[`.

This page is intentionally not in the sidebar. A newest-first published view, including agent-run scorecards, is built at [Process log](process/index.md). Published knowledge lives under `wiki/` and on the Pages site.

Format: `## [YYYY-MM-DD] <action> | <what>` followed by one line with date, action, what, and a result link. Actions: `ingest`, `promote`, `report`, `review`, `publish`.

Paths outside `wiki/` (scorecards, retros) are shown in backticks so MkDocs does not need to resolve them.

## [2026-11-29] publish | Homepage H-01–H-11 live on Pages

2026-11-29 | publish | Homepage tasks H-01–H-11 landed on `feature/homepage-v0.2.1` (`3d4d173`) and were published to Pages as `e437fb0` at 23:02 Asia/Shanghai | `gh-pages` commit `e437fb0`

## [2026-11-29] review | Carbon baseline: 69

2026-11-29 | review | Carbon baseline scoring of the then-current site, overall 69 | `docs/agent-runs/2026-11-30-carbon/scorecard-carbon.md`

## [2026-11-30] review | Carbon round 1: 85

2026-11-30 | review | Carbon rescoring after round-1 fixes, 69 → 85 | `docs/agent-runs/2026-11-30-carbon/scorecard-carbon-r1.md`

## [2026-11-30] review | Carbon round 2: 89

2026-11-30 | review | Carbon rescoring after round-2 fixes, 85 → 89 | `docs/agent-runs/2026-11-30-carbon/scorecard-carbon-r2.md`

## [2026-11-30] publish | Pages from 36fcbf1 (score 89)

2026-11-30 | publish | Published the 89-point tree `36fcbf1` to GitHub Pages as `409ff4c` at 07:23 Asia/Shanghai | `gh-pages` commit `409ff4c`

## [2026-11-30] report | Weekly reports moved under projects

2026-11-30 | report | Weekly reports moved from `wiki/project/reports/` to `wiki/projects/<id>/reports/`; current beacon-ops report is [Weekly Report 2026-11-27](projects/beacon-ops/reports/weekly-2026-11-27.md) | [weekly-2026-11-27](projects/beacon-ops/reports/weekly-2026-11-27.md)

## [2026-11-30] publish | Pages with weekly-report redirects

2026-11-30 | publish | Legacy weekly-report URLs now redirect; published `f1168ea` to Pages as `0e13297` at 07:49 Asia/Shanghai | `gh-pages` commit `0e13297`

## [2026-11-30] publish | Pages from e706e7c (directory restructure)

2026-11-30 | publish | Published the directory-restructure tree `e706e7c` (process log, agent-run docs, `wiki/project/` merged into `wiki/projects/beacon-ops/`) to Pages as `3e828e4` at 13:48 Asia/Shanghai | `gh-pages` commit `3e828e4`

## [2026-11-30] publish | Pages from 70e8675 (plumbing, process log, offline)

2026-11-30 | publish | Published `70e8675` (git-plumbing gh-pages deploy, process-record page, and offline-safe assets) to Pages as `f496150` at 14:43 Asia/Shanghai | `gh-pages` commit `f496150`

## [2026-11-30] docs | README ELI5 Quick Start

2026-11-30 | docs | Added a plain-language Quick Start to `README.md` / `README.zh-CN.md` (view the site, ingest a file, build and dry-run publish) and corrected stale build-step, evidence-column, and layout notes
