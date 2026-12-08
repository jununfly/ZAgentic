---
doc-kind: agreement
authority: primary
authority-id: agreement.develop-guides.human-agent-collaboration
model-elements: [entity.agreement]
---

# Human–Agent collaboration（协作约定）

> **落位**：`docs/agreements/develop-guides/entry-human-agent-collaboration.md`。
> 本 topic 回答：Human 与 Agent 如何分工、交接、验收。

## 1. 分工

工作按风险与创造性分三类，不混用模式：

| 类别 | 工作 | 主导方 |
| --- | --- | --- |
| Agent 主导 | 标准化代码生成、单元测试编写、API 文档生成等规则明确的重复任务 | Agent |
| 人机协作 | 技术方案设计、复杂逻辑实现、代码审查 | Agent 起草 → Human 裁决 |
| Human 主导 | 需求分析、架构设计、质量决策、最终签核 | Human |

**原则**：人类主导，AI 辅助。三类不可倒置——高风险、高创造性的工作不交给 Agent 独立决定。

**判断与实现的分工边界**（来自 openai/codex）：问题理解、方案选择、优先级排序由 Human 保留；实现可由 Agent 承担——实现相对便宜，判断才稀缺。外部输入（issue、日志、根因分析）先由 Human 判断价值与优先级，再决定是否进入实现；「有人提了需求」不等于「应该写代码」。

## 2. 交接：工作单元七段

每次交给 Agent 的工作必须是完整的工作单元（不可缺段）：

1. **Context / Background** — 现状、限制、前置依赖（只写不可推断的事实）；
2. **Goals** — 要解决什么、达成什么指标（可验证）；
3. **Non-goals** — 明确不做什么（遏制过度发挥的关键刹车片）；
4. **Scope / Impacted Files** — 允许创建/修改/删除的具体路径与接口契约；
5. **Implementation Steps** — 原子级 `- [ ]` 步骤，执行前 Human 可增删或调序；
6. **Risks & Edge Cases** — 破坏性变更、并发问题、兼容性隐患、边界条件；
7. **Verification / Test Plan** — 明确命令与预期结果，或人工必须验证的具体交互。

缺任一段即不完整，不进入执行。Non-goals 与 Verification 最不可省。

**Implementation Steps 的原子性判据**（来自 superpowers `self-verifying-step`）：

- 每项自带完整测试周期，可被新 reviewer 独立把关；
- 每项写明验证步骤（命令 + 预期结果）；
- **路径粒度按载体寿命决定**：短寿命执行计划可写精确路径，长期发布到 tracker 的
  tracker-ticket 不写具体路径（会 stale）；
- 不支持"实现完整功能"这类无法独立验证的条目。

> 概念对齐：`self-verifying-step`（执行期）/ `tracker-ticket`（对外协作期）/ `run-ticket`
> （run 内编排期）是同一份工作在三个阶段的形态，不是同义词——详见 ZJ-CONTEXT 各定义。

**文档同步判据**（来自 mattpocock/skills）：一次行为变更若没有同步对应的说明页与入口索引，
视为未完成。验收时核对：文档页的四段（What it does / When to reach for it /
Common questions / It's working if）与路由入口是否仍准确。索引失效比索引缺失更危险。

## 3. 阶段闸门

- **写前**：Human 确认工作单元与 Agent 草案；未确认不写。
- **写前审批要可逐行反馈**：计划审批提供"批准 / 请求修改 / 行内评论"三种回路；请求修改回到规划态，评论随批准一并传递。
- **写中**：增量验证，不大批量生成后才检查方向。
- **写后**：Human 验收——对照 Verification 段逐条核对，不以"看起来对"为准。
  结果不是代码本身，而是**证据链**：plan、失败的测试、通过的测试、审查发现、最终验证
  （来自 ECC README）。缺任一环不算完成。
- **失败回滚**：连续三次修同一问题未果 → 回滚到稳定提交，换思路重来。
- **合并前**：核对 required check 聚合 job 的结果为 `success`（而非仅「已运行/被跳过」）；闸门清单变更与分支保护配置同步更新。
- **Agent 建 PR 前**：把拟提交的标题与完整正文展示给 Human，取得明确确认；确认不替代测试、敏感信息检查或 CI。
- **收尾回写与披露**：任务结束前按变化回写项目事实、决策与近期任务记录，并在输出中列明已更新 / 无变更及原因；跳过回写须有明确条件，不能静默省略。

## 4. 决策记录

需要 Human 裁决的事项（分级、改进提议、Role 变更、判据修订）须记录：

- 判断人、时间、当时依据（Human 判断也是"某时间点的判断"，不是绝对真理）；
- 修正对象标注（是改 Agent 的输入、规则，还是改 Human 自己的先前判断）；
- 后续若被证明有误，回溯只改判据、不追责。

**决策记录的生命周期与归属**：

- 四态流转：`proposed / implemented / rejected / archived`；落地后改写为现在时并移入 `implemented`，失去当前价值才进 `archived`；
- 每条标明 Owner（拥有当前行为的代码、契约或文档）；记录只保留问题、决策、替代方案、后果与验证，不反向成为运行时事实源；
- 删除旧能力的决定须写「旧能力不存在」与「重新引入条件」，防止只加替代物而不撤旧表面。

重大取舍另附方案对比（每个候选的优点与缺点）、决策者与影响范围；理由只写一次，不复制到多处事实 Owner。

### 规范条目的决策结构

约定条目本身也是决策记录，按四段写：

| 段 | 内容 |
| --- | --- |
| 定义 | 规则是什么、适用边界 |
| 优点 | 采纳它能解决什么真实问题 |
| 缺点 | 代价、误报、理解成本、被否方案 |
| 结论 | 硬性要求 + 例外条件；没有例外就写「无」 |

- 只写「可明确执行」的硬性规则；无法由人或工具判定的建议不进约定。
- 示例代码不具规范性：示例展示一种写法，不作为强制格式。
- 例外/抑制必须可搜索、带理由、可复评（见 Agent 约束 §1.2）。

- **信任边界显式化**（来自 ECC）：外部工具引入前审查 release source 与 registry integrity；
  Codex hooks 等需要显式 trust decision 的机制不得静默批准；生成知识只在 human-inspected、
  受版本控制的范围内分享，经 Human review 后才晋升为受治理文档。
- **生成环境披露**：PR / tracker-ticket 须记录 model+version、harness+version、已装插件清单、
  以及"批准该 diff 的 Human 伙伴"——来自 superpowers 的 PR 模板强制字段。
  目的是让贡献可按产生它的环境被复核，不隐藏 agent 来源。

## 5. 上下文与注意力管理

- 任务之间清理上下文；用 subagent 隔离需要不同视角的阶段（如实现 vs 审查）。
- 上下文是稀缺预算，不是知识容器——常驻手册极小，细节按需加载。
- **记忆分层与晋升门槛**：常驻索引由主题文件生成且只读；新观察先进 inbox，按明确门槛晋升为主题；旧记忆附失效提示，引用前重新核对当前状态。
- 约束的具体化优于笼统：不说"遵循规范"，说"用 X 工具、按 Y 错误码规则"。

## 迭代声明

本 topic 是**循环 3 的改进对象**。蒸馏出的协作实践经 Human 批准后回写；改动须同步检查 A1 共识与 A2 筛选标准。
