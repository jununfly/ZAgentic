# Agent conventions（Agent 工程约束）

> **目标仓库落位**：`docs/agreements/develop-guides/entry-agent-conventions.md`。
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

## 2. Issue tracker 协议

> 本仓库使用的 tracker 类型与具体命令，由 zj-repo-init 在预置时写入。下方是形状，具体值按目标仓库协议填。

- **Tracker 类型**：<GitHub / GitLab / local Markdown / 其他——由 zj-repo-init 确认>
- **创建工单**：<命令模板，如 `gh issue create --title "..." --body-file ...`>
- **读取工单**：<命令模板，如 `gh issue view <n> --comments`>
- **发布 spec/tickets**：按依赖顺序发布；阻塞边用 tracker 的原生关系表达，或写入工单文本。
- **PR/MR 是否算请求面**：<是/否——由 zj-triage 读取>

## 3. Triage 角色与标签

五个 canonical role 名固定，标签字符串按目标仓库实际配置：

| Role 名 | 本仓库标签 | 含义 |
| --- | --- | --- |
| `needs-triage` | <填> | 维护者需评估 |
| `needs-info` | <填> | 等待报告人补充信息 |
| `ready-for-agent` | <填> | 规格完整，可由 Agent 接手 |
| `ready-for-human` | <填> | 需 Human 实现 |
| `wontfix` | <填> | 不处理 |

Agent 提到 role 时说 role 名；打标签时用右列的实际字符串。

## 4. 文档入口

- 开始前读本手册（`docs/agreements/develop-guides.md`）；需要细节时进 topic。
- 文档地图：<由 zj-repo-init 指向的 selected map 路径；未建立时写"先跑 /zj-docs-ontology">
- 遇到 ADR 冲突**显式标出**，不静默覆盖。

## 迭代声明

本 topic 是**循环 3 的改进对象**。蒸馏归纳的工程实践经 Human 批准后回写；改动须同步检查
是否影响共识文档（A1）与筛选标准（A2）。
