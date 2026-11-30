

# `project-lifecycle-wiki` 独立评审报告（`fix/carbon-90` 轮次）

- **评审对象**：本地仓库 `plw-plan-work/prod-kb-fix`，分支 `fix/carbon-90@5239d25`（未引用线上旧版站点；只读构建输出至 `/tmp/plw-carbon-review-r1/`，仓库工作区零写入）
- **对照依据**：`prod-kb-plan/homepage-product-def.md`（v1.1）、`prod-kb-plan/homepage-business-rules.md`（BA v1.1 + PO 裁定）、`prod-kb-plan/homepage-design.md`（v0.2.2）；评分尺度对齐 `prod-kb-plan/scorecard-carbon.md`
- **独立核验结果**：`check_dlp.py`（源码仓 + 临时构建产物）通过；`validate_frontmatter.py`（109 页 / 68 唯一 ID / 181 条链接）通过；`mkdocs build --strict -d /tmp/plw-carbon-review-r1` 零告警通过；`verify_build_output.py`（174 个产物文件、126 个 HTML）通过；`unittest` **84 项测试全绿**；全站 HTML 内部/子路径断链扫描 **0 断链**；`1280×800` 与 `900×800` 中英双站无头 Chrome 截图实测完成
- **总分**：**85 / 100**（十维均分 **8.5 / 10**）

---

## 一、十维评分总览

| # | 评审维度 | 得分（1–10） | 一句话核心判断 |
| --- | --- | :---: | --- |
| 1 | 管理层一眼可读性 | **9** | 站点定位重命名、首页风险 RAG 灯号与中英标题回退全部到位且双视口一屏尽览，唯证据页第④表漏写两列表头且风险项缺一键锚点直达 |
| 2 | 信息架构与导航 | **8** | 跨项目阶段/交付视图、`900px` 响应式子导航与中文搜索同语言命中已打通，仅资产/学习详情页桌面左侧栏仍回落到“项目”树 |
| 3 | 视觉设计与美感 | **8** | 离线中英排版、统一状态徽章与紧凑空阶段完成度高，但证据页第④表“3 表头对 5 数据列”破版且详情溯源徽章引用了未定义圆角变量 |
| 4 | 人+agent 协作模式的体现 | **9** | 全站详情页自动注入中英协作溯源与双向复用条并打通真实脚本契约，仅手工页仍一律打上“AI 起草”标签且与正文元数据重复 |
| 5 | ROI 证据可信度 | **8** | 第①项拆分“已交付 vs 跟踪/台账”并补齐 `uses` 完整性校验显著增信，但第④表多出无表头裸数字且第③项中位数仍混入常驻系统台账 |
| 6 | 新人上手（场景入口） | **9** | 三大场景具备四步操作路径，9 个资产与 4 篇学习笔记均补齐可执行步骤、CLI 契约与一键复制 Prompt，仅步骤内资产编号尚未超链接化 |
| 7 | 日常维护成本 | **8** | `.zh.md` 字段继承、`promote_entry.py` 与入库自动提取 `project`/`received` 大幅减负，但 `.gitignore` 忽略新 `raw/` 与 `source_file` 磁盘强校验存在跨机断链冲突，且 `README` 滞后于代码 |
| 8 | 可扩展性（多项目、内部部署） | **8** | 多项目周报隔离、全库系统扫描、`PRODKB_SITE_URL` 子路径覆盖与 `requirements.lock` 已就绪，但入库/结案默认目录与 MI 看板仍偏单项目集中式 |
| 9 | 工程质量（测试、门禁、代码结构） | **9** | `check_dlp.py` 与 `verify_build_output.py` 已强绑定构建/发布双门禁、84 项测试全绿且生成零漂移，但产物校验漏检了表格表头与数据列数不一致 |
| 10 | 安全与合规 | **9** | `/mi/` 草稿计数泄露彻底清零并接入前后置 DLP + 原文哈希隔离门禁，仅缺针对 `wiki/` 草稿正文未脱敏提交的 Git 预提交拦截与 `site/*.js` 扫描 |
| — | **合计** | **85 / 100** | **核心产品闭环、内容深度与安全门禁已完成实质性跨越，修复两处具体构建校验/渲染缺陷并收敛文档漂移即可进入高成熟度发布态** |

---

## 二、分维度详细评审

### 1. 管理层一眼可读性：**9 / 10**

