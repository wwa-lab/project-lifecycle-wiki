# 复盘：用 Paseo + Antigravity 做 project-lifecycle-wiki 首页与质量提升

- 对象：homepage v0.2.1 实现 + Carbon 评分循环 + 周报按项目迁移
- 时间：2026-11-29 下午至 2026-11-30 07:49（Asia/Shanghai）
- 读者：Leo Zhang
- 性质：里程碑后复盘草稿。本文只沉淀建议，**尚未改**团队规则、`AGENTS.md` 或 skill。
- 写法：先结论；事实与解释分开；每条关键事实在附录标出处。不编造未核到的细节。

---

## 1. 一句话结论

Paseo 在 Mac 上调度 Antigravity，把「已确认的任务清单」做成可发布产品，比让 Grok 团队 bot 隔空等批准要快得多；真正拖时间的不是模型能力，而是 **Mac 离线/命令批准、Antigravity 个人额度共用、以及复评循环没有可叫醒的自动续跑**。89 分已经够用，死盯 90 分不值得作为默认门槛。

---

## 2. 数据（只写有证据的）

### 时间线（Asia/Shanghai）

| 时间 | 事件 |
|---|---|
| 11-29 18:26 | 产品定义到 v1.1 |
| 18:31–约 20:37 | BA 等 Mac 上 Antigravity 命令批准；Architect 按安排在等 BA，约 2 小时没动 |
| 约 20:37 | PO 改为并行，并设「10 分钟拿不到批准就直接写」 |
| 20:39 | Leo 选定继续走 Antigravity，PO 撤回「直接写」；但 BA v1.1、方案 v0.2 已按后备办法直接写完，PO 决定不返工 |
| 20:46–20:48 | BA 误用 Antigravity 稿覆盖已审规则（冲掉 PO 裁定），约 2 分钟内恢复 |
| 此后两轮 | Architect 用 Neon 在 Mac 上改出方案/原型 v0.2.1（PO 曾因证据口径退回 v0.2 一次） |
| 21:22 | Leo 确认原型 v0.2.1 和 6 条口径，授权本地实现，不授权 push/发布 |
| 21:45–21:55 | SM 拆出 H-01–H-11；PO 裁定 Q-B/D/H/I（含避免负天数的回填规则） |
| 21:51、21:57 | **Worker-Bot** 提交 H-01、H-02 |
| 21:59 | Leo 为省 Grok 额度，改由 Paseo 实现；PO 叫停 SM/Worker |
| 22:02:50–22:38:59 | Paseo 会话 `47fed6f`（Neon、full-access）提交 H-03–H-11，共 11 个 commit；会话约 **36 分钟** |
| 22:53–23:05 | PO 验收：**14 条正式 P0 AC 全部通过**，3 条低级别观察不阻塞 |
| 23:02:10 | 首页版发布（`gh-pages` 自 `3d4d173`） |
| 23:08–23:47 | Carbon 基线评审（`68633b4`，**plan 模式**），总分 **69**；报告 23:48 落盘 |
| 23:31–23:39 | Neon 写出双语 README；23:51 修正示例路径后合入 |
| 23:55–00:29 | Neon 修 r1（`fc1b1a7`），结束时提示个人额度用尽，约 1 小时 29 分后重置（约 01:58） |
| 00:29–00:38 | 改用 Codex `gpt-6.2-astra` 续跑 r1 剩余修复（提示词写明前一 Antigravity 会话额度用尽） |
| 00:41 | Carbon r1 评审会话 `fe19e9e` 几乎立刻再次撞上同一「Individual quota」，约 1 小时 14 分后重置（约 01:56） |
| 02:05 前后 | 预定自动续跑；Leo-bot 事后说这次没把自己叫醒（本复盘未能在 automations 目录找到例行任务原文） |
| 06:12–06:26 | Carbon r1 重评（`3bb43b6`），**85 分** |
| 06:27–06:52 | Neon 修 r2；06:54–07:10 Carbon r2 复评，**89 分** |
| 07:11–07:20 | Neon 已开始 r3，07:23 发布前停住；半成品在本地 `fix/carbon-90-r3-wip` |
| 07:23:29 | 按 Leo 决定发布 89 分这一版（`36fcbf1`） |
| 07:31–07:48 | 周报迁到 `wiki/projects/<id>/reports/`，并加旧址跳转；07:49:23 再发布 |

