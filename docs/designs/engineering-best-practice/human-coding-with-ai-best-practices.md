---
doc-kind: design
authority: primary
authority-id: design.human-coding-with-ai-best-practices
model-elements: [entity.design]
---

# Human coding with AI 最佳实践共识文档

> **本页性质**：这是 ZAgentic 对"Human coding with AI 方式开发维护代码项目的最佳实践是什么"的
> **第一性原理共识**。它是 `design.`（设计权威）页，给出概念模型、度量方法与示例；客观证据与来源
> 在 [`docs/evidences/human-coding-with-ai-best-practices-evidence.md`](../../evidences/human-coding-with-ai-best-practices-evidence.md)，
> 本页不重复证据细节。本文语言遵循简单、直接、无歧义、非口语的原则。
> **对应 dp-driven run-ticket A1**（初稿，待 Human accept）。

## 1. 核心主题与第一性原理

### 1.1 要回答的问题

在 Human 与 AI Agent 共同开发维护代码项目时：

1. 为什么必须有明确的工程约束，而不能依赖 Agent 自由发挥？
2. 什么是"好的实践"？如何判断一套实践够不够好？
3. 这些实践应该以什么结构沉淀到仓库中，才能被 Human 与 Agent 共同遵守并持续迭代？

### 1.2 第一性原理

**原理 1：AI 降低的是生成成本，不是判断成本。**

把一段代码写出来的成本接近零；判断这段代码是否正确、是否适合本仓库、是否可长期维护的成本没有下降。
因此工程质量的瓶颈从"能否写出代码"转移到"能否约束与验证代码"。

证据：Peng et al. 单任务实验快 55.8%；METR 真实仓库实验慢 19%，而开发者主观认为快 20%；
He et al. 仓库级纵向研究显示代码量提升两月消散、静态警告 +30%、复杂度 +41% 不回落。
详见证据页 §1。

**原理 2：早期质量决策会复合累积。**

AI Agent 生成的代码匹配其上下文中的质量模式（contextual quality contagion）。
若早期代码质量低，后续 Agent 输出以低质量为基准继续生成。质量债不是线性叠加，而是放大。

证据：Command Coding 论文（ACM 3832783.3834536）。详见证据页 §1。

**原理 3：人不能靠体感判断 AI 是否在帮忙。**

METR 实验中开发者主观认为快 20%，实际慢 19%。感知与实际相反。
因此"感觉顺畅"不能作为实践有效的判据；必须使用客观指标。

**原理 4：约束的效力取决于是否可机械执行。**

写在提示词或 AGENTS.md 中的规则是建议性的（模型的判断）；写成 hook、linter、结构测试的约束是
确定性的（harness 强制执行）。能机械执行的约束优于只能靠文字表达的约束。

证据：Böckeler《Harness engineering》Guides/Sensors × Computational/Inferential 框架；
Anthropic 官方明确"要阻止某动作，用 PreToolUse hook，不是 CLAUDE.md 文字"。详见证据页 §3。

**原理 5：上下文是稀缺预算，不是知识容器。**

向 Agent 注入更多上下文不必然提升结果。ETH Zurich 的 AGENTbench 显示：LLM 生成的上下文文件使
任务成功率平均下降 3%、推理成本增加 20% 以上；手写文件仅 +4%，成本也上升 19%；"仓库概览/目录树"
不帮助 Agent 更快定位文件。上下文文件应只写不可从代码推断的信息，且保持最小。

证据：Gloaguen et al. 2026（arXiv:2602.11988）。详见证据页 §4。

**原理 6：人的角色必须是编排者、验证者与责任主体。**

AI 提升初始完成度但损害代码理解；低努力交互（复制粘贴提示、自动接受）与低理解相关。
需求澄清、架构取舍、质量决策、最终签核不可外置。

证据：Balepur et al.（arXiv:2607.26375）、Urs 2025（新手缺陷率 +71%）、
得物技术文章"人类主导，AI 辅助"的分工结论。详见证据页 §2、§6。

### 1.3 由原理导出的共识立场

| 立场 | 含义 |
| --- | --- |
| 约束优于自由发挥 | 仓库必须预置一套长期维护的工程约束；不依赖 Agent 的临时判断 |
| 约束必须分层 | 不可机械执行的写在文档，可机械执行的写成 linter/hook/结构测试 |
| 约束必须小而准 | 只写不可推断的信息；避免大而全的说明书 |
| 约束必须可迭代 | 同一问题出现两次，改约束本身，而不是只改这一次的输出 |
| 人保留最终判断 | 需求、架构、验收、签核由人负责；AI 产出必须经人验收 |

