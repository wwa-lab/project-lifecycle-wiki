[English](README.md) | **简体中文**

# 项目生命周期与生产运维 LLM 知识库 (`prod-kb`)

这是一个基于 MkDocs Material 构建的静态、完全离线可用、中英双语（`English` / `简体中文`）**项目生命周期与生产运维知识库**：编码 Agent 将原始邮件、会议笔记或 PDF 整理成结构化 Markdown 草稿，由人工审阅确认后进入构建流程，网站最终只展示经人审通过的已确认成果、学习与知识、可复用资产以及可核验的管理层证据。

- **线上演示站点（英文）：** <https://wwa-lab.github.io/project-lifecycle-wiki/>
- **线上演示站点（简体中文）：** <https://wwa-lab.github.io/project-lifecycle-wiki/zh/>

> **⚠️ 虚构演示数据声明与生产安全边界**
>
> - **100% 虚构 POC 数据：** 本仓库中的所有公司、项目、系统、人员、主机、工单和账号均为虚构演示数据（`Example Corp`、`@example.com`、`*.internal.example`、项目 `beacon-ops` 灯塔运维平台 / `harbor-ledger` 港湾账本迁移、系统 `OPG` / `NBS` / `ACL` / `HLG`，以及 `INC-DEMO-*`、`QRY-DEMO-*`、`ACCT-DEMO-*`、`TXN-EXAMPLE-*` 等合成编号）。**不包含任何真实公司信息、客户数据、密钥或生产数据。**
> - **人机边界（Human-in-the-loop）：** Agent **绝不**直接连接、查询或修改生产环境。遇到生产问题时，Agent 只分析仓库内文档并给出**只读建议查询**，由人工在生产环境执行后再把脱敏结果反馈回知识库。

---

## 1. Quick Start（通俗快速上手 / ELI5）

### 用生活化类比讲清整个流程

可以把这套仓库想象成一家**分工明确的编辑部 + 公开陈列室**：

1. **原始材料（`inbox/` 收件盘和聊天笔记）** — 平时收到的 `.eml` / `.msg` 邮件、`.pdf` 报告、会议零散记录或生产咨询，先放进「收件盘」（`inbox/` 或直接发给 Agent）。
2. **Agent 整理成草稿（`wiki/` + `raw/`）** — 编码 Agent 就像编辑助理：它会先把原件锁进只读档案柜（`raw/`，之后永不修改），再在 `wiki/` 里写好一张格式整齐的 Markdown 卡片，并在上面盖一个**「草稿」印章**（`draft: true`、`status: open` 或带 `draft` 标签）。
3. **你来审阅确认（人工把关）** — 你是总编辑：核对事实是否准确，补全 `received` / `published` / `uses` 等字段，并摘掉草稿印章（例如把 `status` 改为 `done` 或 `closed`，或运行 `scripts/close_runbook.py`）。
4. **本地构建与检查（`bash scripts/build.sh`）** — 质检员兼印刷机：逐一校验元数据与链接，**把所有带草稿印章的卡片留在后台、绝不印进对外页面**，顺手算好管理层证据表，输出静态网站到 `site/`。
5. **`git push` 与发布（`scripts/publish.sh --publish`）** — 提交代码并发布后，站点更新到 `gh-pages`，自动展示**所有已审阅确认的成果**。

### 第一次在本地跑起来（4 条命令）

