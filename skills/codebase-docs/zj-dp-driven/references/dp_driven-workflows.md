# dp_driven workflows — 可执行工作流全景图

> 目的（issue #378）：把"我这个场景该按什么顺序敲哪些命令"前置成**可发现的工作流**，
> 让 agent 不必通读全部 references 再自行拼装。本页只给**场景 → 命令序列 → 不变量锚点**；
> 每条命令的精确签名、flag、exit code、错误码**只在 [CLI reference](dp_driven-cli.md) 有权威表**，
> 本页**指向它、不复制命令表**（守仓库 DRY×closure 约定，避免制造第二处命令真相）。
> 状态语义与列定义见 [data-model](dp_driven-data-model.md)，收摊契约见 [closeout](dp_driven-closeout.md)。

## 0. 先读这条决策规则（#378 的真实误区）

"我有一个 open finding 要处理"有**两条完全不同的路径**，选错的根因是二者的语义看似重叠：

| 时机 | 用什么 | 语义 | 落点 |
|---|---|---|---|
| **run 中途发现新工作**（结论/灵感/新问题） | `finding dispose` + `--derived-from-finding`（form-①②③） | 处置**这一个** memo，就地派生下游 | W2 |
| **run 收尾**、整库还有 open 项要交给下一 run | `closeout fork` | 把**所有** open finding/ticket 搬进密封后继库 | W4（步 1.5） |

一句话：**execution-time discovery → form-③（dispose 派生）；run-end carry → fork。**
`fork` 不是"处理单个 finding"的工具；`dispose` 派生也不搬动无关 open 项。二者不可互替。

---

## W1 标准执行（一个 task 的推进）

场景：已知要做什么，建计划、铺 ticket、依赖、推进到完成。

```
init → task add → ticket add → blocks add → claim → ticket/task status → complete-check → viz
```

关键锚点：
- `blocks add` 构成的层二图**必须是 DAG**（#371①）。闭合已有路径 → `E_CYCLE` 写前拒、且不留半条边（§3.2 / [CLI](dp_driven-cli.md) 错误码）。
- `被阻塞` 永远派生、不落列；无事阻塞时 `blocked`/`blocked_reason` **缺席而非 false**（§3.2）。用 `status DB ticket:N` 读派生态，不要试图写 `被阻塞`（→ `E_INVALID_STATUS`）。
- 推进终态走 `claim` 门：agent 写 `ticket/task status` 受 plan/ticket claim 约束（§4.4）；**过期租约视作无人持有**，`--now` 注入时钟判定（§4.4 TTL / [ttl](dp_driven-ttl.md)）。
- `complete-check` 读 §5.1 完成判据；`validate` 跑全部 §3 结构不变量（收尾前自查）。
- 可视化只读、确定性（§6 R1–R7 / [viz](dp_driven-viz.md)），不改状态。

自查不变量：§3.1（状态单一源）、§3.2（blocked 派生）、§3.2/§4.5（DAG）、§4.4（两层 claim + 过期惰性）、§5.1。

---

## W2 执行中发现新工作（form-①②③ 物化派生）

场景：推进某 task 途中观察到一个结论/新问题（observation finding），需要就地开辟下游。

```
finding add → （需要时）finding membership add → finding dispose --to 已完成
   ├─ 派生新 ticket：ticket add --derived-from-finding F [--idempotency-key K]   (form-①)
   ├─ 派生新 finding：finding add --derived-from-finding F                        (form-②)
   └─ 开辟新 task：     task add --name … --derived-from-finding F                (form-③)
```

关键锚点：
- **memo 语义**：`已完成` = 已处置——`dispose_finding` 标态**并从所有归属 plan 摘除**，绝不重复处理（§3.5）。
- **处置终态锁定（#371③）**：已处置后再 `dispose` 同目标 = 幂等 no-op（保留首次 `completed_at`）；冲突目标（如已完成再要已放弃）→ `E_FINDING_ALREADY_DISPOSED` 并回报首次结果，下游 blocks 不翻转。
- **派生幂等（#371④）**：中断恢复重放"同一预期产物"时，`ticket add --idempotency-key K` 对同一 `(finding, key)` 复用已建 ticket、不重复产子票；不同产物用不同 key 或省略 key，**1→n 派生天然保留**。
- **单父溯源列**：三类派生各写一个 `derived_from_finding` 列（§3.5 / [data-model](dp_driven-data-model.md) form-②③ / §7 Q1）；源 finding 不存在 → `validate` 报 `E_REF_MISSING`。
- **observation vs guardrail**：observation 走上面 memo 生命周期；guardrail 是常驻边界事实，**从不在 pool、永不作 blocks 前驱**（→ `E_GUARDRAIL_NOT_PREREQ`），只能 `dispose ... force` 退役（否则 `E_GUARDRAIL_NOT_DISPOSABLE`），收尾升为持久决策记录（§3.5 双型）。