- **一句理由**：首页在 `1280×800` 与 `900×800` 中英双视口下均能不滚动一屏看清项目定位、当前阶段、已确认成果数与里程碑/任务红黄灯风险，中文子页英文工单标题残留也已全部消除，仅证据页第④表漏写表头导致两列裸数字含义不明。
- **取证依据**：
  - `plw-plan-work/prod-kb-fix/mkdocs.yml#L1-L66` 与 `plw-plan-work/prod-kb-fix/scripts/build_portal.py#L434-L437` 已统一更名为 `Project Lifecycle Wiki` / `项目生命周期协作知识库`；无头浏览器实测首页项目卡新增 `.portal-pcard__risk`（`红灯 1 里程碑 · 黄灯 1 里程碑 · 1 风险任务` vs `正常（0 风险）`），且 `1280×800` 与 `900×800` 首屏均无纵向溢出。
  - `plw-plan-work/prod-kb-fix/wiki/projects/beacon-ops.zh.md#L34-L62` 与 `plw-plan-work/prod-kb-fix/wiki/evidence/index.md#L39` 已通过 `nav_title` / `nav_title_en` 实现地道双语标题回退。
  - 短板在于：管理层看到 `beacon-ops` 红灯告警点进项目页后，红灯项 `MS-04` / `TSK-006` 位于底部的 `#project-level` 分组，缺少一键跳转锚点；同时管理层点进 `plw-plan-work/prod-kb-fix/wiki/evidence/index.zh.md#L127-L129` 第④项会看到 `24` 右侧凭空多出无表头的 `15` 和 `9` 两列数字。
- **最重要的 1–2 条改进**：
  1. 修复 `plw-plan-work/prod-kb-fix/scripts/build_portal.py#L1090-L1092` 第④表的表头列，使“已交付/已闭环”与“跟踪/台账”数字一眼可读；并在第①项将 `delivered`（13）与 `tracking`（10）做视觉缩进或前缀 `↳ 其中：`，避免与顶层三块（`23 + 3 + 7 = 33`）平级混排。
  2. 在单项目页顶部当前阶段旁补充风险摘要胶囊并链向 `#project-level`（或首个 `at-risk` 条目），让管理层从首页红灯点进来后一键定位风险源。

---

### 2. 信息架构与导航：**8 / 10**

- **一句理由**：原先割裂的旧单项目阶段页与交付页已重构为跨项目聚合视图，`900px` 窄屏门户子导航与 `/zh/` 搜索同语言路由均已跑通，仅学习/资产详情页在桌面端的左侧栏上下文仍挂在“项目”栏目下。
- **取证依据**：
  - `plw-plan-work/prod-kb-fix/scripts/build_portal.py#L1127-L1246` 与 `plw-plan-work/prod-kb-fix/scripts/sync_nav.py#L211-L254` 已将 `01..07` 与 `project/` 重建为跨项目聚合视图（如 `plw-plan-work/prod-kb-fix/wiki/03-build/index.zh.md#L28-L38` 正确汇总 `harbor-ledger` 当前阶段与 2 条成果）。
  - `<1220px` 下 `.portal-subnav`（`plw-plan-work/prod-kb-fix/wiki/assets/stylesheets/extra.css#L984-L1021`）在 `900×800` 实测清晰展示五大一级入口；且因 `mkdocs_hooks.py` 为 `/zh/` 回退页注入了中文协作条，`site/search/search_index.json` 现已完整收录 62/62 篇中文路径文档（如 `zh/07-maintenance/runbooks/RB-0004/`），修复了 `/zh/` 搜索跳回英文根壳层的问题。
  - 但构建日志显示 `learn/KN-*.md`、`reuse/*.md`、`projects/harbor-ledger/{EST,DSC}-*.md` 共 16 篇详情页不在 `mkdocs.yml` 的 `nav` 中：桌面端访问 `/zh/reuse/SOP-0001/` 时，顶栏没有高亮 `可复用资产`，左侧边栏反而展开默认的 `项目` 目录树。
- **最重要的 1–2 条改进**：
  1. 在 `plw-plan-work/prod-kb-fix/scripts/sync_nav.py#L255-L261` 中将已确认的 `learn/*` 与 `reuse/*` 条目按主题/类型自动同步进 `mkdocs.yml` 对应顶栏分支下（同时消除构建期 32 条 `not included in the "nav"` 提示，并让详情页顶栏高亮与左侧栏上下文一致）。
  2. 在单项目成果柜的阶段小标题（如 `03 建设`、`07 生产维护`、`项目级`）提供跳往对应跨项目阶段页的小链接，打通“单项目纵览”与“跨项目横切”两套视图。

