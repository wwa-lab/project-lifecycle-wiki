# `project-lifecycle-wiki` 独立评审报告（`fix/carbon-90@36fcbf1` 轮次）

- **评审对象**：本地仓库 `plw-plan-work/prod-kb-fix`，分支 `fix/carbon-90@36fcbf1`（未引用线上旧版站点；只读构建输出至 `/tmp/plw-carbon-review-r2/site`，仓库工作区零写入、零缓存污染）
- **对照依据**：`prod-kb-plan/homepage-product-def.md`（v1.1）、`prod-kb-plan/homepage-business-rules.md`（BA v1.1 + PO 裁定）、`prod-kb-plan/homepage-design.md`（v0.2.2）；评分尺度对齐 `prod-kb-plan/scorecard-carbon.md`（69）与 `prod-kb-plan/scorecard-carbon-r1.md`（85）
- **独立核验结果**：`check_dlp.py`（源码仓 + `/tmp/plw-carbon-review-r2/site`）通过；`validate_frontmatter.py --require-raw`（109 页 / 68 唯一 ID / 181 条引用）通过；`mkdocs build --strict -d /tmp/plw-carbon-review-r2/site` 零告警、零未入导提示通过；`verify_build_output.py`（174 个产物文件、126 个 HTML、全站表格列数断言）通过；`unittest` **95 项测试**与 `test_escaping.py` 全绿；生成器幂等复跑漂移文件数为 `0`；全站 126 个 HTML 内部链接与 `#anchor` 锚点 **0 断链**；无头 Chrome 在 `1280×800` 与 `900×800` 中英双站实测取证完成
- **总分**：**89 / 100**（十维均分 **8.9 / 10**）

---

## 一、十维评分总览

| # | 评审维度 | 得分（1–10） | 一句话核心判断 |
| --- | --- | :---: | --- |
| 1 | 管理层一眼可读性 | **9** | 组合概览、风险跳转锚点与证据页分层结构清晰可读，但卡片风险数漏计黄灯任务、成果柜未标 RAG 且 `1280×800` 右下证据链接被首屏底边裁切 |
| 2 | 信息架构与导航 | **9** | `learn`/`reuse` 详情页顶栏与侧栏上下文、阶段双向互链均已收敛打通，唯 `status` 触发 Material 侧栏全员 `ⓘ` 图标且中英回退正文仍有不对称 |
| 3 | 视觉设计与美感 | **8** | 证据表④表头、圆角变量与 `900px` 卡片贴底均已修复，但实测 `1280×800` 首屏右下角裁切、侧栏满屏 `md-status` 图标及宽命令表格溢出构成新视觉瑕疵 |
| 4 | 人+agent 协作模式的体现 | **9** | 门闩声明、只读边界与双向复用溯源闭环完整，但缺省 `source_format` 致 29 篇页面（含手写 SOP）仍标“AI 辅助起草”且已闭环 `RB-0004` 残留 `TODO` |
| 5 | ROI 证据可信度 | **9** | 第③项主显“已交付非系统台账中位数 4 天”并配齐第①④项分层拆解大幅增信，仅受限于 61% 历史缺 `received` 样本、单窗口静态配置及 `README` 列序微瑕 |
| 6 | 新人上手（场景入口） | **9** | 三大场景一屏呈现可点击资产链路、代码高亮命令与 9 套完整资产模板，但 `.github/prompts/` 两处指令误导新人对 Runbook 执行不支持的 `promote_entry.py` |
| 7 | 日常维护成本 | **9** | `.zh.md` 继承、干净克隆 `raw/` 降级 `REPORT`、跨目录 `close_runbook.py` 与双语 `README` 形成顺畅闭环，仅 `promote_entry.py` 类型/同步覆盖不全且周报仅出中文 |
| 8 | 可扩展性（多项目、内部部署） | **9** | 多项目入库/结案路由、按项目 MI 拆分、`PRODKB_SITE_URL` 与离线安装指引均已就绪，唯默认项目路径耦合、侧栏任务无上限与缺哈希锁/CI 模板待补齐 |
| 9 | 工程质量（测试、门禁、代码结构） | **9** | 模块解耦清晰、95 项单测与全站表格列数门禁扎实且根目录已归档整洁，但 2 项单测硬依赖未追踪的 `site/` 致干净克隆直接跑单测或预提交钩子会失败 |
| 10 | 安全与合规 | **9** | 草稿零泄露、XSS 多层转义与前后置 DLP（含 `.js`/`.css` 及版本号豁免）严密，但新加的 `check_precommit.py` 漏检了草稿 Runbook 的未脱敏邮件正文段 |
| — | **合计** | **89 / 100** | **上轮核心结构缺陷已全部闭环，产品完成度高；收敛预提交查询草稿漏检、首屏底边与侧栏 `ⓘ` 视觉回归及干净克隆单测依赖即可迈过 92+ 准生产水位** |

