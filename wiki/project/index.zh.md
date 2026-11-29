---
id: IDX-PROJECT
title: 项目管理与周报 (Project)
nav_title: 项目管理
nav_title_en: Project Overview
stage: project
type: stage-index
system: n/a
date: 2026-11-27
status: in-progress
tags:
  - project
  - milestones
  - tasks
  - reports
links:
  - HUB-ROOT
  - MS-01
  - MS-02
  - MS-03
  - MS-04
---

# 项目管理与周报 (Project)

> 场景 C 演示区域（虚构项目进度数据）：通过里程碑与任务的 YAML front matter 自动生成周报（Markdown、Outlook 文本正文与独立 HTML 附件）。

## 最新周报

<!-- BEGIN GENERATED:LATEST_REPORT -->
- [2026-11-27 周报 (Weekly Status Report)](reports/weekly-2026-11-27.md)
<!-- END GENERATED:LATEST_REPORT -->

## 里程碑 (Milestones)

| ID | 名称 | 系统 | 负责人 | 计划日期 | 实际日期 | RAG | 状态 | 页面 |
| --- | --- | --- | --- | ---: | ---: | --- | --- | --- |
| `MS-01` | OPG Ingress Retry Throttling Rollout | `OPG` | Alex Example | 2026-10-30 | 2026-10-28 | <span class="kb-pill kb-rag-green">green</span> | <span class="kb-pill kb-status-done">done</span> | [MS-01](milestones/MS-01.md) |
| `MS-02` | NBS Semaphore Auto-TTL Hardening | `NBS` | Sam Sample | 2026-11-26 | 2026-11-25 | <span class="kb-pill kb-rag-green">green</span> | <span class="kb-pill kb-status-done">done</span> | [MS-02](milestones/MS-02.md) |
| `MS-03` | ACL Read-Replica Lag Mitigation | `ACL` | Pat Placeholder | 2026-12-04 | - | <span class="kb-pill kb-rag-amber">amber</span> | <span class="kb-pill kb-status-in-progress">in-progress</span> | [MS-03](milestones/MS-03.md) |
| `MS-04` | OPG Connection Pool Capacity Upgrade | `OPG` | Alex Example | 2026-12-11 | - | <span class="kb-pill kb-rag-red">red</span> | <span class="kb-pill kb-status-at-risk">at-risk</span> | [MS-04](milestones/MS-04.md) |

## 任务列表 (Tasks)

| ID | 任务 | 系统 | 负责人 | 计划日期 | 实际日期 | RAG | 状态 |
| --- | --- | --- | --- | ---: | ---: | --- | --- |
| [TSK-001](tasks/TSK-001.md) | Enable NBS Semaphore 15-min TTL | `NBS` | Sam Sample | 2026-11-24 | 2026-11-24 | <span class="kb-pill kb-rag-green">green</span> | <span class="kb-pill kb-status-done">done</span> |
| [TSK-002](tasks/TSK-002.md) | Publish OPG Retry Backoff Config Note | `OPG` | Alex Example | 2026-11-26 | 2026-11-25 | <span class="kb-pill kb-rag-green">green</span> | <span class="kb-pill kb-status-done">done</span> |
| [TSK-003](tasks/TSK-003.md) | Add ACL Replica Lag Auto-Fallback Flag | `ACL` | Taylor Test | 2026-11-27 | 2026-11-26 | <span class="kb-pill kb-rag-green">green</span> | <span class="kb-pill kb-status-done">done</span> |
| [TSK-004](tasks/TSK-004.md) | Complete ACL Read-Replica Sizing Review | `ACL` | Pat Placeholder | 2026-12-01 | - | <span class="kb-pill kb-rag-green">green</span> | <span class="kb-pill kb-status-in-progress">in-progress</span> |
| [TSK-005](tasks/TSK-005.md) | Run NBS End-to-End Dry Run Batch | `NBS` | Sam Sample | 2026-12-03 | - | <span class="kb-pill kb-rag-amber">amber</span> | <span class="kb-pill kb-status-planned">planned</span> |
| [TSK-006](tasks/TSK-006.md) | Stress-Test OPG Pool via Synthetic Replay | `OPG` | Alex Example | 2026-12-04 | - | <span class="kb-pill kb-rag-red">red</span> | <span class="kb-pill kb-status-at-risk">at-risk</span> |
| [TSK-007](tasks/TSK-007.md) | Dual-Approve OPG DR Failover Checklist | `OPG` | Jordan Demo | 2026-12-09 | - | <span class="kb-pill kb-rag-amber">amber</span> | <span class="kb-pill kb-status-in-progress">in-progress</span> |