---

### 3. 视觉设计与美感：**8 / 10**

- **一句理由**：零外部依赖的系统字体栈、中英混排细节、单行七阶段轨道与深浅主题配色沉稳克制，但证据页第④表表头截断破版与详情溯源条未定义 CSS 变量构成两处肉眼可见的视觉瑕疵。
- **取证依据**：
  - `1280×800` 与 `900×800` 截图实测表明，`plw-plan-work/prod-kb-fix/wiki/assets/stylesheets/extra.css#L1047-L1089` 统一了 `.kb-pill` 与 `.portal-st`/`.portal-rag` 的语义色板与字号，空阶段 `.portal-group--empty`（`plw-plan-work/prod-kb-fix/wiki/assets/stylesheets/extra.css#L1393-L1408`）压缩为紧凑单行，大幅改善了单项目页阅读节奏。
  - **视觉缺陷 ①**：在 `/zh/evidence/` 截图中，`④ 各项目当前阶段` 表格 `<thead>` 只有 3 列（`项目 | 当前阶段 | 已确认成果`），而 `<tbody>` 渲染了 5 列（`灯塔运维平台 | 07 生产维护 | 24 | 15 | 9`），表头浅色底条在第 3 列戛然而止，右侧右上角出现突兀缺口，且第 4、5 列缺少 `.portal-num` 等宽对齐样式。
  - **视觉缺陷 ②**：`plw-plan-work/prod-kb-fix/wiki/assets/stylesheets/extra.css#L1715` 中 `.kb-collab-bar__badge` 使用了全文件未定义的 `var(--kb-radius-pill)`（`:root` 仅定义了 `--kb-radius-sm/md/lg`，见 `plw-plan-work/prod-kb-fix/wiki/assets/stylesheets/extra.css#L10-L13`），导致详情页左上角绿底 `AI 起草 · 人工审核确认` 渲染成 `0px` 直角方框，与紧邻的 `4px` 圆角徽章不协调；此外 `900px` 双列首页卡片未设 `display: flex; flex-direction: column`，左卡风险徽章折行后右卡底栏 `进入项目 →` 悬空未贴底。
- **最重要的 1–2 条改进**：
  1. 在 `plw-plan-work/prod-kb-fix/wiki/assets/stylesheets/extra.css#L10-L13` 补齐 `--kb-radius-pill: 999px`（或统一用 `var(--kb-radius-sm)`），并同步补全证据页第④表 `<thead>` 与 `td.portal-num` 类名。
  2. 将 `.portal-pcard` 设为 `display: flex; flex-direction: column`、`.portal-pcard__foot` 设为 `margin-top: auto`，保证 `900px` 及多项目双列网格下不同风险行数卡片的底栏严格对齐。

---

### 4. 人+agent 协作模式的体现：**9 / 10**

- **一句理由**：构建钩子在所有已确认详情页自动生成“AI 起草 · 人工审核确认 + 周期 + 原文归档 + 双向资产引用”溯源条，配合生产只读 Runbook 与可执行 SOP/Skill 契约，将“agent 整理、人工把关”的产品灵魂落到了每一页。
- **取证依据**：
  - `plw-plan-work/prod-kb-fix/scripts/mkdocs_hooks.py#L218-L326` 在 `on_page_markdown` 阶段自动为中英详情页注入 `.kb-collab-bar`：正向渲染 `引用资产`（如 `RB-0004` 链向 `SOP-0002`、`SKILL-0001`），反向渲染 `被 N 项成果复用`（如 `SKILL-0001` 自动汇总 `TSK-0021` 与 `RB-0004`，且严格排除草稿），并以 `<code>` 安全展示 `raw/` 归档路径。
  - `harbor-ledger` 成果页（如 `plw-plan-work/prod-kb-fix/wiki/projects/harbor-ledger/DSC-0001.zh.md#L39-L42`）均补充了 `## 人机协作记录`，明确了复用资产与人工审阅人结论。
  - 扣分点在于：`plw-plan-work/prod-kb-fix/scripts/mkdocs_hooks.py#L226` 对所有公开条目无差别硬编码 `"AI 起草 · 人工审核确认"`，即便 `source_format: manual` 的人工手写页也显示“AI 起草”；同时 `TSK-0021`、`DSC-0001`、`SYS-HLG` 正文首段手工列表与自动注入的 `.kb-collab-bar` 在前 15 行内重复展示了两遍相同的负责人、日期与引用资产；且 `plw-plan-work/prod-kb-fix/.github/prompts/ingest-ff-mail.prompt.md` 与站点 `wiki/reuse/PR-0001.md` 仍是双份手写维护。