---

## 二、分维度详细评审

### 1. 管理层一眼可读性：**9 / 10**

- **一句理由**：首页与单项目页清晰展示项目阶段、已确认成果数、风险跳转胶囊及分层证据表，但风险统计口径与 MI/周报差了 2 条黄灯任务、成果柜条目未渲染 RAG 色标，且 `1280×800` 首屏右下角链接被裁切。
- **取证依据**：
  - `plw-plan-work/prod-kb-fix/wiki/projects/beacon-ops.zh.md#L28-L31` 新增了跳往 `#project-level` 的风险胶囊，`plw-plan-work/prod-kb-fix/wiki/evidence/index.zh.md#L54-L130` 第①项缩进子行与第④项 5 列完整表头一眼可读。
  - **风险口径不一致与定位断层**：`plw-plan-work/prod-kb-fix/scripts/build_portal.py#L273-L289` 的 `_compute_project_risks` 只统计 `rag_status == "red"` 或 `at-risk` 的任务，漏计了 2 条 `rag_status: amber` 任务（`TSK-005`、`TSK-007`），导致首页/项目页显示 3 项风险（`红灯 1 里程碑 · 黄灯 1 里程碑 · 1 风险任务`），而 `plw-plan-work/prod-kb-fix/wiki/mi/index.zh.md#L78`（`风险项: 5`）与周报（5 项）口径不同；且管理层点击 `↓` 跳到 `#project-level` 后，列表仅展示 `status`（`in-progress`/`planned`）未展示 `rag_status`，无法区分黄灯 `MS-03` 与绿灯 `TSK-004`。
  - **首屏底边裁切**：无头 Chrome `1280×800` 实测中，因首页 `.portal-ev` 新增双行周期说明，中文首页底部 `查看证据链 →` 被 `800px` 底边横向截断一半，英文首页 `See the evidence list →` 几乎完全跌出 `800px` 首屏；英文 `beacon-ops` 页 `RB-0004` 仍带 `[Business Query][ACL]` 前缀未清洗（`plw-plan-work/prod-kb-fix/scripts/build_portal.py#L177`）。
- **最重要的 1–2 条改进**：
  1. 在 `plw-plan-work/prod-kb-fix/scripts/build_portal.py#L273-L289` 纳入 `amber` 风险任务计数以对齐 MI/周报，并在成果柜条目上为 `red`/`amber` 项渲染 `.portal-rag` 徽章。
  2. 压缩首页右侧 `.portal-side` / `.portal-ev` 纵向内边距或精简周期副文案（同时将卡片小标题链向 `/evidence/`），确保 `1280×800` 中英首页底部链接完整落在 `800px` 内。

---

### 2. 信息架构与导航：**9 / 10**

- **一句理由**：`learn/*` 与 `reuse/*` 详情页已纳入对应顶栏与左侧导航树、阶段小标题补齐跨项目互链且全站 126 个 HTML 零断链，唯 front matter 的 `status` 触发了 Material 侧栏全量 `ⓘ` 图标且中英未译页回退不对称。
- **取证依据**：
  - `plw-plan-work/prod-kb-fix/scripts/sync_nav.py#L285-L318` 已按主题/资产类型将全部已确认学习笔记、可复用资产与阶段报告同步进中英 `nav`，实测 `/zh/reuse/SOP-0001/` 顶栏准确高亮 `可复用资产`、MkDocs 构建 `not included in the "nav"` 提示降为 `0`，全站链接与 `#anchor` 扫描结果均为 `0` 错误。
  - **侧栏 `md-status` 冲突**：`plw-plan-work/prod-kb-fix/scripts/mkdocs_hooks.py#L370` 与源文件 front matter 中的 `status: done|in-progress|closed|resolved` 被 Material for MkDocs 识别为内置页面状态属性，在左侧栏**每一条导航链接右侧**渲染了 `<span class="md-status md-status--...">` 默认 `ⓘ` 图标。
  - **回退不对称与多主题归类**：`plw-plan-work/prod-kb-fix/scripts/sync_nav.py#L293` 仅将多主题学习条目挂在 `topics[0]` 下；全站 43 篇公开详情页中有 24 篇（`beacon-ops` 全部条目）无 `.zh.md` 译稿（中文站回退英文标题/正文），而 `plw-plan-work/prod-kb-fix/wiki/project/reports/weekly-2026-11-27.md#L31` 则是纯中文正文直接回退展示在英文站 `/project/reports/weekly-2026-11-27/` 上。
