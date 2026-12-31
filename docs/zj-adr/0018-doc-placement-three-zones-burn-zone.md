---
doc-kind: adr
authority: historical
issue: "391"
status: accepted
model-elements: [entity.adr]
---
> 状态：**accepted（zj 已于 2026-12-30 签字）**。本页是对 ADR 0010 的修订：落盘「二分」扩为
> **三区**（gitignored 隔离区 / `docs/plans/` 进行中计划 / `docs/burn/` 燃烧区），并把
> 单向耦合从 plans 单目录扩到全部 process 类目。签字生效后 supersede ADR 0010 Decision
> 2 中「过程/计划落 `docs/plans/`」句与 Decision 4 中「指向 `docs/plans/`」的专项表述；
> 0010 其余条款（gitignored 隔离区、非项目输出必须问 Human）继续有效。裁决来源：
> issue #391（待审建议）经 zj-grilling 设计树 3 轮 Q1–Q15 收敛，执行契约三段（PR-A/B/C）
> 已按其落地并合入 main（merge 提交 `9338fae` / `f4d368b` / `5c7f11e`，契约页已按计划烧除）。

# 落盘三区：docs/plans 收窄与 docs/burn 燃烧区

## Context

issue #391 报告了通用症状：pilot 原始输出、中间草稿、待筛选轨迹这类临时文档与正式
计划、证据长期混放，文档随使用频率越堆越多，信噪比恶化，最终无人维护。其建议是把文档
分层显式化为「决策承载 / 进行中 / 燃烧」三层，并新增燃烧区。经对本仓全量清点
（80 处引用 / 37 个文件）与逐条审视，issue 的三层方向成立，但按原文执行会引入四处
与本仓现实的冲突，本 ADR 逐一定正。

仓库事实基线（2026-12-30）：

- 现行落盘约定为 ADR 0010 的二分（项目产物 → gitignored `tmp/skills-outputs/`，
  过程/计划 → git-tracked `docs/plans/`），规则正文现于 AGENTS.md 落盘段，
  0010 本身已标 historical。
- `zj-docs-ontology` 的 canonical-preset 已把过程类目定义为 `process = [plans,
  specs, debriefs]` 三类（issue 只谈了 plans），`docs/specs/` 与 `docs/debriefs/`
  各有已闭环的机读出口（source-id receipt、`extracted-to` 回执）。
- 本仓 `docs/plans/`、`docs/specs/`、`docs/debriefs/` 目前均为空，本修订零内容迁移。
- 机读面滞后于术语面：`check-docs-dangling-refs.py` 的单向耦合规则只硬编码 `docs/plans/`
  前缀，而 ZJ-CONTEXT 术语「One-directional coupling」覆盖全部过程材料；
  `zj-domain-modeling` 的 `PROCESS_PREFIXES` 注释自引 ADR 0010 为依据（非独立契约），
  却缺 `docs/specs/`。process 枚举消费者现共三处、各写各的——类目一旦从 3 扩到 4，
  手抄面的漂移风险即成为现实问题。（`zj-docs-metrics` 不在此列：其契约明文将自身 scope
  声明为独立于 preset、允许分歧，见 Decision 9(c)。）
- `zj-dp-driven` 设计页 §5.4 有一条现成 [未决]：dp-driven 落点与 `docs/plans/`、
  `tmp/skills-outputs/`「如何并存——留 §8 统一谈，不预设、不写死路径」。本 ADR
  即该未决的裁定。
- issue 引用的方法名（E3-engineering-loop-v1）与理想目录名（decisions/contracts/
  ledgers/evidence）不在本仓词表内，本 ADR 一律映射到现行词表，不采纳该组名称。

## Decision

1. **燃烧区定名 `docs/burn/`**（issue 原文 `be-burning` 为概念表述，非定名，经审改定）。
   术语登记为 **Burn zone**；canonical-preset 类目串 `"burn"`；耦合前缀
   `docs/burn/`。定名依据：与仓内既有目录语法同为名词、不编码当前状态；burn bag /
   burn pit 的既有语义（待销毁材料，有价值部分先取出）与本区「fork 后删除」逐项吻合。