- **最重要的 1–2 条改进**：
  1. 在 `plw-plan-work/prod-kb-fix/scripts/mkdocs_hooks.py#L226` 根据 `source_format` / `uses` 区分溯源徽章文案（如邮件/资产辅助页显示 `AI 辅助起草 · 人工审核确认`，`source_format: manual` 且无 `uses` 页显示 `人工编撰 · 审核已确认`），并精简 `harbor-ledger` 正文顶部重复的手工元数据列表。
  2. 让 `.github/prompts/*.prompt.md` 与 `wiki/reuse/PR-*.md` 共享单一模板源（或由脚本校验关键命令一致性），避免仓库内置 Prompt 与站点展示 Prompt 逐渐偏离。

---

### 5. ROI 证据可信度：**8 / 10**

- **一句理由**：证据页第①项新增“已交付/已闭环（13）”与“跟踪/静态台账（10）”分层明细，配合 `uses` 目标存在性校验，大幅增强了审计说服力，但第④表漏写表头产生两列无名数字，且第③项周期中位数仍被静态系统台账拉高。
- **取证依据**：
  - `plw-plan-work/prod-kb-fix/scripts/validate_frontmatter.py#L558-L567` 新增了 `uses` 必须指向 `wiki/reuse/` 已定义资产的强制校验；`plw-plan-work/prod-kb-fix/scripts/build_portal.py#L891-L915` 按 `is_delivered` 将项目成果拆出 `13` 条已闭环交付物与 `10` 条跟踪/台账项，诚实回应了管理层质询。
  - **缺陷 ①（第④表列数错位）**：`plw-plan-work/prod-kb-fix/scripts/build_portal.py#L1007-L1016` 在 `proj_rows` 中追加了 `sum(is_delivered(...))` 与 `sum(not is_delivered(...))` 两个 `<td>`，但第 1091 行 `<thead>` 仍只写了 3 个 `<th>`，导致中英证据页第④表出现 `24 | 15 | 9` 无表头裸数字。
  - **缺陷 ②（第③项周期口径仍混入常驻系统台账）**：`plw-plan-work/prod-kb-fix/scripts/_portal_model.py#L567-L598` 的 `compute_lead_time_median` 仍纳入 `type: system`：当前计入的 9 条样本中有 4 条是常驻 `in-progress` 系统页（`SYS-ACL` 7d、`SYS-HLG` 7d、`SYS-NBS` 9d、`SYS-OPG` 13d），把真正已交付成果（`RB-0004` 2d、`TSK-0021` 3d、`EST-0001` 4d、`DSC-0001` 6d、`DSC-0002` 7d，中位数 **4 天**）拉高到了首页与证据页展示的 **7 天**；此外 `plw-plan-work/prod-kb-fix/scripts/weekly_report.py#L136-L138` 生成周报时只写 `published` 不写 `received`，使新生成的周报也会落入“未计入”列表。
- **最重要的 1–2 条改进**：
  1. 补齐 `plw-plan-work/prod-kb-fix/scripts/build_portal.py#L1091` 第④表缺失的两个 `<th>`（`已交付/已闭环`、`跟踪/台账`）及 `class="portal-num"`。
  2. 在证据页第③项（及首页摘要旁注）同步提供或切换为“已完结交付物周期中位数（排除常驻 `system` 台账）”子口径，并在 `weekly_report.py` 生成周报时记录 `received: <week_ending>`。

---

### 6. 新人上手（场景入口）：**9 / 10**

