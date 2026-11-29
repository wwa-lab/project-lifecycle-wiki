---
id: IDX-07-MAINTENANCE
title: 07 Maintenance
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

# 07 Maintenance

Primary active workspace in v1, covering **Scenario A (Closed-Loop Query Runbooks)** and **Scenario B (Firefighting Knowledge Base)**, cross-linked through the fictional system ledger.

## Fictional System Ledger (Systems)

| ID | Code | System Name | Status | Page |
| --- | --- | --- | --- | --- |
| `SYS-OPG` | `OPG` | Orion Payments Gateway (OPG) | <span class="kb-pill kb-status-in-progress">in-progress</span> | [OPG Profile](systems/opg.md) |
| `SYS-NBS` | `NBS` | Nimbus Batch Scheduler (NBS) | <span class="kb-pill kb-status-in-progress">in-progress</span> | [NBS Profile](systems/nbs.md) |
| `SYS-ACL` | `ACL` | Atlas Customer Ledger (ACL) | <span class="kb-pill kb-status-in-progress">in-progress</span> | [ACL Profile](systems/acl.md) |

## Closed-Loop Runbooks (Scenario A) { #runbooks }

<!-- BEGIN GENERATED:RUNBOOKS -->
| ID | Date | Title | System | Severity | Status | Recurrence | Page |
| --- | ---: | --- | --- | --- | --- | ---: | --- |
| `RB-0005` | 2026-11-27 | Merchant Refund Batch Status Pending Check | `OPG` | <span class="kb-pill kb-sev-p3">P3</span> | <span class="kb-pill kb-status-open">open</span> | 1 | [RB-0005](runbooks/RB-0005.md) |
| `RB-0004` | 2026-11-25 | Customer Daily Statement Export Delayed | `ACL` | <span class="kb-pill kb-sev-p3">P3</span> | <span class="kb-pill kb-status-closed">closed</span> | 1 | [RB-0004](runbooks/RB-0004.md) |
| `RB-0003` | 2026-11-12 | ACL Intraday Balance Mismatch from Replica Lag | `ACL` | <span class="kb-pill kb-sev-p3">P3</span> | <span class="kb-pill kb-status-resolved">resolved</span> | 1 | [RB-0003](runbooks/RB-0003.md) |
| `RB-0002` | 2026-10-28 | NBS EOD Batch Stuck on Stale Semaphore Lock | `NBS` | <span class="kb-pill kb-sev-p2">P2</span> | <span class="kb-pill kb-status-resolved">resolved</span> | 2 | [RB-0002](runbooks/RB-0002.md) |
| `RB-0001` | 2026-10-14 | OPG Settlement DB Connection Pool Exhaustion | `OPG` | <span class="kb-pill kb-sev-p2">P2</span> | <span class="kb-pill kb-status-resolved">resolved</span> | 3 | [RB-0001](runbooks/RB-0001.md) |
<!-- END GENERATED:RUNBOOKS -->

## Firefighting Knowledge Base (Scenario B) { #firefighting }

<!-- BEGIN GENERATED:FF -->
| ID | Date | System | Severity | Status | Title | Page |
| --- | ---: | --- | --- | --- | --- | --- |
| `FF-2026-0007` | 2026-11-26 | `OPG` | <span class="kb-pill kb-sev-p3">P3</span> | <span class="kb-pill kb-status-open">open</span> | Internal DNS Cache Stale Endpoint Incident | [FF-2026-0007](ff/FF-2026-0007.md) |
| `FF-2026-0006` | 2026-11-24 | `NBS` | <span class="kb-pill kb-sev-p2">P2</span> | <span class="kb-pill kb-status-open">open</span> | EOD-BATCH-09 Semaphore Lock Recurrence | [FF-2026-0006](ff/FF-2026-0006.md) |
| `FF-2026-0005` | 2026-11-18 | `OPG` | <span class="kb-pill kb-sev-p1">P1</span> | <span class="kb-pill kb-status-resolved">resolved</span> | OPG Morning Payout Wave Connection Pool Saturation | [FF-2026-0005](ff/FF-2026-0005.md) |
| `FF-2026-0004` | 2026-11-10 | `ACL` | <span class="kb-pill kb-sev-p3">P3</span> | <span class="kb-pill kb-status-resolved">resolved</span> | ACL Read-Replica Lag During Intraday Bulk Posting | [FF-2026-0004](ff/FF-2026-0004.md) |
| `FF-2026-0003` | 2026-10-29 | `NBS` | <span class="kb-pill kb-sev-p2">P2</span> | <span class="kb-pill kb-status-closed">closed</span> | NBS EOD-BATCH-09 Blocked by Stale Lock Token | [FF-2026-0003](ff/FF-2026-0003.md) |
| `FF-2026-0002` | 2026-10-15 | `OPG` | <span class="kb-pill kb-sev-p2">P2</span> | <span class="kb-pill kb-status-closed">closed</span> | OPG Settlement Pool Timeout Triggered by Retry Storm | [FF-2026-0002](ff/FF-2026-0002.md) |
| `FF-2026-0001` | 2026-09-18 | `OPG` | <span class="kb-pill kb-sev-p2">P2</span> | <span class="kb-pill kb-status-closed">closed</span> | OPG Month-End Settlement Pool Exhaustion | [FF-2026-0001](ff/FF-2026-0001.md) |
<!-- END GENERATED:FF -->
