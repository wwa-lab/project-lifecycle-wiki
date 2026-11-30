# 项目生命周期协作知识库（`prod-kb`）

[English Documentation](README.md)

这是一个项目协作知识库网站：把邮件或文件放进收件盒，人审过之后，就会变成可以在网页里查阅的条目（项目进展、故障记录、操作说明等）。本仓库里的人名、系统和工单都是虚构演练数据，不是真实生产记录。

> **100% 虚构数据 POC：** 仓库内所有系统（`OPG`、`NBS`、`ACL`、`HLG`）、项目（`beacon-ops`、`harbor-ledger`）、人员（`Alex Example`、`Sam Sample`、`Pat Placeholder`、`@example.com`）、单号（`INC-DEMO-*`）和账号（`ACCT-DEMO-*`）均为虚构样例。Agent 绝不连接或操作生产环境，只为人工操作员生成**只读排查命令建议**。

## 快速开始

第一次使用请先看下面的「环境初始化、构建流水线与编写约定」，装好 `.venv`。日常只需做这三件事。

### 1. 看网站

```bash
open https://wwa-lab.github.io/project-lifecycle-wiki/zh/
```

- **做什么：** 用浏览器打开已发布的中文站点。英文站是同一地址去掉 `/zh/`。
- **你应该看到：** 项目组合首页，侧栏里有「过程记录」，以及各项目、学习和可复用资产页面。
- **如果失败：** 先检查网络。若要看本机刚构建的版本，先运行第 3 步的 `bash scripts/build.sh`，再执行 `.venv/bin/python -m http.server 8000 --directory site`，然后打开 <http://127.0.0.1:8000/zh/>。构建失败时看终端里是缺 `.venv`，还是 DLP / 校验报错。

### 2. 放入新邮件或文件：草稿 → 审核 → 转正

把 `.eml`、`.msg` 或 `.pdf` 放到 `inbox/` 后，按顺序执行。

**预览（不写文件、不移动原件）**

```bash
.venv/bin/python scripts/ingest_email.py inbox/your-file.eml --dry-run
```

- **做什么：** 解析文件，并在终端打印将要生成的草稿。
- **你应该看到：** 一篇带 `draft` 标记的 Markdown（故障 `FF-*`，或咨询 Runbook `RB-*`）。
- **如果失败：** 确认文件在 `inbox/` 且后缀受支持。若提示找不到 Python 模块，先完成环境初始化。

**生成草稿**

```bash
.venv/bin/python scripts/ingest_email.py inbox/your-file.eml
```

- **做什么：** 把原件归档到 `raw/`，并在 `wiki/` 写下带草稿标记的中英页面。
- **你应该看到：** 脚本打印新页面路径和 ID。草稿不会出现在公开导航或搜索里，这是正常的。
- **如果失败：** 阅读报错（常见是重复摄取或校验失败）。不要手工乱删 `inbox/` 或 `raw/` 里的原件。

**人工审核**

打开刚生成的 `wiki/` 页面（以及对应的 `.zh.md`），检查正文和脱敏节选，改完保存。无需额外命令。

**转正**

故障或知识类条目：

```bash
.venv/bin/python scripts/promote_entry.py FF-YYYY-NNNN --received YYYY-MM-DD --published YYYY-MM-DD
```

咨询类闭环（需已有人工回填的结果文件）请改用 `scripts/close_runbook.py`，详见下方「标准协作工作流」。

- **做什么：** 去掉草稿标记，写入收到/发布日期；此后该页可以进入导航并出现在站点上。
- **你应该看到：** 脚本确认该 ID 已转正，中英两份都通过校验。
- **如果失败：** 核对 ID 与日期格式（`YYYY-MM-DD`），并检查页面中是否还有未脱敏的邮件原文。转正后还要执行第 3 步，站点才会更新。

### 3. 构建并发布

```bash
bash scripts/build.sh
```

- **做什么：** 跑完 7 步校验（含生成过程记录页和 DLP）并写出 `site/`。
- **你应该看到：** 最后一行是 `Build pipeline completed successfully.`
- **如果失败：** 终端会标明失败步骤。先修好再构建，不要发布。

```bash
bash scripts/publish.sh
```