- **最重要的 1–2 条改进**：
  1. 在 `plw-plan-work/prod-kb-fix/scripts/mkdocs_hooks.py#L441-L447` 的 `on_page_context`（或 `plw-plan-work/prod-kb-fix/wiki/assets/stylesheets/extra.css` `.md-nav .md-status { display: none; }`）屏蔽未配置的 Material `md-status` 侧栏图标。
  2. 为高频被引用的示例页（如 `RB-0004`、`FF-2026-0005`）及周报补齐中英双语对等正文，并让 `sync_nav.py` 支持多 `topics` 条目按主题完整归档。

---

### 3. 视觉设计与美感：**8 / 10**

- **一句理由**：上轮证据表④破版、`--kb-radius-pill` 缺失与 `900px` 卡片底栏不齐三项问题均已修复，但无头浏览器实测暴露出 `1280×800` 首页右下角裁切、详情页侧栏满屏 `ⓘ` 图标及长命令表格横向截断三处可见视觉回归。
- **取证依据**：
  - `plw-plan-work/prod-kb-fix/wiki/assets/stylesheets/extra.css#L13` 已补齐 `--kb-radius-pill: 999px`、`plw-plan-work/prod-kb-fix/wiki/assets/stylesheets/extra.css#L1024-L1176` 已启用 Flex 贴底布局；`900×800` 双列项目卡与 `/zh/evidence/` 四宫格视觉平衡感出色。
  - **视觉瑕疵 ①（首屏底边溢出）**：`1280×800` 截图实测 `.portal-side` 总高超出 `800px` 约 `14–18px`，导致中英首页右下角 `查看证据链 →` / `See the evidence list →` 被视口底边截断（`900×800` 英文首页底栏卡片下边框同样触底裁切）。
  - **视觉瑕疵 ②（侧栏 `ⓘ` 视觉噪音与表格溢出）**：详情页（如 `/zh/reuse/SOP-0001/`）左侧栏每行末尾均悬浮一个灰色 `ⓘ` 圆标；同时因 `plw-plan-work/prod-kb-fix/wiki/assets/stylesheets/extra.css#L358-L361` 对所有表格强制设置 `td code { white-space: nowrap; }`，`SOP-0001` 第 2 节四列表格在 `1280px` 视口下被长 CLI 命令撑出横向滚动条，右侧“核验门禁”列被截断。
- **最重要的 1–2 条改进**：
  1. 收紧首页 `.portal-home` / `.portal-side` / `.portal-box` 间距（省出约 `20px` 纵向余量）并隐藏侧栏冗余 `.md-status` 图标，恢复 `1280×800` 与 `900×800` 完整首屏收口。
  2. 将 `plw-plan-work/prod-kb-fix/wiki/assets/stylesheets/extra.css#L359-L361` 的 `td code { white-space: nowrap; }` 限制在首列 ID 或短代码列，允许正文说明列中的长命令自动折行（`overflow-wrap: anywhere`）。

---

### 4. 人+agent 协作模式的体现：**9 / 10**