## 2. 概念模型

### 2.1 定义

**工作单元（Work Unit）**：交给 Agent 执行的一次有边界的工作。它必须能回答四类问题：

- 做什么（What）
- 怎么做（How）
- 有什么要注意的问题（What to watch）
- 怎样算做完（Done）

一份工作单元若不能完整回答这四类问题，即为不完整，不应进入执行。

### 2.2 工作单元的七段结构

一份完整、高质量的工作单元按以下七段建立。这七段是"做什么、怎么做、有什么要注意的问题、
怎样算做完"的具体化。

| 段 | 回答的问题 | 内容要求 |
| --- | --- | --- |
| Context / Background（背景与现状） | 为什么做？现状是什么？ | 现有模块、架构限制、前置依赖；通常由 Agent 检索代码库填充；只写不可从代码推断的事实 |
| Goals（目标） | 要解决什么？达成什么指标？ | 核心问题、业务或技术指标；可验证，避免抽象形容词 |
| Non-goals（非目标 / 禁区） | 明确不做什么？ | 显式列出不做的事；这是遏制 AI 过度发挥的关键刹车片 |
| Scope / Impacted Files（变更范围） | 允许改哪里？ | 具体文件路径与接口契约；允许创建、修改、删除的范围 |
| Implementation Steps / To-dos（分步执行清单） | 按什么步骤做？ | 每项自带测试周期、可被新 reviewer 独立把关（self-verifying-step）；带 `- [ ]` 复选框；路径粒度按载体寿命决定；执行前允许人工增删或调整顺序 |
| Risks & Edge Cases（风险与边界情况） | 什么会出错？ | 破坏性变更、并发问题、兼容性隐患、边界条件 |
| Verification / Test Plan（验收与测试标准） | 怎样算做完？ | 明确命令与预期结果，或人工必须验证的具体交互 |

**使用规则**：

1. 七段中任意一段缺失，工作单元不完整。
2. Non-goals 与 Verification 是最不可省略的两段：前者约束范围，后者定义完成。
3. Implementation Steps 必须是 self-verifying-step：自带测试周期、可被新 reviewer 独立把关、
   可勾选，不允许"实现完整功能"这类无法独立验证的条目。**路径粒度按载体寿命决定**：短寿命
   执行计划可写精确路径，长期发布到 tracker 的 tracker-ticket 不写具体路径（会 stale）。
4. Context 由 Agent 检索填充时，仍须由人确认其中"不可推断的事实"部分。

### 2.3 结构在 ZAgentic 中的对应

本仓已有技能与该结构对应：

| 结构段 | ZAgentic 对应 |
| --- | --- |
| Context / Background | `zj-code-research` 的检索结果、`ZJ-CONTEXT.md` 术语、ADR |
| Goals / Non-goals / Scope | `zj-to-spec`、`zj-to-tickets` 产出的规格与 tracker-ticket |
| Implementation Steps | `zj-to-tickets` 产出的阻塞边与 tracker-ticket 清单；dp-driven 的 run-ticket 图 |
| Risks & Edge Cases | `zj-tech-design-review` 的评审维度、ADR 的"被拒方案" |
| Verification / Test Plan | `zj-tdd` 的红-绿循环、`zj-dry-run` 的发布前验证 |

### 2.4 仓库侧约束的承载结构

工程约束沉淀到目标仓库时，采用渐进式暴露结构（详见计划中的 develop-guides 约定；
模板创建时须按 A2 §5.4 三循环对齐——循环 3 会经它回改本页）：

```
docs/agreements/<name>.md            参考手册：主题列表 + 必要摘要，尺寸受限，常驻 Agent 内存
docs/agreements/<name>/<topic>.md    主题正文
docs/agreements/<name>/topicN-xxx.md 需要时的原子细分
```

手册只写不可推断的信息与指针；细节放在主题文件，按需加载。理由见原理 5。

**生命周期分层作为具体实例**（来自蒸馏循环 3）：约定按生命周期分层——promoted（日常使用，
有维护承诺）才进常驻手册与 manifest；in-progress / misc / deprecated 不进。晋升有明确门槛，
避免常驻上下文被未成熟内容稀释。本仓有自己的桶约定（六公共 bucket），此处只取"分层 +
晋升门槛"的原理，不照搬外部 bucket 名。

