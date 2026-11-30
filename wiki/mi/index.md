# Management Information (MI) Dashboard

!!! info "Generated at build time (confirmed entries only)"
    This page is generated during `scripts/build_mi.py` from **confirmed & published** YAML front matter across `wiki/` (excluding `wiki/mi/`). Unpublished drafts and open items are excluded at build time with zero draft inventory or counts emitted.

<div class="kb-kpi-strip" role="region" aria-label="Key Operational and Project KPIs"><div class="kb-kpi"><div class="kb-kpi__value">5</div><div class="kb-kpi__label">Confirmed FF Incidents</div><div class="kb-kpi__sub">Published firefighting cases</div></div><div class="kb-kpi"><div class="kb-kpi__value">4</div><div class="kb-kpi__label">Confirmed Runbooks</div><div class="kb-kpi__sub">Published &amp; closed/resolved</div></div><div class="kb-kpi"><div class="kb-kpi__value">2</div><div class="kb-kpi__label">FF This Month</div><div class="kb-kpi__sub">Latest month 2026-11</div></div><div class="kb-kpi"><div class="kb-kpi__value">2.03h</div><div class="kb-kpi__label">Average TTR</div><div class="kb-kpi__sub">Resolved/closed (n=9)</div></div><div class="kb-kpi kb-kpi--alert"><div class="kb-kpi__value">2</div><div class="kb-kpi__label">Milestones at Risk</div><div class="kb-kpi__sub">Red 1 / Amber 1</div></div></div>

- **Confirmed Wiki Pages (excl. MI):** 63 | **Runbooks:** 4 | **Milestones:** 5 | **Tasks:** 8

## Firefighting Incidents per Month

<figure class="kb-chart"><svg class="kb-svg" viewBox="0 0 640 210" width="100%" role="img" aria-label="Monthly Firefighting Incidents" xmlns="http://www.w3.org/2000/svg"><title>Monthly Firefighting Incidents</title><line x1="44" y1="172.0" x2="620" y2="172.0" stroke="var(--kb-chart-grid)" stroke-width="1" /><text x="36" y="176.0" text-anchor="end" fill="var(--md-default-fg-color--light)" font-size="11" class="kb-svg-num">0</text><line x1="44" y1="98.0" x2="620" y2="98.0" stroke="var(--kb-chart-grid)" stroke-width="1" /><text x="36" y="102.0" text-anchor="end" fill="var(--md-default-fg-color--light)" font-size="11" class="kb-svg-num">1</text><line x1="44" y1="24.0" x2="620" y2="24.0" stroke="var(--kb-chart-grid)" stroke-width="1" /><text x="36" y="28.0" text-anchor="end" fill="var(--md-default-fg-color--light)" font-size="11" class="kb-svg-num">2</text><rect x="112.0" y="98.0" width="56.0" height="74.0" rx="3" fill="var(--kb-chart-primary)" /><text x="140.0" y="92.0" text-anchor="middle" fill="currentColor" font-size="12" font-weight="600" class="kb-svg-num">1</text><text x="140.0" y="196" text-anchor="middle" fill="var(--md-default-fg-color--light)" font-size="11" class="kb-svg-num">2026-09</text><rect x="304.0" y="24.0" width="56.0" height="148.0" rx="3" fill="var(--kb-chart-primary)" /><text x="332.0" y="18.0" text-anchor="middle" fill="currentColor" font-size="12" font-weight="600" class="kb-svg-num">2</text><text x="332.0" y="196" text-anchor="middle" fill="var(--md-default-fg-color--light)" font-size="11" class="kb-svg-num">2026-10</text><rect x="496.0" y="24.0" width="56.0" height="148.0" rx="3" fill="var(--kb-chart-primary)" /><text x="524.0" y="18.0" text-anchor="middle" fill="currentColor" font-size="12" font-weight="600" class="kb-svg-num">2</text><text x="524.0" y="196" text-anchor="middle" fill="var(--md-default-fg-color--light)" font-size="11" class="kb-svg-num">2026-11</text></svg><figcaption>Chart 1: Monthly FF incidents</figcaption></figure>