- **一句理由**：门户门闩声明、生产只读查询契约、详情页双向资产复用条与精简后的协作记录高度契合产品定位，但缺省 `source_format` 导致 29 篇页面被一律标为“AI 辅助起草”，且已发布标杆 Runbook 仍残留 `TODO (human)`。
- **取证依据**：
  - `plw-plan-work/prod-kb-fix/scripts/mkdocs_hooks.py#L219-L333` 自动渲染正向 `引用资产`、反向 `被 N 项成果复用`（严格剔除草稿）与 `关联场景`；`harbor-ledger` 子页（如 `plw-plan-work/prod-kb-fix/wiki/projects/harbor-ledger/DSC-0001.zh.md#L30-L40`）已消除顶栏重复元数据；`plw-plan-work/prod-kb-fix/scripts/dev/test_docs_and_prompts.py#L23-L35` 守护了 `.github/prompts/` 与 `wiki/reuse/PR-*.md` 的核心契约同步。
  - **溯源徽章过度归因 AI**：`plw-plan-work/prod-kb-fix/scripts/mkdocs_hooks.py#L227` 仅在 `source_format == "manual" and not uses` 时显示“人工编撰 · 审核已确认”。全库扫描显示 43 篇已确认详情页中**仅有 `FF-2026-0001` 1 篇**命中该分支，其余 **29 篇既无 `source_format` 也无 `uses` 的页面**（含人工制定的 `SOP-0001`、`SOP-0002`、`FLOW-0001`、`SKILL-*`、`PR-*` 及里程碑/任务）仍被贴上 `AI 辅助起草 · 人工审核确认`。
  - **人工审校残留占位符**：已确认闭环并作为故障场景示例展示的 `plw-plan-work/prod-kb-fix/wiki/07-maintenance/runbooks/RB-0004.md#L103-L105` 在公开页面的 `## Prevention` 段落仍保留未填完的 `TODO (human): Document follow-up preventive controls or project task links.`。
- **最重要的 1–2 条改进**：
  1. 调整 `plw-plan-work/prod-kb-fix/scripts/mkdocs_hooks.py#L227` 判定逻辑：仅当存在邮件入库来源（`source_format in {"eml","msg","pdf"}`）或显式声明 `uses` 时标记为 `AI 辅助起草 · 人工审核确认`，其余人工维护的治理规范/SOP/台账标为 `人工审核确认`（或补齐 `source_format`）。
  2. 补完 `plw-plan-work/prod-kb-fix/wiki/07-maintenance/runbooks/RB-0004.md#L105` 的 `## Prevention` 结论，并在校验器中拦截仍含 `TODO (human)` 的已确认页面。

---

### 5. ROI 证据可信度：**9 / 10**

- **一句理由**：第③项将“已交付非系统台账中位数（4 天，n=5）”设为主指标并保留全口径参考（7 天，n=9），配合第①项缩进分层、第④项 5 列对齐与 HTML 逆向复算，证据链已具备很强的管理层审计说服力。
- **取证依据**：
  - `plw-plan-work/prod-kb-fix/scripts/_portal_model.py#L621-L636` 与 `plw-plan-work/prod-kb-fix/scripts/build_portal.py#L1220-L1245` 完整实现了已交付成果与静态系统台账的双口径对照及逐行 `口径` 标注；`plw-plan-work/prod-kb-fix/scripts/weekly_report.py#L137` 已补写 `received`；`plw-plan-work/prod-kb-fix/scripts/dev/verify_build_output.py#L971-L1004` 独立复算通过。
  - **残余局限**：区间内 23 条项目成果仍有 **14 条（61%）因历史缺 `received` 未计入**（含 `RPT-2026-11-27`），致使 `n=5` 已交付样本中 `harbor-ledger` 占 4 条而 `beacon-ops` 仅占 1 条（`RB-0004`）；`data/evidence.yaml` 仅支持单一固定窗口而无环比/历史窗口对照；此外 `plw-plan-work/prod-kb-fix/README.md#L24` 与 `plw-plan-work/prod-kb-fix/README.zh-CN.md#L24` 将第④表列序误写为“已发布总量在末列”（实际页面为第 3 列 `已确认成果`）。
- **最重要的 1–2 条改进**：
  1. 在证据页第③项补充按项目拆分的样本数提示（或在 `data/evidence.yaml` 支持上期对照窗口），让管理层看清各项目的真实样本覆盖度。
  2. 修正 `plw-plan-work/prod-kb-fix/README.md#L24` 与 `plw-plan-work/prod-kb-fix/README.zh-CN.md#L24` 中对证据页第④表 5 列顺序的文字描述，与实际渲染保持一致。

---

### 6. 新人上手（场景入口）：**9 / 10**