- **做什么：** 再跑一遍构建，并对照远程 `gh-pages` 的文件树，默认 `--dry-run`，**不会推送**。也可以双击仓库根目录的 `同步知识库.command`（同样默认演练；只有输入 `PUBLISH` 才会真正发布）。
- **你应该看到：** `Mode: DRY-RUN`；若树相同会提示跳过，若不同会说明只有加上 `--publish` 才会推送。
- **如果失败：** 先保证 `build.sh` 已通过，且已配置 `origin`。真正发布命令是 `bash scripts/publish.sh --publish`，需要明确批准后再运行。

---

## 核心能力

本仓库按 Karpathy LLM-Wiki 三层架构组织（`inbox/` 收件区 → 不可变 `raw/` 原件区 → 互链 `wiki/` 知识库 → 静态 `site/` 站点），用 MkDocs Material（`mkdocs-static-i18n` 中英双语）生成可离线部署的内网静态站点。


- **项目组合首页与中英双语门户（`EN` / `中文`）：**
  - **项目组合首页：** 按 `data/projects.yaml` 配置顺序展示全部项目、7 个固定 SDLC 阶段（`01 估算` → `07 生产维护`）当前状态、风险跳转锚点与最新已发布成果。
  - **三大货架（Three Shelves）：**
    1. **项目成果**：覆盖 `01`–`07` 跨项目阶段视图与项目工作区（`wiki/projects/<id>/`）。
    2. **学习与知识**（`wiki/learn/`）：按 `data/topics.yaml` 注册主题分类归档。
    3. **可复用资产**（`wiki/reuse/`）：沉淀 `SOP`、`Flow`、`Skill`、`Prompt` 四类资产（`SOP-*`、`FLOW-*`、`SKILL-*`、`PR-*`）。
  - **场景手册（`wiki/scenarios/`）：** 面向 **发版（Release）**、**故障（Incident）**、**调研（Research）** 的分步操作流，自动把步骤中的已发布资产 ID 渲染为可点击跳转链接。
  - **管理层证据页（`wiki/evidence/`）：** 基于 `data/evidence.yaml` 闭区间口径实时核验：
    - **① 窗口内已发布总量**（按三大货架拆解），并在项目成果下以 `↳ 其中：` 缩进子行区分 **已交付 / 已闭环** 与 **跟踪 / 台账**。具体数字每次构建都会按 `data/evidence.yaml` 的闭区间窗口重算，以 `wiki/evidence/` 为准。
    - **② 可复用资产复用数**：统计全时间跨 ≥ 2 个配置项目复用的 SOP 与 Skill 数量。
    - **③ 周期中位数（Cycle Time Median）**：突出展示 **已交付 / 已闭环非系统台账成果的中位数**，同时保留包含 `type: system` 在内的 **全口径历史参考值**。当前窗口的数字见证据页，不在本说明里写死。
    - **④ 项目当前阶段与成果分布表**（5 列完整表头：项目、当前阶段、已确认成果、已交付 / 已闭环、跟踪 / 台账）。
  - **过程记录（`wiki/process/`）：** 构建时根据 `wiki/log.md` 与 `docs/agent-runs/` 生成、按新到旧排列的站点页面（并发布打分卡副本）。
- **邮件摄取、闭环 Runbook 与多项目路由：**
  - `scripts/ingest_email.py` 支持从 `inbox/` 提取 `.eml`、`.msg`、`.pdf`，原件无损归档至 `raw/`，基于历史记录计算故障复发次数（`recurrence`），支持按 `--project <id>` 路由到默认目录或 `wiki/projects/<id>/`、可选 `--redact-excerpt` 脱敏节选正文，并生成带 `draft` 标记的草稿供审核。
  - `scripts/close_runbook.py` 支持全库检索 `RB-NNNN.md`（覆盖 `wiki/07-maintenance/runbooks/` 与 `wiki/projects/*/runbooks/`），回填人工排查结果与最终解决方案、清理草稿标记、记录 `--uses` / `--received`、同步 `.zh.md` 兄弟页元数据并执行原子化校验。
  - `scripts/promote_entry.py` 在双语人工审核完成后执行正式转正发布（写入 `--received`、`--published`、可选 `--project` 与 `--uses`）。