| Month | FF Count | Distribution |
| --- | ---: | --- |
| `2026-09` | 1 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--amber" style="width:50%"></span></span> |
| `2026-10` | 2 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--amber" style="width:100%"></span></span> |
| `2026-11` | 2 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--amber" style="width:100%"></span></span> |

## Firefighting Incidents by System

<figure class="kb-chart"><svg class="kb-svg" viewBox="0 0 640 126" width="100%" role="img" aria-label="FF Incidents by System" xmlns="http://www.w3.org/2000/svg"><title>FF Incidents by System</title><text x="64" y="35.0" text-anchor="end" fill="currentColor" font-size="12" font-weight="600" class="kb-svg-num">OPG</text><rect x="76" y="23.0" width="476" height="16" rx="3" fill="var(--kb-chart-track)" /><rect x="76" y="23.0" width="476.0" height="16" rx="3" fill="var(--kb-chart-primary)" /><text x="562" y="35.0" text-anchor="start" fill="currentColor" font-size="12" class="kb-svg-num">3</text><text x="64" y="69.0" text-anchor="end" fill="currentColor" font-size="12" font-weight="600" class="kb-svg-num">ACL</text><rect x="76" y="57.0" width="476" height="16" rx="3" fill="var(--kb-chart-track)" /><rect x="76" y="57.0" width="158.7" height="16" rx="3" fill="var(--kb-chart-primary)" /><text x="562" y="69.0" text-anchor="start" fill="currentColor" font-size="12" class="kb-svg-num">1</text><text x="64" y="103.0" text-anchor="end" fill="currentColor" font-size="12" font-weight="600" class="kb-svg-num">NBS</text><rect x="76" y="91.0" width="476" height="16" rx="3" fill="var(--kb-chart-track)" /><rect x="76" y="91.0" width="158.7" height="16" rx="3" fill="var(--kb-chart-primary)" /><text x="562" y="103.0" text-anchor="start" fill="currentColor" font-size="12" class="kb-svg-num">1</text></svg><figcaption>Chart 2: Cumulative FF count by system</figcaption></figure>

| System | FF Count | Distribution |
| --- | ---: | --- |
| [OPG](../07-maintenance/systems/opg.md) | 3 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:100%"></span></span> |
| [ACL](../07-maintenance/systems/acl.md) | 1 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:33%"></span></span> |
| [NBS](../07-maintenance/systems/nbs.md) | 1 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:33%"></span></span> |

## Average Time to Resolve (TTR) by System

Confirmed resolved/closed average TTR: **2.03h** (`n=9`, confirmed `resolved`/`closed` items with `TTR > 0`).

<figure class="kb-chart"><svg class="kb-svg" viewBox="0 0 640 126" width="100%" role="img" aria-label="Average TTR by System (Hours)" xmlns="http://www.w3.org/2000/svg"><title>Average TTR by System (Hours)</title><text x="64" y="35.0" text-anchor="end" fill="currentColor" font-size="12" font-weight="600" class="kb-svg-num">ACL</text><rect x="76" y="23.0" width="476" height="16" rx="3" fill="var(--kb-chart-track)" /><rect x="76" y="23.0" width="476.0" height="16" rx="3" fill="var(--kb-chart-secondary)" /><text x="562" y="35.0" text-anchor="start" fill="currentColor" font-size="12" class="kb-svg-num">2.58h (n=3)</text><text x="64" y="69.0" text-anchor="end" fill="currentColor" font-size="12" font-weight="600" class="kb-svg-num">OPG</text><rect x="76" y="57.0" width="476" height="16" rx="3" fill="var(--kb-chart-track)" /><rect x="76" y="57.0" width="345.5" height="16" rx="3" fill="var(--kb-chart-secondary)" /><text x="562" y="69.0" text-anchor="start" fill="currentColor" font-size="12" class="kb-svg-num">1.88h (n=4)</text><text x="64" y="103.0" text-anchor="end" fill="currentColor" font-size="12" font-weight="600" class="kb-svg-num">NBS</text><rect x="76" y="91.0" width="476" height="16" rx="3" fill="var(--kb-chart-track)" /><rect x="76" y="91.0" width="276.4" height="16" rx="3" fill="var(--kb-chart-secondary)" /><text x="562" y="103.0" text-anchor="start" fill="currentColor" font-size="12" class="kb-svg-num">1.50h (n=2)</text></svg><figcaption>Chart 3: Mean hours to resolve for confirmed resolved/closed Runbooks and FF entries (TTR &gt; 0)</figcaption></figure>