- **一句理由**：三大场景页在 `1280×800` 一屏内完整呈现带资产内链与命令高亮的四步操作流，9 个可复用资产与 4 篇学习资料内容扎实可实操，唯仓库内置 Prompt 存在一处不支持的 CLI 调用指引。
- **取证依据**：
  - `plw-plan-work/prod-kb-fix/scripts/build_portal.py#L881-L916` 的 `_render_step_html` 已将步骤中的 `SOP-0001`、`SKILL-0002`、`PR-0002` 等自动转为详情页超链接并将 CLI 命令转为 `<code>`；`plw-plan-work/prod-kb-fix/wiki/learn/KN-0001.zh.md#L36` 的 `TSK-001` 链接已修复。
  - **Prompt 契约矛盾**：`plw-plan-work/prod-kb-fix/.github/prompts/new-query-case.prompt.md#L18` 与 `plw-plan-work/prod-kb-fix/.github/prompts/close-runbook.prompt.md#L21` 均指引在 `close_runbook.py` 后按需执行 `scripts/promote_entry.py RB-NNNN`（且 `plw-plan-work/prod-kb-fix/wiki/reuse/PR-0001.md#L32` 直接引用了前者），但 `plw-plan-work/prod-kb-fix/scripts/promote_entry.py#L32-L35` 明确拒绝 `type: runbook` 且拒绝已闭环条目，新人照敲会直接报错退出。
  - 此外 `_render_step_html` 仅自动链接 `REUSE_TYPES`，尚未自动链接步骤中若提及的 `LEARN_TYPES` 或项目实例 ID，且中文故障场景下的实例 `RB-0004` 点开仍为英文未译页并带 `TODO`。
- **最重要的 1–2 条改进**：
  1. 清理 `plw-plan-work/prod-kb-fix/.github/prompts/new-query-case.prompt.md#L18` 与 `plw-plan-work/prod-kb-fix/.github/prompts/close-runbook.prompt.md#L21` 中对 `RB-NNNN` 调用 `promote_entry.py` 的矛盾说明（明确 Runbook 由 `close_runbook.py` 一步闭环上架），并补入 `test_docs_and_prompts.py` 断言。
  2. 将 `_render_step_html` 的自动内链范围扩展至全部已确认公开条目 ID（含 `KN-*` 与实例 `RB-*`/`FF-*`/`DSC-*`），并为场景页引用的核心实例补齐中文译稿。

---

### 7. 日常维护成本（写一篇→审阅→push 的顺畅度）：**9 / 10**

- **一句理由**：`.zh.md` 字段继承、未追踪 `raw/` 干净克隆免阻断、全库寻址版 `close_runbook.py` 以及全面刷新的 `AGENTS.md`/`README` 彻底打通了多项目日常写稿闭环，仅 `promote_entry.py` 覆盖范围与生成文件 Git 噪音尚可精简。
- **取证依据**：
  - `plw-plan-work/prod-kb-fix/scripts/validate_frontmatter.py#L359-L364` 默认对缺失的本地 `raw/` 仅输出 `REPORT`（收件本机可用 `--require-raw` 强校验），彻底消除了上轮 P0 跨机断链冲突；`plw-plan-work/prod-kb-fix/scripts/close_runbook.py#L127-L385` 补齐了跨目录检索、`--uses`/`--received`、全量 `DRAFT_TOKENS` 清理与失败回滚；中英 `README` 已完整重写对齐 7 步流水线。
  - **剩余摩擦点**：① `plw-plan-work/prod-kb-fix/scripts/promote_entry.py#L32-L65` 不支持将草稿态 `milestone`/`task`/`system` 转正，且未像 `close_runbook.py` 那样自动调用 `sync_nav.sync_all()`；② `plw-plan-work/prod-kb-fix/scripts/weekly_report.py#L122-L246` 仅生成中文周报正文且标题不含项目名；③ 每次改稿执行 `build.sh` 仍需在 Git 中一并提交 20+ 个自动生成的门户/阶段/MI Markdown 与 `mkdocs.yml`，带来一定 PR review 噪音。
- **最重要的 1–2 条改进**：
  1. 扩展 `plw-plan-work/prod-kb-fix/scripts/promote_entry.py#L32` 支持 `milestone`/`task`/`system`（允许按类型指定目标状态如 `done`/`in-progress`）并在成功后自动调用 `sync_nav.sync_all()`。
  2. 让 `plw-plan-work/prod-kb-fix/scripts/weekly_report.py#L102-L246` 在标题中带上项目展示名并生成 `.md`（英文）+ `.zh.md`（中文）双语周报对。