- **草稿隔离、DLP 防泄漏与构建校验：**
  - 门户页、侧边栏导航（`sync_nav.py`，已收录已发布的 `learn/*`、`reuse/*` 与阶段报告）、MI 看板（`build_mi.py`，含按项目分布维度）、搜索索引和 `sitemap.xml` 严格过滤 `draft: true`、`status: open` 及未审核标记。
  - 来源协作条精确区分：`source_format: manual` 且未引用资产（无 `uses`）显示为 **“人工编撰 · 审核已确认”**；邮件摄取或资产辅助页面显示为 **“AI 辅助起草 · 人工审核确认”**。
  - 确定性 DLP 扫描器（`scripts/check_dlp.py`）覆盖源码、配置文件、根目录 `mkdocs.yml` / `*.md` 以及构建产物 `site/`（含作者脚本/样式 `.js`/`.css` 与第三方主题资源凭证扫描，并豁免四段版本号 `v1.2.3.4` 误报）。

---

## 环境初始化、构建流水线与编写约定

### 1. 环境初始化

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.lock
```

**内网离线（Wheelhouse）安装示例：**

```bash
python3 -m venv .venv
.venv/bin/pip install --no-index --find-links /path/to/wheelhouse -r requirements.lock
```

可选启用本地 Git Pre-commit 门禁（检查源码 DLP、拦截仍含未脱敏 `Original email excerpt` 的暂存草稿，并运行单元测试）：

```bash
git config core.hooksPath scripts/hooks
```

### 2. 一键全量校验与静态站点构建（7 步流水线 + DLP）

构建前可通过环境变量设置批准的内网基础 URL（未设置时回退到 `mkdocs.yml` 默认值）：

```bash
export PRODKB_SITE_URL="https://kb.internal.example/prod-kb/"
bash scripts/build.sh
```

`bash scripts/build.sh` 依次执行：
- **前置检查：** `.venv/bin/python scripts/check_dlp.py` 扫描源码与配置。
- **[1/7]** `scripts/weekly_report.py`：生成当期周报并完整保留历史周报。
- **[2/7]** 先运行 `scripts/build_process_log.py`，再运行 `scripts/validate_frontmatter.py`：根据 `wiki/log.md` 与 `docs/agent-runs/` 生成 `wiki/process/` 下的中英过程记录页，然后校验 Front Matter 结构、枚举、双语继承一致性及页面 ID 互链；干净克隆环境中缺失被 `.gitignore` 忽略的 `raw/` 原件仅输出 `REPORT` 提示，在收件工作机可加 `--require-raw` 强制检查磁盘原件存在。
- **[3/7]** `scripts/build_portal.py`：生成中英双语首页、项目工作区、`01`–`06` 跨项目阶段视图、三大货架、场景页与证据页。
- **[4/7]** `scripts/sync_nav.py`：同步中英双语导航（含 `learn/*`、`reuse/*`、过程记录与阶段报告）及维护/项目概览表。
- **[5/7]** `scripts/build_mi.py`：生成仅统计已发布条目的 MI 管理看板（含按项目分布表）。
- **[6/7]** `.venv/bin/mkdocs build --strict`：严格模式编译 `site/` 并触发 `scripts/mkdocs_hooks.py` 的构建后 DLP 复检，以及把 CDN 加载器改写为本地桩文件。
- **[7/7]** `scripts/dev/verify_build_output.py`：校验草稿隔离、过程记录页、站点无外部运行时资源、全站所有 HTML `<table>` 表头/表体列数一致、证据指标重算一致性以及 EN/ZH 结构对等。

### 3. 双语编写约定（`.zh.md` 元数据继承）

在 `mkdocs-static-i18n` 后缀模式下：
- `page.md` 为英文主文件，`page.zh.md` 为简体中文翻译页。
- **无需手工复制整套字段：** `.zh.md` 只需保留一致的 `id`、翻译后的 `title`、可选短标题 `nav_title` 与正文；省略的流程、分类、关联、来源及类型专属字段会自动继承主文件。若显式写出，则必须与主文件一致。

---

## 标准协作工作流

### 场景 A：业务咨询 → 闭环 Runbook

```bash
# 1. 预览并摄取邮件/PDF 为草稿 RB-NNNN
.venv/bin/python scripts/ingest_email.py inbox/<file> --kind query [--project <project-id>] [--redact-excerpt] --dry-run
.venv/bin/python scripts/ingest_email.py inbox/<file> --kind query [--project <project-id>] [--redact-excerpt]

# 2. 补充排查步骤与只读排查语句（必须标注仅由人工在生产执行）
# 3. 拿到人工回传的脱敏查询结果（保存至 inbox/processing/<RB-NNNN>-result.txt）后闭环：
.venv/bin/python scripts/close_runbook.py RB-NNNN \
  --result-file inbox/processing/<RB-NNNN>-result.txt \
  --resolution "<已验证解决方案>" \
  --ttr <小时数> \
  --root-cause "<确认根因>" \
  [--received YYYY-MM-DD] \
  [--uses SKILL-0001]

bash scripts/build.sh
```

### 场景 B：生产故障（FF）邮件摄取与审核转正

```bash
.venv/bin/python scripts/ingest_email.py inbox/<file> --kind ff [--project <project-id>] [--redact-excerpt]
# 审核中英文正文与脱敏邮件节选后转正：
.venv/bin/python scripts/promote_entry.py FF-YYYY-NNNN \
  --received YYYY-MM-DD \
  --published YYYY-MM-DD \
  [--project <project-id>] \
  [--uses SOP-0002]
bash scripts/build.sh
```

### 场景 C：项目周报生成

```bash
# 先更新里程碑与任务状态，再在 wiki/projects/<project-id>/reports/ 生成 .md / .email.txt / .html 三联周报：
.venv/bin/python scripts/weekly_report.py --project <project-id> --week-ending YYYY-MM-DD
bash scripts/build.sh
```

### 内网静态产物发布（`scripts/publish.sh`）

`bash scripts/publish.sh` 始终先完整执行 `bash scripts/build.sh`（含 DLP 与产物核验），再仅将校验通过的 `site/` 目录发布，确保 `inbox/`、`raw/`、草稿与 git 历史不对外暴露。默认是 `--dry-run`（构建、fetch `origin/gh-pages`、比较树、不推送）。`--publish` 用 git plumbing（`git write-tree` / `git commit-tree` / `git push --force-with-lease`）写入 `gh-pages` 提交，不切换分支、不改源工作区或 `.git/index`；树相同时跳过推送。不要使用 `mkdocs gh-deploy`。在 Mac 上也可以双击根目录的 `同步知识库.command`（先演练；只有输入 `PUBLISH` 才真正发布）。发布站点保持离线自包含：`theme.font: false`，无 analytics/仓库组件，构建时会把 Material 的 CDN 加载器（ResizeObserver / mermaid）改写到本地桩文件。

---

## 仓库目录结构

```text
.
├── 同步知识库.command           # 双击：publish.sh --dry-run；输入 PUBLISH 才真正发布
├── AGENTS.md                   # Agent 行为规范、虚构数据策略与 Schema 唯一真实来源
├── mkdocs.yml                  # MkDocs Material + static-i18n 中英双语配置
├── requirements.lock           # 锁定的 Python 依赖（支持离线 wheelhouse 安装）
├── data/                       # 注册表配置（projects, topics, scenarios, evidence）
├── docs/archive/               # 归档的历史 M0/M1/Fix 说明与 v0.2 HTML 原型
├── docs/agent-runs/            # Agent 打分卡与运行索引
├── docs/retro/                 # 工程复盘
├── .github/
│   ├── copilot-instructions.md
│   └── prompts/                # 可复用 Agent 操作 Prompt 模板
├── inbox/                      # 待摄取邮件/PDF 投递区（含 processing/ 提取文本）
├── raw/                        # 不可变原件归档区（新归档文件默认 gitignore）
├── scripts/
│   ├── build.sh                # 7 步校验、生成与严格构建脚本
│   ├── publish.sh              # 全量构建并仅发布 site/ 的安全发布脚本
│   ├── publish_gh_pages.sh     # 用 git plumbing 发布 gh-pages（临时 index、force-with-lease）
│   ├── build_process_log.py    # 根据 log.md 与 docs/agent-runs/ 生成 wiki/process/
│   ├── offline_assets.py       # 改写 Material CDN 加载器，并扫描站点外部资源
│   ├── ingest_email.py         # 多格式邮件/PDF 解析、复发率计算与项目路由脚本
│   ├── close_runbook.py        # 跨目录 Runbook 闭环与双语元数据同步脚本
│   ├── promote_entry.py        # 草稿审核转正发布脚本
│   ├── weekly_report.py        # 周报（Markdown / 邮件文本 / 独立 HTML）生成器
│   ├── validate_frontmatter.py # Schema、互链、双语继承与 --require-raw 校验器
│   ├── build_portal.py         # 门户、项目工作区、01-06 阶段视图与证据页生成器
│   ├── sync_nav.py             # 中英双语导航与维护/项目摘要同步器
│   ├── build_mi.py             # 仅统计已确认条目的 MI 看板（含按项目分布）
│   ├── mkdocs_hooks.py         # 来源协作条、草稿隔离、CDN 改写与构建后 DLP 钩子
│   ├── check_dlp.py            # 源码与 site/ 产物 DLP 扫描器（--site site）
│   ├── check_precommit.py      # Pre-commit 门禁（DLP、草稿摘录与单测）
│   ├── hooks/pre-commit        # 可选本地 Git 钩子（git config core.hooksPath scripts/hooks）
│   ├── sync_server.py          # 可选的本机 127.0.0.1 演练/发布小页面
│   └── dev/                    # 单元测试、转义测试、E2E 与产物门禁校验脚本
└── wiki/                       # Markdown 知识库（01..07, projects, process, learn, reuse, scenarios, evidence, mi, log.md）
```

---


## 结果在哪

- **已审核知识正文：** `wiki/`，以及线上站点 <https://wwa-lab.github.io/project-lifecycle-wiki/>（中文：<https://wwa-lab.github.io/project-lifecycle-wiki/zh/>）。
- **过程日志（agent 刚做了什么）：** 站点上新到旧的发布页是 [`wiki/process/index.md`](wiki/process/index.md)（线上：<https://wwa-lab.github.io/project-lifecycle-wiki/zh/process/>）。只追加的源文件是 [`wiki/log.md`](wiki/log.md)（中文：[`wiki/log.zh.md`](wiki/log.zh.md)）。
- **打分卡与评审循环产物：** [`docs/agent-runs/`](docs/agent-runs/)（过程记录页也会列出并链接）。
- **复盘：** [`docs/retro/`](docs/retro/)。
- **`reviews/`** 是 2026-11-29 的代码审查（`round-1.md` … `round-3.md`），不是后来的 Carbon 69→85→89 打分卡。

## 测试与核验命令

```bash
# 运行全部单元测试与集成测试
.venv/bin/python -m unittest discover -s scripts/dev -p 'test_*.py'
.venv/bin/python scripts/dev/test_escaping.py

# 独立验证构建产物 site/（草稿零泄漏、全站表格列数、证据指标与双语对等）
.venv/bin/python scripts/dev/verify_build_output.py --site site --data data --wiki wiki

# 显式运行源码与站点产物 DLP 扫描
.venv/bin/python scripts/check_dlp.py
.venv/bin/python scripts/check_dlp.py --site site

# 在收件工作机上强制校验本地 raw/ 原件全部在盘
.venv/bin/python scripts/validate_frontmatter.py --require-raw
```

---

## 常见问题（FAQ）

1. **为什么新摄取的邮件在网站上搜不到、导航里也没有？**
   新摄取记录默认带 `status: open` 与 `draft` 标签。所有公开门户、侧边栏、MI、搜索索引与 `sitemap.xml` 都会严格隐藏草稿，直到执行 `close_runbook.py` 或 `promote_entry.py` 转正。
2. **为什么干净克隆后运行 `validate_frontmatter.py` 会输出 `REPORT: Referenced local raw/ source files absent on disk`？**
   新增 `raw/` 原件受 `.gitignore` 保护以免真实收件原件进入 Git 历史，因此干净克隆中只报告信息级 `REPORT` 而不会阻断构建；在收件本机可使用 `--require-raw` 强制校验磁盘原件。
3. **为什么证据页第 ③ 项会同时展示两个周期中位数？**
   一个只统计已交付/已闭环的业务成果（排除持续跟踪中的 `type: system` 系统台账）；另一个保留包含这些台账的全口径参考值。当前窗口的具体数字以 `wiki/evidence/`（或构建后的证据页）为准，每次构建都会重算，不在本说明里写死。
4. **中英文双语检索如何工作？**
   英文站（`/` → `search/search_index.json`）与中文站（`/zh/` → `zh/search/search_index.json`，结合 `jieba` 中文分词）各自生成可离线运行的浏览器本地索引；未单独翻译的页面会自动回退并保留在对应站内路径。
