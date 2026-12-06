# 筛选决策记录：obra/superpowers（第一轮）

## 候选信息

- 仓库：https://github.com/obra/superpowers
- 固定版本（G1）：`22f0b463e7a5e579904dd6211a520321035526f7`（2026-11-03，Release v7.0.2）
- 评估日期：2026-12-06
- 读取方式：GitHub API（gh api），一级路径均为该 commit 下的一手文件

## 维度判定

| 维度 | 判定 | 判定来源 | 输入来源 | 证据（文件/commit/章节） |
| --- | --- | --- | --- | --- |
| D1 判断成本治理 | 强 | x | x | `AGENTS.md` §If You Are an AI Agent：6 条强制动作（读完整 PR 模板/查重复 PR/验证真问题/确认归属/披露 model+harness/**向 Human 展示完整 diff 并获显式批准**）；`.github/PULL_REQUEST_TEMPLATE.md` 强制字段 "Human partner who reviewed this diff" |
| D2 早期质量约束 | 强 | x | x | `README.md` §The Basic Workflow 七步强制流程（brainstorming → worktree → plans → TDD → review → finish）；§Contributing 要求按 `skills/writing-skills/SKILL.md` 写 skill；`RELEASE-NOTES.md` 版本沿革 |
| D3 客观度量 | 弱 | x | x | `tests/` 下 12+ harness 测试目录（claude-code/codex/hooks/diagnosing-superpowers 等）；`evals/` 在 .pre-commit-config.yaml 中以 ruff/ty 检查（内容 404，未取到一手实验数据）——机制有、数值无 |
| D4 机械约束 | 强 | x | x（存在性由 y-pure 提供） | `.pre-commit-config.yaml` 3 个 local hooks（evals ruff check/format/ty check）；`hooks/hooks.json`、`hooks/hooks-cursor.json`、`hooks/session-start`、`hooks/run-hook.cmd`；Muse 用 SessionStart hook 注入 bootstrap（README §Muse） |
| D5 上下文纪律 | 强 | x | x（尺寸由 y-pure 提供） | `AGENTS.md` 开篇 "Stop. Read this section before doing anything."——极简、高信号、入口式；README §How it works "skills trigger automatically, you don't need to do anything special"；README §Skills Library 分层（Testing/Debugging/Collaboration/Meta）按需加载 |
| D6 Human-Role 明确 | 强 | x | x | `AGENTS.md` "Your job is to protect your human partner"——明确 Human 是受保护的责任主体；6 条强制动作均指向 Human 确认；PR 模板要求披露 model/harness/plugins 与 "Human partner who reviewed this diff"；README §Philosophy "Evidence over claims" |

## 致命缺陷

- 无。审查关口有（PR 模板 + Human 批准 diff）、Human 角色明确（AGENTS.md）、版本已固定、证据有一手锚点。

## 闸门结果

| 闸门 | 通过 | 依据 |
| --- | --- | --- |
| G1 版本固定 | ✅ | commit SHA 22f0b46… 已固定（2026-11-03） |
| G2 证据非空 | ✅ | 六维度均附 ≥1 一手路径 |
| G3 致命缺陷为零 | ✅ 机械半 ✅ 语义半 | 机械：G1/G2 通过；语义：D1/D6 无致命缺陷 |
| G4 人确认候选 | ✅ | zj 2026-12-06 "123：三个都确认" |
| G5 分级达标 | ✅ | 分级 A（见下） |

## 分级

- **分级：A（直接蒸馏）**。理由：六维度全有正向证据；D1/D4/D6 三个强证据（≥2）；无致命缺陷；五闸门全过。
- D3 为弱证据（机制有、实验数值无），按 A 级"全量蒸馏"处理时标注"度量口径待补数值"——不因单项弱证据降到 B。

## 蒸馏内容

### 最佳实践条目（Agent part）

1. **强制工作流而非建议**：README §The Basic Workflow 的七个 skill 是 mandatory workflows, not suggestions；
   每个 skill 有明确触发时机（" Activates before/after/when …"）——可直接映射到 develop-guides 的
   Agent part：把"什么时候必须做什么"写成触发条件，而非泛泛原则。
2. **工作单元即计划**：writing-plans skill "breaks work into bite-sized tasks (2-5 minutes each).
   Every task has exact file paths, complete code, verification steps"——与 A1 工作单元七段的
   Steps + Verification 段直接对应；可补强 A3 collaboration topic 的"原子步骤"判据。
3. **子代理两阶段审查**：subagent-driven-development "review after each task (spec compliance,
   then code quality)"——两阶段审查（规格符合 → 代码质量）比单阶段更细，可蒸馏为协作 part 的
   "实现-审查"循环参考。
4. **诊断失败模式**：diagnosing-superpowers skill "reads the session transcript, reports what happened
   with line-level evidence"——对应 A1 原理 3"不靠体感"与 A2 运行总结；可蒸馏为
   "当流程本身出问题时的取证方法"。
5. **机械约束**：`.pre-commit-config.yaml` + `hooks/session-start`——与 A1 原理 4 一致；
   可补强 A3 agent-conventions topic 的 hook 实例。

### Human-Role-PlayBook 条目（系统维护者）

1. **保护 Human 伙伴**：AGENTS.md "Your job is to protect your human partner from that outcome"
   ——Role 的核心职责定义：Agent 不是取悦者，是防止 Human 声誉受损的守门员。
2. **提交前六查**：读完整 PR 模板 / 查重（开+关）/ 验证真问题 / 确认归属 / 披露环境 / **展示完整 diff 并获显式批准**
   ——可直接作为系统维护者 PlayBook 的"签核"段检查表（与 A3 human-roles §4 对位）。
3. **拒绝伪贡献**：PR 模板 "does not accept agent-written PRs that fix issues filed by someone else"
   ——对应 A1 原理 6"人的判断责任"；可蒸馏为"何时不该动手"的判据。
4. **披露生成环境**：PR 模板强制字段 model+version / harness+version / all plugins / human partner
   ——可蒸馏为决策记录模板的"判断人/时间/依据"之外的"生成环境"字段建议（须经 Human 批准才进模板）。

### Role 增删改建议

- **无**。初版只「系统维护者」足够；superpowers 的"Human partner"与本 Role 同构，不新增 Role。

### 对共识/筛选标准的回改建议（循环 3 候选）

1. A1 §2.2 工作单元七段的 Steps 判据可补"自带测试周期 + 验证步骤 + 按载体寿命决定路径粒度"——
   来自 superpowers `self-verifying-step` 与 zj-to-tickets 的对照；这是**建议**，须经 Human 批准才改 A1。
2. A2 §5.4 运行总结的"显式重算次数"之外可加"流程诊断取证"——来自 diagnosing-superpowers；
   **建议**，须 Human 批准。

## 运行总结

- 判定项总数 6 / y 判定 3（G1/G2 算术、配置存在性、尺寸）/ x 判定 6 / x 兜底 3；
- 冲突项（x ≠ y）：无；
- Human 修正项：待复核后回填；
- y-dep 输入来源汇总：3/3 来自 x（G2/G5/尺寸判定依赖 x 的"正向维度/证据"输入）；
- 显式重算次数：0（本轮证据一致，未触发）；
- 异常项：evals/ 目录 404（README 提及但 API 未取到内容，D3 判弱证据）；
- 本次消耗：约 6 次 API 调用 + 3 次 WebFetch（估算，非精确 token 计数）。

## 改进策略（基于本次总结）

| 触发信号 | 改进提议 | 是否提交 Human 批准 |
| --- | --- | --- |
| 无冲突、无修正 | 无 f(x,y) 改动提议 | 否 |
| D3 证据弱（evals 404） | 下轮采集时先确认 `evals/` 是否为子模块/独立仓库 | 否（执行细节） |

## Human 复核

- 复核人：待 zj
- 复核结果：待定
- 修正理由：待定