自查不变量：§3.5（memo + 双型 + 终态锁定）、§3.4（ticket 单归属 / finding 多归属）、§7 Q1（派生列）。

> **别把这里误用成 fork**：W2 是"处置一个 finding、就地长出一个产物"。若你要的是"整库收尾时把所有 open 项交给下一 run"，那是 W4 步 1.5 的 `closeout fork`。

---

## W3 编排 / 热插 / 结算（多 plan 并发推进）

场景：pool 里有散项，需要 optimizer 提议归组、热插进已有 plan、或结算剩余。

```
pool → suggest (只读预览) → orchestrate --agent A            # 预览，不写
                          → orchestrate --agent A --execute  # 应用：new_plan/hotplug/settle
settlement run            # §4.5 结算轮的唯一实现入口（optimizer 的 settle 步也委派到它）
```

关键锚点：
- **实现唯一性**：结算只有 `settlement_run` 一处实现；`Step.items` 是预览，**live pool 决定实际收纳**（§4.5）。`suggest`/无 `--execute` 的 `orchestrate` 只读、**不写事件日志**（§9 / [metrics](dp_driven-metrics.md)）。
- **热插资格（#371⑤）**：optimizer 的 hotplug 目标必须是**持 live Plan Claim 的 in-flight plan**；未认领 / 租约已过期的 plan **不接收热插**（§4.2）。仅 `external_hold` 的票**仍可归入**（等待解除），但理由标『外部等待』而非『无阻塞』——`shown_blocked = derived ∨ hold` 是正交态（§3.2.1）。
- **plan-claim 带真实租约**：`--execute` 造的 plan-claim 携 `epoch/lease_seconds`，死掉的 agent 不会永久占坑（§4.4 / [ttl](dp_driven-ttl.md)）。
- 内聚评分/容量（`1.0` 门槛、`8` 容量，即 `COHESION_THRESHOLD_DEFAULT` / `MAX_PLAN_SIZE_DEFAULT`；比较所有合格 plan 取最高边际收益）属**独立策略议题**，当前 `suggest` 取首个 fit，见 [optimizer](dp_driven-optimizer.md)。

自查不变量：§3.2.1（hold 正交）、§4.2（路由）、§4.5（结算唯一）、§4.4（claim 租约）。

---

## W4 run 收尾（两段式 closeout，§5.2）

场景：一个 DP run 结束，把过程态提炼成持久文档、删掉 sqlite carrier。

```
closeout summary --out P          # 步 1 导出快照
metrics report --out P            # 步 1b §9 数字进 corpus
# 步 1.5（可选，#352）：整库仍有 open 项 → 交给同目录密封后继库（唯一复制点）
closeout fork --to SUCCESSOR
<ontology 正式 pass>              # 独立安装的 zj-docs-ontology，见下"边界"
# 步 2 门
closeout check                    # marker 门 + carry gate（open 项必须有 receipt 承接）
closeout delete --force           # 步 3 删 carrier/WAL/SHM/lock + 事件日志 + 已消费 marker/receipt + 解封 successor
# 下一 run 接续 open 项（不复制、不解封）：
init NEXT --destination "接续" --from SUCCESSOR
```

关键锚点：
- **顺序是承重的**：snapshot → 治理门（`.governed.json` marker）→ 删。跳步 → `E_NOT_COMPLETE` / `E_CLOSEOUT_NOT_GOVERNED` / `E_CLOSEOUT_CONFIRM_REQUIRED`（§5.2）。
- **fork 未满足前置（#371②）**：`closeout fork` 遇"已放弃前驱 + open 被搬运依赖"的 blocks 边会**先拒后写**、报 `E_CARRY_UNMET_DEP` 并列受影响边——因为丢弃该边会让依赖在后继库**静默失阻塞**。前驱**已完成**则丢弃合法（§3.2 前置已满足，#352/ADR 0014 决策 2）。
- **carry gate**：有 open 项却无有效 receipt / 部分覆盖 / 幽灵 id → `E_OPEN_ITEMS_UNCARRIED`；delete 时旧库冒出 fork 快照外新 open → `E_OPEN_ITEMS_ADDED_AFTER_FORK`（恢复 = sealed 后重新 fork，**不得手改 receipt**）。
- **sealed 窗口**：successor 在 delete 成功前只读（写命令 → `E_CARRY_SEALED`；只读不受限）；`fork` 强制与源库同目录（跨目录 → `E_CARRY_DIR_MISMATCH`）。
- **owner 边界**：marker 由 Human 在 ontology **正式 pass 后手写**；dp-driven 只消费、ontology 只作 `UNGOVERNED_CORPUS` 前置门读它、**两者都不产出** marker。`$ONTOLOGY_SKILL_ROOT` 是 ontology 自身安装根，**禁止在被治理目标仓 find 校验脚本**。

