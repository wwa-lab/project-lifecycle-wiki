# MI 统计看板 (Build-Time Management Information)

!!! info "构建时自动生成（仅统计已确认条目）"
    本页面由 `scripts/build_mi.py` 在构建时聚合 `wiki/`（不含 `wiki/mi/`）中**已确认并发布**的 YAML front matter 生成（草稿及未闭环条目已在构建期过滤，不输出任何草稿计数），包含静态内联 SVG 图表与明细表，无需后端数据库或外部脚本。

<div class="kb-kpi-strip" role="region" aria-label="核心运维与项目 KPI 摘要"><div class="kb-kpi"><div class="kb-kpi__value">5</div><div class="kb-kpi__label">累计 FF 事件</div><div class="kb-kpi__sub">已确认并归档的 FF 事件</div></div><div class="kb-kpi"><div class="kb-kpi__value">4</div><div class="kb-kpi__label">已闭环 Runbook</div><div class="kb-kpi__sub">已确认并发布</div></div><div class="kb-kpi"><div class="kb-kpi__value">2</div><div class="kb-kpi__label">本月新增 FF</div><div class="kb-kpi__sub">统计月份 2026-11</div></div><div class="kb-kpi"><div class="kb-kpi__value">2.03h</div><div class="kb-kpi__label">平均处置时长</div><div class="kb-kpi__sub">已闭环样本均值 (n=9)</div></div><div class="kb-kpi kb-kpi--alert"><div class="kb-kpi__value">2</div><div class="kb-kpi__label">风险里程碑</div><div class="kb-kpi__sub">Red 1 / Amber 1</div></div></div>

- **已确认页面总数（不含 MI）：** 63 | **闭环 Runbook：** 4 | **项目里程碑：** 5 | **项目任务：** 8

## 每月 FF 事件数量

<figure class="kb-chart"><svg class="kb-svg" viewBox="0 0 640 210" width="100%" role="img" aria-label="每月 FF 事件趋势" xmlns="http://www.w3.org/2000/svg"><title>每月 FF 事件趋势</title><line x1="44" y1="172.0" x2="620" y2="172.0" stroke="var(--kb-chart-grid)" stroke-width="1" /><text x="36" y="176.0" text-anchor="end" fill="var(--md-default-fg-color--light)" font-size="11" class="kb-svg-num">0</text><line x1="44" y1="98.0" x2="620" y2="98.0" stroke="var(--kb-chart-grid)" stroke-width="1" /><text x="36" y="102.0" text-anchor="end" fill="var(--md-default-fg-color--light)" font-size="11" class="kb-svg-num">1</text><line x1="44" y1="24.0" x2="620" y2="24.0" stroke="var(--kb-chart-grid)" stroke-width="1" /><text x="36" y="28.0" text-anchor="end" fill="var(--md-default-fg-color--light)" font-size="11" class="kb-svg-num">2</text><rect x="112.0" y="98.0" width="56.0" height="74.0" rx="3" fill="var(--kb-chart-primary)" /><text x="140.0" y="92.0" text-anchor="middle" fill="currentColor" font-size="12" font-weight="600" class="kb-svg-num">1</text><text x="140.0" y="196" text-anchor="middle" fill="var(--md-default-fg-color--light)" font-size="11" class="kb-svg-num">2026-09</text><rect x="304.0" y="24.0" width="56.0" height="148.0" rx="3" fill="var(--kb-chart-primary)" /><text x="332.0" y="18.0" text-anchor="middle" fill="currentColor" font-size="12" font-weight="600" class="kb-svg-num">2</text><text x="332.0" y="196" text-anchor="middle" fill="var(--md-default-fg-color--light)" font-size="11" class="kb-svg-num">2026-10</text><rect x="496.0" y="24.0" width="56.0" height="148.0" rx="3" fill="var(--kb-chart-primary)" /><text x="524.0" y="18.0" text-anchor="middle" fill="currentColor" font-size="12" font-weight="600" class="kb-svg-num">2</text><text x="524.0" y="196" text-anchor="middle" fill="var(--md-default-fg-color--light)" font-size="11" class="kb-svg-num">2026-11</text></svg><figcaption>图 1：每月新增 FF 事件数</figcaption></figure>

| 月份 | FF 数量 | 趋势 |
| --- | ---: | --- |
| `2026-09` | 1 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--amber" style="width:50%"></span></span> |
| `2026-10` | 2 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--amber" style="width:100%"></span></span> |
| `2026-11` | 2 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--amber" style="width:100%"></span></span> |

