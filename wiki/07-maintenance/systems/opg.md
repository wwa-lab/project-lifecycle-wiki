---
id: SYS-OPG
title: Orion Payments Gateway (OPG)
nav_title: "OPG 支付网关"
project: beacon-ops
stage: 07-maintenance
type: system
system: OPG
date: 2026-11-27
published: 2026-11-27
received: 2026-11-14
uses:
  - FLOW-0001
status: in-progress
tags:
  - system
  - payments
  - opg
links:
  - RB-0001
  - FF-2026-0001
  - FF-2026-0002
  - FF-2026-0005
---

# Orion Payments Gateway (OPG)

> **Fake System Profile (`Example Corp`)** — 虚构支付网关与商户清结算入口服务。

## 系统概览

- **系统编号：** `SYS-OPG` (`OPG`)
- **虚构主机：** `opg-worker-01.internal.example`、`opg-db-01.internal.example`
- **负责人：** Alex Example (`alex.example@example.com`)
- **核心职责：** 接收实时支付请求与早间/月末批量清结算指令，调用下游 `ACL` 账本入账。

## 常见故障模式

1. 峰值批量波次或下游回调慢引发重试风暴，导致网关数据库连接池（60 连接上限）耗尽。
2. `pool_wait_ms > 5000` 触发 HTTP 504 Gateway Timeout。

## 关联 Runbook 与 FF

- Runbook：[RB-0001 — OPG Settlement DB Connection Pool Exhaustion](../runbooks/RB-0001.md)
- FF 记录：
  - [FF-2026-0001 (2026-09-18)](../ff/FF-2026-0001.md)
  - [FF-2026-0002 (2026-10-15)](../ff/FF-2026-0002.md)
  - [FF-2026-0005 (2026-11-18)](../ff/FF-2026-0005.md)