---

### 8. 可扩展性（多项目、内部部署）：**9 / 10**

- **一句理由**：多项目邮件路由与 Runbook 寻址、MI 按项目分布表、`PRODKB_SITE_URL` 子路径适配与 `requirements.lock` 离线安装指引均已落地并通过端到端验证，仅目录历史耦合、侧栏长列表上限及供应链哈希校验有待加固。
- **取证依据**：
  - `plw-plan-work/prod-kb-fix/scripts/ingest_email.py#L783-L798` 已支持路由至 `wiki/projects/<project>/{ff,runbooks}/` 且全库去重分配 ID；`plw-plan-work/prod-kb-fix/scripts/build_mi.py#L505-L530` 新增了“按项目分布”统计表；`plw-plan-work/prod-kb-fix/README.zh-CN.md#L45-L65` 提供了离线 wheelhouse 与内网 URL 配置命令。
  - **规模化边界**：① `plw-plan-work/prod-kb-fix/scripts/ingest_email.py#L783-L786` 将目录路由与 `defaults.weekly_report_project` 耦合（一旦切换默认周报项目，新邮件落盘位置会在 `wiki/07-maintenance/` 与 `wiki/projects/<id>/` 之间跳变），且所有项目的周报仍混放在单一 `wiki/project/reports/`；② `plw-plan-work/prod-kb-fix/scripts/sync_nav.py#L273-L283` 仅对 Runbook/FF 设了 `nav_limit=20`，跨项目 `Milestones`、`Tasks`、`Systems`、`Reports` 无数量上限也未按项目折叠，扩展至 10+ 项目时侧栏将过长；③ `requirements.lock` 尚未附带 `--generate-hashes` SHA-256 摘要，且仓库尚无开箱即用的 CI 流水线配置（GitLab CI / GitHub Actions）。
- **最重要的 1–2 条改进**：
  1. 解耦 `ingest_email.py` 落盘目录与 `weekly_report_project`（在 `data/projects.yaml` 显式配置项目目录或统一采用 `wiki/projects/<id>/`），并为 `sync_nav.py` 的里程碑/任务/周报补充 `nav_limit` 截断或按项目分组。
  2. 为 `requirements.lock` 增加 `--generate-hashes` 离线完整性校验，并补充一份只读构建 + `verify_build_output.py` + `unittest` 的企业内网 CI 模板。

---

### 9. 工程质量（测试、门禁、代码结构）：**9 / 10**

- **一句理由**：纯函数模型、95 项单测 + XSS 专项测试、全站 HTML 表格列数门禁与根目录历史文件归档均展现出极佳工程纪律，但有 2 项单测硬依赖被 `.gitignore` 忽略的 `site/` 目录，且缺少对已确认页残留 `TODO` 的门禁拦截。
- **取证依据**：
  - `plw-plan-work/prod-kb-fix/scripts/dev/verify_build_output.py#L93-L170` 新增 `_TableIntegrityParser` 锁死了全站 126 个 HTML 的 `<thead>`/`<tbody>` 列宽一致性；历史 `*BRIEF.md` 与旧原型已迁入 `docs/archive/`；临时副本复跑 `build.sh --no-site-build` 零文件漂移。
  - **干净克隆测试缺陷**：`site/` 位于 `plw-plan-work/prod-kb-fix/.gitignore#L2`，但在全新 `git clone` 或 `git worktree` 尚未运行 `build.sh` 前直接执行 `unittest`（或触发新加的 `plw-plan-work/prod-kb-fix/scripts/check_precommit.py#L108-L110` 钩子）时，`plw-plan-work/prod-kb-fix/scripts/dev/test_build_gate.py#L50-L51` 与 `plw-plan-work/prod-kb-fix/scripts/dev/test_portal_ui.py#L62-L73` 直接读取 `REPO_ROOT / "site"` 而未做临时构建或 `skipTest`，会立即抛出 `AssertionError` / `FileNotFoundError`。
  - **门禁缺口**：`validate_frontmatter.py` 与 `verify_build_output.py` 均未检查已确认公开页正文中遗留的 `TODO (human):` 占位符，未能拦截 `RB-0004.md` 中的未完成段落。
