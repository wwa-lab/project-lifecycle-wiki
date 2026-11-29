---
id: SKILL-0002
title: "release-notes"
nav_title: "release-notes"
nav_title_en: "release-notes"
type: skill
date: 2026-11-07
published: 2026-11-07
status: done
tags:
  - reuse
  - skill
scenarios:
  - release
---

# SKILL-0002: release-notes

> 虚构 POC 数据（`Example Corp`）。用于汇总发版检查单、里程碑 RAG 状态与多项目周报的 Agent Skill 契约。

## 1. 触发时机与绑定资产

- **触发时机：** 执行 [SOP-0001](SOP-0001.md) 整理发版就绪检查单，或按周汇总项目交付状态时。
- **绑定仓库模板：** `.github/prompts/weekly-report.prompt.md`。
- **配套 Prompt：** [PR-0002（生成发版检查单）](PR-0002.md)。
- **关联脚本：** `scripts/weekly_report.py`、`scripts/validate_frontmatter.py`、`scripts/build.sh`。

## 2. 输入 / 输出契约

- **输入：** 按 `project:` 归类的已确认里程碑与任务 front matter，以及 `--week-ending YYYY-MM-DD`。
- **输出：** 分项目隔离的周报文件包（存放于 `wiki/projects/<project>/reports/`，含 `weekly-<project>-<date>.md` / `.email.txt` / `.html`，ID 为 `RPT-<PROJECT>-<date>`），以及包含 `amber`/`red` 风险和回滚负责人的发版清单。

## 3. 标准执行命令

```bash
# 1. 更新对应项目里程碑与任务的 status、actual_date、rag_status、risk
# 2. 按项目生成互不覆盖的周报产物
.venv/bin/python scripts/weekly_report.py --project harbor-ledger --week-ending 2026-11-27

# 3. 执行全量校验、门户生成与构建产物门禁
bash scripts/build.sh
```

## 4. 安全与规范护栏

- 严禁虚构 `actual_date` 或隐藏 `at-risk` / `red` 风险条目。
- 始终通过 `--project <project-id>` 生成分项目周报，防止多项目同周文件相互覆盖。

## 5. 已确认关联条目

- [RB-0002](../07-maintenance/runbooks/RB-0002.md) · [RPT-2026-11-27](../projects/beacon-ops/reports/weekly-2026-11-27.md) · [KN-0003](../learn/KN-0003.md)