### 分数（十分制）

| 维度 | r0 / 69 | r1 / 85 | r2 / 89 |
|---|:-:|:-:|:-:|
| 管理层可读性 | 8 | 9 | 9 |
| 信息架构 | 6 | 8 | 9 |
| 视觉设计 | 8 | 8 | 8 |
| 人+agent 协作 | 7 | 9 | 9 |
| ROI 证据 | 7 | 8 | 9 |
| 新人上手 | 6 | 9 | 9 |
| 维护成本 | 6 | 8 | 9 |
| 可扩展性 | 6 | 8 | 9 |
| 工程质量 | 8 | 9 | 9 |
| 安全合规 | 7 | 9 | 9 |

r0 的 P0：公开 MI 泄露草稿计数、`verify_build_output`/`site_url` 未进发布门禁、场景/资产页是空壳。r1 的 P0：证据页第④表 3 列表头对 5 列数据、`raw/` 忽略与强校验冲突。r2 的 P0：预提交检查漏掉查询类草稿 Runbook 的未脱敏正文。

### 工作量与返工

- 首页实现：13 个 commit。其中 Worker 2 个（21:51–21:57），Paseo/Neon 11 个（22:11–22:37）。从 Worker 第一笔到 H-11 收尾约 47 分钟；Paseo 会话本身约 36 分钟。验收时 59 项测试通过。
- 质量循环：r1 在 `00:07–00:38` 提交一批；r2 在 `06:36–06:51`；测试数 r1 报告 84 项、r2 报告 95 项。
- 明确打回/退回：**1 次**（PO 退回方案 v0.2 的证据口径，复用误计 flow、发布数未按三块拆）。另有 BA 覆盖已审文件后自行恢复，不算正式打回。
- SM 阶段的 Q-B/D/H/I 是开工前裁定，不是对已交付代码的打回。
- 实现本身 PO 未打回（14/14 P0）。
- README 示例路径错误在合并前被发现并修正（`ca138c7`）。

---

## 3. 做得好的

1. **先把产品口径钉死，再让模型写代码。** Leo 21:22 确认原型和 6 条口径后，SM 拆成 H-01–H-11，PO 把草稿零泄露、项目归属、回填和负天数问题写成书面裁定。Paseo 会话按已签字的任务表直接开工，36 分钟做完后 14 条 P0 一次通过。
2. **不可逆操作始终先问。** 本地分支、PO 验收、push/发布、停 r3 改发 89 分版、周报迁移加跳转，都是 Leo 点头后才做。发布后英文/中文/证据页/sitemap、以及新旧周报地址都做了线上核对。
3. **Neon 写、Carbon 评，分工有效。** 69→85→89，每轮 P0 都对得上上一轮报告，并且补进了构建门禁（表格列数、DLP、`verify_build_output` 绑定发布脚本）。
4. **发现冲突能停下来问，而不是硬做。** 最典型的是回填 `received` 会得到负天数，SM 报给 PO，裁定「只补 uses + 校验器拒绝晚于发布的收到日期」。已确认的产品决定（首页结构、七阶段、FF 名称、证据口径）在修复循环里没有被擅自改掉；周报目录这类产品/结构变动单独拿出来问。
5. **额度不够时，把重活从 Grok bot 挪到 Paseo 是对的。** 同一套任务，Worker 隔空调 `agy` 还要过 Grok 配额和会话编排；Paseo 在 Mac 上 full-access 跑 Neon，路径更短。

