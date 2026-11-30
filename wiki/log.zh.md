---
id: LOG-WIKI
title: 过程日志
---

# 过程日志

只追加、不改写的 agent 操作记录。新条目加在文末。可用 `^## \[` 检索。

本页不进侧栏。站点上新到旧、并带打分卡表的发布页见 [过程记录](process/index.md)。已发布知识在 `wiki/` 与 Pages 站点。

格式：`## [YYYY-MM-DD] <action> | <摘要>`，下一行写日期、动作、内容和结果链接。动作取值：`ingest`、`promote`、`report`、`review`、`publish`。

`wiki/` 之外的路径（打分卡、复盘）用反引号标出，避免 MkDocs 解析为站内链接。

## [2026-11-29] publish | 首页 H-01–H-11 发布到 Pages

2026-11-29 | publish | 首页任务 H-01–H-11 合入 `feature/homepage-v0.2.1`（`3d4d173`），并于 Asia/Shanghai 23:02 以 `e437fb0` 发布到 Pages | `gh-pages` commit `e437fb0`

## [2026-11-29] review | Carbon 基线：69

2026-11-29 | review | 对当时站点的 Carbon 基线评分，总分 69 | `docs/agent-runs/2026-11-30-carbon/scorecard-carbon.md`

## [2026-11-30] review | Carbon 第 1 轮：85

2026-11-30 | review | 第 1 轮修复后复评，69 → 85 | `docs/agent-runs/2026-11-30-carbon/scorecard-carbon-r1.md`

## [2026-11-30] review | Carbon 第 2 轮：89

2026-11-30 | review | 第 2 轮修复后复评，85 → 89 | `docs/agent-runs/2026-11-30-carbon/scorecard-carbon-r2.md`

## [2026-11-30] publish | 从 36fcbf1 发布 Pages（89 分）

2026-11-30 | publish | 将 89 分版本 `36fcbf1` 于 Asia/Shanghai 07:23 发布为 `409ff4c` | `gh-pages` commit `409ff4c`

## [2026-11-30] report | 周报挪到各项目目录

2026-11-30 | report | 周报从 `wiki/project/reports/` 迁至 `wiki/projects/<id>/reports/`；当前灯塔运维周报为 [2026-11-27 周报](projects/beacon-ops/reports/weekly-2026-11-27.md) | [weekly-2026-11-27](projects/beacon-ops/reports/weekly-2026-11-27.md)

## [2026-11-30] publish | 带旧周报跳转的 Pages 发布

2026-11-30 | publish | 旧周报 URL 已加跳转；于 Asia/Shanghai 07:49 将 `f1168ea` 发布为 `0e13297` | `gh-pages` commit `0e13297`

## [2026-11-30] publish | 从 e706e7c 发布 Pages（目录调整）

2026-11-30 | publish | 将含过程日志、agent-run 文档、以及 `wiki/project/` 并入 `wiki/projects/beacon-ops/` 的 `e706e7c` 于 Asia/Shanghai 13:48 发布为 `3e828e4` | `gh-pages` commit `3e828e4`

## [2026-11-30] publish | 从 70e8675 发布 Pages（plumbing、过程记录、离线资源）

2026-11-30 | publish | 将含 git plumbing 发布、过程记录页与离线自包含资源的 `70e8675` 于 Asia/Shanghai 14:43 发布为 `f496150` | `gh-pages` commit `f496150`

## [2026-11-30] docs | README 通俗快速开始

2026-11-30 | docs | 在 `README.md` / `README.zh-CN.md` 增加通俗快速开始（看站点、投递文件、构建与演练发布），并修正过时的构建步骤、证据列表头和目录说明
