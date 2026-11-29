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
  - cross-project
links:
  - HUB-ROOT
  - SYS-OPG
  - SYS-NBS
  - SYS-ACL
  - RB-0001
  - RB-0002
  - RB-0003
  - RB-0004
---

# 07 生产维护 (Maintenance)

跨项目第 07 阶段（生产维护）聚合视图，汇总所有已配置项目中已确认的**系统台账**、**闭环 Runbook** 与 **FF 知识库**条目。

## 跨项目系统台账 (Systems) { #systems }

<!-- BEGIN GENERATED:SYSTEMS -->
| 项目 | ID | 系统代码 | 系统名称 | 阶段 | 状态 | 页面 |
| --- | --- | --- | --- | --- | --- | --- |
| 灯塔运维平台 | `SYS-ACL` | `ACL` | ACL 客户总账 | `07-maintenance` | <span class="kb-pill kb-status-in-progress">in-progress</span> | [SYS-ACL](systems/acl.md) |
| 港湾账本迁移 | `SYS-HLG` | `HLG` | 账本 API 服务 | `03-build` | <span class="kb-pill kb-status-in-progress">in-progress</span> | [SYS-HLG](../projects/harbor-ledger/SYS-HLG.md) |
| 灯塔运维平台 | `SYS-NBS` | `NBS` | NBS 批量调度 | `07-maintenance` | <span class="kb-pill kb-status-in-progress">in-progress</span> | [SYS-NBS](systems/nbs.md) |
| 灯塔运维平台 | `SYS-OPG` | `OPG` | OPG 支付网关 | `07-maintenance` | <span class="kb-pill kb-status-in-progress">in-progress</span> | [SYS-OPG](systems/opg.md) |
<!-- END GENERATED:SYSTEMS -->

## 闭环 Runbooks { #runbooks }

<!-- BEGIN GENERATED:RUNBOOKS -->
| 项目 | ID | 日期 | 标题 | 系统 | 严重度 | 状态 | 重复次数 | 页面 |
| --- | --- | ---: | --- | --- | --- | --- | ---: | --- |
| 灯塔运维平台 | `RB-0004` | 2026-11-25 | ACL 账单导出延迟 | `ACL` | <span class="kb-pill kb-sev-p3">P3</span> | <span class="kb-pill kb-status-closed">closed</span> | 1 | [RB-0004](runbooks/RB-0004.md) |
| 灯塔运维平台 | `RB-0003` | 2026-11-12 | ACL 副本延迟差异 | `ACL` | <span class="kb-pill kb-sev-p3">P3</span> | <span class="kb-pill kb-status-resolved">resolved</span> | 1 | [RB-0003](runbooks/RB-0003.md) |
| 灯塔运维平台 | `RB-0002` | 2026-10-28 | NBS 信号量残留锁 | `NBS` | <span class="kb-pill kb-sev-p2">P2</span> | <span class="kb-pill kb-status-resolved">resolved</span> | 2 | [RB-0002](runbooks/RB-0002.md) |
| 灯塔运维平台 | `RB-0001` | 2026-10-14 | OPG 连接池耗尽 | `OPG` | <span class="kb-pill kb-sev-p2">P2</span> | <span class="kb-pill kb-status-resolved">resolved</span> | 3 | [RB-0001](runbooks/RB-0001.md) |
<!-- END GENERATED:RUNBOOKS -->

## FF 知识库 { #firefighting }

<!-- BEGIN GENERATED:FF -->
| 项目 | ID | 日期 | 系统 | 严重度 | 状态 | 标题 | 页面 |
| --- | --- | ---: | --- | --- | --- | --- | --- |
| 灯塔运维平台 | `FF-2026-0005` | 2026-11-18 | `OPG` | <span class="kb-pill kb-sev-p1">P1</span> | <span class="kb-pill kb-status-resolved">resolved</span> | OPG 早高峰连接池饱和 | [FF-2026-0005](ff/FF-2026-0005.md) |
| 灯塔运维平台 | `FF-2026-0004` | 2026-11-10 | `ACL` | <span class="kb-pill kb-sev-p3">P3</span> | <span class="kb-pill kb-status-resolved">resolved</span> | ACL 日间副本延迟 | [FF-2026-0004](ff/FF-2026-0004.md) |
| 灯塔运维平台 | `FF-2026-0003` | 2026-10-29 | `NBS` | <span class="kb-pill kb-sev-p2">P2</span> | <span class="kb-pill kb-status-closed">closed</span> | NBS 日终批量锁阻塞 | [FF-2026-0003](ff/FF-2026-0003.md) |
| 灯塔运维平台 | `FF-2026-0002` | 2026-10-15 | `OPG` | <span class="kb-pill kb-sev-p2">P2</span> | <span class="kb-pill kb-status-closed">closed</span> | OPG 重试风暴超时 | [FF-2026-0002](ff/FF-2026-0002.md) |
| 灯塔运维平台 | `FF-2026-0001` | 2026-09-18 | `OPG` | <span class="kb-pill kb-sev-p2">P2</span> | <span class="kb-pill kb-status-closed">closed</span> | OPG 月末结算连接池耗尽 | [FF-2026-0001](ff/FF-2026-0001.md) |
<!-- END GENERATED:FF -->