---

## 4. 问题与根因

### 事实

1. BA 自 18:31 等待在 BA-bot 对话里批准 Mac 命令；期间 Mac 离线过。Architect 被要求先等 BA 规则，所以也没动。Leo 来问进度时，定义已到 v1.1 约两小时，规则和原型还是旧版。
2. 「尽量把重活交给 Antigravity」和「Mac 必须在线并在对应 bot 对话里点批准」叠在一起，把文档工作也绑到了本机批准链上。实现方式一天里改了多次（先文档直写、再全部交 Antigravity、再 10 分钟后备直写、再撤回后备、再改由 Paseo 实现）。
3. BA 在 PO 已复核 v1.1 并写上裁定后，仍用 Antigravity 稿覆盖同一文件，冲掉裁定，随后恢复。
4. Carbon 基线评审开在 **plan 模式**。日志显示 plan 模式禁止先写文件，模型改为把完整评分报告写在最终回复里，再另存到计划目录。
5. Antigravity 的「Individual quota」是 **Neon 和 Carbon 共用的**：Neon 修 r1 在 00:29 用尽，Carbon 复评在 00:41 再次撞上，重置都在约 01:56–01:58。之后到 06:12 才真正重评，中间空了约 4 小时。
6. 续跑 r1 时改用了 Codex `gpt-6.2-astra`。原因写在提示词标题和正文里：上一场 Antigravity 会话额度用尽。不是模型偏好变更。
7. 质量循环原定最多 3 轮、目标 90 分。发到 89 时 Leo 判断 90 太苛刻。r3 已改出本地半成品，未进入发布。
8. `~/wwa-lab/leo-bot-backup/STATUS.md` 仍停在 11-29 22:20（Paseo 实现还在跑），备份状态没有跟着发布更新。
9. PO 验收报告把 13 个 commit 都写成「作者 Leo、时间 22:0x–22:37」。git 记录是：H-01/H-02 作者为 `Worker-Bot`，时间为 21:51 和 21:57。

### 解释（不是事实本身）

- 两小时停滞的主因是 **批准链 × 串行排期 × Mac 离线**，不是 BA/Architect 不会做。产品定义已经够 Architect 先改原型。
- 把「省 Grok 额度」理解成「连规则和方案也必须经 Antigravity」，会引入新的等待，还可能在交叉消息里覆盖已审文件。轻量文档由岗位直写，重活再交 Paseo，更稳。
- 评审用 plan 模式的本意是只读，但 Paseo 的 plan 模式会阻挡写报告文件，看起来像「卡住」，实际是模式与「请把 scorecard 写到某路径」冲突。只读评审更适合：full-access 或 Auto，加上极严的只读提示，产物只准写到 `/tmp` 或会话回复。
- 额度重置后仍空 4 小时，说明「定一个 02:05 续跑」如果不能叫醒编排 bot，就等于没有续跑。用长 sleep 轮询同样不可靠（Leo-bot 事后也提到执行器曾被长等待打断；相关子代理会话本次检索不到，不把次数当已核事实）。
- 69→85 是补内容和门禁，85→89 是修具体缺陷，再往上多是视觉边距、图标、测试环境假设。把 90 当硬门槛，会让 Carbon 每轮发明新的 P1/P2，收益递减。

---

## 5. 可沉淀项（建议文案，先不入库）

### A. 新 skill：`paseo-antigravity-dispatch`（调度手册）

建议写成可执行手册，至少包含：