2. **落盘三区，各区一句定义性描述，不设判据裁决树**：
   - `tmp/skills-outputs/`——gitignored 机器产物（ADR 0010 原句不动）；
   - `docs/plans/`——有 owner、等决策或里程碑关闭的进行中计划；
   - `docs/burn/`——无出口条件的一次性草稿、实验件与执行夹具；**预设为空**。
   分界靠语义自明，不新增给人用的判定流程（轻量自解释取向，与 ADR 0011 拒绝默认
   门禁同一血统）。

3. **Plan 一词按语境分岔**（Human 裁定）：一型「为目标预先安排、需存续一段时间的步骤」
   与二型「已决动作的执行夹具（防动作变形）」。`zj-to-plan` 默认落点仍为
   `docs/plans/`（对应一型，亦为二型默认）；二型在 **Human 指名**时可落 `docs/burn/`，
   SKILL.md 默认落点处写明该留白。分岔不自动裁决，机器不猜语境。

4. **燃烧定义**：烧 = 把有价值部分按判据（支撑已登记决策 / 不可由其他长期文档再生 /
   含不可再生 provenance）fork 进决策承载层，再 safe-delete 原件。燃烧区**预设为空、
   惰性创建**（缺省不存在即合规，不预放 README，git 亦存不了空目录）。**不设**
   burn-manifest、引用完整性审计、门禁；非空状态仅由 `zj-docs-ontology` 治理
   inventory 以 signal 呈报（signal ≠ gate，永不阻断）。

5. **目录集合**：canonical-preset `categories.process` 扩为
   `[plans, specs, debriefs, burn]`。`docs/specs/`、`docs/debriefs/` 原位保留、
   不迁移（各有闭环出口）；燃烧区**不专设 evidence 子目录**——`docs/evidences/`
   仍是唯一证据类目，issue 原文「证据类进燃烧区」括注删去；**不新增 doc-kind、
   不新增 frontmatter schema**，燃烧区内文档不要求 frontmatter。

6. **单向耦合扩围**：durable 文档/代码不得引用四类 process 区内的具体文件。
   `check-docs-dangling-refs.py` 的 plan-coupling 规则泛化为 process-coupling，
   前缀集合运行时从 canonical-preset 派生，不再硬编码；preset 不可读时脚本以明确
   错误退出，不降级为单前缀。裸目录提及因路径后缀匹配天然豁免（已核实现存 durable
   页零违规），约定自身的描述页因此无需白名单。

7. **dp-driven 整体迁移**：默认落点从 `docs/plans/dp-driven/<topic>/` 迁至
   `docs/burn/dp-driven/<topic>/`（carrier、过程 md、viz、summary、metrics 全部），
   carrier 的 closeout SQLite 删除机制不变；终态结论在 closeout 时经 fork 直接进
   决策承载层，不设双目录、不区分「导出报告」去向。该迁移同时裁定设计页 §5.4
   [未决] → [定稿]。

8. **目标仓行为**：skill 装入外部仓、目标目录缺失时**自动创建**并在 close-out 说明；
   若该仓无 `docs/` 树，回落 `tmp/skills-outputs/` 并说明。不沿用 ADR 0010「非项目
   输出必须问 Human」——burn/plans 属过程类，非该条所指。

9. **枚举收口，按消费者分层**：canonical-preset 为 process 集合的唯一权威，三个
   消费者的收口方式按各自约束区分，不搞一刀切：
   (a) `scripts/check-docs-dangling-refs.py`——仓内脚本、无便携负担，**运行时**读
   preset 派生前缀，不留手抄副本；
   (b) `zj-domain-modeling` 的 `PROCESS_PREFIXES`——其注释以 ADR 0010 约定为依据、
   无独立契约保护，补 `docs/specs/` 与 `docs/burn/` 与 preset 对齐，并在 skill 测试
   加 canary 断言与 preset 一致（照 `zj-docs-architecture` 对 no-status token 表的
   既有 canary 模式）；
   (c) `zj-docs-metrics`——其 `metrics-contract.md` 明文规定 living-page scope 刻意
   独立于 ontology preset、禁止 align 两者定义、禁止引入 preset 词汇（portability
   boundary）；scope 段缺 `specs` 属**契约豁免的分歧，不是漂移**，本 ADR 不顺手"修复"。
   燃烧区对它只要求一个自洽最小动作：scope 段集合增列 `burn`（否则燃烧区文档会被当
   living page 计量）。不为它建对 preset 的 canary；`specs` 是否纳入由该 skill 自身
   裁决，另案处理。
   process 枚举**不**进 skill-conventions.json core（closed-schema 检查不允许仓约定
   扩展混入共享标尺），亦不新建生成器链。