| System | Samples (Resolved/Closed) | Avg TTR (h) | Comparison |
| --- | ---: | ---: | --- |
| [ACL](../07-maintenance/systems/acl.md) | 3 | 2.58 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--secondary" style="width:100%"></span></span> |
| [NBS](../07-maintenance/systems/nbs.md) | 2 | 1.50 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--secondary" style="width:58%"></span></span> |
| [OPG](../07-maintenance/systems/opg.md) | 4 | 1.88 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--secondary" style="width:73%"></span></span> |

## Milestone Summary & RAG Mix

<figure class="kb-chart"><svg class="kb-svg" viewBox="0 0 640 104" width="100%" role="img" aria-label="Milestone RAG Mix" xmlns="http://www.w3.org/2000/svg"><title>Milestone RAG Mix</title><rect x="12.0" y="18" width="369.6" height="26" fill="var(--kb-green-bar)" /><text x="196.8" y="35" text-anchor="middle" fill="var(--kb-bar-label-fg)" font-size="11" font-weight="700" class="kb-svg-num">3 (60%)</text><rect x="381.6" y="18" width="123.2" height="26" fill="var(--kb-amber-bar)" /><text x="443.2" y="35" text-anchor="middle" fill="var(--kb-bar-label-fg)" font-size="11" font-weight="700" class="kb-svg-num">1 (20%)</text><rect x="504.8" y="18" width="123.2" height="26" fill="var(--kb-red-bar)" /><text x="566.4" y="35" text-anchor="middle" fill="var(--kb-bar-label-fg)" font-size="11" font-weight="700" class="kb-svg-num">1 (20%)</text><rect x="12.0" y="66" width="12" height="12" rx="2" fill="var(--kb-green-bar)" /><text x="30.0" y="76" fill="currentColor" font-size="12" class="kb-svg-num">Green: 3 (60%)</text><rect x="177.0" y="66" width="12" height="12" rx="2" fill="var(--kb-amber-bar)" /><text x="195.0" y="76" fill="currentColor" font-size="12" class="kb-svg-num">Amber: 1 (20%)</text><rect x="342.0" y="66" width="12" height="12" rx="2" fill="var(--kb-red-bar)" /><text x="360.0" y="76" fill="currentColor" font-size="12" class="kb-svg-num">Red: 1 (20%)</text></svg><figcaption>Chart 4: Milestone RAG status distribution</figcaption></figure>

| RAG Status | Milestones | Distribution |
| --- | ---: | --- |
| <span class="kb-pill kb-rag-green">green</span> | 3 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--green" style="width:100%"></span></span> |
| <span class="kb-pill kb-rag-amber">amber</span> | 1 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--amber" style="width:33%"></span></span> |
| <span class="kb-pill kb-rag-red">red</span> | 1 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--red" style="width:33%"></span></span> |

