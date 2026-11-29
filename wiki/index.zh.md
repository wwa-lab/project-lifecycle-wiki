---
id: HUB-ROOT
title: 生产运维与项目知识库 (FAKE DATA POC)
nav_title: 首页
nav_title_en: Home
type: hub
date: 2026-11-27
status: in-progress
tags:
  - hub
  - sdlc
  - poc
links:
  - IDX-01-ESTIMATION
  - IDX-02-DISCOVERY
  - IDX-03-BUILD
  - IDX-04-TESTING
  - IDX-05-DEPLOYMENT
  - IDX-06-IMPLEMENTATION
  - IDX-07-MAINTENANCE
  - IDX-PROJECT
---

<div class="kb-header-band">
  <div class="kb-header-band__top">
    <h1 class="kb-header-band__title">生产运维与项目知识库</h1>
    <span class="kb-poc-tag">虚构示例数据（POC）</span>
  </div>
  <p class="kb-header-band__desc">面向 Example Corp 虚构系统（<code>OPG</code>、<code>NBS</code>、<code>ACL</code>）的生产支持知识库，汇集闭环 Runbook、FF 事件库、项目跟踪与构建时 MI 报表。</p>
</div>

<!-- KPI:BEGIN -->
<div class="kb-kpi-strip" role="region" aria-label="核心运维与项目 KPI 摘要"><div class="kb-kpi"><div class="kb-kpi__value">7</div><div class="kb-kpi__label">累计 FF 事件</div><div class="kb-kpi__sub">全部已归档与跟踪事件</div></div><div class="kb-kpi kb-kpi--warn"><div class="kb-kpi__value">3</div><div class="kb-kpi__label">待处理 / 草稿</div><div class="kb-kpi__sub">status=open 或 draft 标签</div></div><div class="kb-kpi"><div class="kb-kpi__value">4</div><div class="kb-kpi__label">本月新增 FF</div><div class="kb-kpi__sub">统计月份 2026-11</div></div><div class="kb-kpi"><div class="kb-kpi__value">2.03h</div><div class="kb-kpi__label">平均处置时长</div><div class="kb-kpi__sub">已闭环样本均值 (n=9)</div></div><div class="kb-kpi kb-kpi--alert"><div class="kb-kpi__value">2</div><div class="kb-kpi__label">风险里程碑</div><div class="kb-kpi__sub">Red 1 / Amber 1</div></div></div>
<!-- KPI:END -->

## SDLC 七阶段导航

<div class="grid cards kb-stage-grid" markdown>

-   **01 估算** <span class="kb-pill kb-status-planned">planned</span>

    ---

    立项商业论证、成本估算与基础设施预算审批记录（v1 占位）。

    [进入 01 阶段](01-estimation/index.md)

-   **02 Discovery** <span class="kb-pill kb-status-planned">planned</span>

    ---

    业务痛点访谈、可行性评估与需求范围基线（v1 占位）。

    [进入 02 阶段](02-discovery/index.md)

-   **03 Build** <span class="kb-pill kb-status-planned">planned</span>

    ---

    系统架构说明、接口契约与架构决策记录（v1 占位）。

    [进入 03 阶段](03-build/index.md)

-   **04 Testing** <span class="kb-pill kb-status-planned">planned</span>

    ---

    SIT / UAT 测试方案、合成压测结论与缺陷映射（v1 占位）。

    [进入 04 阶段](04-testing/index.md)

-   **05 Deployment** <span class="kb-pill kb-status-planned">planned</span>

    ---

    发布检查单、变更窗口、灰度步骤与回滚预案（v1 占位）。

    [进入 05 阶段](05-deployment/index.md)

-   **06 实施** <span class="kb-pill kb-status-planned">planned</span>

    ---

    上线割接时间表、业务操作培训与 Hypercare 交接清单（v1 占位）。

    [进入 06 阶段](06-implementation/index.md)

-   **07 生产维护** <span class="kb-badge-active">v1 主力运行</span>

    ---

    v1 核心工作区：生产 Query 闭环 Runbook、FF 事件知识库与虚构系统台账。

    [进入生产维护](07-maintenance/index.md)
    {: .kb-stage-active }

</div>

## 项目管理与 MI 看板

<div class="grid cards kb-ops-grid" markdown>

-   **项目管理与周报**

    ---

    里程碑进度、任务清单、RAG 风险跟踪以及自动生成的周报（Markdown、Outlook 纯文本与独立 HTML 附件）。

    <!-- BEGIN GENERATED:LATEST_REPORT -->
    [项目总览](project/index.md) · [最新周报 (2026-11-27)](project/reports/weekly-2026-11-27.md)
    <!-- END GENERATED:LATEST_REPORT -->

-   **构建时 MI 统计看板**

    ---

    构建期聚合全库 front matter 生成的静态内联 SVG 图表与数据明细表，支持亮/暗双主题与打印导出。

    [查看 MI 报表](mi/index.md)

</div>
