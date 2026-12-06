# 蒸馏 diff 提案：ECC → develop-guides（第二轮）

状态：**已合并（2026-12-06）**。三处模板改动经 zj "批准" 后合并；回改建议 2 条未采纳，
与 superpowers 轮次 3 条合计 5 条待裁决。本文件保留为决策史据。

## 依据

- 决策记录：`docs/plans/dp-driven/eng-baseline/findings/round2-ecc-decision.md`
- 固定版本：`affaan-m/ECC@4adeee6732a12d1540f49a4d50a38ce8c97f9a53`

---

## Diff 1 — `skills/engineering/zj-repo-init/develop-guides/entry-agent-conventions.md`

**位置**：§1.1 触发式纪律之后、§2 Issue tracker 协议之前，新增 §1.2。

```markdown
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
```

**依据**：README `Skills keep the context focused` + `Key Concepts → Hooks` + `hooks/hooks.json`（实测存在）。

---

## Diff 2 — `skills/engineering/zj-repo-init/develop-guides/entry-human-agent-collaboration.md`

**位置**：§3 阶段闸门，"写后"一条补强。

```markdown
- **写后**：Human 验收——对照 Verification 段逐条核对，不以"看起来对"为准。
  结果不是代码本身，而是**证据链**：plan、失败的测试、通过的测试、审查发现、最终验证
  （来自 ECC README）。缺任一环不算完成。
```

**位置**：§4 决策记录，新增一条。

```markdown
- **信任边界显式化**（来自 ECC）：外部工具引入前审查 release source 与 registry integrity；
  Codex hooks 等需要显式 trust decision 的机制不得静默批准；生成知识只在 human-inspected、
  受版本控制的范围内分享，经 Human review 后才晋升为受治理文档。
```

**依据**：README `TDD: Test-Driven Development` 的 evidence trail 段 + `Install ECC` + `Memory Vault in depth`。

---

## Diff 3 — `skills/engineering/zj-repo-init/develop-guides/entry-human-roles.md`

**位置**：PlayBook §2 验证与监督，新增一条。

```markdown
- **量化基线与失败回滚**（来自 ECC `rules/common/testing.md`）：覆盖率基线 80%，
  测试分 unit / integration / E2E 三类且全部要求；TDD 六步 MANDATORY
  （RED → FAIL → GREEN → PASS → REFACTOR → coverage 80%+）。
  工具层提供 doctor / repair / uninstall --dry-run 等运维入口——引用前先核实工具存在。
```

**位置**：PlayBook §4 签核，新增一条。

```markdown
- **外部工具引入前审查**（来自 ECC）：运行包代码前先审查 release source 与 registry integrity；
  需要显式信任决策的 hook 不得由 Agent 静默批准。
```

**依据**：`rules/common/testing.md`（实测，含 80% 与六步）+ README `Install ECC` / `Platform Support`。

---

## Role 增删改建议

- **无**。ECC 的 72 agents 是能力分工，不是 Human Role。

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

1. **A1 §3.1** 参考阈值表补"覆盖率基线 80%"（来自 ECC `rules/common/testing.md`）。
2. **A2 §9.1** 加"触发式纪律覆盖率"指标（写成触发条件的规则数 / 总规则数）。

> 注：这两条与 superpowers 轮次的回改建议（3 条）**尚未被 Human 裁决**——若本轮也批准，  
> 需合并两轮建议一次性改 A1/A2，避免多次改同一段。

---

## 合并检查清单（批准后执行）

- [ ] 三处模板改动逐条合并，不夹带建议项；
- [ ] 检查与第一轮已合并内容的重叠（尤其 §1.1 触发式纪律 vs §1.2 上下文分层）；
- [ ] 合并后跑：closure lint / ontology validate / dangling-refs / ontology tests；
- [ ] 全局 grep 陈旧串归零。