| ID | Milestone | Owner | Planned | Actual | RAG | Status |
| --- | --- | --- | ---: | ---: | --- | --- |
| [MS-01](../projects/beacon-ops/milestones/MS-01.md) | OPG Ingress Retry Throttling Rollout | Alex Example | 2026-10-30 | 2026-10-28 | <span class="kb-pill kb-rag-green">green</span> | <span class="kb-pill kb-status-done">done</span> |
| [MS-0101](../projects/harbor-ledger/MS-0101.md) | Kick-off approved | Jordan Demo | 2026-10-27 | 2026-10-27 | <span class="kb-pill kb-rag-green">green</span> | <span class="kb-pill kb-status-done">done</span> |
| [MS-02](../projects/beacon-ops/milestones/MS-02.md) | NBS Semaphore Auto-TTL Hardening | Sam Sample | 2026-11-26 | 2026-11-25 | <span class="kb-pill kb-rag-green">green</span> | <span class="kb-pill kb-status-done">done</span> |
| [MS-03](../projects/beacon-ops/milestones/MS-03.md) | ACL Read-Replica Lag Mitigation | Pat Placeholder | 2026-12-04 | - | <span class="kb-pill kb-rag-amber">amber</span> | <span class="kb-pill kb-status-in-progress">in-progress</span> |
| [MS-04](../projects/beacon-ops/milestones/MS-04.md) | OPG Connection Pool Capacity Upgrade | Alex Example | 2026-12-11 | - | <span class="kb-pill kb-rag-red">red</span> | <span class="kb-pill kb-status-at-risk">at-risk</span> |

## Top 10 Recurring Issues

| ID | Type | System | Severity | Recurrence | Title |
| --- | --- | --- | --- | ---: | --- |
| [FF-2026-0001](../07-maintenance/ff/FF-2026-0001.md) | <span class="kb-pill kb-type-ff">ff</span> | `OPG` | <span class="kb-pill kb-sev-p2">P2</span> | 3 | OPG Month-End Settlement Pool Exhaustion |
| [FF-2026-0002](../07-maintenance/ff/FF-2026-0002.md) | <span class="kb-pill kb-type-ff">ff</span> | `OPG` | <span class="kb-pill kb-sev-p2">P2</span> | 3 | OPG Settlement Pool Timeout Triggered by Retry Storm |
| [FF-2026-0005](../07-maintenance/ff/FF-2026-0005.md) | <span class="kb-pill kb-type-ff">ff</span> | `OPG` | <span class="kb-pill kb-sev-p1">P1</span> | 3 | OPG Morning Payout Wave Connection Pool Saturation |
| [RB-0001](../07-maintenance/runbooks/RB-0001.md) | <span class="kb-pill kb-type-runbook">runbook</span> | `OPG` | <span class="kb-pill kb-sev-p2">P2</span> | 3 | OPG Settlement DB Connection Pool Exhaustion |
| [FF-2026-0003](../07-maintenance/ff/FF-2026-0003.md) | <span class="kb-pill kb-type-ff">ff</span> | `NBS` | <span class="kb-pill kb-sev-p2">P2</span> | 2 | NBS EOD-BATCH-09 Blocked by Stale Lock Token |
| [RB-0002](../07-maintenance/runbooks/RB-0002.md) | <span class="kb-pill kb-type-runbook">runbook</span> | `NBS` | <span class="kb-pill kb-sev-p2">P2</span> | 2 | NBS EOD Batch Stuck on Stale Semaphore Lock |
| [FF-2026-0004](../07-maintenance/ff/FF-2026-0004.md) | <span class="kb-pill kb-type-ff">ff</span> | `ACL` | <span class="kb-pill kb-sev-p3">P3</span> | 1 | ACL Read-Replica Lag During Intraday Bulk Posting |
| [RB-0003](../07-maintenance/runbooks/RB-0003.md) | <span class="kb-pill kb-type-runbook">runbook</span> | `ACL` | <span class="kb-pill kb-sev-p3">P3</span> | 1 | ACL Intraday Balance Mismatch from Replica Lag |
| [RB-0004](../07-maintenance/runbooks/RB-0004.md) | <span class="kb-pill kb-type-runbook">runbook</span> | `ACL` | <span class="kb-pill kb-sev-p3">P3</span> | 1 | Customer Daily Statement Export Delayed |

## Counts by Project