## 按系统分布的 FF 事件

<figure class="kb-chart"><svg class="kb-svg" viewBox="0 0 640 126" width="100%" role="img" aria-label="按系统分布的 FF 事件数" xmlns="http://www.w3.org/2000/svg"><title>按系统分布的 FF 事件数</title><text x="64" y="35.0" text-anchor="end" fill="currentColor" font-size="12" font-weight="600" class="kb-svg-num">OPG</text><rect x="76" y="23.0" width="476" height="16" rx="3" fill="var(--kb-chart-track)" /><rect x="76" y="23.0" width="476.0" height="16" rx="3" fill="var(--kb-chart-primary)" /><text x="562" y="35.0" text-anchor="start" fill="currentColor" font-size="12" class="kb-svg-num">3</text><text x="64" y="69.0" text-anchor="end" fill="currentColor" font-size="12" font-weight="600" class="kb-svg-num">ACL</text><rect x="76" y="57.0" width="476" height="16" rx="3" fill="var(--kb-chart-track)" /><rect x="76" y="57.0" width="158.7" height="16" rx="3" fill="var(--kb-chart-primary)" /><text x="562" y="69.0" text-anchor="start" fill="currentColor" font-size="12" class="kb-svg-num">1</text><text x="64" y="103.0" text-anchor="end" fill="currentColor" font-size="12" font-weight="600" class="kb-svg-num">NBS</text><rect x="76" y="91.0" width="476" height="16" rx="3" fill="var(--kb-chart-track)" /><rect x="76" y="91.0" width="158.7" height="16" rx="3" fill="var(--kb-chart-primary)" /><text x="562" y="103.0" text-anchor="start" fill="currentColor" font-size="12" class="kb-svg-num">1</text></svg><figcaption>图 2：各虚构系统累计 FF 数量</figcaption></figure>

| 系统 | FF 数量 | 分布 |
| --- | ---: | --- |
| [OPG](../07-maintenance/systems/opg.md) | 3 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:100%"></span></span> |
| [ACL](../07-maintenance/systems/acl.md) | 1 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:33%"></span></span> |
| [NBS](../07-maintenance/systems/nbs.md) | 1 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:33%"></span></span> |

## 按系统平均处理时长

已确认且已闭环样本平均处置时长：**2.03h**（`n=9`，仅统计 `resolved`/`closed` 且 `TTR > 0` 的已确认条目）。

<figure class="kb-chart"><svg class="kb-svg" viewBox="0 0 640 126" width="100%" role="img" aria-label="按系统平均处置时长（小时）" xmlns="http://www.w3.org/2000/svg"><title>按系统平均处置时长（小时）</title><text x="64" y="35.0" text-anchor="end" fill="currentColor" font-size="12" font-weight="600" class="kb-svg-num">ACL</text><rect x="76" y="23.0" width="476" height="16" rx="3" fill="var(--kb-chart-track)" /><rect x="76" y="23.0" width="476.0" height="16" rx="3" fill="var(--kb-chart-secondary)" /><text x="562" y="35.0" text-anchor="start" fill="currentColor" font-size="12" class="kb-svg-num">2.58h (n=3)</text><text x="64" y="69.0" text-anchor="end" fill="currentColor" font-size="12" font-weight="600" class="kb-svg-num">OPG</text><rect x="76" y="57.0" width="476" height="16" rx="3" fill="var(--kb-chart-track)" /><rect x="76" y="57.0" width="345.5" height="16" rx="3" fill="var(--kb-chart-secondary)" /><text x="562" y="69.0" text-anchor="start" fill="currentColor" font-size="12" class="kb-svg-num">1.88h (n=4)</text><text x="64" y="103.0" text-anchor="end" fill="currentColor" font-size="12" font-weight="600" class="kb-svg-num">NBS</text><rect x="76" y="91.0" width="476" height="16" rx="3" fill="var(--kb-chart-track)" /><rect x="76" y="91.0" width="276.4" height="16" rx="3" fill="var(--kb-chart-secondary)" /><text x="562" y="103.0" text-anchor="start" fill="currentColor" font-size="12" class="kb-svg-num">1.50h (n=2)</text></svg><figcaption>图 3：各系统已闭环 Runbook 与 FF 平均处理耗时（仅含已确认且 TTR &gt; 0 条目）</figcaption></figure>