**CI 闸门防假绿作为具体实例**（来自蒸馏循环 3，openai/codex）：把全部 blocking checks 收进一个版本化聚合 check，分支保护只 require 它；聚合 job 用 `always()` 保证依赖失败时仍上报失败，并对 `needs.<job>.result` 显式断言 `success`；PR 的 required checks 跑在 synthetic merge commit 上。理由：GitHub 在依赖失败时默认 skip 下游 job，required check 显示成功即假绿——约束必须被 harness 确定性执行，不能靠配置者的注意力。这是原理 4 的实例，不新增原理。

## 3. 度量方法

### 3.1 原则

优先给出可量化指标。不能量化的，给出定性问题。指标用于判断"够好或不够好"，不用于自动裁定质量。

### 3.2 可量化指标

以下指标分为三类：过程指标（约束是否被遵守）、结果指标（产出是否被接受）、质量债指标（长期是否健康）。

| 类别 | 指标 | 计算方式 | 参考阈值（待校准） | 依据 |
| --- | --- | --- | --- | --- |
| 过程 | 工作单元完整率 | 七段齐全的工作单元数 / 总工作单元数 | 目标 100% | §2.2 使用规则 1 |
| 过程 | 机械约束覆盖率 | 由 linter/hook/结构测试强制的规则数 / 可机械执行的规则总数 | 越高越好，无绝对阈值 | 原理 4 |
| 过程 | 上下文手册尺寸 | 常驻手册行数 | 建议 200 行以内 | 原理 5；得物技术文章系统提示词 200 字以内的经验 |
| 过程 | 低努力交互率 | 自动接受 / 复制粘贴的轮次 / 总交互轮次 | 越低越好 | 原理 6；Balepur 2026 |
| 结果 | 一次通过率 | 首次人工复核即通过的工作单元数 / 提交复核的总数 | 越高越好 | §1.2 原理 1 的验证成本 |
| 结果 | 返工率 | 因规格不清或越界导致的返工数 / 总工作单元数 | 越低越好 | SpecBench、DualGauge |
| 结果 | 感知偏差 | 开发者主观效率评分 − 客观完成率评分 | 接近 0；显著正值为风险信号 | 原理 3；METR |
| 结果 | 测试覆盖率基线 | 自动化测试覆盖的代码比例 | 参考 80%，按项目校准 | affaan-m/ECC `rules/common/testing.md`（蒸馏轮次 2）|
| 质量债 | 静态警告密度增量 | 采用 AI 后警告数增量 / 千行代码 | 不上升；He et al. 观察到 +30% | He et al. 2025/26 |
| 质量债 | 复杂度增量 | 采用 AI 后认知复杂度增量 | 不上升；He et al. 观察到 +41% | He et al. 2025/26 |
| 质量债 | 后续演进时间 | 他人修改 AI 辅助代码的时间 / 修改同类非 AI 代码的时间 | 接近 1 | Borg et al.《Echoes of AI》 |

**阈值说明**：上表阈值为参考起点，不是已校准的目标值。校准需要真实项目数据；在数据不足时，
指标用于观察趋势，不用于判定通过或失败。

### 3.3 定性问题

不能量化的方面，用以下问题判断。对每个问题回答"是"或"否"，并说明理由。

1. Non-goals 是否具体到了能阻止"顺手重构"或其他越界行为？
2. 同一类问题第二次出现时，是否修改了约束本身，而不是只修复这一次的产出？
3. Human 是否能独立解释关键代码为何如此设计？
4. 每条机械可执行的规则，是否已从文字约定迁移到 linter、hook 或结构测试？
5. 验收标准是否定义了可观察的结果，而不是"代码看起来正确"？
6. 人工复核是否集中在最高杠杆处（需求、架构、验收、签核）？
7. 上下文手册是否只包含不可从代码推断的信息？
8. 当 AI 产出与预期不符时，是否有明确的回滚路径（例如功能分支、提交锚点）？

## 4. 示例

### 4.1 好的工作单元：为登录接口增加速率限制

以下示例按 §2.2 的七段结构书写。