- CLI：`/Applications/Paseo.app/Contents/Resources/bin/paseo`（不在 PATH）。常用：`run --no-wait --json --title --provider antigravity --model <m> --cwd <dir> "<prompt>"`，以及 `ls` / `inspect` / `logs` / `send` / `wait` / `stop`。
- 模型：实现、改仓库、写长文档默认 `gemini-pro-orchestrator-neon`（thinking auto，模式 full-access）。独立评分/审查用 `gemini-4-carbon`（thinking high）。
- 模式：实现用 full-access。只读评审不要用会拦写文件的 plan 模式去「请把报告写到某路径」；应在提示词里写死「仓库零写入，构建输出到 `/tmp/...`，完整报告放最终回复」。
- 额度：Antigravity 个人额度 Neon 与 Carbon 共用。长修复结束后先看是否还够评审；不够就等重置，或在提示词中写明改用备用模型的原因。本次备用是 Codex `gpt-6.2-astra`，仅用于续完已开工的修复，不是默认评审模型。
- 轮询：单次等待不超过 5 分钟，禁止长时间 sleep。例行续跑必须能叫醒编排 bot，否则要在额度重置点改用会叫醒的提醒。
- 质量循环：最多 N 轮（本次 3）。停止条件建议为 **没有新的 P0，且总分 ≥85**。90 分只作拉伸目标。已确认的产品决定只列给 Leo，不在循环里改。不 push、不合并、不发布，除非 Leo 对该动作和对象明确同意。
- 工作区：在 worktree 里做（本次是 `~/wwa-lab/plw-plan-work/...`），提示词写清分支、对照文档、禁止事项和最终报告格式。

### B. 团队规则（需 Leo 确认后才改 v2.13）

建议新增一条，暂称 **R11 本机 agent 调度与批准**：

> 需要 Leo Mac 上的 Paseo/Antigravity 时：1）不把「等 BA 交规则」和「等本机批准」串成一条链；定义已足够时，方案/原型与规则并行。2）Mac 离线或 10 分钟内拿不到批准，计划目录里的轻量文档由岗位直接写，并注明写法；不要空等。3）已经 PO 复核通过的文件，不得用另一模型的草稿覆盖；新稿只作对照。4）独立评审与实现不要在同一份 Antigravity 个人额度刚用尽时无缝衔接。5）质量评分循环默认停在「无 P0 且 ≥85」，更高分数须 Leo 另定。

另建议补强已有规则：交接仍要叫醒（R5）；等待超过 10 分钟要去产出位置查看（R6）——对 Paseo 会话同样适用，查看手段是 `paseo ls/inspect/logs`，不是干等。

### C. `~/wwa-lab/AGENTS.md`（Paseo 备份入口）

建议补上，不删现有权限边界：

- Mac 必须保持唤醒，Paseo 会话才能跑；离线时只做 box 上能做的，并告诉 Leo。
- 上表的模型/模式/额度/短轮询约定。
- 这份备份「不能主动找 Leo，不能定时巡检，也不能给 Grok 里的 bot 发消息」仍然成立；因此不能依赖「设个例行任务就一定会续跑」，除非该例行任务被验证能叫醒编排方。
- 主线状态写在 `leo-bot-backup/STATUS.md`，发布或停手后要更新，避免停在「还在跑」。

### D. 项目 `~/wwa-lab/prod-kb/AGENTS.md`

建议记入已验证的工程教训（代码里不少已经修了，规则要防止回潮）：

- 构建门禁必须检查全站表格表头列数与数据列数一致。
- 预提交/DLP 必须扫草稿正文，不只扫摘录或已发布页。
- 单测不得硬依赖未追踪的 `site/`。
- 干净克隆时，被 gitignore 的 `raw/` 缺失不能直接让构建失败（可用 `--require-raw` 在收件机上加强）。
- 溯源徽章不得把无入库来源的手写 SOP 标成「AI 起草」。
- 周报路径是 `wiki/projects/<id>/reports/`；改公共 URL 必须带旧址跳转。

### E. `rejection-log.md` 检查项（打回即标准）

建议追加（出处见附录）：