- **最重要的 1–2 条改进**：
  1. 修复 `plw-plan-work/prod-kb-fix/scripts/dev/test_build_gate.py#L49-L52` 与 `plw-plan-work/prod-kb-fix/scripts/dev/test_portal_ui.py#L61-L74` 对工作区 `REPO_ROOT / "site"` 的隐式状态依赖（无 `site/` 时在 `tempfile` 中构建或统一逻辑，并将 `test_escaping.py` 纳入 `unittest` 自动发现），确保干净克隆直接跑单测与 `pre-commit` 100% 通过。
  2. 在 `validate_frontmatter.py`（或 `verify_build_output.py`）中新增断言：凡 `is_published(meta) == True` 的页面正文不得包含 `TODO (human)` 模板占位符。

---

### 10. 安全与合规（草稿泄露、密钥、真实数据隔离）：**9 / 10**

- **一句理由**：全站 174 个构建产物草稿零泄露、XSS 防护严密、前后置 DLP 已覆盖 `.js`/`.css`/根目录文档与四段版本号豁免，但新引入的 `check_precommit.py` 仅扫描 FF 草稿标题而漏放了业务查询 Runbook 草稿中的未脱敏邮件全文。
- **取证依据**：
  - `plw-plan-work/prod-kb-fix/scripts/check_dlp.py#L24-L136` 已补齐 `VERSION_QUAD` 豁免、`site/*.{js,css}` 扫描与根目录 `mkdocs.yml`/`*.md` 扫描，实测零误报、零漏检。
  - **已实证的预提交绕过漏洞**：`plw-plan-work/prod-kb-fix/scripts/check_precommit.py#L17-L30` 硬编码只匹配 `^##\s+Original\s+email\s+excerpt\s*$`（仅在 `ingest_email.py` 的 `kind == "ff"` 模板中生成）。当对客户业务咨询邮件执行 `ingest_email.py --kind query`（或 `--kind auto` 默认回退分支）且未加 `--redact-excerpt` 时，`plw-plan-work/prod-kb-fix/scripts/ingest_email.py#L674-L679` 会将原始邮件全文原样写入 **`## Symptom / Business query`** 代码块——实测 `check_precommit.check_draft_excerpts()` 对此类未脱敏草稿 `RB-NNNN.md` 返回 `errors=[]`，完全放行入库提交！
  - 此外，`ingest_email.py` 的 `--redact-excerpt` 默认仍为关闭（`False`），`core.hooksPath` 需开发者手工配置，且 `check_dlp.py` 源码模式尚未覆盖 `.github/` 与 `docs/` 目录。
- **最重要的 1–2 条改进**：
  1. 立即修补 `plw-plan-work/prod-kb-fix/scripts/check_precommit.py#L17-L30`，同时拦截草稿 Runbook 的 `## Symptom / Business query` 未脱敏原文块（并在 `build.sh` 中对 git 已追踪的草稿也给出一行告警或支持默认开启 `--redact-excerpt`）。
  2. 将 `.github/` 与 `docs/` 纳入 `plw-plan-work/prod-kb-fix/scripts/check_dlp.py#L91` 源码扫描范围；在内网真实部署前从孤立干净分支初始化生产仓，剥离 Git 历史中已追踪的旧 `raw/*` 与 `inbox/processing/*` 样例文件。

---

## 三、Top 5 优先改进建议（按 P0 / P1 / P2 排序）

1. **[P0] 修补 `check_precommit.py` 漏检查询类草稿 Runbook 未脱敏正文的绕过缺口**
   - **问题**：`plw-plan-work/prod-kb-fix/scripts/ingest_email.py#L674-L679` 在 `--kind query`（及 `--kind auto` 默认分支）下将原始邮件全文写入 `## Symptom / Business query`，而 `plw-plan-work/prod-kb-fix/scripts/check_precommit.py#L17-L29` 仅检查 `## Original email excerpt`（仅限 FF），实测未脱敏的业务查询草稿 `RB-NNNN.md` 可直接绕过预提交守卫进入 Git 历史。
   - **动作**：在 `check_precommit.py` 中覆盖 `## Symptom / Business query` 段落（并考虑让 `ingest_email.py` 默认开启 `--redact-excerpt`、改用 `--include-raw-excerpt` 显式放行虚构样例），同时把 `.github/` 与 `docs/` 纳入 `check_dlp.py` 扫描。