前置条件：本机已安装 Python 3（`python3`）和 Git。请始终使用项目本地虚拟环境（不要全局安装依赖，也不要使用 `sudo`）：

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
bash scripts/build.sh
.venv/bin/mkdocs serve
```

启动后在浏览器打开：

- 英文版：<http://127.0.0.1:8000/>
- 简体中文版：<http://127.0.0.1:8000/zh/>

### `bash scripts/build.sh` 依次做了什么（6 步）

| 步骤 | 执行命令 | 作用 |
| --- | --- | --- |
| `[1/6]` | `.venv/bin/python scripts/weekly_report.py --only-if-empty` | 仅当 `wiki/project/reports/` 尚无周报时自动生成一份默认周报 |
| `[2/6]` | `.venv/bin/python scripts/validate_frontmatter.py` | 校验 `data/*.yaml` 与全部 `wiki/**/*.md` 的 front matter、ID 唯一性、日期逻辑、中英一致性和内部链接 |
| `[3/6]` | `.venv/bin/python scripts/build_portal.py` | 生成中英文门户页（项目一览、各项目详情页、学习与知识、可复用资产、场景页、管理层证据页） |
| `[4/6]` | `.venv/bin/python scripts/sync_nav.py` | 同步 `mkdocs.yml` 中英文导航（Runbook/FF 侧栏默认最多 20 条）、`07-maintenance/index*.md` 表格及最新周报链接 |
| `[5/6]` | `.venv/bin/python scripts/build_mi.py` | 生成 `wiki/mi/index.md` 和 `wiki/mi/index.zh.md` 离线内联 SVG 图表与报表（排除草稿） |
| `[6/6]` | `.venv/bin/mkdocs build --strict` | 严格构建站点到 `site/`；`scripts/mkdocs_hooks.py` 会在构建和建索引前移除全部草稿 |

---

## 2. User Guide（使用指南）

### 2.1 站点怎么看

顶部导航提供五个核心入口（右上角支持浅色/深色主题切换、`English` / `简体中文` 语言切换以及浏览器本地全文搜索）：

- **项目一览（`/` 与 `/zh/`）：**
  - 按 `data/projects.yaml` 展示**项目卡片**（例如 *灯塔运维平台*、*港湾账本迁移*），每张卡片显示当前所处阶段徽章、7 阶段迷你进度条、全周期已确认成果数和最近发布日期。
  - **右侧边栏**提供「按场景上手」入口、「资料与资产」计数（学习与知识、可复用资产）以及「管理层证据」摘要卡。
  - 顶部门禁说明明确提示：草稿、进行中的会话和 `inbox/` 原文不会出现在网站中。
- **七阶段轨道与成果柜（`/projects/<project-id>/`）：**
  - 页面上方是横向 **7 阶段 SDLC 轨道**：`01 估算` → `02 调研` → `03 建设` → `04 测试` → `05 部署` → `06 实施` → `07 生产维护`，高亮标出该项目的 `current_stage`。
  - 下方是按阶段收纳的**成果柜**：**当前阶段排在最前**，其余阶段按 `01`–`07` 顺序列出，最后是**项目级**（`stage: project` 或未归入 7 阶段的产出，如立项里程碑）。每个柜内按 `date` 倒序、`id` 升序排列。
  - 展开「项目」菜单还可以查看 **SDLC 阶段** 说明页（`01-estimation/` 至 `07-maintenance/`）、**项目跟踪与 MI**（`project/` 里程碑、任务、周报）以及 **MI 报表**（`mi/`）。
- **学习与知识（`/learn/`）：**
  - 按**主题**分组（来自 `data/topics.yaml`，如 `批处理`、`运维`、`发版`、`账本`、`AI`），并标注关联的**场景**，不按项目阶段归类。收纳 `study`（学习笔记）、`research-note`（调研笔记）和 `reference`（收集资料）。
- **可复用资产（`/reuse/`）：**
  - 按 4 类分组：`SOP`、`Flow`、`Skill`、`Prompt`。
  - 每条资产旁显示被配置项目的复用/关联情况（`SOP`/`Skill` 显示「用于 N 个项目」，`Flow` 显示「关联 N 个项目」）。
- **场景入口（`/scenarios/` 与 `/scenarios/<id>/`）：**
  - 面向具体任务场景（`发版`、`故障`、`调研`），把同一场景下已确认的 **SOP / Flow**、**Skill**、**Prompt**、**已确认项目例子** 和 **相关学习资料** 汇总到同一页，方便新人按场景直接上手。
- **管理层证据页（`/evidence/`）：**
  - 展示 4 组可审计指标，每组均可展开或对照旁边的明细表逐条核对来源；刻意不展示 AI 使用量、调用次数或 token 数。

---

### 2.2 怎么新增内容

> **重要原则：** 切勿手改自动生成页面（`wiki/index*.md`、`wiki/projects/<id>*.md`、`wiki/learn/index*.md`、`wiki/reuse/index*.md`、`wiki/scenarios/*.md`、`wiki/evidence/index*.md`、`wiki/mi/index*.md`）或自动生成区块（`mkdocs.yml` 导航块、`wiki/07-maintenance/index*.md` 列表块、`wiki/project/index*.md` 最新周报块）。请编辑下方的源配置文件或内容页，再执行 `bash scripts/build.sh`。

#### A. 加一个新项目（`data/projects.yaml`）

在 `data/projects.yaml` 的 `projects:` 下新增一项：

```yaml
defaults:
  weekly_report_project: beacon-ops

projects:
  - id: beacon-ops
    name_en: Beacon Ops Platform
    name_zh: 灯塔运维平台
    current_stage: 07-maintenance
    order: 1
  - id: ledger-archive        # 仅允许小写 kebab-case（^[a-z0-9]+(?:-[a-z0-9]+)*$）
    name_en: Ledger Archive
    name_zh: 账本归档项目
    current_stage: 02-discovery  # 必填，必须为 7 个阶段 key 之一（无默认值兜底）
    order: 3
```

保存后运行 `bash scripts/build.sh`，系统会自动生成 `wiki/projects/ledger-archive.md` 和 `.zh.md` 并更新首页和导航。（注意：不要把 `current_stage` 写进 Markdown 页面 front matter，`validate_frontmatter.py` 会报错拦截。）

#### B. 加一条项目成果

项目成果可通过**手动新建 Markdown** 或 **邮件/PDF 自动录入**两种方式添加：

1. **手动新建 Markdown**（例如放在 `wiki/projects/harbor-ledger/DSC-0004.md`）：

   ```yaml
   ---
   id: DSC-0004
   title: "Settlement cutoff survey"
   nav_title: "结算截点调研"
   nav_title_en: "Settlement cutoff survey"
   project: harbor-ledger
   stage: 02-discovery
   type: report
   system: n/a
   date: 2026-11-28
   received: 2026-11-25
   published: 2026-11-28
   uses:
     - FLOW-0001
     - SKILL-0003
   status: done
   tags:
     - discovery
     - harbor-ledger
   links:
     - IDX-02-DISCOVERY
   ---
   ```

   如果尚在编写中不想公开展示，请设 `status: open`、`draft: true`，并在 `tags:` 中保留 `draft`（确认发布前先不写 `published`）。

2. **邮件 / PDF 录入**（适用于 07 生产维护阶段的 Runbook 和 FF 记录）：
   - 将 `.eml`、`.msg` 或 `.pdf` 文件放入 `inbox/`。
   - 先演练预览（不写盘、不移动文件）：
     ```bash
     .venv/bin/python scripts/ingest_email.py inbox/<文件名> --dry-run
     ```
   - 批量录入 `inbox/` 中所有待处理文件（`--kind auto` 自动识别 `ff` 或 `query`，提取纯文本到 `inbox/processing/<stem>.txt`，在 `wiki/07-maintenance/ff/` 或 `runbooks/` 生成带 `draft` 的条目，并将原件原封不动归档到 `raw/`）：
     ```bash
     .venv/bin/python scripts/ingest_email.py --all
     ```
   - 如果是业务咨询 Runbook，待人工在生产执行只读查询并把脱敏结果保存到 `inbox/processing/RB-0004-human-result.txt` 后，用以下命令闭环：
     ```bash
     .venv/bin/python scripts/close_runbook.py RB-0005 \
       --result-file inbox/processing/RB-0004-human-result.txt \
       --resolution "Confirmed settlement batch cleared after cutoff window." \
       --ttr 1.0 \
       --root-cause "Synthetic cutoff window delay on opg-worker-01.internal.example"
     ```

#### C. 加一条学习与知识（`wiki/learn/`）

在 `wiki/learn/` 下新建 `KN-NNNN.md`（以及可选的 `KN-NNNN.zh.md`）。其中 `topics` 必须在 `data/topics.yaml` 中已配置（如需新主题，先在 `data/topics.yaml` 添加 `id`、`name_en`、`name_zh`）：

```yaml
---
id: KN-0006
title: "Idempotent batch retries"
nav_title: "幂等批处理重试"
nav_title_en: "Idempotent batch retries"
type: study           # study | research-note | reference
date: 2026-11-28
published: 2026-11-28
status: done
tags:
  - learn
  - batch
topics:               # 必填且非空，取值须存在于 data/topics.yaml
  - batch
scenarios:            # 可选，取值须存在于 data/scenarios.yaml
  - incident
---
```

#### D. 加一个可复用资产（`wiki/reuse/` — SOP / Flow / Skill / Prompt）

在 `wiki/reuse/` 下新建 `<SOP|FLOW|SKILL|PR>-NNNN.md`（及可选 `.zh.md`）：

```yaml
---
id: SOP-0003
title: "Cutover dry-run SOP"
nav_title: "割接演练 SOP"
nav_title_en: "Cutover dry-run SOP"
type: sop             # sop | flow | skill | prompt
date: 2026-11-28
published: 2026-11-28
status: done
tags:
  - reuse
  - sop
scenarios:
  - release
---
```

当某条**已确认的项目成果**在 `uses:` 中写上 `SOP-0003` 时，可复用资产页和证据页就会统计到该项目的复用记录。

#### E. 加一个场景（`data/scenarios.yaml`）

在 `data/scenarios.yaml` 的 `scenarios:` 下新增配置：

```yaml
  - id: audit-prep          # 小写 kebab-case
    name_en: Audit Prep
    name_zh: 审计准备
    sop:                    # 接受 type 为 sop 或 flow 的 ID
      - SOP-0001
    skills:                 # 接受 type 为 skill 的 ID
      - SKILL-0003
    prompts:                # 接受 type 为 prompt 的 ID
      - PR-0003
    examples:               # 接受已确认且归属已配置项目的成果 ID
      - DSC-0001
```

四个列表字段（`sop`、`skills`、`prompts`、`examples`）均为必填（没有可填 `[]`）。若引用了草稿或不存在的 ID，构建时会自动过滤并在标准输出打印 `REPORT: Invalid/draft scenario references ...`，不会让草稿漏入站点。

---

### 2.3 Front Matter 字段说明

以下规则严格以仓库实际校验器 `scripts/validate_frontmatter.py` 与 `scripts/_portal_model.py` 为准。

#### 内容类型 `type` 枚举

| 所属板块 | 允许的 `type` 取值 |
| --- | --- |
| 项目成果 | `runbook`、`ff`、`system`、`milestone`、`task`、`report` |
| 学习与知识 | `study`、`research-note`、`reference` |
| 可复用资产 | `sop`、`flow`、`skill`、`prompt` |
| 结构性页面 | `stage-index`、`hub` |

#### 字段校验规则表

| 字段 | 适用范围 / 是否必填 | 说明与约束 |
| --- | --- | --- |
| `id` | 全部页面必填 | `wiki/` 内全局唯一非空字符串（如 `RB-0004`、`DSC-0001`、`KN-0001`、`SOP-0001`） |
| `title` | 全部页面必填 | 非空字符串；禁止包含控制字符或原始 HTML 标签（`<...>`） |
| `type` | 全部页面必填 | 上表 15 种类型之一 |
| `date` | 全部页面必填 | `YYYY-MM-DD` 日期格式 |
| `status` | 全部页面必填 | 草稿态：`open`、`draft`、`pending`、`wip`、`unpublished`、`review` · 非草稿确认态：`in-progress`、`planned`、`resolved`、`closed`、`done`、`at-risk` |
| `tags` | 全部页面必填 | 非空字符串列表（YAML list） |
| `project` | 已确认的项目成果必填 | 只要 `type` 属于项目成果且通过发布门禁，必须填写且值须在 `data/projects.yaml` 中配置 |
| `stage` | `stage-index` 必填；项目成果建议填写 | `01-estimation`、`02-discovery`、`03-build`、`04-testing`、`05-deployment`、`06-implementation`、`07-maintenance` 或 `project`（旧名 `01-budget` 会被拒绝；页面 front matter 禁止写 `current_stage`） |
| `draft` | 可选 | 布尔值（`true` / `false`） |
| `received` | 可选 | `YYYY-MM-DD`；对于已发布条目，校验器要求 `received <= published` |
| `published` | 建议已确认页面填写 | `YYYY-MM-DD`；管理层证据 ① 和 ③ 依赖此字段（缺失时校验器会打印 `REPORT` 提示） |
| `uses` | 可选 | 引用的可复用资产 ID 列表（如 `SOP-0001`、`SKILL-0001`、`FLOW-0001`） |
| `topics` | 学习与知识（`study`、`research-note`、`reference`）必填 | 非空列表，每项须在 `data/topics.yaml` 中定义 |
| `scenarios` | 可选 | 列表，每项须在 `data/scenarios.yaml` 中定义 |
| `links` 或 `related` | `hub`、`stage-index` 及全部项目成果必填 | 非空列表，每一项必须是 `wiki/` 中已存在的页面 `id`（学习与知识、可复用资产页可选） |
| `system` | `stage-index`、`runbook`、`ff`、`system` 必填 | 须匹配某个 `type: system` 页面的 `system` 代码（如 `ACL`、`HLG`、`NBS`、`OPG`），或填 `n/a` |
| `severity`、`root_cause`、`time_to_resolve`、`recurrence` | `runbook`、`ff` 必填 | `severity`：`P1`–`P4` · `root_cause`：非空字符串 · `time_to_resolve`：≥ `0` 的数字（小时） · `recurrence`：≥ `1` 的整数 |
| `owner`、`planned_date`、`actual_date`、`rag_status`、`risk` | `milestone`、`task` 必填 | `owner`：非空字符串 · `planned_date`：`YYYY-MM-DD` · `actual_date`：`YYYY-MM-DD` 或 `null` · `rag_status`：`green \| amber \| red` · `risk`：非空字符串或 `null` |
| `source_format`、`source_file` | 可选溯源字段 | `source_format`：`eml \| msg \| pdf \| manual` · `source_file`：仓库内相对路径，除 `source_format: manual` 外磁盘上必须存在该文件 |
| `nav_title`、`nav_title_en` | 可选展示字段 | 中/英文短导航标题（禁止控制字符与原始 HTML 标签） |

#### 中英双语文件（`.zh.md`）一致性规则

并不是每页都必须翻译（`fallback_to_default: true` 会自动兜底展示默认页）。但如果新建了 `<name>.zh.md`，`scripts/validate_frontmatter.py` 会强制校验：

- 必须存在同目录同名的默认 `<name>.md`（不允许孤立 `.zh.md`）。
- `id` 必须与 `<name>.md` 完全一致。
- 以下 8 个元数据字段必须与 `<name>.md` 保持完全一致：`type`、`stage`、`system`、`project`、`date`、`received`、`published`、`uses`。

---

### 2.4 草稿与发布门禁规则

所有生成器与构建钩子共用 `scripts/_portal_model.py` 中的 `is_published(meta)`。只要满足以下**任意一条**，页面即被判定为**草稿 / 未发布**：

1. `draft` 为真值（如 `draft: true`、`1` 或 `"true"` / `"yes"` / `"1"`）。
2. `status` 为 `open`、`draft`、`pending`、`wip`、`unpublished` 或 `review`（不区分大小写）。
3. `tags` 包含 `draft`、`pending`、`wip`、`unpublished` 或 `review` 中任意一项（不区分大小写）。

**门禁如何生效：**

- `scripts/mkdocs_hooks.py` 的 `on_files` 钩子以优先级 `100` 运行（严格早于 `mkdocs-static-i18n` 的 `-100`），只要默认页 `.md` 或译文 `.zh.md` 任意一方未通过 `is_published`，整对文件都会从构建列表中移除。
- `build_portal.py`、`sync_nav.py`、`build_mi.py`、`weekly_report.py` 同样过滤掉草稿，确保草稿 ID 不会出现在公开 HTML、`search/search_index.json`、`zh/search/search_index.json`、`sitemap.xml` 或导航栏里。

**把草稿转为正式发布的检查清单：**

1. 人工审阅正文与事实准确性，确认不含任何真实公司或客户信息。
2. 删除 `draft: true`（或改为 `draft: false`），并从 `tags:` 中删掉 `draft` 等草稿标签。
3. 把 `status:` 改为已确认态（`done`、`closed`、`resolved`、`in-progress`、`planned` 或 `at-risk`）。
4. 项目成果务必确认已填写正确的 `project:`、`published: YYYY-MM-DD`（以及适用的 `received: YYYY-MM-DD`，且 `received <= published`）。
5. 运行 `bash scripts/build.sh` 确认零报错零警告。

---

### 2.5 管理层证据数字怎么算

管理层证据页（`wiki/evidence/index.md` / `.zh.md`）以及首页右侧「管理层证据」卡片由 `scripts/_portal_model.py` 与 `scripts/build_portal.py` 确定性计算，统计区间读取自 `data/evidence.yaml`：

```yaml
window:
  start: 2026-11-01
  end: 2026-11-30
```

| 指标 | 计算口径 | 关键细节 |
| --- | --- | --- |
| **① 区间内发布的成果** | 统计**三块公开内容**（项目成果 + 学习与知识 + 可复用资产）中所有已确认且 `window.start <= published <= window.end` 的条目，按 `id` 去重 | **区间含首尾（inclusive）**，即包含 `start` 与 `end` 当天。缺 `published` 字段的条目不计入（不会拿 `date` 替代）。注意：首页项目卡片上的「已确认成果数」统计的是**不限区间、仅限项目成果**，因此两者口径不同。 |
| **② 被多个项目复用的 SOP / Skill** | 统计**不限时间区间**内，在 `data/projects.yaml` 已配置项目的已确认项目成果里，通过 `uses:` 被 **≥ 2 个不同项目**引用的可复用资产数量 | **只统计 `type: sop` 与 `type: skill`**（`REUSE_METRIC_TYPES = {"sop", "skill"}`），**不含 `flow` 与 `prompt`**。 |
| **③ 从收到材料到 review 后发布（中位数）** | 对区间 `[window.start, window.end]`（含首尾）内发布的已确认**项目成果**，计算每条的 `(published - received).days`，再求中位数 | **中位数规则：** 奇数条取排序后正中间的值；**偶数条取中间两值的平均数**（整数显示为整数天，否则保留 1 位小数；无有效条目显示 `—`）。缺 `received` 或 `published` 的条目不计入、不估算补齐，并明示在「未计入清单」中供核对。 |
| **④ 各项目当前阶段** | 读取 `data/projects.yaml`（按 `order` 排序），列出每个项目的 `current_stage` 与全周期已确认项目成果总数 | `current_stage` 仅从 `data/projects.yaml` 读取，不允许缺省回退。 |

---

### 2.6 常见报错与修复

| 常见报错 | 原因 | 修复办法 |
| --- | --- | --- |
| `confirmed project artifact missing required 'project' field (Q1)` 或 `unknown 'project'` | 已确认的项目成果缺少 `project` 字段，或填写了未在 `data/projects.yaml` 注册的项目 ID | 补上 `project: <id>`，或先在 `data/projects.yaml` 中配置该项目 |
| `'current_stage' is forbidden in page front matter` | 把 `current_stage` 写进了 Markdown 页面 front matter | 删除页面里的 `current_stage`，只在 `data/projects.yaml` 维护阶段 |
| `stage '01-budget' has been renamed to '01-estimation'` | 使用了已更名的旧阶段标识 | 改为 `stage: 01-estimation` |
| `'received' (...) must not be later than 'published' (...) (Q-I)` | 已确认条目的 `received` 晚于 `published` | 检查并修正 `received` 或 `published`，确保 `received <= published` |
| `unknown value '...' in 'topics'` / `'scenarios'` / `'system'` | 引用了未登记的主题、场景或系统代码 | 先在 `data/topics.yaml`、`data/scenarios.yaml` 注册，或新增对应的 `type: system` 页面 |
| `translation '...' must match default page` 或 `orphan translation` | `.zh.md` 缺少同名的默认 `.md`，或 `id` / 8 个对齐字段与默认页不一致 | 确保 `.md` 和 `.zh.md` 的 `id`、`type`、`stage`、`system`、`project`、`date`、`received`、`published`、`uses` 完全一致 |
| `'links' points to unknown id '...'` | `links` 或 `related` 里引用了不存在的页面 `id` | 修正拼写错误或补建目标页面 |
| `mkdocs build --strict` 因断链报错失败 | **已确认**页面用 Markdown 链接 `[...](...)` 指向了被门禁排除的**草稿**，或直接链接了 `raw/` 下的原件 | 不要从已确认页面链接到草稿（或先将目标页转正发布）；引用 `raw/` 文件请用反引号 `` `raw/file.eml` ``，不要写 Markdown 超链接 |
| `Target already exists in raw/ (immutable)` | `inbox/` 中待录入文件与 `raw/` 已有归档重名 | 严禁覆盖 `raw/`；把 `inbox/` 中的新文件改用带日期或序号的唯一文件名 |
| `Publish refused: git remote 'origin' is not configured` 或 `HEAD is unborn` | 在没有配置远程或没有任何 commit 时执行了 `--publish` | 本地测试请使用默认 dry-run（`bash scripts/publish.sh`）；需要发布时先 commit 并按规范配置远程 |

---

### 2.7 发布（`scripts/publish.sh`）

本项目不使用 GitHub Actions，而是从本地通过脚本安全发布：

- **演练模式（默认，不会推远端也不会移动 `inbox/`）：**

  ```bash
  bash scripts/publish.sh
  # 等价于：bash scripts/publish.sh --dry-run
  ```

  会自动用 `--dry-run` 预览 `inbox/`，执行 `bash scripts/build.sh`，并把静态站点构建到 `site/`。

- **正式发布（必须显式指定）：**

  ```bash
  bash scripts/publish.sh --publish
  # 可选指定远程名：bash scripts/publish.sh --publish --remote origin
  ```

  需要显式传入 `--publish`（或设置环境变量 `PRODKB_CONFIRM_PUBLISH=yes`），且本地必须已有 Git 远程和至少一个提交（`HEAD`）。脚本会正式录入 `inbox/`、运行 `bash scripts/build.sh --no-site-build`，并调用 `.venv/bin/mkdocs gh-deploy --clean --strict --remote-name <remote> --remote-branch gh-pages`。

- **本地同步界面与双击脚本：**
  - Web 同步按钮：运行 `.venv/bin/python scripts/sync_server.py`，浏览器访问 `http://127.0.0.1:8770`（仅监听本机回环地址；默认只有 **演练（Dry-run）**，点击 **发布（Publish）** 需输入 `PUBLISH` 二次确认）。
  - macOS 双击运行：双击根目录的 `同步知识库.command`，会先执行演练；仅在交互式终端且远程与 `HEAD` 就绪时才提示输入 `PUBLISH` 进行真实发布。
  - 并发锁：通过 `.publish.lock/`（记录 PID）防止并发发布冲突，并支持死锁自动恢复。
- **配置 GitHub Pages：** 打开仓库 **Settings → Pages → Build and deployment**，选择 **Deploy from a branch**，分支选 **`gh-pages`**、目录选 **`/ (root)`** 保存。在公司内部 GitHub Enterprise 上建议把可见性设为 **Private / Internal**。
- **可选站点核验脚本：** 运行 `bash scripts/build.sh` 后，可执行 `.venv/bin/python scripts/dev/verify_build_output.py`，对 `site/` 和 `site/zh/` 做端到端 HTML 检查（零草稿泄漏、阶段顺序、链接有效性以及 4 项管理层证据独立重算）。

---

## 3. 与 Agent 协作的日常工作流和提示词示例

### 日常 4 步协作流（VS Code / Paseo）

1. **喂原始材料：** 把 `.eml` / `.msg` / `.pdf` 放进 `inbox/`，或者把脱敏后的文字笔记直接贴给 VS Code（Copilot / Claude Code / Codex / OpenCode）或 Paseo（`agy`）里的 Agent。
2. **让 Agent 生成草稿：** Agent 遵循 `AGENTS.md`，在 `wiki/` 生成结构完整的 Markdown 草稿（带 `status: open`、`draft: true`、`draft` 标签），如有 `inbox/` 原件则自动归档至 `raw/`。
3. **你来审阅（或人工跑只读查询）：** 你核对内容并补充脱敏反馈；确认无误后去掉草稿标记、补齐 `published` 与 `project`。
4. **构建、预览并提交：** 执行 `bash scripts/build.sh` 与 `.venv/bin/mkdocs serve` 检查效果，再 `git add`、`git commit`、`git push`，最后按需运行 `bash scripts/publish.sh --publish`。

仓库 `.github/prompts/` 下已内置 4 个常用工作流模板：
- `ingest-ff-mail.prompt.md` — 录入 Firefighting 总结邮件到 `wiki/07-maintenance/ff/`
- `new-query-case.prompt.md` — 分诊业务咨询邮件/PDF 并生成只读查询 Runbook 草稿
- `close-runbook.prompt.md` — 使用 `scripts/close_runbook.py` 闭环草稿 Runbook
- `weekly-report.prompt.md` — 更新里程碑/任务状态并生成周报

### 可直接复制使用的提示词示例

**示例 1 — 让 Agent 根据原始笔记生成一条项目成果草稿**
> 请阅读 `AGENTS.md` 和 `data/projects.yaml`。根据下面这段脱敏后的调研笔记，为项目 `harbor-ledger` 新增一条 **草稿状态** 的 `02-discovery` 成果 `DSC-0004`（同时生成 `wiki/projects/harbor-ledger/DSC-0004.md` 和 `DSC-0004.zh.md`），设定 `received: 2026-11-28`、`uses: [FLOW-0001, SKILL-0003]`，保留 `status: open`、`draft: true` 和 `draft` 标签。完成后运行 `bash scripts/build.sh`，确认站点里不会露出这条草稿。

**示例 2 — 处理生产咨询邮件并闭环 Runbook**
> 请按 `.github/prompts/new-query-case.prompt.md` 流程处理 `inbox/<文件名>`：先用 `scripts/ingest_email.py --kind query --dry-run` 预览再正式录入，检索 `wiki/07-maintenance/` 中相似故障，在 `## Investigation steps` 和 `## Suggested queries (read-only, human executes)` 给出仅限人工执行的只读 SQL/CLI 检查。等我把脱敏查询结果放进 `inbox/processing/RB-XXXX-result.txt` 后，再用 `scripts/close_runbook.py` 闭环并跑 `bash scripts/build.sh`。

**示例 3 — 审阅通过后把草稿转正发布**
> 我已经审阅完 `wiki/projects/harbor-ledger/DSC-0003.md`（及 `.zh.md`），请帮我转正：把 `status` 改为 `done`，去掉 `draft: true` 和 `draft` 标签，在英文和中文文件中同步补充 `received: 2026-11-27` 和 `published: 2026-11-29`，然后运行 `bash scripts/build.sh` 与 `.venv/bin/python scripts/dev/verify_build_output.py` 验证通过。

**示例 4 — 新增一条学习笔记或可复用资产，并挂到场景入口**
> 请在 `wiki/learn/` 下新增一条已确认的运维学习笔记 `KN-0006`（topic 填 `ops`，scenario 填 `incident`），或在 `wiki/reuse/` 新增 `SOP-0003` 并把它加入 `data/scenarios.yaml` 的 `release` 场景。改完运行 `bash scripts/build.sh`，确认没有 `REPORT: Invalid/draft scenario references` 异常提示。

---

## 4. 仓库结构一览

```text
.
├── AGENTS.md                  # 仓库唯一权威规则：虚构数据红线、Schema 与 Agent 工作流
├── README.md                  # 英文文档（默认）
├── README.zh-CN.md            # 简体中文文档
├── mkdocs.yml                 # MkDocs Material 配置（中英文导航块由 sync_nav.py 自动管理）
├── requirements.txt           # 本地 .venv Python 依赖
├── 同步知识库.command          # macOS 双击启动器（默认演练，确认后发布）
├── .github/
│   ├── copilot-instructions.md
│   └── prompts/               # 内置 Agent 工作流提示词（FF 录入、咨询分诊、Runbook 闭环、周报）
├── data/                      # 单一数据源 YAML 配置
│   ├── projects.yaml          # 已配置项目、current_stage、展示顺序、weekly_report_project
│   ├── topics.yaml            # 学习与知识允许的主题 ID 列表
│   ├── scenarios.yaml         # 场景入口（sop、skills、prompts、examples）
│   └── evidence.yaml          # 管理层证据统计时间窗（start、end，含首尾）
├── inbox/                     # 待录入的 .eml / .msg / .pdf 投放区
│   └── processing/            # 自动提取的纯文本 .txt 与人工查询反馈文件
├── raw/                       # 不可变原始文件归档区（禁止修改或覆盖）
├── scripts/                   # 构建、校验、门户生成、录入与发布脚本
│   ├── build.sh               # 6 步全流程校验与严格构建脚本
│   ├── publish.sh             # 一键同步脚本（默认 dry-run；--publish 才推送）
│   ├── sync_server.py         # 本地回环 Web 同步按钮（127.0.0.1:8770）
│   ├── validate_frontmatter.py# YAML front matter、日期、链接、双语一致性与门禁校验
│   ├── build_portal.py        # 生成中英文门户页与管理层证据页
│   ├── sync_nav.py            # 同步 mkdocs.yml 导航、07-maintenance 表格与最新周报链接
│   ├── build_mi.py            # 生成 wiki/mi/index*.md（含离线内联 SVG 图表）
│   ├── ingest_email.py        # 多格式（.eml/.msg/.pdf）自动录入脚本
│   ├── close_runbook.py       # 注入人工反馈并闭环草稿 Runbook
│   ├── weekly_report.py       # 生成周报（.md / .email.txt / .html）
│   ├── mkdocs_hooks.py        # 构建期草稿排除（on_files priority 100）、锚点规范化与 XSS 转义
│   ├── _frontmatter.py        # 公共 front matter 解析与安全 Markdown 工具
│   ├── _portal_config.py      # data/*.yaml 严格加载与校验
│   ├── _portal_model.py       # 公共发布门禁、阶段轨道与证据计算纯函数模型
│   └── dev/                   # 虚构测试样本生成、单测/端到端测试及 verify_build_output.py
└── wiki/                      # MkDocs 文档根目录（默认英文 *.md + 可选 *.zh.md 译文）
    ├── index.md / .zh.md      # [自动生成] 项目一览首页
    ├── projects/              # [自动生成 <id>*.md] 及各项目专属成果目录（如 harbor-ledger/）
    ├── 01-estimation/ .. 06-implementation/  # 其余 SDLC 阶段索引占位页（v1）
    ├── 07-maintenance/        # 生产维护主工作区：index*.md、systems/、runbooks/、ff/
    ├── project/               # 项目跟踪与周报：index*.md、milestones/、tasks/、reports/
    ├── learn/                 # [自动生成 index*.md] + KN-*.md 学习与知识条目
    ├── reuse/                 # [自动生成 index*.md] + SOP-*.md、FLOW-*.md、SKILL-*.md、PR-*.md
    ├── scenarios/             # [自动生成 index*.md 与 <scenario>*.md]
    ├── evidence/              # [自动生成 index*.md] 管理层证据页
    ├── mi/                    # [自动生成 index*.md] 构建期 MI 仪表盘
    └── assets/stylesheets/    # 离线安全自定义样式（extra.css）
```

> **禁止手改的自动生成目标：** `wiki/index*.md`、`wiki/projects/<project-id>*.md`、`wiki/learn/index*.md`、`wiki/reuse/index*.md`、`wiki/scenarios/*.md`、`wiki/evidence/index*.md`、`wiki/mi/index*.md`、`mkdocs.yml` 中的 `nav:` 与 `# BEGIN GENERATED:ZH_NAV` 区块，以及 `wiki/07-maintenance/index*.md` 和 `wiki/project/index*.md` 中的 `<!-- BEGIN GENERATED:... -->` 区块。

---

## 5. FAQ（常见问题）

**1. 为什么我刚写的 Markdown 页面没有出现在网站里？**
请先检查发布门禁（`scripts/_portal_model.py:is_published`）：只要存在 `draft: true`，或 `status` 为 `open` / `draft` / `pending` / `wip` / `unpublished` / `review`，或 `tags` 里包含这些词，页面就会被彻底排除在构建与搜索之外。此外，修改后请务必运行一次 `bash scripts/build.sh`，让 `build_portal.py` 和 `sync_nav.py` 重新生成门户列表与导航。

**2. 为什么首页项目卡片上的「已确认成果数」和「管理层证据 ①」数字不一样？**
两者口径不同：
- **首页项目卡片**统计的是该项目**全时间段、仅限项目成果**（`runbook`、`ff`、`system`、`milestone`、`task`、`report`）的已确认条数。
- **管理层证据 ①** 统计的是 `data/evidence.yaml` 指定时间窗内、**三块公开内容合并去重**（项目成果 + 学习与知识 + 可复用资产）的总数。

**3. 为什么「管理层证据 ②（跨项目复用）」不统计 `Flow` 和 `Prompt`？**
这是有意为之的设计（`REUSE_METRIC_TYPES = {"sop", "skill"}`）：管理层证据 ② 仅统计被 ≥ 2 个已配置项目在 `uses:` 中复用的 `SOP` 和 `Skill`；`Flow` 与 `Prompt` 仍可在「可复用资产」和「场景」页面中正常查看和使用。

**4. 为什么页面上不展示 AI 使用量、调用次数或 token 消耗？**
本仓库强调「结果与复用导向」的真实交付证据——只展示经人工审阅发布的成果、跨项目复用资产以及收到材料到发布的交付周期，不展示虚荣性的 AI 调用指标。

**5. 必须把每个页面都翻译成中英双语吗？**
不需要。`mkdocs.yml` 中 `mkdocs-static-i18n` 启用了 `fallback_to_default: true`，只有单语 `.md` 的页面（例如单独的 Runbook、FF、任务页）在访问 `/zh/` 时会自动回退显示默认页。若要额外维护 `.zh.md`，只需保证 `id` 与 8 个对齐字段和 `.md` 一致即可。

**6. 这套方案能在完全离线或公司内网环境使用吗？**
可以。`mkdocs.yml` 配置了 `theme.font: false`（完全使用本地系统字体，不加载 Google Fonts 或外部 CDN），MI 图表采用离线内联 `<svg>`，搜索由浏览器本地加载 `search_index.json` 完成，发布通过本地 `scripts/publish.sh` 直接推送到 `gh-pages`，不依赖外网或 GitHub Actions。

**7. 已知限制：在中文版 `/zh/` 搜索未翻译的回退页面时跳到了英文路径 `/`？**
因为 `mkdocs.yml` 对 `mkdocs-static-i18n` 开启了 `reconfigure_search: true`，构建出的 `site/search/search_index.json` 会把中英文条目合并并对未翻译的回退页面（如 `RB-*`、`FF-*`、`SYS-*`、`MS-*`、`TSK-*`、`weekly-*`）去重保留根路径 `/` URL，因此从 `/zh/` 搜索点击这些回退页面会打开根路径页面壳。

**8. 可以让 Agent 直接连生产库或自动执行运维命令吗？**
绝对不行。Agent 只能阅读仓库文件、执行本地校验构建脚本，并编写**人工执行的只读查询建议**；必须由运维人员核对后在生产执行，再把脱敏输出传回知识库。