```markdown
## Context / Background
- 登录接口位于 src/api/auth/login.ts，当前无速率限制。
- 架构限制：限流状态必须存 Redis，禁止使用进程内存。
- 前置依赖：项目已使用 @shared/redis-client，配置见 src/config/redis.ts。
- 不可推断的事实：登录接口在网关层已有每 IP 20 次/分钟的限制；本此改动是应用层的每账号限制，
  两者不冲突。

## Goals
- 对每个账号实施 10 次/分钟的登录失败限流。
- 限流触发时返回 429 与错误码 AUTH_RATE_LIMITED。

## Non-goals
- 不修改网关层配置。
- 不修改登录成功后的会话逻辑。
- 不引入新的 Redis key 命名规范之外的命名。
- 不顺手重构 src/api/auth/ 下的其他文件。

## Scope / Impacted Files
- 修改：src/api/auth/login.ts
- 新增：src/api/auth/rate-limit.ts
- 新增测试：tests/api/auth/rate-limit.test.ts
- 不改：网关配置、会话模块、数据库 Schema

## Implementation Steps
- [ ] 确认 @shared/redis-client 的现有接口与 key 命名规范
- [ ] 编写失败用例：同一账号连续 11 次失败登录，第 11 次返回 429
- [ ] 运行测试，确认失败
- [ ] 实现 rate-limit.ts，暴露 checkAndIncrement(accountId) 接口
- [ ] 在 login.ts 的失败分支调用该接口
- [ ] 运行测试，确认通过
- [ ] 运行 npm run lint，确认无新增告警

## Risks & Edge Cases
- 账号不存在时仍需按输入的账号标识限流，避免绕过。
- Redis 不可用时：当前策略为放行并记录告警；此策略需人工确认。
- 并发请求下计数器的原子性依赖 Redis INCR，需测试并发场景。

## Verification / Test Plan
- 命令：npm test -- tests/api/auth/rate-limit.test.ts，全部通过
- 命令：npm run lint，无新增告警
- 人工验证：使用测试账号连续失败 11 次，确认第 11 次返回 429 与错误码 AUTH_RATE_LIMITED
- 人工验证：确认网关层 20 次/分钟限制未被修改
```

### 4.2 对照：不完整的示例

```markdown
## 需求
给登录加个限流，防止刷接口。用 Redis 做，写好测试。
```

该示例的问题：

| 缺失段 | 后果 |
| --- | --- |
| Non-goals 缺失 | Agent 可能修改网关配置或重构认证模块 |
| Scope 缺失 | Agent 可能修改任意文件 |
| Verification 缺失 | 无明确的"做完"标准；无法判断是否通过 |
| Risks 缺失 | 并发、Redis 不可用、账号不存在等边界无人定义 |
| Goals 不具体 | "防止刷接口"不可验证；未定义限流阈值与错误码 |

## 5. 与本仓其他权威的关系

- 客观证据：[`docs/evidences/human-coding-with-ai-best-practices-evidence.md`](../../evidences/human-coding-with-ai-best-practices-evidence.md)
  —— 本页第一性原理的证据来源。
- ADR 0011：文档质量契约落在治理层而非运行时。本页是共识，不构成机械门禁。
- ADR 0010：本地落盘使用相对路径与隔离目录。工作单元的 Scope 段遵守此约定。
- `design.skill-runtime-closure`：目标仓库 bare `docs/...` 与源仓 `../docs/...` 的分界。
- [筛选标准（A2）](./human-coding-with-ai-best-practices-screening-criteria.md)：本页六条原理派生出
  六个筛选维度；本页是共识，A2 是判定仪器。二者是**双向关系**：本页 → 派生 → A2；A2 的递归
  循环 2/3 → 回改 → 本页。
- develop-guides 模板（计划中，A3 run-ticket）：本页概念模型将落入该模板的 Human part 与协作 part；
  创建时须按 A2 §5.4 的三循环链路对齐（循环 3 会经 develop-guides 回改本页）。

### 5.1 本页是递归循环的改进对象

A2 §5.4 定义三个递归改进循环。**循环 2**（维护者学到更好实践）和**循环 3**（蒸馏最新实践）
的终点都包含"改进本页共识文档"。因此本页**不是冻结的共识**，而是随时间被改进的对象：

- 循环 2：维护者习得新实践 → 改本页 → 改 A2 筛选标准 → 改进 f；
- 循环 3：蒸馏产出 → 改 develop-guides → 改本页 → 改 A2 → 改进 f。

所有改进须经 Human 批准并回写归属文档。本页的六条原理若被修订，A2 的六个维度必须同步——
这是 A2 §2「新增维度须回到 A1」的反向约束。

## Source map

- 证据页：[human-coding-with-ai-best-practices-evidence.md](../../evidences/human-coding-with-ai-best-practices-evidence.md)
- 外部实践参考：得物技术《AI编程实践：从Claude Code实践到团队协作的优化思考》
  https://tech.dewu.com/article?id=202
- 外部实践参考：知乎《Claude Code开发规范与团队协作指南梳理》
  https://zhuanlan.zhihu.com/p/2010003517167932613

## Related authority

- ADR 0010（本地文件持久化约定）、ADR 0011（文档治理质量契约与拒绝默认）
- `design.repo-init-skill`（工作单元约束向目标仓库协议文件的落地路径）