- **一句理由**：“发版 / 故障 / 调研”三大场景均配备了由配置驱动的四步串联操作路径，且点进全部 SOP、Flow、Skill、Prompt 都能拿到角色分工表、CLI 命令契约与带占位符的一键复制代码块，新人可真正照单实操。
- **取证依据**：
  - `plw-plan-work/prod-kb-fix/data/scenarios.yaml#L7-L61` 新增 `steps_en` / `steps_zh`，在 `plw-plan-work/prod-kb-fix/wiki/scenarios/release.zh.md#L29-L32`、`incident.zh.md`、`research.zh.md` 顶部渲染清晰的四步路径，同时草稿 `PR-0004` 被安全过滤并在构建日志提示 `REPORT: Invalid/draft scenario references (1)`。
  - 抽查 `plw-plan-work/prod-kb-fix/wiki/reuse/SOP-0001.zh.md`、`plw-plan-work/prod-kb-fix/wiki/reuse/SOP-0002.zh.md`、`plw-plan-work/prod-kb-fix/wiki/reuse/SKILL-0001.zh.md`、`plw-plan-work/prod-kb-fix/wiki/reuse/PR-0001.zh.md` 等中英配对页，全部包含适用前提、人机职责边界、标准命令、可一键复制的 `text` Prompt 模板和审校清单。
  - 细微不足：场景页 `.portal-steps__list`（`plw-plan-work/prod-kb-fix/scripts/build_portal.py#L848`）将 `SOP-0001`、`SKILL-0002`、`PR-0002`、`bash scripts/build.sh` 纯文本转义输出，未自动转为指向对应资产页的链接或 `<code>` 高亮；`plw-plan-work/prod-kb-fix/wiki/learn/KN-0001.zh.md#L36` 存在一处笔误 `[TSK-0001]`（目标为 `TSK-001`）。
- **最重要的 1–2 条改进**：
  1. 在 `plw-plan-work/prod-kb-fix/scripts/build_portal.py#L845-L855` 渲染场景 `steps` 时，自动将匹配已确认资产 ID（如 `SOP-0001`、`SKILL-0002`、`PR-0002`、`FLOW-0001`）的词元替换为指向该资产详情页的链接，命令片段用 `<code>` 包裹。
  2. 修正 `plw-plan-work/prod-kb-fix/wiki/learn/KN-0001.md#L36` / `plw-plan-work/prod-kb-fix/wiki/learn/KN-0001.zh.md#L36` 中的 `TSK-0001` 编号笔误，并同步更新新人在看的 `README.md` / `README.zh-CN.md` 快速上手章节。

---

### 7. 日常维护成本（写一篇→审阅→push 的顺畅度）：**8 / 10**

- **一句理由**：`.zh.md` 自动继承主文件元数据、`ingest_email.py` 自动推断 `project`/`received` 与 `promote_entry.py` 一键上架形成顺畅闭环，但新 `raw/` 忽略策略与 `source_file` 磁盘强校验存在跨机器构建冲突，且 `README` 与 `close_runbook.py` 尚有口径不一致。
- **取证依据**：
  - `plw-plan-work/prod-kb-fix/scripts/_frontmatter.py#L28-L93` 与 `plw-plan-work/prod-kb-fix/scripts/validate_frontmatter.py#L491-L537` 已支持 `.zh.md` 仅保留 `id` + `title`（见 `plw-plan-work/prod-kb-fix/wiki/projects/harbor-ledger/TSK-0021.zh.md#L1-L4`）；`plw-plan-work/prod-kb-fix/scripts/promote_entry.py#L23-L70` 支持原子更新与校验失败自动回滚；`plw-plan-work/prod-kb-fix/AGENTS.md#L40-L120` 已全面对齐 v1.1。
  - **关键隐患（跨工作副本构建阻断）**：`plw-plan-work/prod-kb-fix/.gitignore#L12-L14` 新增了 `/raw/*` 与 `/inbox/*` 使新入库原件只留在本机不进 Git，但 `plw-plan-work/prod-kb-fix/scripts/ingest_email.py#L627-L628` 仍向 `wiki/` 页面写入 `source_format: eml|msg|pdf` 与 `source_file: "raw/<file>"`，而 `plw-plan-work/prod-kb-fix/scripts/validate_frontmatter.py#L352-L353` 对所有 `source_format != "manual"` 强制要求 `sf_path.is_file()` 存在——一旦作者将新入库并审过的条目 `git push`，任何没有该本地 `raw/<file>` 的同事机器或 CI 构建都会直接报错失败。
  - **工具与文档断层**：`plw-plan-work/prod-kb-fix/scripts/close_runbook.py#L218-L223` 未像 `promote_entry.py` 那样支持 `--uses`/`--received`、未 `pop("draft")`、也未清理 `pending`/`wip` 等其他草稿标签；而 `plw-plan-work/prod-kb-fix/README.md#L45-L55`（及第 273–278、360、442 行）与 `plw-plan-work/prod-kb-fix/README.zh-CN.md#L45-L55` 仍写着旧“6 步构建”“`.zh.md` 必须手写匹配 8 个字段”“`publish.sh` 传 `--no-site-build`”等过时说明。
