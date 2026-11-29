---
id: SYS-HLG
title: 账本 API 服务
nav_title: "账本 API 服务"
nav_title_en: Ledger API service
project: harbor-ledger
stage: 03-build
type: system
system: HLG
date: 2026-11-25
received: 2026-11-18
published: 2026-11-25
uses:
  - SOP-0001
status: in-progress
tags:
  - system
  - ledger
  - harbor-ledger
links:
  - IDX-03-BUILD
  - DSC-0002
  - TSK-0021
---

# SYS-HLG: 账本 API 服务

> 虚构 POC 数据（`Example Corp`）——**港湾账本迁移**建设中的核心账本 API 服务。

- **系统编号：** `HLG`
- **所属阶段：** [03 建设](../../03-build/index.md)
- **虚构主机：** `hlg-api-01.internal.example`、`hlg-db-01.internal.example`
- **负责人：** Jordan Demo (`jordan.demo@example.com`)
- **收到材料 / 发布：** `2026-11-18` / `2026-11-25`
- **引用资产：** `SOP-0001`

## 人机协作记录

- **复用资产协同：** 按 [SOP-0001](../../reuse/SOP-0001.md) 完成系统台账规范化录入，并通过前端字段门闩校验虚构主机域名（`*.internal.example`）。
- **人工审核确认：** `Jordan Demo` 复核系统代号 `HLG`、接口来源 [DSC-0002](DSC-0002.md) 及子任务 [TSK-0021](TSK-0021.md) 后于 `2026-11-25` 确认发布。