| 系统 | 样本数 (已闭环) | 平均耗时 (小时) | 对比 |
| --- | ---: | ---: | --- |
| [ACL](../07-maintenance/systems/acl.md) | 3 | 2.58 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--secondary" style="width:100%"></span></span> |
| [NBS](../07-maintenance/systems/nbs.md) | 2 | 1.50 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--secondary" style="width:58%"></span></span> |
| [OPG](../07-maintenance/systems/opg.md) | 4 | 1.88 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--secondary" style="width:73%"></span></span> |

## 里程碑进度与 RAG 汇总

<figure class="kb-chart"><svg class="kb-svg" viewBox="0 0 640 104" width="100%" role="img" aria-label="里程碑 RAG 状态分布" xmlns="http://www.w3.org/2000/svg"><title>里程碑 RAG 状态分布</title><rect x="12.0" y="18" width="369.6" height="26" fill="var(--kb-green-bar)" /><text x="196.8" y="35" text-anchor="middle" fill="var(--kb-bar-label-fg)" font-size="11" font-weight="700" class="kb-svg-num">3 (60%)</text><rect x="381.6" y="18" width="123.2" height="26" fill="var(--kb-amber-bar)" /><text x="443.2" y="35" text-anchor="middle" fill="var(--kb-bar-label-fg)" font-size="11" font-weight="700" class="kb-svg-num">1 (20%)</text><rect x="504.8" y="18" width="123.2" height="26" fill="var(--kb-red-bar)" /><text x="566.4" y="35" text-anchor="middle" fill="var(--kb-bar-label-fg)" font-size="11" font-weight="700" class="kb-svg-num">1 (20%)</text><rect x="12.0" y="66" width="12" height="12" rx="2" fill="var(--kb-green-bar)" /><text x="30.0" y="76" fill="currentColor" font-size="12" class="kb-svg-num">Green 正常: 3 (60%)</text><rect x="177.0" y="66" width="12" height="12" rx="2" fill="var(--kb-amber-bar)" /><text x="195.0" y="76" fill="currentColor" font-size="12" class="kb-svg-num">Amber 关注: 1 (20%)</text><rect x="342.0" y="66" width="12" height="12" rx="2" fill="var(--kb-red-bar)" /><text x="360.0" y="76" fill="currentColor" font-size="12" class="kb-svg-num">Red 风险: 1 (20%)</text></svg><figcaption>图 4：里程碑 RAG 状态占比</figcaption></figure>

| RAG 状态 | 里程碑数量 | 分布 |
| --- | ---: | --- |
| <span class="kb-pill kb-rag-green">green</span> | 3 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--green" style="width:100%"></span></span> |
| <span class="kb-pill kb-rag-amber">amber</span> | 1 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--amber" style="width:33%"></span></span> |
| <span class="kb-pill kb-rag-red">red</span> | 1 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--red" style="width:33%"></span></span> |

| ID | 名称 | 负责人 | 计划日期 | 实际日期 | RAG | 状态 |
| --- | --- | --- | ---: | ---: | --- | --- |
| [MS-01](../projects/beacon-ops/milestones/MS-01.md) | OPG 重试限流 | Alex Example | 2026-10-30 | 2026-10-28 | <span class="kb-pill kb-rag-green">green</span> | <span class="kb-pill kb-status-done">done</span> |
| [MS-0101](../projects/harbor-ledger/MS-0101.md) | 启动获批 | Jordan Demo | 2026-10-27 | 2026-10-27 | <span class="kb-pill kb-rag-green">green</span> | <span class="kb-pill kb-status-done">done</span> |
| [MS-02](../projects/beacon-ops/milestones/MS-02.md) | NBS 锁自动过期 | Sam Sample | 2026-11-26 | 2026-11-25 | <span class="kb-pill kb-rag-green">green</span> | <span class="kb-pill kb-status-done">done</span> |
| [MS-03](../projects/beacon-ops/milestones/MS-03.md) | ACL 副本延迟治理 | Pat Placeholder | 2026-12-04 | - | <span class="kb-pill kb-rag-amber">amber</span> | <span class="kb-pill kb-status-in-progress">in-progress</span> |
| [MS-04](../projects/beacon-ops/milestones/MS-04.md) | OPG 连接池扩容 | Alex Example | 2026-12-11 | - | <span class="kb-pill kb-rag-red">red</span> | <span class="kb-pill kb-status-at-risk">at-risk</span> |