- **最重要的 1–2 条改进**：
  1. 解耦 `plw-plan-work/prod-kb-fix/scripts/validate_frontmatter.py#L352-L353` 对被 `.gitignore` 忽略的 `raw/` 文件的硬存在性阻断（仅校验路径格式安全不越界 `raw/`，对本地缺失的未追踪 `raw/` 降级为 `INFO/REPORT` 或仅在 `--require-raw` 模式下报错），确保新条目 push 后在干净克隆环境也能正常 `build.sh`。
  2. 为 `close_runbook.py` 补齐 `--uses` / `--received` / 全量 `DRAFT_TOKENS` 清理与全库 Runbook 寻址，并同步更新 `README.md`、`README.zh-CN.md` 与 `.github/prompts/` 对齐 v1.1 工作流。

---

### 8. 可扩展性（多项目、内部部署）：**8 / 10**

- **一句理由**：多项目周报命名隔离、全库系统自动发现、`PRODKB_SITE_URL` 内网子路径注入、3+ 项目双列自适应与依赖精确锁定均已落地，仅邮件落盘路径与 MI 统计仍采用全局集中式结构。
- **取证依据**：
  - `plw-plan-work/prod-kb-fix/scripts/weekly_report.py#L465-L490` 已按 `weekly-<project>-<date>` 与 `RPT-<project>-<date>` 隔离多项目周报并兼容历史旧周报重生成；`plw-plan-work/prod-kb-fix/scripts/ingest_email.py#L747-L757` 支持全库 `type: system` 推断项目归属；`plw-plan-work/prod-kb-fix/scripts/build_portal.py#L391` 在项目数 `>3` 时自动切换 `.portal-projects--grid` 双列布局。
  - `plw-plan-work/prod-kb-fix/mkdocs.yml#L2` 已配置 `site_url` 并在 `plw-plan-work/prod-kb-fix/scripts/mkdocs_hooks.py#L184-L189` 支持 `PRODKB_SITE_URL` 覆盖内网 GHE Pages / Nginx 子路径；仓库新增了 54 项精确锁定的 `plw-plan-work/prod-kb-fix/requirements.lock` 与 `mkdocs>=1.6,<2` 约束。
  - 待提升点：`plw-plan-work/prod-kb-fix/scripts/ingest_email.py#L44-L45` 与 `plw-plan-work/prod-kb-fix/scripts/close_runbook.py#L29` 仍默认把所有项目的 FF/Runbook 集中堆在 `wiki/07-maintenance/` 下；`plw-plan-work/prod-kb-fix/scripts/build_mi.py#L569-L663` 尚未提供按项目拆分的 MI 统计表；`data/evidence.yaml` 仍需每月手改起止日期。
- **最重要的 1–2 条改进**：
  1. 支持 `ingest_email.py` 与 `close_runbook.py` 按 `--project` 路由或全库扫描 `wiki/projects/<id>/` 下的 Runbook/FF，并在 `plw-plan-work/prod-kb-fix/scripts/build_mi.py` 中增加“按项目分布”维度以适配 5–10 个项目并行运营。
  2. 为内网离线安装补充 `pip install --no-index --find-links ... -r requirements.lock` 指引（或 `--generate-hashes` 校验）及企业 GitLab CI / GHE Runner 只读构建发布模板。

---

### 9. 工程质量（测试、门禁、代码结构）：**9 / 10**

- **一句理由**：纯函数领域模型与配置校验职责边界清晰，`check_dlp.py` 与 `verify_build_output.py` 已接入 `build.sh` / `publish.sh` 强制阻断链，84 项隔离夹具测试覆盖全面且构建完全幂等，唯 HTML 解析测试漏检了表格列数对齐。
- **取证依据**：
  - `plw-plan-work/prod-kb-fix/scripts/build.sh#L15-L37` 与 `plw-plan-work/prod-kb-fix/scripts/publish.sh#L96-L115` 现已强制串行跑通 `check_dlp.py` → `validate_frontmatter.py` → 生成器 → `mkdocs build --strict`（含 `on_post_build` DLP 钩子）→ `verify_build_output.py`；实跑 19 个测试文件共 **84 项单测/端到端测试** 全部在 `tempfile` 中隔离通过，临时目录复跑 `build.sh --no-site-build` 漂移文件数为 `0`。
  - 唯一漏网之鱼：`plw-plan-work/prod-kb-fix/scripts/dev/verify_build_output.py#L301-L315` 的 `PortalHTMLParser` 只解析了 `<tbody>` 的前 3 列（`row[0..2]`），未采集 `<thead>` 列数并断言 `len(row) == len(thead)`，导致证据页第④表的 3 头 5 列退化漏过了自动化门禁。
  - 此外根目录仍保留 `M0-BRIEF.md`、`M1-BRIEF.md`、`FIX-R1-BRIEF.md`、`FIX-R2-BRIEF.md`、`UI-BRIEF.md`、`PLAN-v0.2.html` 等历史过程文件，且缺少校验 `README*.md` 命令/步骤与脚本一致性的守护测试。
