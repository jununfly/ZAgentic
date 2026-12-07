---
doc-kind: agreement
authority: primary
authority-id: agreement.develop-guides.agent-conventions
model-elements: [entity.agreement]
---

# Agent conventions（Agent 工程约束）

> **落位**：`docs/agreements/develop-guides/entry-agent-conventions.md`。
> 本 topic 回答：Agent 在本仓库必须遵守的工程约束与 issue tracker 协议。
> **本 topic 吸收了原 `agent-workflow/` 三份协议的内容**（issue-tracker / triage-labels / domain-docs），
> 它们是先期学自 Matt Pocock 实践的产物，属过渡态——完整最佳实践成型后归于此。

## 1. 工程纪律（Agent 必须遵守）

以下规则来自共识文档的第一性原理，是本仓库对 Agent 的硬约束：

1. **先理解再修改**：动手前掌握现有代码结构、依赖关系与上下文；不在不了解的模块里改代码。
2. **最小变更**：在满足需求前提下修改范围越小越好；Non-goals 中声明的边界不可越。
3. **先写测试**：功能代码的交付以测试通过为结束标志；用 red-green 循环，不做水平切片。
4. **保持简洁**：代码易理解、易修改；复杂性是技术债的来源。
5. **判断不外置**：需求澄清、架构取舍、质量决策、签核由 Human 承担；Agent 不自行决定。
6. **裁决不沉默**：语义判断标注为语义判断，不得以确定性语气呈现；冲突与修正必须记录。

### 1.1 触发式纪律（来自 superpowers）

工程纪律不写成泛泛原则，写成**触发条件 → 强制动作**：

| 触发时机 | 强制动作 |
| --- | --- |
| 动手写代码之前 | 先澄清意图与原因；小改动在对话中确认，项目级改动写设计文档 |
| 设计批准后 | 建隔离分支/工作区，验证干净测试基线 |
| 计划确认后 | 拆成 self-verifying-step（自带测试周期、可被新 reviewer 独立把关），每项含验证步骤；路径粒度按载体寿命决定 |
| 实现中 | RED-GREEN-REFACTOR：先写失败测试，再写最小实现 |
| 任务之间 | 对照计划审查；关键问题阻塞后续 |
| 任务完成后 | 验证测试，给出合并/PR/保留/丢弃选项，清理工作区 |

这些是强制流程，不是建议。技能在相关时机自动触发，无需人工记起。

### 1.2 上下文分层与机械约束（来自 ECC）

按"是否常驻上下文"对工程约定分层，不把所有规则塞进同一份文档：

| 类别 | 加载时机 | 承载内容 |
| --- | --- | --- |
| Skills | 任务需要时 | 可复用工作流 |
| Agents | 隔离上下文 | 独立视角的工作（规划/实现/审查） |
| Rules | 总是加载 | 项目级强制标准——因此选择性安装 |
| Hooks | harness 事件触发 | 约束在模型上下文外执行 |
| Instincts | 相关时召回 | 从真实会话习得的模式 |

原则："Optimize the context window. Persist everything else." 能写成 hook / linter /
结构测试的约束，不写进 prompt——与原理 4 一致。

### 1.3 Skill 生命周期与可达性（来自 mattpocock/skills）

工程约定按生命周期分层，并按"谁能触发"分类：

| 生命周期 | 含义 | 是否进 manifest |
| --- | --- | --- |
| promoted | 日常使用，有维护承诺 | 是：README + plugin manifest 双登记 |
| in-progress | beta，公开征求意见 | 否 |
| misc | 保留但少用，不推广 | 否 |
| deprecated | 不再使用 | 否 |

**变更同步义务**：改一个 skill 的行为，须同步它的文档页（What it does / When to reach for it /
Common questions / It's working if）与路由页。路由页若列出已不存在的 skill，就是"说谎的路由"，
比没有路由更糟。

**可达性分类**：user-invoked（仅 Human 可达，显式 disable-model-invocation）vs model-invoked
（模型与 Human 都可触发）。可达性是设计决定，不默认所有能力都给模型。

**fresh context 子 agent**：派 subagent 时明确用新上下文窗口——某些 harness 默认 fork 父对话，
而继承父上下文正是 subagent 要逃离的东西。

## 2. Issue tracker 协议

> 本仓库使用的 tracker 类型与具体命令，由 zj-repo-init 在预置时写入。下方是形状，具体值按目标仓库协议填。

- **Tracker 类型**：GitHub（repo `jununfly/ZAgentic`，gh CLI）
- **创建工单**：`gh issue create --title "..." --body-file /tmp/x.md`（长正文写临时文件，不走 shell 内联）
- **读取工单**：`gh issue view <n> --comments`
- **发布 spec/tickets**：按依赖顺序发布；阻塞边用 tracker 的原生关系表达，或写入工单文本。
- **PR/MR 是否算请求面**：否（单人仓库，无外部贡献者面）

## 3. Triage 角色与标签

五个 canonical role 名固定，标签字符串按目标仓库实际配置：

| Role 名 | 本仓库标签 | 含义 |
| --- | --- | --- |
| `needs-triage` | `needs-triage` | 维护者需评估 |
| `needs-info` | `needs-info` | 等待报告人补充信息 |
| `ready-for-agent` | `ready-for-agent` | 规格完整，可由 Agent 接手 |
| `ready-for-human` | `ready-for-human` | 需 Human 实现 |
| `wontfix` | `wontfix` | 不处理 |

Agent 提到 role 时说 role 名；打标签时用右列的实际字符串。

## 4. 文档入口

- 开始前读本手册（`docs/agreements/develop-guides.md`）；需要细节时进 topic。
- 文档地图：`docs/README.md`
- 遇到 ADR 冲突**显式标出**，不静默覆盖。

## 迭代声明

本 topic 是**循环 3 的改进对象**。蒸馏归纳的工程实践经 Human 批准后回写；改动须同步检查
是否影响共识文档（A1）与筛选标准（A2）。
