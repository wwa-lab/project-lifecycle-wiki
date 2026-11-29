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

# 07 Maintenance

Cross-project Stage 07 maintenance workspace aggregating confirmed **System Profiles**, **Closed-Loop Runbooks**, and **Firefighting (FF)** entries across all configured projects.

## Projects & System Ledger { #systems }

<!-- BEGIN GENERATED:SYSTEMS -->
| Project | ID | Code | System Name | Stage | Status | Page |
| --- | --- | --- | --- | --- | --- | --- |
| Beacon Ops Platform | `SYS-ACL` | `ACL` | Atlas Customer Ledger | `07-maintenance` | <span class="kb-pill kb-status-in-progress">in-progress</span> | [SYS-ACL](systems/acl.md) |
| Harbor Ledger Migration | `SYS-HLG` | `HLG` | Ledger API service | `03-build` | <span class="kb-pill kb-status-in-progress">in-progress</span> | [SYS-HLG](../projects/harbor-ledger/SYS-HLG.md) |
| Beacon Ops Platform | `SYS-NBS` | `NBS` | Nimbus Batch Scheduler | `07-maintenance` | <span class="kb-pill kb-status-in-progress">in-progress</span> | [SYS-NBS](systems/nbs.md) |
| Beacon Ops Platform | `SYS-OPG` | `OPG` | Orion Payments Gateway | `07-maintenance` | <span class="kb-pill kb-status-in-progress">in-progress</span> | [SYS-OPG](systems/opg.md) |
<!-- END GENERATED:SYSTEMS -->

## Closed-Loop Runbooks (Scenario A) { #runbooks }

<!-- BEGIN GENERATED:RUNBOOKS -->
| Project | ID | Date | Title | System | Severity | Status | Recurrence | Page |
| --- | --- | ---: | --- | --- | --- | --- | ---: | --- |
| Beacon Ops Platform | `RB-0004` | 2026-11-25 | Customer Daily Statement Export Delayed | `ACL` | <span class="kb-pill kb-sev-p3">P3</span> | <span class="kb-pill kb-status-closed">closed</span> | 1 | [RB-0004](runbooks/RB-0004.md) |
| Beacon Ops Platform | `RB-0003` | 2026-11-12 | ACL Intraday Balance Mismatch from Replica Lag | `ACL` | <span class="kb-pill kb-sev-p3">P3</span> | <span class="kb-pill kb-status-resolved">resolved</span> | 1 | [RB-0003](runbooks/RB-0003.md) |
| Beacon Ops Platform | `RB-0002` | 2026-10-28 | NBS EOD Batch Stuck on Stale Semaphore Lock | `NBS` | <span class="kb-pill kb-sev-p2">P2</span> | <span class="kb-pill kb-status-resolved">resolved</span> | 2 | [RB-0002](runbooks/RB-0002.md) |
| Beacon Ops Platform | `RB-0001` | 2026-10-14 | OPG Settlement DB Connection Pool Exhaustion | `OPG` | <span class="kb-pill kb-sev-p2">P2</span> | <span class="kb-pill kb-status-resolved">resolved</span> | 3 | [RB-0001](runbooks/RB-0001.md) |
<!-- END GENERATED:RUNBOOKS -->

## Firefighting Knowledge Base (Scenario B) { #firefighting }

<!-- BEGIN GENERATED:FF -->
| Project | ID | Date | System | Severity | Status | Title | Page |
| --- | --- | ---: | --- | --- | --- | --- | --- |
| Beacon Ops Platform | `FF-2026-0005` | 2026-11-18 | `OPG` | <span class="kb-pill kb-sev-p1">P1</span> | <span class="kb-pill kb-status-resolved">resolved</span> | OPG Morning Payout Wave Connection Pool Saturation | [FF-2026-0005](ff/FF-2026-0005.md) |
| Beacon Ops Platform | `FF-2026-0004` | 2026-11-10 | `ACL` | <span class="kb-pill kb-sev-p3">P3</span> | <span class="kb-pill kb-status-resolved">resolved</span> | ACL Read-Replica Lag During Intraday Bulk Posting | [FF-2026-0004](ff/FF-2026-0004.md) |
| Beacon Ops Platform | `FF-2026-0003` | 2026-10-29 | `NBS` | <span class="kb-pill kb-sev-p2">P2</span> | <span class="kb-pill kb-status-closed">closed</span> | NBS EOD-BATCH-09 Blocked by Stale Lock Token | [FF-2026-0003](ff/FF-2026-0003.md) |
| Beacon Ops Platform | `FF-2026-0002` | 2026-10-15 | `OPG` | <span class="kb-pill kb-sev-p2">P2</span> | <span class="kb-pill kb-status-closed">closed</span> | OPG Settlement Pool Timeout Triggered by Retry Storm | [FF-2026-0002](ff/FF-2026-0002.md) |
| Beacon Ops Platform | `FF-2026-0001` | 2026-09-18 | `OPG` | <span class="kb-pill kb-sev-p2">P2</span> | <span class="kb-pill kb-status-closed">closed</span> | OPG Month-End Settlement Pool Exhaustion | [FF-2026-0001](ff/FF-2026-0001.md) |
<!-- END GENERATED:FF -->
