---
id: SYS-ACL
title: Atlas Customer Ledger (ACL)
nav_title: "ACL 客户总账"
project: beacon-ops
stage: 07-maintenance
type: system
system: ACL
date: 2026-11-27
published: 2026-11-27
received: 2026-11-20
status: in-progress
tags:
  - system
  - ledger
  - acl
links:
  - RB-0003
  - FF-2026-0004
---

# Atlas Customer Ledger (ACL)

> **Fake System Profile (`Example Corp`)** — 虚构客户总账与日间余额查询系统。

## 系统概览

- **系统编号：** `SYS-ACL` (`ACL`)
- **虚构主机：** `acl-primary-01.internal.example`（主库）、`acl-read-02.internal.example`（只读副本）
- **负责人：** Pat Placeholder (`pat.placeholder@example.com`)
- **核心职责：** 承接交易入账与批量过账，为门户与财务报表提供余额视图。

## 常见故障模式

1. 日间大批量入账期间，只读副本同步延迟（Replication Lag > 120s），造成门户查询余额短时落后于主库导出报表。

## 关联 Runbook 与 FF

- Runbook：[RB-0003 — ACL Intraday Balance Mismatch from Replica Lag](../runbooks/RB-0003.md)
- FF 记录：[FF-2026-0004 (2026-11-10)](../ff/FF-2026-0004.md)
