---
id: SKILL-0003
title: "research-digest"
nav_title: "research-digest"
nav_title_en: "research-digest"
type: skill
date: 2026-11-04
published: 2026-11-04
status: done
tags:
  - reuse
  - skill
scenarios:
  - research
---

# SKILL-0003: research-digest

> 虚构 POC 数据（`Example Corp`）。用于梳理系统台账、比对上下游接口差异并沉淀调研报告或主题学习笔记的 Agent Skill 契约。

## 1. 触发时机与绑定资产

- **触发时机：** 按 [FLOW-0001](FLOW-0001.md) 将调研资料整理为项目报告（`DSC-*`）或按主题归档的学习笔记（`KN-*`）时。
- **配套 Prompt：** [PR-0003（多来源比对）](PR-0003.md)。
- **配置来源：** `data/topics.yaml`、`data/scenarios.yaml`。
- **关联脚本：** `scripts/promote_entry.py`、`scripts/validate_frontmatter.py`、`scripts/build.sh`。

## 2. 输入 / 输出契约

- **输入：** 两份及以上脱敏资料（接口契约、批处理清单、系统简介）及明确的 `received` 日期。
- **输出：** 项目调研报告（`type: report`、`project`、`stage: 02-discovery`、`uses: [FLOW-0001, SKILL-0003]`）或学习笔记（`type: study | research-note | reference`、`topics` 来自 `data/topics.yaml`），内含一致项、差异点与待人工核实问题表。

## 3. 标准执行命令

```bash
# 1. 以 draft: true 与 status: open 起草报告或学习笔记
# 2. 校验 topics / project / uses 字段合法性
.venv/bin/python scripts/validate_frontmatter.py

# 3. 人工审校通过后执行上架脚本并构建
.venv/bin/python scripts/promote_entry.py DSC-0001 --project harbor-ledger --published 2026-11-10
bash scripts/build.sh
```

## 4. 安全与规范护栏

- 存在冲突或缺失信息时必须列为“待人工核实”，不得自行脑补主机名或接口字段。
- 全文仅使用虚构域名（`example.com`、`*.internal.example`）与合成 ID。

## 5. 已确认复用实例

- [DSC-0001](../projects/harbor-ledger/DSC-0001.md)（`harbor-ledger`） · [KN-0001](../learn/KN-0001.md) · [KN-0004](../learn/KN-0004.md)