| 建议标准 | 依据 |
|---|---|
| 本机批准未到时，不让下游角色空等已够用的产品定义 | PO 18:31–20:37 串行等待 |
| 不得覆盖已有 PO 裁定的文件；新模型稿只放对照路径 | BA 20:46 覆盖事件 |
| 只读评审的产物路径必须是 `/tmp` 或会话正文，避免 plan 模式写文件冲突 | Carbon r0 会话 `68633b4` |
| 验收报告的作者、时间和提交数以 `git log` 为准，不凭印象 | 验收报告把 Worker 的 H-01/H-02 写成 Leo、22:0x |
| 修复后立刻复评前，先确认 Antigravity 个人额度还够 | 00:29 与 00:41 连续额度耗尽 |

---

## 6. 待 Leo 拍板

这些涉及流程或权限，按团队规则 4，必须你点头才改正式文件：

1. 是否把质量循环的默认停止条件定为「无 P0 且 ≥85」，90 分只作拉伸目标？
2. 是否采纳 R11（本机调度、并行、10 分钟文档后备、禁止覆盖已审文件、额度衔接）写入 `~/leo-team-rules` 下一版？
3. 是否授权新增 skill `paseo-antigravity-dispatch`，并按上面的要点更新 `~/wwa-lab/AGENTS.md` 和项目 `AGENTS.md`、`rejection-log.md`？（本次只出草稿，未改这些文件。）
4. 额度用尽时，是否允许在提示词写明原因后用 Codex 等备用模型续完已开工修复，但评审仍优先等 Carbon？
5. 本地分支 `fix/carbon-90-r3-wip`（草稿防泄露、默认脱敏、隐藏侧栏 ⓘ、压缩首屏间距）还要不要做完再评、再考虑发布？
6. `~/wwa-lab/leo-bot-backup/STATUS.md` 要不要更新到「89 分版与周报迁移已于 11-30 07:49 发布」？

---

## 附录 A. 出处

### 计划目录与评分

- 产品定义 v1.1 及 Leo 21:22 确认：`/workspace/prod-kb-plan/homepage-product-def.md` 末节。
- 实现方式：`/workspace/prod-kb-plan/implementation-method.md`。
- PO 验收：`/workspace/prod-kb-plan/acceptance-homepage-impl-v0.2.1.md`（22:53–23:05；14 P0 通过；但「作者 Leo、22:0x 起」与 git 不符，见下）。
- 评分：`scorecard-carbon.md`（69，落盘 23:48:19）、`scorecard-carbon-r1.md`（85，`fix/carbon-90@5239d25`，落盘 06:27:03）、`scorecard-carbon-r2.md`（89，`@36fcbf1`，落盘 07:11:10）。
- 续跑 r1 提示词（写明前一 Antigravity 会话额度用尽）：Mac `~/wwa-lab/prod-kb-plan/agy-prompt-carbon-r1-continue.md`，mtime 00:29。
- 只读复评提示词：`agy-prompt-carbon-review-r1.md`。

### git（`~/wwa-lab/prod-kb`，只读）

- H-01 `c1d9f56` 21:51:16 作者 Worker-Bot；H-02 `54efe9c` 21:57:14 作者 Worker-Bot；H-03 起至 H-11 `3d4d173` 22:11:59–22:37:59 作者 Leo。共 13 个 commit，基线 `c9b0f86`。
- 发布：`e437fb0` 23:02:10 自 `3d4d173`；`409ff4c` 07:23:29 自 `36fcbf1`；`0e13297` 07:49:23 自 `f1168ea`。
- README：`7fb71cd` 23:39:29，路径修正 `ca138c7` 23:51:23。
- r3 半成品：`fix/carbon-90-r3-wip` 上 `1eaffc9` 07:20:05、`2d12109` 07:21:02。
- 周报：`305be5e` 07:39:03，跳转 `f1168ea` 07:48:49。

### Paseo（`paseo` 0.18.1，`ls`/`inspect`/`logs`，只读）

时间戳原为 UTC，下表已换算为 Asia/Shanghai。

