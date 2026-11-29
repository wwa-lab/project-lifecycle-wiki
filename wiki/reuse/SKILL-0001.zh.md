---
id: SKILL-0001
title: "runbook-writer"
nav_title: "runbook-writer"
nav_title_en: "runbook-writer"
type: skill
date: 2026-11-06
published: 2026-11-06
status: done
tags:
  - reuse
  - skill
scenarios:
  - incident
---

# SKILL-0001: runbook-writer

> 虚构 POC 数据（`Example Corp`）。将 `inbox/` 咨询与告警邮件整理为结构化只读 Runbook 及闭环故障记录的 Agent Skill 契约。

## 1. 触发时机与绑定资产

- **触发时机：** 按 [SOP-0002](SOP-0002.md) 分诊新入库问题，或收到人工只读查询反馈准备结案时。
- **绑定仓库模板：** `.github/prompts/new-query-case.prompt.md`、`.github/prompts/ingest-ff-mail.prompt.md`、`.github/prompts/close-runbook.prompt.md`。
- **配套 Prompt：** [PR-0001（把故障邮件整理成摘要）](PR-0001.md)。
- **关联脚本：** `scripts/ingest_email.py`、`scripts/close_runbook.py`、`scripts/promote_entry.py`、`scripts/validate_frontmatter.py`。

## 2. 输入 / 输出契约

- **输入：** `inbox/` 中的 `.eml` / `.msg` / `.pdf`（或 `inbox/processing/` 提取文本）、`data/projects.yaml` 中的目标项目、以及人工回填的脱敏结果 `inbox/processing/<RB-NNNN>-result.txt`。
- **输出：** 符合 Schema 的 `runbook` / `ff` 文档（含 `project`、`received`、`uses: [SOP-0002, SKILL-0001]`、`severity`、`root_cause`、`time_to_resolve`、`recurrence`），且 Runbook 具备完整 7 个二级标题。

## 3. 标准执行命令

```bash
# 1. 预览并入库生成草稿 Runbook
.venv/bin/python scripts/ingest_email.py inbox/<query-file> --kind query --dry-run
.venv/bin/python scripts/ingest_email.py inbox/<query-file> --kind query --project beacon-ops

# 2. 人工执行只读命令并保存 inbox/processing/RB-NNNN-result.txt 后结案：
.venv/bin/python scripts/close_runbook.py RB-NNNN \
  --result-file inbox/processing/RB-NNNN-result.txt \
  --resolution "确认批量入账波次结束后副本延迟回落至正常水位。" \
  --ttr 1.25 --root-cause "ACL 日间只读副本同步延迟"

# 3. 校验与全站构建
bash scripts/build.sh
```

## 4. 安全与规范护栏

- 建议查询严格限于 **只读 SQL / 只读 CLI**，禁止出现写操作或直接连接生产库命令。
- 引用 `raw/` 文件一律用反引号 `` `raw/...` ``，不要写成 Markdown 超链接，避免 `--strict` 断链报错。
- 勿手改 `mkdocs.yml` 导航或 `wiki/07-maintenance/index*.md` 自动生成表格。

## 5. 已确认复用实例

- [RB-0004](../07-maintenance/runbooks/RB-0004.md)（`beacon-ops`） · [TSK-0021](../projects/harbor-ledger/TSK-0021.md)（`harbor-ledger`） · [KN-0002](../learn/KN-0002.md)