## 重复问题 Top 10

| ID | 类型 | 系统 | 严重度 | 重复次数 | 标题 |
| --- | --- | --- | --- | ---: | --- |
| [FF-2026-0001](../07-maintenance/ff/FF-2026-0001.md) | <span class="kb-pill kb-type-ff">ff</span> | `OPG` | <span class="kb-pill kb-sev-p2">P2</span> | 3 | OPG 月末结算连接池耗尽 |
| [FF-2026-0002](../07-maintenance/ff/FF-2026-0002.md) | <span class="kb-pill kb-type-ff">ff</span> | `OPG` | <span class="kb-pill kb-sev-p2">P2</span> | 3 | OPG 重试风暴超时 |
| [FF-2026-0005](../07-maintenance/ff/FF-2026-0005.md) | <span class="kb-pill kb-type-ff">ff</span> | `OPG` | <span class="kb-pill kb-sev-p1">P1</span> | 3 | OPG 早高峰连接池饱和 |
| [RB-0001](../07-maintenance/runbooks/RB-0001.md) | <span class="kb-pill kb-type-runbook">runbook</span> | `OPG` | <span class="kb-pill kb-sev-p2">P2</span> | 3 | OPG 连接池耗尽 |
| [FF-2026-0003](../07-maintenance/ff/FF-2026-0003.md) | <span class="kb-pill kb-type-ff">ff</span> | `NBS` | <span class="kb-pill kb-sev-p2">P2</span> | 2 | NBS 日终批量锁阻塞 |
| [RB-0002](../07-maintenance/runbooks/RB-0002.md) | <span class="kb-pill kb-type-runbook">runbook</span> | `NBS` | <span class="kb-pill kb-sev-p2">P2</span> | 2 | NBS 信号量残留锁 |
| [FF-2026-0004](../07-maintenance/ff/FF-2026-0004.md) | <span class="kb-pill kb-type-ff">ff</span> | `ACL` | <span class="kb-pill kb-sev-p3">P3</span> | 1 | ACL 日间副本延迟 |
| [RB-0003](../07-maintenance/runbooks/RB-0003.md) | <span class="kb-pill kb-type-runbook">runbook</span> | `ACL` | <span class="kb-pill kb-sev-p3">P3</span> | 1 | ACL 副本延迟差异 |
| [RB-0004](../07-maintenance/runbooks/RB-0004.md) | <span class="kb-pill kb-type-runbook">runbook</span> | `ACL` | <span class="kb-pill kb-sev-p3">P3</span> | 1 | ACL 账单导出延迟 |

## 按项目分布

| 项目 | 已确认成果 | 系统 | Runbook | FF | 里程碑 | 任务 | 风险项 | 占比条 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| [灯塔运维平台](../projects/beacon-ops.md) | 24 | 3 | 4 | 5 | 4 | 7 | 5 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:100%"></span></span> |
| [港湾账本迁移](../projects/harbor-ledger.md) | 6 | 1 | 0 | 0 | 1 | 1 | 0 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:25%"></span></span> |

## 按阶段分布

| 阶段 | 页面数 | 占比条 |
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

## 按类型分布

| 类型 | 页面数 | 占比条 |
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

## 按状态分布

| 状态 | 页面数 | 占比条 |
| --- | ---: | --- |
| <span class="kb-pill kb-status-at-risk">at-risk</span> | 2 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:8%"></span></span> |
| <span class="kb-pill kb-status-closed">closed</span> | 4 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:17%"></span></span> |
| <span class="kb-pill kb-status-done">done</span> | 24 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:100%"></span></span> |
| <span class="kb-pill kb-status-in-progress">in-progress</span> | 24 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:100%"></span></span> |
| <span class="kb-pill kb-status-planned">planned</span> | 4 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:17%"></span></span> |
| <span class="kb-pill kb-status-resolved">resolved</span> | 5 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--primary" style="width:21%"></span></span> |

## 入库来源格式分布

| 来源格式 | 页面数 (Runbook + FF) | 占比条 |
| --- | ---: | --- |
| `eml` | 5 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--secondary" style="width:100%"></span></span> |
| `msg` | 1 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--secondary" style="width:20%"></span></span> |
| `pdf` | 0 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--secondary" style="width:0%"></span></span> |
| `manual` | 3 | <span class="kb-bar" aria-hidden="true"><span class="kb-bar__fill kb-bar__fill--secondary" style="width:60%"></span></span> |