| 短 ID | 标题 | 模型 | 模式 | 创建–更新（+8） |
|---|---|---|---|---|
| 47fed6f | prod-kb homepage H-01 to H-11 | Neon | full-access | 22:02:50–22:38:59 |
| 68633b4 | plw product scorecard (Carbon) | Carbon | plan | 23:08:29–23:47:24 |
| d6a9d3b | plw README bilingual | Neon | full-access | 23:31:42–23:39:41 |
| fc1b1a7 | prod-kb carbon-90 fix r1 | Neon | full-access | 23:55:15–00:29:18 |
| 40328dc | prod-kb carbon-90 fix r1 continue | Codex gpt-6.2-astra | full-access | 00:29:46–06:18:44（提交集中在 00:30–00:38） |
| fe19e9e | plw carbon-90 review r1 | Carbon | plan | 00:41:57–00:41:58 |
| 3bb43b6 | plw carbon-90 review r1b | Carbon | plan | 06:12:17–06:26:04 |
| a128190 | prod-kb carbon-90 fix r2 | Neon | full-access | 06:27:43–06:52:53 |
| 146f0f4 | plw carbon-90 review r2 | Carbon | plan | 06:54:49–07:10:46 |
| c8883ca | prod-kb carbon-90 fix r3 | Neon | full-access | 07:11:31–07:20:20（后为 idle） |
| 85acdf1 | prod-kb reports per project | Neon | full-access | 07:31:04–07:39:22 |

额度原文（`paseo logs`）：`fc1b1a7` 末尾「Individual quota reached… Resets in 1h28m58s」；`fe19e9e`「…Resets in 1h14m23s」。`68633b4` 日志多次提到 plan 模式禁止在批准前写目标路径，改为在最终回复中交付完整报告。

### 团队会话（SearchTranscripts / ReadTranscript）

- PO-bot `6e07f7fe-…` 约 pos 333–334、337–355、360–380：两小时停滞与改并行、Leo 选 Antigravity、不返工已直写稿、证据口径退回、21:22 确认、21:59 改 Paseo 并叫停、PO 验收 14 P0。
- BA-bot `b121a921-…` 约 pos 56–67：等批准、直写 v1.1、误覆盖与恢复。Antigravity 对照稿在 `/workspace/ba-homepage-v1.1/agy-draft-reference-only.md`。
- Architect-bot `39f31b4d-…` 约 pos 90–99：Mac 离线直写 v0.2；v0.2.1 由 Neon 两轮完成。
- SM-bot `93e5bc69-…`、Worker-bot `d801416b-…`：任务拆解、Q 裁定、Worker 接手后被 21:59 STOP。本次未见 Worker 对 STOP 的状态回复；仓库状态以 git 为准。

Leo-bot 本会话的历史正文，本次用 SearchTranscripts 读不到完整记录（子代理 `sand-subagent-564735f7-…`、`sand-subagent-80832146-…` 也不可读）。因此「02:05 例行任务未叫醒」「执行器被长 sleep 打断」只引用 Leo-bot 后来向你转述的说法，不当作另有独立日志的已核次数。

### 规则与备份

- `~/leo-team-rules/v2.13/team-rules.md` 规则 4（里程碑后复盘；改范围/权限/流程须 Leo 确认）、规则 5–6、R5/R6。
- `~/wwa-lab/AGENTS.md`（114 行）已有 Paseo CLI、Neon 默认模型和不可逆操作边界。
- `~/wwa-lab/leo-bot-backup/STATUS.md` 更新至 11-29 约 22:20，记录会话 `47fed6f` 于 22:02 启动、至 22:19 仍在跑。
- `rejection-log.md` 尚无本次条目。

### 未能核到的

- 02:05 `carbon-90` 例行任务的配置原文（box 上 automations 目录为空）。
- 执行器被长等待打断的具体次数与会话日志。
- Carbon r0「执行器只批准了只读」的单独批准记录；能核到的是该会话模式为 plan，且日志因 plan 模式改走正文交付。
