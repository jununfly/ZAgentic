# 蒸馏 diff 提案：mattpocock/skills → develop-guides（第三轮）

状态：**已合并（2026-12-06）**。三处模板改动经 zj "批准第三轮" 后合并；"不采纳"3 条与
回改建议 2 条未进模板。三轮累计 7 条回改建议待裁决。本文件保留为决策史据。

## 依据

- 决策记录：`docs/plans/dp-driven/eng-baseline/findings/round3-mattpocock-decision.md`
- 固定版本：`mattpocock/skills@f72828b1963140a33111a18bb3c4c64ebac305bc`
- 特殊定位：本轮是**先期吸收对照**——ZAgentic 多个技能已源自此仓，只蒸馏尚未吸收的缺口。

---

## Diff 1 — `skills/engineering/zj-repo-init/develop-guides/entry-agent-conventions.md`

**位置**：§1.2 上下文分层之后、§2 Issue tracker 协议之前，新增 §1.3。

```markdown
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
```

**依据**：`AGENTS.md` 全文 + 21 个 engineering skills 的 bucket 结构 + `scripts/` 4 个校验脚本。

---

## Diff 2 — `skills/engineering/zj-repo-init/develop-guides/entry-human-agent-collaboration.md`

**位置**：§2 交接的工作单元七段之后（现有"Implementation Steps 的原子性判据"段之后），新增一段。

```markdown
**文档同步判据**（来自 mattpocock/skills）：一次行为变更若没有同步对应的说明页与入口索引，
视为未完成。验收时核对：文档页的四段（What it does / When to reach for it /
Common questions / It's working if）与路由入口是否仍准确。索引失效比索引缺失更危险。
```

**依据**：`AGENTS.md` 的 docs 四段式与 ask-matt router 段。

---

## Diff 3 — `skills/engineering/zj-repo-init/develop-guides/entry-human-roles.md`

**位置**：PlayBook §1 意图表达，新增一条。

```markdown
- **Human 是可达性的决策者**（来自 mattpocock/skills）：哪些能力仅 Human 可触发、哪些可交给
  模型，是维护者的显式决定，不是默认全开。新增能力时先定可达性，再定实现。
```

**依据**：`AGENTS.md` 的 user-invoked / model-invoked 分类段。

---

## 不采纳的条目（说明理由）

1. **"No em-dashes" 风格纪律**：可机械检查，但属该仓特定风格偏好，与最佳实践共识无关——不蒸馏。
2. **具体 bucket 名（in-progress/misc/deprecated）**：ZAgentic 有自己的桶约定（六公共 bucket），
   不照搬——只蒸馏"分层 + promotion 门槛"的原理。
3. **具体命令（`claude plugin validate . --strict`、`scripts/link-skills.sh`）**：工具特定，
   不写进通用模板——只在决策记录保留为证据。

---

## Role 增删改建议

- **无**。mattpocock 的 user/model-invoked 是能力可达性，不是 Human Role；初版「系统维护者」足够。

---

## 对 A1 共识 / A2 筛选标准的回改建议（循环 3）

> **裁决（2026-12-06，Q17–Q23，zj "全批推荐"）**：7 条中 6 批准、1 驳回改定性——
> - Q17 A1 §2.2 Steps 判据（round1 #1）→ 批准并回写
> - Q18 A2 §5.4 流程诊断取证（round1 #2）→ 批准并回写
> - Q19 A2 §8 生成环境字段（round1 #3）→ 批准并回写
> - Q20 A1 §3.1 覆盖率 80% 基线（round2 #1）→ 批准并回写
> - Q21 A2 §9.1 触发式纪律覆盖率指标（round2 #2）→ **驳回**，因分母"总规则数"无单一清单、
>   不可机械定义；改为 §9.2 定性问题第 9 问
> - Q22 A1 §2.4 生命周期分层（round3 #1）→ 批准（抽象化，不照搬 bucket 名）并回写
> - Q23 A2 §3 D5 promotion 门槛（round3 #2）→ 批准并回写
> 已于 2026-12-06 一次性回写 A1/A2 与 doc-map。以下原文保留作史据。

以下为原始建议（裁决前）：

1. **A1 §2.4** 补"skill 生命周期分层"作为上下文纪律实例。
2. **A2 §3 D5** 补"promotion 门槛"作为上下文纪律正向证据判据。

> 三轮累计回改建议 **7 条**（superpowers 3 + ECC 2 + mattpocock 2），均未裁决。
> 若批准，须一次性改 A1/A2 并更新 doc-map，避免多次动同一段。

---

## 合并检查清单（批准后执行）

- [ ] 三处模板改动逐条合并，不夹带"不采纳"条目与回改建议；
- [ ] 检查与前两轮已合并内容的重叠（§1.1/§1.2/§1.3 三段是否各自独立）；
- [ ] 合并后跑：closure lint / ontology validate / dangling-refs / ontology tests；
- [ ] 全局 grep 陈旧串归零；
- [ ] D2 ticket 完成后，考虑 7 条回改建议的一次性裁决。
