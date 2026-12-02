---
doc-kind: adr
authority: historical
status: accepted
issue: "352"
model-elements: [entity.adr]
---
> 时点说明：本页记录 2026-12-02 由 issue #352 触发的 dp-driven closeout 契约修订。方案与
> 实现过程材料在 `docs/plans/zj-dp-driven/`（按 ADR 0010 过程区纪律，close-out 后清理）；
> 本页是长期权威，契约细节以 skill 内
> `skills/codebase-docs/zj-dp-driven/references/dp_driven-closeout.md` 为准。

# Open 项跨 run 接续用 fork-on-closeout，不用跨 run 台账文档

## Context

dp-driven 的 run 过程状态（ticket / finding / blocks 边 / membership）全在 SQLite carrier 里，
closeout 两段式把长期结论提升为 scope 化 md 后删除 carrier。`is_complete()` 只检查 plan 终态
（§5.1），完全不看 open finding / open ticket——carrier 在这些活状态还挂着时被合法删除。#352
记录了一次实际 run 的缺口：标 open 的证据强度缺口、跨阶段 flaky 修复、4 条未做项在 closeout 后
只剩交付页里的散文行，没有执行态载体，跨 run 只能靠人肉读上一阶段交付页，最容易被静默跳过。

候选方案 A（跨 run 的 open-items 台账页，注册进 docs map）被否决：把活状态降格为死文档——
status 三态、blocks 派生、claim/lease、membership、`derived_from_*` 溯源、`md_path` 回链全部
丢失；没有任何代码路径消费台账（"下次 run 以台账为准绳"仍是人工承诺）；且违反 §5.3 权威方向
（dp-driven 不写 durable docs）与 ADR 0010（过程产物 closeout 即清理），造成双真相源。

## Decision

1. **closeout 从「删除」改为「快照 → 治理 → fork → 删除」**：新增 `closeout fork --to
   <successor>`（同目录强制，`E_CARRY_DIR_MISMATCH`），把 open finding / open ticket 搬进
   后继库——fork 是唯一复制点（D6），`init --from` 只打开 successor + 设 destination + 校验
   provenance，不复制不解封，全程只有两个库文件。guardrail finding 不进 fork，走 closeout
   summary 第 6 节 promote-to-decision-record 出口（D4）。
2. **搬运规则（结构合法优先）**：指针端点未搬运一律置 NULL 并记入 `receipt.dropped`，绝不保留
   原值（`validate()` 对悬空 `ticket.task_id` / `parent_id` / `derived_from_*` 报
   `E_REF_MISSING`）；blocks 边与 membership 未搬运端点丢弃留痕。claim/lease、`.events.jsonl`、
   marker、receipt、`.mmd`/`.html` 视图一律不跨代。绿条件是后继库 `validate()==[]`。
3. **carry gate 是 gating 不是 advisory**：`closeout_verify_carry` 在 `closeout check` 与
   `closeout delete` **共用**（单实现双入口，防「check 说 ok、delete 拒绝」假绿）；判定基准是
   **fork 时刻快照**（`source_open_at_fork`）而非 delete 时刻重读——fork 后处置项是子集通过，
   快照外新 open id 报 `E_OPEN_ITEMS_ADDED_AFTER_FORK`。
4. **封存窗口（D7）**：fork 时写 `meta.carry_sealed=true`；delete 成功前 successor 上所有写
   命令报 `E_CARRY_SEALED`（集中式守卫，按 handler 名判定，不逐命令散写）；`E_OPEN_ITEMS_
   ADDED_AFTER_FORK` 的唯一恢复动作是「确认 sealed → 重新 fork」——重新 fork 仅在 successor
   仍 sealed 且同血统（`carry_from` 匹配）时幂等覆盖 receipt 与后继库，禁止手改 receipt。
   sealed 判定单一谓词 `is_carry_sealed`（SQLite TEXT 往返使裸 truthy 把 `"false"` 判成
   sealed——历史假绿源，收口为严格字符串比较）。
5. **receipt 归宿（ADR 0010 对齐）**：delete 成功时 receipt 与 marker 一并删除；provenance
   折进后继库 `meta.carry_from` / `meta.carry_id_map`（fork 时写入），不在旧目录留悬空文件。
6. **可观测性不混入门禁（§3.6）**：`complete-check` 增加派生 `open_items` advisory
   （total + findings/tickets/guardrails 分类），non-gating，`is_complete()` 判据不动；
   guardrail 计入 advisory 但被 carry gate 排除——可观测与门禁是不同消费者，刻意区分。

## Consequences

- open 项留在原生数据结构里跨 run 延续，status / 溯源 / 依赖边不降格；「绝不静默跳过」从
  人工承诺变为代码断言（gate 双向验：漏搬运必红、全量搬运绿）。
- §5.2/§5.3 不变量修订落进 skill 的 SKILL.md invariant #9 与
  `skills/codebase-docs/zj-dp-driven/references/dp_driven-closeout.md`；
  相关错误码 `E_OPEN_ITEMS_UNCARRIED` / `E_OPEN_ITEMS_ADDED_AFTER_FORK` / `E_CARRY_SEALED` /
  `E_CARRY_DIR_MISMATCH` / `E_CARRY_SUCCEEDED_EXISTS` 进 CLI reference。
- 版本兼容：存量库无 receipt 时 gate 只在有 open 项时生效，行为不变；#352 之前已 closeout 的
  run 不做追溯修复（open 项只在 md 里，接受为已知遗留）。
- 不引入新文档类型：successor 是过程态（ADR 0010 process zone），不注册 docs map，不进
  ontology 治理。