- **最重要的 1–2 条改进**：
  1. 在 `plw-plan-work/prod-kb-fix/scripts/dev/verify_build_output.py` 中增加全站 HTML `<table>` 结构完整性断言（强制要求每行有效列宽之和严格等于 `<thead>` 列数），彻底杜绝错列表格上线。
  2. 将根目录 6 个历史阶段 Brief / 原型文件归档至 `docs/archive/`（或 `design-ref/`），并补充轻量 Git `pre-commit` 脚本一键调用 `unittest` + `check_dlp.py`。

---

### 10. 安全与合规（草稿泄露、密钥、真实数据隔离）：**9 / 10**

- **一句理由**：公开 `/mi/` 草稿计数泄露已 100% 清除并由全站 HTML 正则断言锁死，新增的前后置 `check_dlp.py` 对密钥特征、非虚构域名/IP 及 `raw/`/`inbox/` 原文混入 `site/` 实施了硬阻断，仅缺针对 `wiki/` 草稿正文人工脱敏前的误提交护栏。
- **取证依据**：
  - **草稿零泄露验证**：`plw-plan-work/prod-kb-fix/scripts/build_mi.py#L577-L578` 全面接入 `is_published(meta)`；实测 `/tmp/plw-carbon-review-r1/mi/index.html` 与 `/zh/mi/index.html` 仅统计 61 篇已确认页面，7 个草稿 ID 在全站 174 个产物文件中 **0 命中**，草稿计数敏感词在全站 126 个 HTML 中 **0 命中**。
  - **双阶段 DLP 与哈希隔离**：`plw-plan-work/prod-kb-fix/scripts/check_dlp.py#L26-L104` 同时在构建前（扫描 `wiki/`、`data/`、`inbox/`、`raw/`）与 `mkdocs_hooks.py:on_post_build`（扫描 `site/`，覆盖 `gh-deploy` 二次构建）拦截私钥/Token、赋值型凭证、非 `example` 域名、非回环 IP，以及任何与 `inbox/`/`raw/` 同 SHA-256 摘要的原件流入发布产物。
  - **残余风险点**：① `plw-plan-work/prod-kb-fix/scripts/ingest_email.py#L643-L672` 生成草稿时会将邮件全文原样写进 `wiki/07-maintenance/{ff,runbooks}/*.md` 代码块，而 `wiki/` 不在 `.gitignore` 中——若作者尚未删除自然语言客户姓名/真实内部代号（不含邮箱/IP/密钥时正则无法识别）就执行 `git commit && git push`，未审敏感文本仍会进入源码分支历史；② `plw-plan-work/prod-kb-fix/scripts/check_dlp.py#L70` 在 `--site` 模式下扫描 `{.html, .json, .xml, .txt}`，未纳入 `.js`/`.css`，且 `V4` 正则会将文档中的四段版本号（如 `v1.2.3.4`）误判为 IP 地址。
- **最重要的 1–2 条改进**：
  1. 增加可选的 `pre-commit` / 发布前草稿入库检查（例如禁止向共享主干提交仍带 `draft` 标记且含 `## Original email excerpt` 未审原文块的页面，或在 `ingest_email.py` 增加 `--redact-excerpt` 仅落盘摘要占位符）。
  2. 在 `plw-plan-work/prod-kb-fix/scripts/check_dlp.py#L70` 的 `--site` 分支补入 `.js`/`.css` 扫描、源码分支补入根目录 `mkdocs.yml`/`*.md`，并对形如 `v1.2.3.4` 的常见语义化四段版本号做精确前缀豁免以防运维文档误报。

---

## 三、Top 5 优先改进建议（按 P0 / P1 / P2 排序）