2. **[P1] 消除 `1280×800` 首页右下角底边裁切、侧栏全员 `ⓘ` 图标污染与宽命令表格溢出**
   - **问题**：无头 Chrome `1280×800` 实测显示首页右侧 `.portal-ev` 因新增双行副注将底部 `查看证据链 →` / `See the evidence list →` 挤出 `800px` 首屏底边；front matter 中的 `status` 触发 Material 内置 `<span class="md-status">` 在详情页左侧栏每条链接旁渲染无意义的 `ⓘ` 图标；`plw-plan-work/prod-kb-fix/wiki/assets/stylesheets/extra.css#L360` 的 `td code { white-space: nowrap; }` 导致 `SOP-0001` 操作表右侧列在 `1280px` 下被横向截断。
   - **动作**：微调 `.portal-side` / `.portal-ev` 间距省出 `~20px` 使 `1280×800` 与 `900×800` 完整收口；在 `mkdocs_hooks.py` 或 `extra.css` 中屏蔽 `.md-nav .md-status`；放开非首列 `td code` 的自动折行。

3. **[P1] 解耦 2 项单测对未追踪 `site/` 的硬依赖，并新增已确认页残留 `TODO (human)` 门禁**
   - **问题**：`plw-plan-work/prod-kb-fix/scripts/dev/test_build_gate.py#L50-L51` 与 `plw-plan-work/prod-kb-fix/scripts/dev/test_portal_ui.py#L62-L73` 直接读取 `.gitignore` 忽略的 `REPO_ROOT / "site"`，导致干净克隆在运行 `build.sh` 前执行 `unittest` 或触发 `pre-commit` 钩子直接报错；同时已发布标杆页 `plw-plan-work/prod-kb-fix/wiki/07-maintenance/runbooks/RB-0004.md#L105` 仍残留 `TODO (human):` 未被构建门禁捕获。
   - **动作**：让上述两项测试在 `site/` 不存在时自动在临时目录构建（或共享夹具构建），将 `test_escaping.py` 纳入 `unittest discover`；补完 `RB-0004.md` 的 `## Prevention`，并在 `validate_frontmatter.py` / `verify_build_output.py` 阻断含 `TODO (human)` 的已确认页面。

4. **[P1] 统一首页/项目页与 MI 的风险计数及 RAG 色标展示，修正详情页“AI 辅助起草”过度归因**
   - **问题**：`plw-plan-work/prod-kb-fix/scripts/build_portal.py#L273-L289` 漏计黄灯任务（`beacon-ops` 显示 3 项风险，而 MI/周报为 5 项），且成果柜列表不显示 `rag_status` 使管理层跳到 `#project-level` 后找不出黄灯项；`plw-plan-work/prod-kb-fix/scripts/mkdocs_hooks.py#L227` 因非邮件页未填 `source_format: manual`，把 29 篇无 `uses` 的人工页面（含全部 SOP/Flow/Skill/Prompt）均标成“AI 辅助起草”。
   - **动作**：在 `_compute_project_risks` 纳入黄灯任务并在项目成果柜条目旁渲染 `red`/`amber` RAG 胶囊；将溯源条改为仅在有邮件 `source_format` 或非空 `uses` 时标“AI 辅助起草”，其余标“人工审核确认”。

5. **[P2] 修正 `.github/prompts/` 中 `promote_entry.py RB-NNNN` 矛盾指引，完善多项目/双语工具细节**
   - **问题**：`plw-plan-work/prod-kb-fix/.github/prompts/new-query-case.prompt.md#L18` 与 `plw-plan-work/prod-kb-fix/.github/prompts/close-runbook.prompt.md#L21` 指引对 `RB-NNNN` 执行不支持 `runbook` 类型的 `promote_entry.py`；`promote_entry.py` 缺 `milestone`/`task` 支持与 `sync_nav` 自动同步；`weekly_report.py` 仅出中文周报且混放于单目录；`README*.md` 第 24 行对证据表④列序描述略有偏差。
   - **动作**：修正上述两份 Prompt 文案，扩展 `promote_entry.py` 类型支持与自动 `sync_nav`，支持双语/分项目周报与侧栏长列表 `nav_limit` 上限，并对齐 `README` 列序说明及 `requirements.lock` 哈希校验。