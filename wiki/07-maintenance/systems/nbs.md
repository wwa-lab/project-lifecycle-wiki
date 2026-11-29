---
id: SYS-NBS
title: Nimbus Batch Scheduler (NBS)
nav_title: "NBS 批量调度"
project: beacon-ops
stage: 07-maintenance
type: system
system: NBS
date: 2026-11-27
published: 2026-11-27
received: 2026-11-18
status: in-progress
tags:
  - system
  - batch
  - nbs
links:
  - RB-0002
  - FF-2026-0003
---

# Nimbus Batch Scheduler (NBS)

> **Fake System Profile (`Example Corp`)** — 虚构日终批量调度与依赖锁管理平台。

## 系统概览

- **系统编号：** `SYS-NBS` (`NBS`)
- **虚构主机：** `nbs-ctrl-02.internal.example`
- **负责人：** Sam Sample (`sam.sample@example.com`)
- **核心职责：** 编排日终批量作业链（如 `EOD-PREP-04` → `EOD-BATCH-09`），维护作业信号量锁（如 `LOCK_NBS_EOD_LEDGER_09`）。

## 常见故障模式

1. 上游任务异常中止未触发 `release` 钩子，导致信号量锁长期处于 `HELD` 状态。
2. 下游批处理作业停滞在 `WAITING_LOCK`。

## 关联 Runbook 与 FF

- Runbook：[RB-0002 — NBS EOD Batch Stuck on Stale Semaphore Lock](../runbooks/RB-0002.md)
- FF 记录：[FF-2026-0003 (2026-10-29)](../ff/FF-2026-0003.md)