## Consequences

- **零内容迁移**：本仓三个 process 目录皆空，改动全部是约定文字、preset 与机器面；
  成本可控但涉及约 30 个文件的措辞与断言同步，按 PR-A（约定层）→ PR-B（行为迁移）→
  PR-C（机器收口）三段执行，每段验收 = 既有 CI 四 job 全绿 + 针对性 unittest 套件，
  另以 coupling canary 测试的合入前红/合入后绿作为机器证据。
- **AGENTS.md 落盘段改引本页**，ZJ-CONTEXT 增 Burn zone 词条、修订 Process zone 与
  One-directional coupling 词条；ontology 模型增加与 plan-material-temporary 平行的
  burn 规则；`docs/README.md` 过程材料节补 burn 行。
- **跨仓复利即风险面**：dp-driven 分发副本升级后，外部仓（如 f5b73614 用户体验仓库）
  默认落点变为 `docs/burn/dp-driven/`；旧路径内容不自动迁移，燃烧/归档由对方仓按本
  约定自决。这正是 issue 所说「复利到所有使用 ZAgentic 的 repo」，也是必须明示的
  行为变更。
- **耦合面从 1 个前缀扩到 4 个**：durable 引用任何 process 区具体文件从「仅 plans
  报警」变为全部报错。现存引用已核实为零；若 PR-A 合入时暴露新违例，逐条改写或
  行内 `# docs-ref-allow` 标记，不整体豁免。
- **living-page 计量口径变化**：`zj-docs-metrics` 自增 `burn` 段后，燃烧区文档不再计入
  living pages，历史数字不可直接对映（预期内）；其 scope 与 preset 类目的既有分歧
  （缺 `specs`）按契约继续豁免，`specs` 纳入与否留给该 skill 自己裁决。
- **后续动作溯源**（超出 #391 原任务书范围、均经会话内 Human 裁定的独立后续，勿判
  scope creep）：ZJ-CONTEXT 词条晋升（Red-state evidence 与三条操作教训，走 debrief→
  权威生命周期）；SKILL.md 硬层台账剥号与本页入 doc map（zj-docs-ontology 治理 pass
  输出）。
- 本 ADR 不影响：ADR 0010 的 gitignored 隔离区条款与「非项目输出问 Human」条款、
  ADR 0011 的治理合同与拒绝默认门禁、`docs/evidences/` 与 sealed ledger 链路、
  0013/0014/0015/0016/0017 全部。

## Sign-off

- zj 签字：**zj**（日期：**2026-12-30**，会话内显式指令「同意 0018 的 status: draft → accepted
  + Sign-off 日期」，同一指令确认将 dangling-refs Windows 自排除修复并入执行计划 S-A3）。
- 签字即时生效范围：本页成为现行决策权威；0010 已按 0011/0015 先例在状态 blockquote 追加
  Amended-by 行（正文未动）。
- 签字后动作（已完成）：PR-A → PR-B → PR-C 全部合入（`9338fae` / `f4d368b` / `5c7f11e`）；
  PR-A 合入后已在 issue #391 回帖（方案摘要 + `be-burning → burn` rename 说明 + 证据括注
  删去说明）；三段执行计划页已按本 ADR 自身约定燃烧（plans 区，载具 closeout 同日完成）。
- 同日审计修订（2026-12-30）：签字后审核发现 Decision 9 中「metrics 对齐 preset + canary」
  与 `skills/codebase-docs/zj-docs-metrics/references/metrics-contract.md:37-46` 的
  portability boundary 声明冲突——该契约明文禁止 align 两个 scope，metrics 缺 `specs`
  属**契约豁免的分歧**而非先前判定的「现行漂移」。D-018-9 已按消费者分层重写
  （metrics 只自加 `burn` 段，不对 preset 建 canary），Context 与 Consequences 相应句同步
  修正；zj 以「解决上面的所有问题」会话指令确认本次修订。其余 Decision 未动。
