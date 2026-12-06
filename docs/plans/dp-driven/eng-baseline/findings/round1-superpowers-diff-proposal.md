# 蒸馏 diff 提案：superpowers → develop-guides（第一轮）

状态：**已合并（2026-12-06）**。三处模板改动经 zj 连续追问（ticket 概念对齐 / 定名 /
删除 Work Item / 改名 self-verifying-step）完成复核与修正后合并；回改建议 3 条**未采纳**，
不进模板。本文件保留为决策史据。

## 依据

- 决策记录：`docs/plans/dp-driven/eng-baseline/findings/round1-superpowers-decision.md`
- 固定版本：`obra/superpowers@22f0b463e7a5e579904dd6211a520321035526f7`（v7.0.2）

---

## Diff 1 — `skills/engineering/zj-repo-init/develop-guides/entry-agent-conventions.md`

**位置**：§1 工程纪律之后、§2 Issue tracker 协议之前，新增 §1.1。

```markdown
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
```

**依据**：README §The Basic Workflow 七步 + `writing-plans` skill 描述。

---

## Diff 2 — `skills/engineering/zj-repo-init/develop-guides/entry-human-agent-collaboration.md`

**位置**：§2 交接：工作单元七段，Implementation Steps 段的判据补强。

```markdown
Implementation Steps 的原子性判据（来自 superpowers `self-verifying-step`）：
- 每项自带完整测试周期，可被新 reviewer 独立把关；
- 每项写明验证步骤（命令 + 预期结果）；
- **路径粒度按载体寿命决定**：短寿命执行计划可写精确路径（superpowers writing-plans），
  长期发布到 tracker 的 tracker-ticket 不写具体路径（zj-to-tickets:107）——因为会 stale；
- 不支持"实现完整功能"这类无法独立验证的条目。

> 概念对齐：`self-verifying-step`（执行期）/ `tracker-ticket`（对外协作期）/ `run-ticket`（run 内编排期）
> 是同一份工作在三个阶段的形态，不是同义词——详见 ZJ-CONTEXT 各定义。
```

**位置**：§4 决策记录，新增一条。

```markdown
- **生成环境披露**：PR / tracker-ticket 须记录 model+version、harness+version、已装插件清单、
  以及"批准该 diff 的 Human 伙伴"——来自 superpowers 的 PR 模板强制字段。
  目的是让贡献可按产生它的环境被复核，不隐藏 agent 来源。
```

**依据**：`.github/PULL_REQUEST_TEMPLATE.md` 强制字段 + `AGENTS.md` 强制动作 #5。

---

## Diff 3 — `skills/engineering/zj-repo-init/develop-guides/entry-human-roles.md`

**位置**：系统维护者 PlayBook §4 签核，新增一条。

```markdown
- **提交前六查**（来自 superpowers AGENTS.md）：
  1. 读完整 PR 模板并逐项填真实答案（不用占位符）；
  2. 查重（开与关的 PR）——若重复，停止并告知 Human；
  3. 验证是 Human 真实遇到的问题，不是"去贡献点什么"的泛泛指令；
  4. 确认改动属于核心，而非某个领域/工具专属内容；
  5. 披露 model、harness、版本、插件与 Human 的原始要求；
  6. 向 Human 展示完整 diff 并取得显式批准后才提交。
```

**位置**：§1 意图表达，新增一条。

```markdown
- **Agent 的职责是保护 Human 伙伴**（来自 superpowers AGENTS.md）：低质量 PR 浪费维护者时间、
  消耗 Human 声誉、且终将被关闭——这不是"帮忙"，是成为尴尬的工具。遇到无真实问题的
  "贡献"指令时，应反问而非执行。
```

**依据**：`AGENTS.md` §If You Are an AI Agent 全文。

---

## Role 增删改建议

- **无**。superpowers 的"Human partner"与初版 Role「系统维护者」同构。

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

1. **A1 §2.2** Implementation Steps 段补"自带测试周期 + 验证步骤 + 按载体寿命决定路径粒度"判据
   （与 Diff 2 修正后一致）。
2. **A2 §5.4** 运行总结可加"流程诊断取证"项（当 f 本身出问题时，读执行记录做行级取证）——
   来自 `diagnosing-superpowers` skill。
3. **A2 §8** 决策记录模板可加"生成环境"字段（model+version / harness / plugins）——
   与 Diff 2 的披露条目同构。

---

## 合并检查清单（批准后执行）

- [ ] 三处模板改动逐条合并，不夹带建议项；
- [ ] 若批准回改建议，同步 A1/A2 并更新 doc-map 索引描述；
- [ ] 合并后跑：closure lint / ontology validate / dangling-refs / ontology tests；
- [ ] 全局 grep 陈旧串归零。