1. **[P0] 解决 `.gitignore` 忽略新 `raw/` 与 `validate_frontmatter.py` 强制磁盘存在检查的跨机断链冲突**
   - **问题**：`plw-plan-work/prod-kb-fix/.gitignore#L13-L14` 已将新入库的 `/raw/*` 设为仅留本机不进 Git，但 `plw-plan-work/prod-kb-fix/scripts/ingest_email.py#L627-L628` 仍写入 `source_format: eml|msg|pdf` + `source_file: "raw/<file>"`，导致 `plw-plan-work/prod-kb-fix/scripts/validate_frontmatter.py#L352-L353` 在任何其他开发者工作副本或 CI 干净克隆上因找不到 `raw/<file>` 直接阻断 `build.sh`。
   - **动作**：保留 `source_file` 不得越界仓库根与 `raw/` 前缀的安全校验；当 `raw/<file>` 被 Git 忽略而不在本地磁盘时，默认仅输出 `REPORT` 提示（另供本地入库机器使用 `--require-raw` 严格核验），并补一条干净克隆构建端到端测试。

2. **[P0] 修复管理层证据页第④表“3 表头 vs 5 数据列”破版 Bug，并在 `verify_build_output.py` 补齐表格列数断言**
   - **问题**：`plw-plan-work/prod-kb-fix/scripts/build_portal.py#L1007-L1016` 向证据页 `④ 各项目当前阶段` 表格写入了 5 个 `<td>`（含已交付数与跟踪/台账数），但第 1091 行 `<thead>` 只有 3 个 `<th>`，导致中英证据页右上角表头截断并露出 `15 | 9`、`5 | 1` 无名数字。
   - **动作**：在 `<thead>` 补齐 `已交付 / 已闭环`（`Delivered / closed`）与 `跟踪 / 台账`（`Tracking / ledger`）两列表头、为第 4–5 列加上 `class="portal-num"`，并在 `plw-plan-work/prod-kb-fix/scripts/dev/verify_build_output.py` 中断言全站每个 `<table>` 的 `<thead>` 与 `<tbody>` 列宽严格一致。

3. **[P1] 优化管理层证据第③项周期口径（剥离常驻 `system` 台账干扰）与第①项子行视觉层级**
   - **问题**：`plw-plan-work/prod-kb-fix/scripts/_portal_model.py#L570` 计算周期中位数时仍把 4 个常驻 `in-progress` 系统台账（7–13 天）与 5 个真实交付成果（中位数 **4 天**）混算成 **7 天**；第①项新增的 `delivered (13)` 与 `tracking (10)` 折叠条与顶层三块平齐排布，初看易误读总数关系。
   - **动作**：在第③项排除 `type: system`（或并列展示“已交付成果中位数 4 天”与全量口径），在 `plw-plan-work/prod-kb-fix/scripts/weekly_report.py#L136-L138` 生成周报时写入 `received`，并为第①项两个子维度增加缩进样式（`↳ 其中：...`）。

4. **[P1] 收敛日常维护工具链差异与 `README` / Prompt 文档漂移，打通场景步骤内链与侧栏上下文**
   - **问题**：`plw-plan-work/prod-kb-fix/README.md` 与 `plw-plan-work/prod-kb-fix/README.zh-CN.md` 仍停留在旧 6 步构建与 `.zh.md` 手写 8 字段说明；`plw-plan-work/prod-kb-fix/scripts/close_runbook.py` 缺少 `--uses`/`--received` 及多项目目录支持；场景 `steps` 中的资产编号未超链接化；`learn/*` 与 `reuse/*` 详情页未进 `nav` 导致桌面左侧栏落在“项目”树。
   - **动作**：同步刷新中英 `README` 与 `.github/prompts/`；对齐 `close_runbook.py` 与 `promote_entry.py` 参数能力；在 `build_portal.py` 将场景步骤中的资产 ID 自动转为内链，并在 `sync_nav.py` 将已确认 `learn/`、`reuse/` 页挂入对应顶栏导航。

5. **[P2] 打磨视觉细节、溯源徽章精准度与草稿正文预提交防护**
   - **问题**：`plw-plan-work/prod-kb-fix/wiki/assets/stylesheets/extra.css#L1715` 使用未定义变量 `--kb-radius-pill` 致溯源徽章呈直角；`900px` 双列项目卡底栏未贴底对齐；手工页（`source_format: manual`）一律显示“AI 起草”；`ingest_email.py` 将未审邮件正文直接写入非忽略的 `wiki/` 目录。
   - **动作**：补齐 `--kb-radius-pill` 与 `.portal-pcard` Flex 贴底布局，增加项目页红灯跳 `#project-level` 锚点；按 `source_format`/`uses` 精准区分溯源徽章文案；扩展 `check_dlp.py` 覆盖 `site/*.{js,css}` 并提供 Git `pre-commit` 草稿原文防误推钩子，同时归档根目录历史 `*BRIEF.md` 文件。