# `project-lifecycle-wiki` 独立评审报告（Carbon）

- **评审对象**：`project-lifecycle-wiki`（本地仓库 `main@3d4d173`，线上站点 [英文站](https://wwa-lab.github.io/project-lifecycle-wiki/) · [中文站](https://wwa-lab.github.io/project-lifecycle-wiki/zh/)）
- **对照基线**：`prod-kb-plan/homepage-product-def.md`（v1.1）、`prod-kb-plan/homepage-business-rules.md`（BA v1.1 + PO 裁定）、`prod-kb-plan/homepage-design.md`（v0.2.2）
- **评审时间**：2026-11-29（只读代码/配置审计 + 59 项单测与构建产物复算 + 线上 `1200px`/`900px` 视口实测）
- **总分**：**69 / 100**（十维均分 **6.9 / 10**）

---

## 一、十维评分总览

| # | 评审维度 | 得分（1–10） | 核心判断 |
| --- | --- | :---: | --- |
| 1 | 管理层一眼可读性 | **8** | 第一屏主次分明、双视口一屏尽览，但顶栏仍挂“生产运维知识库”旧名且缺风险灯号 |
| 2 | 信息架构与导航 | **6** | 五大顶栏清晰，但“新多项目门户”与“旧单项目侧栏/阶段占位页”双轨并存造成认知分裂 |
| 3 | 视觉设计与美感 | **8** | 离线系统字体栈、中英混排微调、等宽数字与单行轨道克制耐看，唯新旧两套组件语言未统一 |
| 4 | 人+agent 协作模式的体现 | **7** | 门闩声明到位、旧 Runbook 闭环扎实，但 v1.1 新增页几乎看不见人机分工痕迹与真实资产 |
| 5 | ROI 证据可信度 | **7** | 摒弃虚指标且数字可逐行复算，但 61% 周期样本缺失且把系统台账/未完待办计入产出削弱说服力 |
| 6 | 新人上手（场景入口） | **6** | 场景路由与门闩过滤完整，但点进 SOP/Skill/Prompt 全是一句话空壳，无法真正拿来上手 |
| 7 | 日常维护成本 | **6** | 生成器省去手改索引，但入库脚本/规范未对齐新字段、FF 缺结案工具、双语需重复维护 8 个字段 |
| 8 | 可扩展性（多项目、内部部署） | **6** | 纯静态零外部依赖适合内网，但周报/入库路径仍是单项目硬编码且缺 `site_url` 致线上 404 |
| 9 | 工程质量（测试、门禁、代码结构） | **8** | 纯函数领域层清晰、59 项测试全过，但 `verify_build_output.py` 未接入构建/发布脚本自动阻断 |
| 10 | 安全与合规 | **7** | XSS/CSRF 防护严密且草稿页 404，但线上 `/zh/mi/` 仍暴露草稿计数、Git 主干直接追踪 `raw/` 原文且缺自动脱敏扫描 |
| — | **合计** | **69 / 100** | **骨架与工程门闩扎实，但内容深度、新旧架构收敛与维护闭环尚差“最后一公里”** |

---

## 二、分维度详细评审

### 1. 管理层一眼可读性：**8 / 10**

- **一句理由**：首页在 `1280px` 与 `900px` 视口下都能不滚动一屏看清各项目所处阶段、已确认成果数与核心证据摘要，但站点顶栏仍挂着“生产运维知识库”旧定位且项目卡缺少风险（RAG）信号。
- **取证依据**：线上实测中文站 `1200×1223` 下左栏项目卡（`y: 170..521px`）与右栏三块入口（`y: 170..744px`）、`900×800` 下双列项目卡（`y: 170..340px`）加底栏三卡（`y: 352..635px`）均完整落在 `800px` 首屏内；但 `mkdocs.yml#L1-L65` 与 `wiki/index.zh.md#L3` 仍显示 `生产运维知识库 / Prod-Support Wiki`，且 `beacon-ops` 明明存在 `MS-04`（Red / `at-risk`），首页项目卡却无任何风险提示；点进 `wiki/projects/beacon-ops.zh.md#L33-L61` 后 24 条成果中有 23 条直接展示英文长标题。
- **最重要的 1–2 条改进**：
  1. 将 `mkdocs.yml#L1-L65` 的 `site_name` 与首页 `title` 统一更名为多项目全生命周期工作台定位（如 `Project Lifecycle Wiki / 项目生命周期协作知识库`），并在首页项目卡补充一行关键风险计数（如 `Red/Amber` 里程碑数）。
  2. 在 `scripts/build_portal.py#L144-L155` 读取中文标题时，对尚无 `.zh.md` 译稿的条目优先回退 front matter 已有的中文 `nav_title`（英文站优先回退 `nav_title_en`），消除中文项目页与证据页满屏英文工单标题的问题。

---

### 2. 信息架构与导航：**6 / 10**

- **一句理由**：顶栏“项目 / 学习与知识 / 可复用资产 / 场景 / 管理层证据”五分法切分准确，但 `项目` 栏目下把新多项目门户与旧 M1 单项目目录树硬拼在一起，形成严重的信息架构分裂。
- **取证依据**：`mkdocs.yml#L85-L133` 在两个新项目页下方保留了仅服务 `beacon-ops` 的 `SDLC 阶段` 与 `项目跟踪与 MI`；点开 `03 建设`（`wiki/03-build/index.zh.md#L21-L23`）仍提示“v1 优先跑通第 7 阶段，本阶段预留占位”，与正处于 `03 建设` 且已有 2 条确认产出的“港湾账本迁移”直接矛盾；同时门户页全部设置 `hide: [navigation, toc]`，而 `900px` 视口下实测 `.md-tabs` 为 `display: none`，进入子页后除左上角汉堡菜单外失去横向一级导航。
- **最重要的 1–2 条改进**：
  1. 收敛 `项目` 侧栏结构：将 `wiki/01-estimation/index.zh.md` 至 `07-maintenance` 及 `wiki/project/index.zh.md` 改造为自动聚合所有已配置项目的跨项目阶段视图（或收归到各项目自身子目录），彻底清除“v1 占位”过时文案。
  2. 为 `hide: [navigation]` 的门户页在 `<1220px`（Material 隐藏 `.md-tabs` 的断点）下补充轻量页内顶栏导航条，并修复 `/zh/` 搜索未翻译条目跳回英文根路径壳层（`README.md#L124` 已知限制）的体验断层。

---

### 3. 视觉设计与美感：**8 / 10**

- **一句理由**：全站坚持零外部字体/CDN 的机构级冷静审美，中文排版（禁斜体、字距归零）、等宽对齐数字、深浅主题及单行七阶段轨道完成度很高，但新门户 HTML 组件与旧知识库表格页存在两套视觉语言割裂。
- **取证依据**：`wiki/assets/stylesheets/extra.css#L125-L241` 针对中文行高、禁斜体、`tabular-nums`、打印样式与 `900px`/`1280px`/`4K` 断点做了细致打磨，单行 `.portal-rail` 通过底色、2px 粗边框与 `aria-current="step"` 多重标识当前阶段；不足在于门户页（`.portal-ty`、`.portal-box`）与旧阶段/MI 页（`.kb-pill`、`.kb-header-band`）徽章圆角、字号与留白体系不一，且 `wiki/projects/beacon-ops.zh.md#L35-L58` 连续 6 个空阶段纵向平铺挤压了末尾 `项目级（12 条）` 的首屏可达性。
- **最重要的 1–2 条改进**：
  1. 统一 `.portal-*` 与 `.kb-*` 的设计 Token（徽章圆角、内边距、卡片边框层次与表头样式），让从门户页点进 Runbook / 系统正文时的视觉过渡自然连贯。
  2. 对单项目成果柜中连续多个 `0 条已确认` 的空阶段采用紧凑单行或双列折叠排布（仍保留阶段名与“暂无已确认产出”以满足 AC-14），避免把末尾非空的 `项目级` 成果推到长滚屏底部。

---

### 4. 人+agent 协作模式的体现：**7 / 10**

- **一句理由**：门户每页的发布门闩声明与 M1 生产 Runbook 的“agent 拟只读查询 → 人工生产执行回填 → 脚本结案”闭环极具示范性，但 v1.1 新增的项目成果、学习笔记和资产正文几乎看不到人机协作过程痕迹。
- **取证依据**：`wiki/07-maintenance/runbooks/RB-0004.md#L56-L102` 清晰呈现了原始工单、只读安全边界提示、SQL/CLI 建议与人工回填结果；反观 v1.1 新入库的 `wiki/projects/harbor-ledger/DSC-0001.zh.md`、`wiki/learn/KN-0002.zh.md`、`wiki/reuse/SOP-0001.zh.md` 仅 15–37 行，既未展示输入来源/审阅要点，详情页也未自动渲染 `uses`（用到了哪些 Skill/SOP）与反向引用（被哪些成果采用），而仓库内真正可执行的 `.github/prompts/new-query-case.prompt.md` 反而没有呈现在站点资产库中。
- **最重要的 1–2 条改进**：
  1. 在成果详情页与资产详情页构建期自动注入双向协作溯源条（成果页展示：`收到日期 → 发布日期 | 使用的 SOP/Skill/Prompt 链接 | 人工审阅结论摘要`；资产页展示：`被哪些已确认项目成果复用`）。
  2. 将仓库内真实在用的 `.github/prompts/ingest-ff-mail.prompt.md` 与脚本工作流映射或同步渲染进 `wiki/reuse/`，用真实“人+agent 分工契约”替代单句虚构占位描述。

---

### 5. ROI 证据可信度：**7 / 10**

- **一句理由**：彻底摒弃 token/调用量等虚指标、固定统计窗口并做到每个汇总数字可展开逐条复算，但周期指标高达 61% 的缺失率以及将“未完待办/系统台账”计入发布成果的做法经不起管理层深究。
- **取证依据**：`scripts/dev/verify_build_output.py#L705-L843` 对中英证据页做了独立 HTML 解析复算；但在 `wiki/evidence/index.zh.md#L88-L99` 中，区间内 23 条项目成果有 **14 条（61%）因缺 `received` 未计入**，计入的 9 条里又有 3 条是常驻系统台账（`SYS-ACL`/`SYS-NBS`/`SYS-OPG`，7–13 天）拉高了中位数（7 天 vs 唯一闭环 Runbook `RB-0004` 的 2 天）；第①项中 `TSK-005`（`status: planned`）、`MS-04`（`status: at-risk`）因回填了 `published: 2026-11-27` 也被算作“已发布成果”；此外 `scripts/validate_frontmatter.py#L276-L277` 未校验 `uses` 中的 ID 是否真实存在于 `wiki/reuse/`，且英文证据页 `wiki/evidence/index.md#L39` 混入了中文标题 `项目周报 (2026-11-27)`。
- **最重要的 1–2 条改进**：
  1. 收紧第①③项统计口径：区分“已完结交付物（`done/closed/resolved` 的 Runbook/FF/报告/里程碑）”与“进行中跟踪项（`planned/in-progress/at-risk`）及静态系统台账（`system`）”，并在入库/结案工具中强制采集 `received` 日期以降低未计入比例。
  2. 在 `scripts/validate_frontmatter.py#L276-L277` 中增加 `uses` 引用完整性校验（必须指向已定义的 `wiki/reuse/` 资产 ID），防止拼写错误静默漏算跨项目复用数。

---

### 6. 新人上手（场景入口）：**6 / 10**

- **一句理由**：由 `data/scenarios.yaml` 驱动的“发版 / 故障 / 调研”四宫格入口结构清晰且严格执行门闩过滤，但所有 SOP、Flow、Skill、Prompt 子页点进去都只有一句话占位，新人无法照着做完任何一件事。
- **取证依据**：`wiki/scenarios/incident.zh.md#L28-L37` 一屏展示了 `SOP-0002`、`SKILL-0001`、`PR-0001` 与两个项目实例，且自动过滤了草稿 `PR-0004`；然而点进 `wiki/reuse/SOP-0001.zh.md#L21`、`wiki/reuse/SKILL-0001.zh.md#L21`、`wiki/reuse/PR-0001.zh.md#L21`、`wiki/reuse/FLOW-0001.zh.md#L21`，正文全部只有短短一句话（连一段可复制的 Prompt 代码块都没有，浪费了已开启的 `content.code.copy`），场景页也缺少“先看 SOP → 调哪个 Skill → 用哪段 Prompt → 怎么提审”的操作顺序说明。
- **最重要的 1–2 条改进**：
  1. 为每个 SOP / Flow / Skill / Prompt 补齐真正可执行的结构化模板正文（SOP 写清前置条件、人机分步动作与审阅清单；Skill 写清触发命令与输入输出；Prompt 提供带变量占位符的可一键复制代码块）。
  2. 在 `data/scenarios.yaml` 与场景生成页增加一段 3–4 步的“场景串联操作路径（Quickstart Steps）”，告诉新人四个格子的先后配合关系。

---

### 7. 日常维护成本（写一篇→审阅→push 的顺畅度）：**6 / 10**

- **一句理由**：构建生成脚本与本地一键演练/发布器降低了手工改索引的负担，但入库脚本与 `AGENTS.md` 尚未跟上 v1.1 字段模型、FF 缺结案命令且中英译稿需手工双写 8 个一致字段，日常写稿审阅摩擦偏高。
- **取证依据**：
  1. `scripts/ingest_email.py#L642-L662` 生成草稿时不写 `project` 与 `received`；Runbook 虽有 `scripts/close_runbook.py#L218-L220` 自动补 `project`/`published`（仍漏补 `received`），但 FF、学习笔记、资产没有对应结案脚本——作者手工把 `FF-2026-0006` 去掉 `draft` 后若漏填 `project`，构建立即按 Q1 报错中断。
  2. 仓库唯一协作规范 `AGENTS.md#L33-L80` 仍停留在旧 M1 Schema，完全未记载 `project`/`published`/`received`/`uses`/`topics`/`scenarios`、`data/*.yaml` 与 7 种新页面类型，导致后续 agent 按文档写稿必然踩坑。
  3. `scripts/validate_frontmatter.py#L464-L507` 强制 `.zh.md` 重复书写并严格比对 `type/stage/system/project/date/received/published/uses` 8 个字段；且每次跑 `build.sh` 都会改写已提交的 10+ 个生成 Markdown 与 `mkdocs.yml`，放大人工 review diff 噪音；`data/evidence.yaml` 固定月度窗口也需每月手改。
- **最重要的 1–2 条改进**：
  1. 同步更新 `AGENTS.md`，升级 `ingest_email.py`（支持 `--project` 并从邮件日期自动提取 `received`），新增通用上架脚本 `scripts/promote_entry.py <ID> [--project ...]` 一键完成去草稿、补 `published` 与校验。
  2. 允许 `.zh.md` 仅写 `id` + 中文 `title` + 正文，其余元数据在构建与校验期自动继承主文件 `.md`，并将 `build_portal.py` / `build_mi.py` 生成产物改为构建期临时目录或 MkDocs 内存钩子以保持 Git diff 纯净。

---

### 8. 可扩展性（多项目、内部部署）：**6 / 10**

- **一句理由**：纯静态离线架构非常适合银行/企业内网部署，但周报生成、邮件入库和系统台账仍硬编码在单项目目录结构上，且缺失 `site_url` 已在线上子路径触发控制台 404。
- **取证依据**：
  1. `scripts/weekly_report.py#L24-L125` 将输出路径硬编码为 `wiki/project/reports/weekly-<date>.md`、ID 硬编码为 `RPT-<date>`——一旦两个项目在同一周生成周报就会直接互相覆盖文件或触发重复 ID 构建失败；`scripts/ingest_email.py#L42-L46` 仅扫描 `wiki/07-maintenance/systems/*.md`（扫不到 `harbor-ledger` 的 `SYS-HLG`）且固定写入顶层 `07-maintenance/`；首页左栏单列大卡在项目增至 5+ 个时将跌出首屏。
  2. 线上浏览器实测捕获 2 条控制台错误：`404 @ https://wwa-lab.github.io/project-lifecycle-wiki/sitemap.xml` 与 `/zh/sitemap.xml`，根因是 `mkdocs.yml#L1-L4` 未配置带子路径的 `site_url`（迁往企业内部 GitHub Enterprise 子路径时同样会出错）；且 `requirements.txt` 仅用 `>=` 宽松约束，缺少面向内网离线安装的锁定文件与企业 CI 发布模板。
- **最重要的 1–2 条改进**：
  1. 解耦多项目文件路径与命名空间：`weekly_report.py` 按项目分目录并使用 `RPT-<project>-<date>`，`ingest_email.py` 全库扫描 `type: system` 页面并支持按 `--project` 路由目录；项目数 `>3` 时首页自动切换紧凑双列网格。
  2. 在 `mkdocs.yml` 中配置 `site_url`（支持环境变量覆盖以适配内网 GHE Pages / Nginx 子路径），并提供锁定版本的 `requirements.lock` 与内网 CI 发布模板。

---

### 9. 工程质量（测试、门禁、代码结构）：**8 / 10**

- **一句理由**：配置加载、纯函数领域模型、HTML 转义与 59 项隔离夹具测试（含端到端负向测试与 HTML 逆向复算）结构精良，唯一显著短板是产物验真脚本与测试套件尚未接入 `build.sh` / `publish.sh` 形成强制门禁。
- **取证依据**：只读实跑 `unittest` 59 项测试（11.1 秒全绿）与 `verify_build_output.py`（174 个构建文件扫描全绿），`scripts/_portal_model.py` 无磁盘副作用、职责单一；但检查 `scripts/build.sh#L15-L36` 与 `scripts/publish.sh#L96-L120` 可见，两者均未调用 `scripts/dev/verify_build_output.py`（尤其 `publish.sh --publish` 直接跳到 `mkdocs gh-deploy`），仓库也无 CI 或 Git hook；此外仓库根目录遗留了 `M0-BRIEF.md`、`M1-BRIEF.md`、`FIX-R1-BRIEF.md`、`FIX-R2-BRIEF.md`、`UI-BRIEF.md`、`PLAN-v0.2.html` 等过程文件，且通过 `NO_MKDOCS_2_WARNING=1` 压制了上游升级告警。
- **最重要的 1–2 条改进**：
  1. 将 `verify_build_output.py` 作为必跑步骤接入 `scripts/build.sh` 第 7 步，并在 `scripts/publish.sh` 真实 `gh-deploy` 前先构建并跑通产物断言，确保任何草稿/口径回归都无法推上 `gh-pages`。
  2. 锁定 Python 依赖精确版本（含 `mkdocs<2` 上界约束），并将根目录历史过程 Brief / 原型归档至独立 `docs/archive/` 或移出主干以保持工程根目录整洁。

---

### 10. 安全与合规（草稿泄露、密钥、真实数据隔离）：**7 / 10**

- **一句理由**：XSS/模板注入防御、本地同步器防 CSRF/DNS 重绑定、路径穿越校验与 `gh-pages` 草稿页 404 均扎实到位，但线上 `/zh/mi/` 仍公开暴露“待处理 / 草稿: 7”汇总，且 Git `main` 分支直接追踪未审草稿与 `raw/` 原始邮件，缺少自动敏感信息门禁。
- **取证依据**：
  1. **正面验证**：全库扫描零密钥泄露，域名全部收敛于 `example.com` / `*.internal.example`；线上请求草稿 URL `.../FF-2026-0006/` 返回 `404`；`scripts/mkdocs_hooks.py#L43-L123` 正确处理了 `on_files` 优先级与 Jinja2 `striptags` 二次反转义风险；`scripts/sync_server.py#L243-L307` 严格绑定 `127.0.0.1` 并校验 `Host` 与双确认头。
  2. **合规缺口 ①（公开面草稿计数泄露，违反 AC-20 / 方案 §6.3）**：`mkdocs.yml#L132-L202` 仍将 `MI 报表` 挂在公开导航，线上 `/zh/mi/`（HTTP `200`）首屏直接渲染琥珀色告警卡 **`待处理 / 草稿：7（status=open 或 draft 标签）`**（见 `wiki/mi/index.zh.md#L6-L122`），且“知识库页面总数 68”“按类型分布（`ff: 7`、`runbook: 5`、`skill: 4`、`prompt: 4`）”均把草稿混入统计；`scripts/dev/verify_build_output.py#L613-L618` 仅扫描 `portal_htmls` 漏检了 `site/mi/`。
  3. **合规缺口 ②（源码仓暴露与缺少自动 DLP 门禁）**：`git ls-files inbox/ raw/` 显示 `raw/*.eml/.msg/.pdf`、`inbox/processing/*.txt` 及 7 篇草稿全部提交在公开仓库 `main` 分支上；真实落地时若在脱敏审阅前就把原始邮件/草稿推上共享分支，即构成源码侧未审数据泄露；且构建链缺少密钥、真实邮箱/IP/工单号的正则阻断扫描。
- **最重要的 1–2 条改进**：
  1. 按方案 §6.3 从公开导航移除 `mi/`（或让 `scripts/build_mi.py` 全量接入 `is_published` 过滤、移除“待处理 / 草稿”卡片与 `open` 计数），并将 `verify_build_output.py` 的禁词断言扩大到 `site/` 全部 HTML。
  2. 面向真实内部部署拆分“私有原始收件箱仓/本地忽略目录（`inbox/`、`raw/`）”与“已审发布仓”，并在 `build.sh` / `pre-commit` 加入自动 DLP 与密钥门禁（阻断非白名单域名、内网真实 IP、凭证特征与客户敏感号段）。

---

## 三、Top 5 优先改进建议（按 P0 / P1 / P2 排序）

1. **[P0] 堵住 `/mi/` 草稿计数公开泄露，并将 `verify_build_output.py` + `site_url` 纳入强制发布门禁**
   - 立即清理公开导航可见的 `wiki/mi/index.zh.md` / `index.md` 中的“待处理 / 草稿：7”卡片及混入草稿的总数统计（或将 `mi/` 移出公开构建），扩充 `scripts/dev/verify_build_output.py` 覆盖全站 HTML 并挂入 `scripts/build.sh` 与 `scripts/publish.sh`；同时在 `mkdocs.yml` 补齐 `site_url` 消除线上 `sitemap.xml` 404。
2. **[P0] 填实 `wiki/reuse/` 与场景上手正文，收编仓库真实 Prompt / Skill 资产**
   - 将 9 个可复用资产与 4 篇学习笔记从“一句话空壳”补齐为真正可执行的 SOP 步骤、Skill 契约与一键复制 Prompt 模板（直接打通 `.github/prompts/` 现有 4 套真实工作流），并在三个场景页增加分步串联指引与详情页双向引用，兑现“新人按场景进来立刻能干活”的核心价值。
3. **[P1] 收敛“新门户 + 旧单项目侧栏”双轨信息架构，统一站点命名与中英标题回退**
   - 将站点名称从“生产运维知识库 / Prod-Support Wiki”更新为多项目生命周期工作台；重构旧 `01..07` 阶段占位页与 `project/` 总览为跨项目聚合视图；在 `scripts/build_portal.py` 中利用 `nav_title` / `nav_title_en` 做中英标题回退，修复中文项目页满屏英文标题、英文证据页混入中文周报标题及 `<1220px` 视口丢失一级导航的问题。
4. **[P1] 升级多项目日常维护工具链并更新 `AGENTS.md` 单一真相源**
   - 更新 `AGENTS.md` 同步 v1.1 全量字段与 `data/*.yaml` 契约；升级 `ingest_email.py` 自动写入 `received`/`project` 并扫描全库系统页；补充通用结案/上架 CLI（覆盖 FF、学习、资产）；修复 `weekly_report.py` 多项目同周文件覆盖/ID 冲突；支持 `.zh.md` 继承主文件元数据以省去 8 字段手工双写。
5. **[P2] 优化管理层 ROI 统计分层口径，建立内网落地的原文隔离与自动 DLP 门禁**
   - 在证据页区分“已闭环交付成果”与“未完计划项 / 静态系统台账”，在 `validate_frontmatter.py` 补上 `uses` 目标 ID 存在性校验，支持滑动窗口或多期趋势对比；面向企业内部推广时隔离未审 `inbox/`、`raw/` 原文与公开分支，并在构建链内置密钥、真实域名/IP 与敏感数据自动阻断扫描。