| Project | Outcomes | Systems | Runbooks | FF | Milestones | Tasks | At-Risk | Distribution |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| [Beacon Ops Platform](../projects/beacon-ops.md) | 24 | 3 | 4 | 5 | 4 | 7 | 5 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:100%"></span></span> |
| [Harbor Ledger Migration](../projects/harbor-ledger.md) | 6 | 1 | 0 | 0 | 1 | 1 | 0 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:25%"></span></span> |

## Counts by SDLC Stage

| Stage | Pages | Distribution |
| --- | ---: | --- |
| `01-estimation` | 2 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:8%"></span></span> |
| `02-discovery` | 3 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:12%"></span></span> |
| `03-build` | 3 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:12%"></span></span> |
| `04-testing` | 1 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:4%"></span></span> |
| `05-deployment` | 1 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:4%"></span></span> |
| `06-implementation` | 1 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:4%"></span></span> |
| `07-maintenance` | 13 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:52%"></span></span> |
| `hub` | 25 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:100%"></span></span> |
| `project` | 14 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:56%"></span></span> |

## Counts by Page Type

| Type | Pages | Distribution |
| --- | ---: | --- |
| <span class="kb-pill kb-type-ff">ff</span> | 5 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--secondary" style="width:42%"></span></span> |
| <span class="kb-pill kb-type-flow">flow</span> | 1 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--secondary" style="width:8%"></span></span> |
| <span class="kb-pill kb-type-hub">hub</span> | 12 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--secondary" style="width:100%"></span></span> |
| <span class="kb-pill kb-type-milestone">milestone</span> | 5 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--secondary" style="width:42%"></span></span> |
| <span class="kb-pill kb-type-prompt">prompt</span> | 3 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--secondary" style="width:25%"></span></span> |
| <span class="kb-pill kb-type-reference">reference</span> | 1 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--secondary" style="width:8%"></span></span> |
| <span class="kb-pill kb-type-report">report</span> | 4 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--secondary" style="width:33%"></span></span> |
| <span class="kb-pill kb-type-research-note">research-note</span> | 1 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--secondary" style="width:8%"></span></span> |
| <span class="kb-pill kb-type-runbook">runbook</span> | 4 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--secondary" style="width:33%"></span></span> |
| <span class="kb-pill kb-type-skill">skill</span> | 3 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--secondary" style="width:25%"></span></span> |
| <span class="kb-pill kb-type-sop">sop</span> | 2 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--secondary" style="width:17%"></span></span> |
| <span class="kb-pill kb-type-stage-index">stage-index</span> | 8 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--secondary" style="width:67%"></span></span> |
| <span class="kb-pill kb-type-study">study</span> | 2 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--secondary" style="width:17%"></span></span> |
| <span class="kb-pill kb-type-system">system</span> | 4 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--secondary" style="width:33%"></span></span> |
| <span class="kb-pill kb-type-task">task</span> | 8 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--secondary" style="width:67%"></span></span> |

## Counts by Status

| Status | Pages | Distribution |
| --- | ---: | --- |
| <span class="kb-pill kb-status-at-risk">at-risk</span> | 2 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:8%"></span></span> |
| <span class="kb-pill kb-status-closed">closed</span> | 4 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:17%"></span></span> |
| <span class="kb-pill kb-status-done">done</span> | 24 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:100%"></span></span> |
| <span class="kb-pill kb-status-in-progress">in-progress</span> | 24 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:100%"></span></span> |
| <span class="kb-pill kb-status-planned">planned</span> | 4 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:17%"></span></span> |
| <span class="kb-pill kb-status-resolved">resolved</span> | 5 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:21%"></span></span> |

## Ingest Source Formats

| Source Format | Pages (Runbook + FF) | Distribution |
| --- | ---: | --- |
| `eml` | 5 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--secondary" style="width:100%"></span></span> |
| `msg` | 1 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--secondary" style="width:20%"></span></span> |
| `pdf` | 0 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--secondary" style="width:0%"></span></span> |
| `manual` | 3 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--secondary" style="width:60%"></span></span> |
