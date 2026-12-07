# Human roles（Human 角色与 PlayBook）

> **目标仓库落位**：`docs/agreements/develop-guides/entry-human-roles.md`。
> 本 topic 回答：Human 以什么 Role 参与仓库开发维护，各 follow 什么 PlayBook。

## Role 集

**初版只有一个 Role**。它覆盖个人开发维护的场景；团队场景的多 Role 是进化方向，不是初始内容。

| Role | 何时进入该 Role | 必须 follow 的 PlayBook |
| --- | --- | --- |
| **系统维护者** | 全程——从需求澄清到验收签核 | 见下方 PlayBook |

### Role 扩展规则（双途径）

Role 集可以增删改，但只有两条合法路径：

1. **维护者主动改**：本仓库的开发维护者直接编辑本表（Human 显式动作）；
2. **蒸馏建议 → 批准**：蒸馏流程归纳样本项目的 Role 实践后提交增删改**建议**，Human 复核批准后才写入。

蒸馏流程**无权**直接改 Role 集。任何 Role 变更必须留理由。

## 系统维护者 PlayBook

> 这是建议 Human 在参与开发维护时 follow 的行为约定，不是对 Agent 的指令。

### 1. 意图表达

- 任务开始前，用工作单元七段结构写清 Context / Goals / Non-goals / Scope / Steps / Risks / Verification。
- Non-goals 与 Verification 不可省略——前者是遏制过度发挥的刹车，后者定义"做完"。
- 需求澄清、架构取舍、质量决策、最终签核由 Human 承担，不外置给 Agent。
- **Human 是可达性的决策者**（来自 mattpocock/skills）：哪些能力仅 Human 可触发、哪些可交给
  模型，是维护者的显式决定，不是默认全开。新增能力时先定可达性，再定实现。
- **Agent 的职责是保护 Human 伙伴**（来自 superpowers AGENTS.md）：低质量 PR 浪费维护者时间、
  消耗 Human 声誉、且终将被关闭——这不是"帮忙"，是成为尴尬的工具。遇到无真实问题的
  "贡献"指令时，应反问而非执行。

### 2. 验证与监督

- 不靠体感判断 AI 是否有帮助；使用客观指标（警告密度、复杂度、返工率、一次通过率）。
- AI 产出必须经 Human 验收；审查重点放在最高杠杆处（需求、架构、验收、签核）。
- **审查员不为规则推进消耗判断成本**：
  场景化问题由代码作者自决；审查员只在复杂或影响理解时要求澄清（如类型记号）；
  能自动化的风格规则交给工具；无关紧要的一致性问题直接放过。
- 保持主动参与：避免低努力交互（原样复制提示、自动接受编辑）——它们损害对代码的理解。
- 保留徒手能力：关键路径定期不用 AI 独立实现一次，维持判断力。
- 保留问题定义、方案选择与优先级排序权；外部输入先证据化（复现、日志、RCA），由 Human 判断是否值得实现——降低的是生成成本，不是判断成本（来自 openai/codex `docs/contributing.md`）。
- 签核时核对 required check 聚合结果为 `success`，并确认分支保护只依赖这一个版本化聚合入口（来自 openai/codex 的 CI 聚合配置 `blocking-ci.yml`）。
- **量化基线与失败回滚**（来自 ECC 的测试规则文件）：覆盖率基线 80%，
  测试分 unit / integration / E2E 三类且全部要求；TDD 六步 MANDATORY
  （RED → FAIL → GREEN → PASS → REFACTOR → coverage 80%+）。
  工具层提供 doctor / repair / uninstall --dry-run 等运维入口——引用前先核实工具存在。

### 3. 约束维护

- 同类问题出现第二次 → 改约束本身（规范、linter、hook），不只改这一次的输出。
- 能机械执行的规则写成 hook / linter / 结构测试，不只写在文档里。
- 上下文文件小而准，只写不可从代码推断的事实；不写目录树复述。

### 4. 签核

- 合并前确认：分级/闸门结果、Human 修正记录、显式重算记录（若发生）齐全。
- **外部工具引入前审查**（来自 ECC）：运行包代码前先审查 release source 与 registry integrity；
  需要显式信任决策的 hook 不得由 Agent 静默批准。
- **提交前六查**（来自 superpowers AGENTS.md）：
  1. 读完整 PR 模板并逐项填真实答案（不用占位符）；
  2. 查重（开与关的 PR）——若重复，停止并告知 Human；
  3. 验证是 Human 真实遇到的问题，不是"去贡献点什么"的泛泛指令；
  4. 确认改动属于核心，而非某个领域/工具专属内容；
  5. 披露 model、harness、版本、插件与 Human 的原始要求；
  6. 向 Human 展示完整 diff 并取得显式批准后才提交。
- 失败回滚：连续三次修复同一问题未果 → 回滚到上一个稳定提交，换思路重来。

## 迭代声明

本 Role 与 PlayBook 是**循环 2/3 的改进对象**。蒸馏归纳或维护者习得新实践后，经 Human 批准回写本 topic。
