---
id: IDX-07-MAINTENANCE
title: 07 生产维护 (Maintenance)
nav_title: 07 生产维护
nav_title_en: 07 Maintenance
stage: 07-maintenance
type: stage-index
system: n/a
date: 2026-11-27
status: in-progress
tags:
  - sdlc
  - maintenance
  - runbook
  - ff
links:
  - HUB-ROOT
  - SYS-OPG
  - SYS-NBS
  - SYS-ACL
  - RB-0001
  - RB-0002
  - RB-0003
  - RB-0004
  - RB-0005
  - FF-2026-0006
  - FF-2026-0007
---

# 07 生产维护 (Maintenance)

v1 优先跑通的核心板块，涵盖 **场景 A（生产 Query 闭环 Runbook）** 与 **场景 B（FF 邮件知识库）**，并按虚构系统台账串联关联。

## 虚构系统台账 (Systems)

| ID | 系统代码 | 系统名称 | 状态 | 页面 |
| --- | --- | --- | --- | --- |
| `SYS-OPG` | `OPG` | Orion Payments Gateway (OPG) | <span class="kb-pill kb-status-in-progress">in-progress</span> | [OPG 系统页](systems/opg.md) |
| `SYS-NBS` | `NBS` | Nimbus Batch Scheduler (NBS) | <span class="kb-pill kb-status-in-progress">in-progress</span> | [NBS 系统页](systems/nbs.md) |
| `SYS-ACL` | `ACL` | Atlas Customer Ledger (ACL) | <span class="kb-pill kb-status-in-progress">in-progress</span> | [ACL 系统页](systems/acl.md) |

## 闭环 Runbooks（场景 A） { #runbooks }

<!-- BEGIN GENERATED:RUNBOOKS -->
| ID | 日期 | 标题 | 系统 | 严重度 | 状态 | 重复次数 | 页面 |
| --- | ---: | --- | --- | --- | --- | ---: | --- |
| `RB-0005` | 2026-11-27 | OPG 退款状态查询 | `OPG` | <span class="kb-pill kb-sev-p3">P3</span> | <span class="kb-pill kb-status-open">open</span> | 1 | [RB-0005](runbooks/RB-0005.md) |
| `RB-0004` | 2026-11-25 | ACL 账单导出延迟 | `ACL` | <span class="kb-pill kb-sev-p3">P3</span> | <span class="kb-pill kb-status-closed">closed</span> | 1 | [RB-0004](runbooks/RB-0004.md) |
| `RB-0003` | 2026-11-12 | ACL 副本延迟差异 | `ACL` | <span class="kb-pill kb-sev-p3">P3</span> | <span class="kb-pill kb-status-resolved">resolved</span> | 1 | [RB-0003](runbooks/RB-0003.md) |
| `RB-0002` | 2026-10-28 | NBS 信号量残留锁 | `NBS` | <span class="kb-pill kb-sev-p2">P2</span> | <span class="kb-pill kb-status-resolved">resolved</span> | 2 | [RB-0002](runbooks/RB-0002.md) |
| `RB-0001` | 2026-10-14 | OPG 连接池耗尽 | `OPG` | <span class="kb-pill kb-sev-p2">P2</span> | <span class="kb-pill kb-status-resolved">resolved</span> | 3 | [RB-0001](runbooks/RB-0001.md) |
<!-- END GENERATED:RUNBOOKS -->

## Firefighting 知识库（场景 B） { #firefighting }

<!-- BEGIN GENERATED:FF -->
| ID | 日期 | 系统 | 严重度 | 状态 | 标题 | 页面 |
| --- | ---: | --- | --- | --- | --- | --- |
| `FF-2026-0007` | 2026-11-26 | `OPG` | <span class="kb-pill kb-sev-p3">P3</span> | <span class="kb-pill kb-status-open">open</span> | OPG DNS 缓存过期 | [FF-2026-0007](ff/FF-2026-0007.md) |
| `FF-2026-0006` | 2026-11-24 | `NBS` | <span class="kb-pill kb-sev-p2">P2</span> | <span class="kb-pill kb-status-open">open</span> | NBS 信号量锁复发 | [FF-2026-0006](ff/FF-2026-0006.md) |
| `FF-2026-0005` | 2026-11-18 | `OPG` | <span class="kb-pill kb-sev-p1">P1</span> | <span class="kb-pill kb-status-resolved">resolved</span> | OPG 早高峰连接池饱和 | [FF-2026-0005](ff/FF-2026-0005.md) |
| `FF-2026-0004` | 2026-11-10 | `ACL` | <span class="kb-pill kb-sev-p3">P3</span> | <span class="kb-pill kb-status-resolved">resolved</span> | ACL 日间副本延迟 | [FF-2026-0004](ff/FF-2026-0004.md) |
| `FF-2026-0003` | 2026-10-29 | `NBS` | <span class="kb-pill kb-sev-p2">P2</span> | <span class="kb-pill kb-status-closed">closed</span> | NBS 日终批量锁阻塞 | [FF-2026-0003](ff/FF-2026-0003.md) |
| `FF-2026-0002` | 2026-10-15 | `OPG` | <span class="kb-pill kb-sev-p2">P2</span> | <span class="kb-pill kb-status-closed">closed</span> | OPG 重试风暴超时 | [FF-2026-0002](ff/FF-2026-0002.md) |
| `FF-2026-0001` | 2026-09-18 | `OPG` | <span class="kb-pill kb-sev-p2">P2</span> | <span class="kb-pill kb-status-closed">closed</span> | OPG 月末结算连接池耗尽 | [FF-2026-0001](ff/FF-2026-0001.md) |
<!-- END GENERATED:FF -->