自查不变量：§5.1（完成判据）、§5.2（顺序 + carry gate）、§5.4（carrier 落 Human 指定目录，绝不默认 ~/repo root/cwd）。

---

## W5 三条执行姿态（命令集差异）

| 姿态 | 何时 | claim 怎么用 | 备注 |
|---|---|---|---|
| **独席 · `--solo`** | 单 agent + Human 直连 | `claim --solo` 钉住租约（免 `renew`）；`status --solo` = Human 直写（`agent=None` 绕门） | `--solo` 只是参数糖（不改状态机/两层独立）。与**单写者锁**（§4.4 `dp_driven_lock`）是两回事。最省：干脆不 claim ticket、写 status 不传 `--agent`。 |
| **多 agent** | 并发抢占 | `claim/renew/release` 走 plan/ticket 两层门；fan-out 用 `claim --covers` 让父票 live 租约沿 `parent_id` 覆盖无自身 claim 的子票（#347①，读时派生不落列） | 他人 live claim 未过期 → 写被 `E_CLAIM_HELD_BY_OTHER` 挡；**过期直接 claim 视同无 claim、回落容器判定**（#371⑥）；委派认领仍允许（#347）。 |
| **结算 · settlement** | 吸收整池剩余 | `settlement run`（或 `suggest`/`orchestrate` 的 settle 步） | 特殊 plan 收全部 pool，`SETTLEMENT_AGENT` 哨兵绕过其 plan-claim 门，故任何 agent 可认领其中 ticket（§4.5）。 |

详见 [ttl](dp_driven-ttl.md)（租约/heartbeat/容器 claim）、[optimizer](dp_driven-optimizer.md)（编排输入）。

---

## W6 反例 / 易混点（一眼分流）

| 混淆 | 正解 |
|---|---|
| form-③ `dispose`+派生 vs `closeout fork` | 见 §0：中途长一个产物用前者；收尾搬全部 open 项用后者 |
| observation finding vs guardrail finding | observation 进 pool、可 memo、可作 blocks 前驱；guardrail **永不进 pool、永不作前驱、只 force 退役**（§3.5 双型） |
| `blocked` 写不进去 | 它是派生态，缺席非 false；外部等待用 `hold`（`external_hold`），别塞进 `status`（§3.2 / §3.2.1） |
| exit **1** vs **2** | `1` = usage/argparse 错（含 `--solo` 与 `--agent`/`--lease-seconds` 矛盾）；`2` = `DpDrivenError` 业务码（stderr 上有 `<CODE>:`）；`3` 库文件缺失、`4` 锁超时（[CLI](dp_driven-cli.md) Exit codes） |
| WARN vs ERROR | **WARN/advisory 仅信号、从不阻断**：corpus 三终态核对（`closeout_audit_corpus`）、open 项派生提醒（§3.6/#352 advisory）、`UNRESOLVED_SOURCE_ID`（ontology pass 产出，非 dp_driven 自身）——都不 gate、不删数据、不改 exit 0。**ERROR 才阻断**（exit 2）。 |
| 依赖环当执行序 | blocks 图必须 DAG；剩余节点不会"按编号补成序"——三道 `E_CYCLE` 闸门（§3.2/§4.5，#371①） |
| 手改 receipt 救 carry gate | 禁止。恢复动作 = 确认 sealed 后**重新 fork**（§5.2） |

---

## 如何使用本页

1. 先在 §0 与 W6 里定位你的场景属于哪条路径。
2. 进对应 W，按命令序列执行；需要精确签名/flag 时跳 [CLI reference](dp_driven-cli.md) 的权威表。
3. 每步做完，用该 W 末尾"自查不变量"对照 §3 根，确认没跳步。
4. 命令真相只有一处（CLI reference）；本页与 design §5/§7 描述流程与契约，**不复制命令表**。

> 本页是 install 侧的消费视图，随 skill 分发；design 页 `zj-dp-driven-skill-design.md` 仅在 §4/§5 留一句指向本页，契约与不变量仍以 design §3 为权威。
>
> 文中 `§N.N` 均指 design 页的不变式编号（reviewer 上下文，**不随 skill 安装**）。只读本页、拿不到 design 页的 agent：按每行括注里的语义自查即可，`§N.N` 供回仓核对时快速定位，不构成安装态的解析依赖。
