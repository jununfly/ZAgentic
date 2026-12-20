---
doc-kind: design
authority: primary
authority-id: design.dp-driven-skill
model-elements: [entity.design]
---

# zj-dp-driven 设计文档（定位与概要设计 · 基准）

> **本页性质：基准设计页（Phase-1/2/3a/3b/3c/4a 已落地）。** `zj-dp-driven` 的 §2 载体 schema、§3 全部
> `[定稿]` 不变式随 PR #306 落地；§4.0 init / §4.4 两层 claim（含单写者）/ §4.5 结算轮 / §5.2 两段式
> 收摊随 Phase-2 PR 落地；§3.6 F3 编排 optimizer + §4.2 内聚算分器随 Phase-3a PR 落地（种子-扩展贪心，
> 4 因子，`effort` 因无单位定义剔除）；§3.5 形态②③ 溯源（finding→新 finding / 新 task）随 Phase-3b PR
> 落地（`finding/task.derived_from_finding` 单父列，镜像 Q1(a)）；§6 可视化 R1-R6 随 Phase-3c PR 落地
> （stdlib Mermaid 文本后端，只读+确定，`dp_driven_viz.py`）；§4.4 **claim TTL / heartbeat 租约** 随
> Phase-4a PR 落地（`last_seen_at/lease_seconds` 列，`expired` 读时派生、绝不存储，§8 "heartbeat? 固定 TTL?" → heartbeat 租约）；§6 **R7 交互式 HTML 卡片** 随 Phase-4b PR #313 落地（`dp_driven_viz_html.py` 单文件 viewer，内嵌同一 `render()` Mermaid 文本 + node IR 快照，点击→右区卡片，只读零回写）；§9 **metric 采集** 随 Phase-4c PR #314 落地（`dp_driven_metrics.py`：sidecar 事件日志 + 5 指标算式 + 双记账审计；**阈值仍 `[未决]`**）；**Phase-4e（#342）** 落地 §9.1 汇集（`build_rollup`/`metrics rollup`/`dp_driven-calibration.md` 页/`report` 按批准拷贝取值）；**Phase-4d-fix** 修掉 code review 磁盘实测出的四条 wiring 缺口（过期租约不作用于 CLI 写路径、编排造的 claim 无租约、`viz --now` 对 `.mmd` 无效、step-2 marker 逃过收摊清理），落点见 §10 标 Phase-4d 的行；**W5 收口** 随本 PR 落地（`settle` 步委派 `settlement_run`，§4.5 的实现唯一性见 §4.5/§10）。
> 已实现的 `[目标]` 项升级为 `[定稿·已实现]` 并挂 `file:line` 锚点（汇总见 §10）。未落地的 `[目标]` / `[未决]`
> （§9 阈值与 optimizer 权重的实跑校准）维持原标记，待后续 Phase 回灌；**claim 租约默认值不在其中**——已按工程参数定性收口（§8 `[定稿]`）。**贯穿构建期的纪律**：dp-driven 按本页定位与功能模型**独立实现**，
> 不引用 `zj-wayfinder` / `zj-roadmap-driven` 的实现细节；旧 pair 只作 Human 卡壳时翻检的**参考资料**，
> 无继承意图、无兼容 shim、无 legacy 保留义务——Human 判 pair 参考价值耗尽时直接删除。`zj-composer`
> 与 dp-driven 的关系属独立讨论，本轮不预设。
> 标记约定：`[定稿]` = 本轮锁定的基线判据；`[目标]` = 已定方向、待实现的具体机制；`[未决]` = 明确留到下一轮；`[定稿·已实现]` = 该机制已在代码落地并挂 `file:line` 锚点（见 §10）。

## 1. 定位

> **[定稿]** 把一次复杂任务当作**动态规划（DP）在一张部分可观测状态图上的一次运行**：
> **规划 = 展开**未观测状态、**发现 = 从 findings 生成新状态**、**执行 = 推进 tickets 到终态**——
> 三者是**同一次编排调度循环（§4）的不同侧面**。过程态活在运行时 sqlite，
> **执行完即删除**；沉淀的是它引用过的一组 markdown，由 `zj-docs-ontology` 治理成长期文档。

**差异化判据**（相对任何"任务树/路线图"工具，也是**基准本身**立得住的硬标准——不靠与旧 pair 对比挣得合法性）：

1. **规划与执行一体**：不是"先 plan 后 do"的两段式，而是同一次 DP 迭代里展开 + 求解 + 回灌。
2. **过程即燃料**：状态图用完即焚，长期价值只在其引用的 md 语料——反"过程文档腐烂"。
3. **渐进披露 = DP 表压缩**：sqlite 只放图 / 索引 / 时间戳 / 指向 md 的引用；语义全在 scoped md 按需 pull。低 token 占用是一等设计目标。
4. **memoization 贯穿层二全局图**：finding 靠多归属共享处置结论（overlapping subproblem），ticket 靠全局唯一 + `blocks` 边辐射共享终态（单归属但完成事件跨 plan 生效）——两者合起来确保"已做的事不被重复编排"。

**DP 概念 → 本 skill 落点**：

| DP 原语 | zj-dp-driven 落点 | 承载实体 |
| --- | --- | --- |
| **状态图 · 层一（粗粒度）** | 每个 **task** 是一个状态；`tasks-state-graph` = task↔task 节点+边（规划分解、跨 task 依赖） | task |
| **状态图 · 层二（细粒度）** | 每个 **ticket / finding** 是一个状态；`ticket/finding-state-graph` = ticket/finding 节点+边（父子、`blocks` 依赖、`finding→ticket` 物化；finding 亦可派生 finding/task，见 §3.5） | ticket / finding |
| optimal substructure | 层一：task 完成由其 task-plan（层二区域）内 findings∧tickets 终态组合推出；层二：ticket/finding 完成由其依赖下游终态推出 | task ← task-plan ← ticket/finding |
| overlapping subproblem | **finding 多归属**：同一节点被多个 plan 引用 = 同一条观察被多路径需要；**ticket 全局唯一**：单归属但其 `blocks` 出边辐射跨 plan，完成一次 = 所有下游路径同时受益 | finding + ticket |
| memoization | **层二全局图（§3.6 F1）× 节点不复**：① finding 处置一次、跨归属传播（§3.5 多归属路径）；② ticket 全局唯一编号、终态是图上的单点事件、blocks 边自动跨区辐射（单归属路径）。两者共同构成"解一次、处处命中" | 层二全局图 |
| decision / action | ticket（原子动作，单归属，绑定 issue 或本地 md） | ticket |
| value function V | **编排 optimizer 的子集内聚评估**（非逐票排序，见 §4.2 / §3.6 F3）；参考值，不追求严谨（§8） | 算分器 |
| Bellman re-plan | **编排触发 → optimizer 选子集定序 → 执行 → 回灌新 items → 再触发**（§4.1–§4.6），带抢占 + 并发 + 热插 | 运行时循环（§4） |
| top-down（自顶向下展开） | 从 destination 的 scoped context 递归生成 tasks/findings | 规划 + 发现 |
| bottom-up（自底向上收敛） | 叶子 ticket 完成上推 task-plan → task 终态 | 执行收敛 |
| 在线 / 部分可观测 DP | 新 finding 可无归属 → 未来新建 task 编排它（fog 毕业） | orphan finding |

> **[定稿] DP 是两层嵌套，不是单层。** 外层在 `tasks-state-graph` 上对 task 递归；内层在每个 task-plan
> 的区域内对 `ticket/finding-state-graph` 递归。一个 task-plan 正是"外层的一个状态节点 = 内层的一个子问题
> 区域"的对应点。两层的连接拓扑见 §3.6：内层图全局一张（F1）与外层边为内层跨区边商图（F2）均已 **[定稿]**；
> 仅"编排 optimizer 的算分器具体实现"（F3，§3.6）留 §8 待定。

## 2. 功能模型：五实体

> **[定稿·已实现]** 字段级 schema 已落地（`dp_driven_carrier.py:59` `_SCHEMA`，各表见 §10）；实体语义与关系如下。状态列一律
> 取四态词表：`未完成 / 被阻塞 / 已完成 / 已放弃`，其中 `被阻塞` 为派生态、不落库（§3.2）。

| 实体 | 角色（DP 语义） | 关键属性 | 索引 / 归属 |
| --- | --- | --- | --- |
| **task** | **层一状态节点**（粗粒度） | `name`（据 scoped context 总结的简单清晰 self-explain 一句话）、`created_at`、`completed_at`、**scoped context**（md）、**scoped memory**（md） | 自增 `0,1,2…`；`status` **不存储、查询派生** |
| **task-plan** | task 的求解计算单元 = **层二状态图的子问题区域** | 编排一组 findings + tickets（运行时可增删改）、到终态时的简洁总结 | 与 task **1:1**（索引即 task 编号）；`status` **存储**（唯一状态源，见 §3.1） |
| **finding** | **层二 memoized 子问题状态节点** | 原子化、彼此不耦合的观察/发现（结论 / 灵感 / 新问题 / 新细节 / 遗漏细节皆可是）；**不预设已成结论或已可执行**（详见 §3.5）；新发现即追加；关联 scoped md 存放其内容与处置记录（[定稿·已实现] `md_path` `dp_driven_carrier.py:79`；处置标态+摘除 `dp_driven_model.py:234`；派生子 finding 的溯源列 `derived_from_finding` `dp_driven_carrier.py:79`，见 §7 Q1 扩展）。携判别列 **`kind ∈ {observation, guardrail}`**（默认 `observation`）——两型生命周期相反，详见 §3.5「发现分两型」[定稿]（护栏型尚未落码，锚点随实现 PR 补） | 自增 `0,1,2…`；可归属 **0..n 个 task-plan**；可无归属（orphan，待未来 task） |
| **ticket** | **层二原子动作状态节点** | 绑定 github/gitlab issue 或本地 md；`json-string` 内 kv 记录；ticket↔ticket 有**父子关系 + 依赖关系**；`derived_from_finding`（见 §7 Q1）；关联 scoped md 存放其详情与执行记录（[定稿·已实现] `md_path`/`kv` 列 `dp_driven_carrier.py:94`；执行记录回灌随 Phase 2） | 自增 `0,1,2…`；同一时间**只归属一个 task-plan**（单归属） |
| **存储（carrier）** | DP 表的物理之家 | sqlite（仅过程信息）+ 同目录一组 md（长期语料） | 落点**由 Human 指定目录** |

> **[定稿] 术语——available pool**：`pool = { s ∈ 层二全局图（tickets ∪ findings）| s.status = 未完成 ∧ s 未被任何 in-flight plan 收纳 }`。
> 它是**派生视图**（由 ticket/finding 的 `status` + 其 `plan_membership` 引用集合算出），不是一等实体、不单独存储。
> §4 编排循环的"输入"即为 pool 的当前快照。

## 3. 状态规则与核心不变式

### 3.1 状态单一来源（一致性根）
> **[定稿]** 过程状态分**三级**，每级只有一个存储点，越往上越派生：
> - **层二原语**：ticket / finding **各自存储**自身生命周期状态（这是唯一被人工/agent 直接写的底）。
> - **层二区域 → 层一交界**：**task-plan 存储**其生命周期状态（`未完成 / 已完成 / 已放弃` 显式，`被阻塞` 派生）。
> - **层一投影**：**task 的状态一律由查询派生**，绝不落库。
> 动机：杜绝同一语义出现互相矛盾的副本——尤其 task 与其 task-plan 不双写。

### 3.2 被阻塞一律派生、从不存储
> **[定稿]** `被阻塞` 是计算态，不作存储列，且**在两层图上各自派生、语义同构**：
> - **层二 ticket / finding 被阻塞** ⇔ 其在 `ticket/finding-state-graph` 上的 `blocks` 依赖上游未到 `已完成`
>   （父子关系**不**自动阻塞，只有依赖边阻塞）。
> - **层一 task-plan / task 被阻塞** ⇔ 由 §3.6 F2 的**商图**派生：外层依赖边 = 内层跨区 `blocks` 边的投影，故阻塞的
>   **唯一真相源在内层**（外层无独立的 `blocked` 存储）。
> - 无阻塞来源时该字段**缺席**（不写 `false`），以免制造可漂移的副本。

#### 3.2.1 外部 / 非图内阻塞的处置（不破坏派生 blocked）
> **[定稿]** 若阻塞源**不在依赖图上**（例："等第三方回复"、"等 Human 签字"、"等运维开通权限"），按下列**优先级**处理——
> 目标始终是不引入第二真相源、不把 `blocked` 从"派生"退化为"部分存储"：
>
> 1. **节点化（首选）**：建一个 finding / ticket 节点表示该外部等待（比如 `ticket-7 "等供应商回复 API 限额"`），
>    让别的节点通过 `blocks` 边依赖它。它仍是"上游未到终态"，被 §3.2 派生规则天然覆盖，
>    **不新增任何存储字段**。外部状态变化 = 该节点状态变化，单一源不变。
> 2. **`external_hold` 字段（次选）**：仅当"节点化"成本过高（例：临时性极强、不值得占一个 memo 位）时，
>    给 ticket / finding 加一条**独立正交**字段 `external_hold: reason | null`——
>    **绝不并入 `blocked` 语义**。展示态由 `shown_blocked = derived_blocked ∨ (external_hold ≠ null ∧ status = 未完成)` 合成（**[定稿·已实现·修订]**：终态项的残留 hold 是历史事实、非 live wait，故不投影为 blocked；raw `external_hold` 字段仍正交保留，仅投影口径按 status 收窄。两层同规则——终态 plan 与已完成成员上的残留 hold 同样不计入 `plan_shown_blocked`）；
>    存储与语义上两套来源**始终可区分**（`derived_blocked` 是图上事实，`external_hold` 是世界事实的旁路注记）。
>    外层 `shown_blocked` 由**两条正交路径**合成：
>    - `derived_blocked`（plan/task 级）：沿 §3.6 F2 商图规则从内层 `blocks` 边投影；
>    - `external_hold`（plan 级聚合）：`∃ 该 plan 内任一 item 的 external_hold ≠ null`（取 any，非边投影）。
>    两条路径结构不同、语义独立，合起来才得 plan/task 的 `shown_blocked`。
>
> **禁止**：把外部阻塞**直接写入** `status = 被阻塞`。那会让 `blocked` 从"纯派生"退化为"部分存储 + 部分派生"，
> 破坏 §3.1 的单一状态源——正是本设计根除的目标。

### 3.3 task 派生投影（示例规则）
> **[定稿·已实现]** task.status 由 1:1 的 task-plan 投影（"派生"性质 `[定稿]`，规则已落 `dp_driven_model.py:423` `task_view`，锁测试 `test_dp_driven_model.py:46`）：
> `已完成 ⇔ plan.status = 已完成`；`已放弃 ⇔ plan.status = 已放弃`；`被阻塞 ⇔ plan 派生 blocked`；
> 否则 `未完成`。

### 3.4 所有权不变式
> **[定稿]**
> - **ticket 单归属**：同一时刻一个 ticket 只属于一个 task-plan。若两处都需要同一执行 → 说明它其实是**共享的
>   finding**，应先以 finding 表达、再由 finding 按 §3.5 处置出各 plan 各自的下游（常为 ticket，亦可为新 finding/task/细节）。
> - **finding 多归属**：一个 finding 可同时挂在多个 task-plan 上；这是 overlapping subproblem 的落点。

### 3.5 处置与 memoization 不变式
> **[定稿｜finding 含义钉死]** finding 是一条**原子化、彼此不耦合的观察/发现**，形态可以是：调研得出的结论、
> **灵光一闪的想法**、**新发现的问题**、**新发现的细节**、或**此前 miss 的细节**。
> **不得**把 finding 默认成"已确定的观点/结论"或"马上就能转化为行动的东西"——它常常只是**待加工的原材料**，
> 本身可能催生更多 finding 或新 task。（呼应 §2 关键属性。）

> **[定稿｜"已完成" = 已处置，不等于已变成行动]** finding 的 `已完成` 表示它**已被处置(dispositioned)一遍**：
> 内容落进其 scoped md，且下游后果按 finding 的**实际形态**分派，可能是
> ① n 个 tickets、② 新 findings（新问题拆出的子问题）、③ 新 task（灵感开辟的新区域）、
> ④ 仅回写进某 task 的 scoped context/memory 的细节、⑤ 判定无关而 `已放弃`。
> **产出 tickets 只是其中一种**；不存在"每个 finding 都必须 / 即将转成 tickets"的预设。

> **[定稿｜finding 的 memo 路径 = 处置一次 + 跨归属传播 + 之后只读复用]** 因 finding 多归属（§3.4），处置必须**跨归属传播**，
> 才等价于 DP"填 memo → 后续 call site 全命中"：
> 1. 某 task-plan 推进时**首次触达** finding1（finding1 现同时挂 plan1、plan2…）。
> 2. 与 Human/agent 一起**处置** finding1：按上述形态产出下游（tickets / 新 findings / 新 task / scoped 细节），
>    并把下游**分派到每一个引用它的 plan 的合理位置**（各 plan 后续需求不同）。
> 3. **从所有归属它的 plan 中摘除 finding1**、标 `已完成`（或 `已放弃`）；结论/内容存于 finding1 的 scoped md。
> 此后任何 plan 复用 finding1，读的是它的 memo（已落地的下游 + 结论），**不重跑**。
> 少 (2) 的分派 → 某 plan 依赖断链；少 (3) 的摘除 → 会被重复处置，违背 memoization。
> finding 的 `已完成` 与"其 tickets 自身完成"**解耦**：处置只表示"已分派下游"，其价值由**下层** tickets /
> 新生成的 finding 继续承载（见 §4）。

> 例（**仅一种形态**：结论 → tickets）：finding0「Kafka 3.6 是否原生支持 Schema Registry」同时挂 plan-A/plan-B；
> 查证得"支持" → 物化为 `ticket-A1`（选型结论）+ `ticket-B1`（schema 走 Confluent），finding0 从两 plan 摘除、标完成，
> plan-B 后续直接读 memo、不复查。**其余形态**（灵感 / 新问题 / 遗漏细节）处置产物不同，按上 ①–⑤ 落。

> **[定稿｜memoization 不只属于 findings]** 上面描述的是 finding 的**多归属 memo** 路径。memoization 的"重叠→只解
> 一次→处处命中"效应同样落在 **tickets** 上：层二图全局一张（§3.6 F1），每张 ticket 是**全局唯一节点**——无论
> 它由编排 plan 时直接生成、从 parent-ticket 拆解而来、还是由 finding 处置后转化而来，完成一次即通过 `blocks`
> 出边对所有下游（散布在不同 plan 区域）同时生效，无需重复执行。两种路径合起来才完整表达了 DP 的
> "overlapping subproblem → memo table"语义：**finding 靠多归属共享、ticket 靠全局唯一 + 边辐射共享**。

> **[定稿·已实现｜发现分两型：观察型 observation vs 护栏型 guardrail]** 上方 memo 路径（处置一次→跨归属摘除→只读复用、不重跑）定义的是**观察型**发现。另有一类发现并非"待解子问题的观察"，而是**贯穿全 run 的护栏 / 边界约束**（某函数为何留 Python、某阈值不得 promote、某排除项的判据）：按 DP 语义它属*塑造状态转移的常驻事实*、不是被 memo 的已解子问题，故与观察型**共用 finding 节点、分一条相反的生命周期**——
> - **判别列**：finding 携 `kind ∈ {observation, guardrail}`，默认 `observation`（既有 finding 与调用零改）。取名 `guardrail` 而非 `constraint`，为避开 ZJ-CONTEXT 既有 `kind: constraint`（context-entry 非功能约束）与 `RC`（关系约束）的三重撞名，与历史 `constraint → RC` 的消歧处置同口径。
> - **生命周期相反**：护栏型**不入 available pool、不被 settlement 吸收**（它不是待收纳的未解工作项，见 §2 pool 派生 / §4.5）；`is_complete()`（§5.1）只看 plan，本就不受其未处置影响。
> - **处置 = 显式退役、非自动摘除**：护栏型停 `未完成` = active；`dispose_finding` 对护栏型**默认拒绝**（错误码 `E_GUARDRAIL_NOT_DISPOSABLE`），须显式 `force` 才"标态+摘除" = 退役。复用 §5.2 closeout 的 explicit-force 范式，且仍 lock-free（§3.5 处置不设 claim）。
> - **不得作 `blocks` 前驱**：护栏型永不 `已完成`，作依赖会造成下游永久阻塞 → 由 `validate()` 检出为一致性违例（错误码 `E_GUARDRAIL_NOT_PREREQ`，§3.2 blocked 派生对护栏型的限定）。写入侧 `add_blocks` 不强制拦截（护栏是护栏、不是任务，可被引用），收口/CI 的 `validate` 兜底。
> - **可视化**：§6 护栏型在**原位加角标**（`guardrail` class + `⟐` 标记），退役（已完成/已放弃）回落 done/abandoned 色仍带角标；未挂任何 plan 的护栏型单列 `CONSTRAINTS` 子图，**不**混入 R4 orphan「待收纳」桶；不改 F1「共享发现各区各画一次」视图口径。
> - **durable 归宿**：护栏内容天然持久，`closeout_export_summary`（§5.2）**单列一节**列出护栏型及其 scoped md、标注"须提升为 durable 决策记录（ADR / 架构页）"——衔接 §5.3「只有 md durable」，构成"carrier 内常驻、收口时毕业"的闭环（与 #326 P1 corpus 交接协同）。
> - **schema（无迁移）**：carrier `finding` 表增列 `kind TEXT NOT NULL DEFAULT 'observation'`，仅加进 `CREATE TABLE`。carrier 是「执行完即删」的过程态（§5.3），**不支持跨版本旧库续跑**，故不做 `ALTER`/软迁移——旧 carrier 读出缺列属预期外，由 §5.2 closeout 删除兜底。
>
> 本节仅定稿设计；`[定稿·已实现]` 标与 `dp_driven_*.py:NN` 锚点**随实现 PR 一并挂上**，本 PR 不动代码、不产行号漂移。

### 3.6 两层状态图的关系（嵌套 / 连接拓扑）
> **[定稿]** 存在两层：层一 `tasks-state-graph`（task↔task），层二 `ticket/finding-state-graph`（ticket/finding↔ticket/finding）。
> 每个 task-plan 是"层一节点 ↔ 层二一片区域"的对应。连接拓扑已据「finding 多归属」与「状态单一来源」两条不变式收口：

- **[定稿 F1｜内层图 = 全局一张]** 层二是**单一全局** `ticket/finding-state-graph`；task-plan 是其上选出的**子区域**
  （区域内 ticket 集互斥、finding 集可跨区重叠）。共享 finding 是**同一个节点**、绝不按 plan 复制 → memoization 成立。
  - **存储后果**：节点的 plan 归属是多对多引用；删除/裁剪按**节点**处理，不按 plan 边界。
  - **可视化后果（取巧，详 §6）**：某 finding 同时出现在多个 plan 区域时，各区各画一次并加"重叠"角标 + 异色，
    本视图**不**追求表达"该 finding 究竟与哪些 plan 重叠"的全局连线。

- **[定稿 F2｜外层边 = 内层跨区边的商图]** `tasks-state-graph` 的依赖/`blocks` 边是**投影、不独立存储**：
  存在 task A → task B 的依赖边 ⇔ 层二中"A 区域内某 ticket/finding"依赖"B 区域内某 ticket/finding"。
  - **单一真相源**：依赖唯一记录在层二 `blocks` 边；外层 `blocked` 由 §3.2 派生 → 两层不会各有一套阻塞真相。
  - **回灌跨层**：内层 ticket 完成 → 满足跨区边 → 外层对应 task 自然解锁，无需手写外层边。
  - **[边界]** 此处"外层边"仅指**依赖 / blocks** 语义；top-down 展开产生的 task **父子包含**关系是另一回事，不参与 `blocked` 派生（属规划结构）。

- **[定稿·已实现 F3｜值函数 V 的角色重定义]**（Phase-3a 落地，见 §10）旧框架问"V 选下一个 plan / ticket"；
  §4 编排调度模型下这个问法不成立——plans 由 optimizer 按需创建/热插、多 plan 可并行、plan 内次序由 blocks
  拓扑约束决定。V 的实际角色 = **编排 optimizer 评估候选子集的内聚得分**（"选哪批 items 做本轮最优"），非逐票
  排序。Phase-3a 采用**种子-扩展贪心**（`dp_driven_optimize.py`），内聚 = 连通性，算分因子取 §8 候选中的
  **4 个** `关联密度 / 切割面 / 解锁度 / 未标时长`；**`effort` 剔除**——§8 未定义其单位，纳入需新增存储列、
  与 §3.1 状态单一源冲突，待 §9 实跑数据出现再议。`suggest()` 纯只读、从不落库（建议≠状态，§3.1）。

## 4. 运行时循环（编排调度）

> **[定稿]** DP 主循环发生在**编排层**——每轮从 available pool 选出高内聚子集、定内部拓扑序、产出一个 task-plan。
> 这不是"V 逐票排序"，而是**带抢占 + 并发 + 热插的编排调度循环**，直到 §5.1 完成判据成立。
>
> 消费侧"场景 → 命令序列 → 不变量自查"的全景图见 install 侧 `skills/codebase-docs/zj-dp-driven/references/dp_driven-workflows.md`（#378）；本页 §4/§5 只定契约与状态语义，不复述命令编排。

### 4.0 初始化（destination → task0 → pool bootstrap）

> **[定稿]** 启动 `zj-dp-driven` 时的 bootstrap 序列：
> 1. **Human 给出 destination 描述**——一句话或一小段，说明这次 DP 要到达什么终态。
> 2. **agent 据此生成 task0 的 scoped context**——destination 落成 task0 的 scoped context md，成为后续所有展开的
>    顶层参照。
> 3. **首批展开**——agent 基于 destination 做初步分析，生成首批 tickets 和 findings 入 available pool。
> 4. 进入 §4.1 编排主循环（首次触发条件 = "pool 非空 ∧ 无 in-flight plan"）。

### 4.1 编排触发

编排不是线性 round-by-round，以下任一条件均可触发一次新编排决策：

| 触发源 | 说明 |
|---|---|
| 新 items 出现 | ticket 执行涌现、finding 处置产物、Human 手动添加 |
| 当前 plan 被阻塞 | §3.2 派生 blocked → 编排器自然跳过该 plan，选其他可行 plan 顶上（阻塞式抢占） |
| 优先级抢占 | Human/agent 判定当前 in-flight plan 不是最该推进的 → **释放 plan claim**（不新增第五态，status 仍 `未完成`），另开新 plan；旧 plan 之后可被重新 claim 续接 |
| agent 空闲 | 一个 agent 交完手头 tickets → 触发"有没有可编排/可 claim 的下一步"检查 |

### 4.2 编排决策（DP 的"转移"）

```
输入：available pool（未被任何 plan 收纳的 tickets + findings）
      + in-flight plans（已 claim 且未终态，可热插）
      + 层二全局图拓扑（§3.6 F1）

优化目标（判据 = MVP / 强关联性 / 高内聚性）：
  从 pool 选出子集 S，使 S 内部关联度最高、对 pool\S 切割最小、
  且 S 的产出本身构成一个可交付最小增量（MVP）。
  确定 S 内部的拓扑序（由 blocks 边约束，无约束段标注为"可并行"）。

输出：
  ① 新建 task-plan（S 成为其内容），或
  ② 无可行子集 → 触发结算轮（§4.5），或
  ③ 部分 items 热插到已有 in-flight plan（见 §4.3）
```

> **Phase-3a 实装**：`dp_driven_optimize.suggest`（种子-扩展贪心，内聚 = 连通性）；模型只读输入 helper
> `dp_driven_model.py:1143` `in_flight_plans`；CLI `suggest` / `orchestrate --execute`。逐条锚点见 §10。

> **[定稿] optimizer 的路由决定权**：新 items 入 pool 后，由 optimizer 在每次触发时决定其去向——
> 热插到匹配的 in-flight plan（若高关联且无阻塞），或留在 pool 等待后续轮次的新 plan 编排。
> agent 执行期的局部判断（§4.3）是补充路径，不取代 optimizer 的全局路由。

> **[定稿] 算法复杂度约束**："从 pool 选高内聚子集"本质是 densest-k-subgraph 变体（NP-hard）。
> optimizer **使用贪心 / 局部启发式**（§1 差异化判据 3 "少 token、不追求严谨"），**绝不做穷举或精确最优搜索**——
> 实现者不得将"最优解"读为数学最优；它是参考排序 + 可解释的人类确认。

### 4.3 热插（plan 非不可变合同）

> **[定稿]** in-flight plan 允许被追加 items——新 ticket/finding 若**高关联且无阻塞**，可热插到匹配的 in-flight plan，
> 无需等它结束后重新编排。
>
> **`#371⑤` 优化器热插资格（§4.2）**：optimizer 的 hotplug 目标必须是**持 live Plan Claim 的 in-flight plan**——
> `in_flight_plans(epoch)` 剔除未认领 / 租约已过期的 plan（执行追加的 agent 无需是持有人）；仅有 `external_hold`
> 的票**仍可归入**（等待解除），但 `rationale` 标『含外部等待』而非『无阻塞』。此约束只作用于 optimizer 路由，
> §4.4 的 agent 执行期直接 add（lock-free，不需 plan claim）不受影响。

判定"高关联且无阻塞"由**两者互补**：
- **optimizer 批量检查**（全局视野）：每次编排触发时，optimizer 同时审视 pool 与 in-flight plans，把适合归入已有 plan 的 items 直接热插。
- **agent 执行期追加**（局部信息）：agent 在推进 ticket 过程中发现"这件事该归当前 plan"→ 直接 add（不需 plan claim，见 §4.4 锁规则）。

### 4.4 并发与锁（两层 claim）

> **[定稿]**

| 锁层级 | 粒度 | 作用 | 释放条件 |
|---|---|---|---|
| **plan-level claim** | 一个 agent 持有一个 plan | 防两个 agent 同时对同一个 plan 做**重编排**（re-optimize 其结构） | plan 终态 / 主动释放（优先级抢占时） / agent 会话结束 / **超时释放**（`[定稿·已实现]` Phase-4a heartbeat 租约 + Phase-4d-fix 把时钟接到 `task status` / `orchestrate --execute` 两条写路径，`expired` 读时派生、`epoch` 由调用方注入，见 §10） |
| **ticket-level claim** | 一个 agent 持有一张 ticket | 防两个 agent 重复执行同一张 ticket | ticket 到终态 / agent 释放 / **超时释放**（`[定稿·已实现]` Phase-4a，Phase-4d-fix 起 `ticket status` 亦按注入时钟判过期，同上） |

**不受 claim 约束的操作（lock-free）**：
- **finding 处置**：幂等，任何 agent 可直接处置（摘除 + 标态 + 分派下游），即使被触及的 plan 被另一 agent claim——因为 finding 是多归属全局节点，它的处置不是"修改某个 plan 的编排结构"，而是"更新层二图的一个节点 + 从其所有归属 plan 中摘除"。
- **热插 add**：向 in-flight plan 追加 items 不需要 plan claim（见 §4.3）。

> **[定稿] 并发原子性保证**：finding 处置和热插 add 的原子性由 **carrier 单写者**保证——
> sqlite 的串行化写入天然确保"同一 finding 不会被两个 agent 同时处置成功"（第二个写入读到已摘除状态即 no-op）。
> 无需额外分布式锁或乐观并发控制。若未来引入并行写（如 WAL 并行写多连接），需重审此假设。

> **[定稿 · 独席用法不新增语义]** 单执行者 + Human 直发时，claim/lease 的门与 renew 是纯 ceremony（并发控制层，
> 与图语义正交）。`--solo`（#327 P2）只是**参数糖**：在调 model 前翻译成既有默认（claim→`--no-lease` 钉死租约、
> status→`agent=None` 走 §3.5 Human direct），矛盾组合（solo+`--agent` / solo+非默认 `--lease-seconds`）按 usage
> 拒。**它不引入 carrier profile、不折叠 ticket 门到 plan 门**——故 §4.4「两层 claim 独立」[定稿] 原样保持。若日后
> 出现 flag 表达不了的跨命令一致默认，再议升为 profile（届时才触及本节）。

> **[定稿 · release 判别只显式化、不改布尔语义]**（`#347②` · observability，**不设 gate**）`release()` 的三态
> 本就互可区分——`True`＝释放了一条在租 claim、`False`＝无状态可释放（幂等 no-op，§4.1 优先级抢占据此保留）、
> wrong-owner＝抛 `E_CLAIM_NOT_OWNER`。本项**不动 `bool` 返回、不动抛出**，只把「判别」落成显式业务码：只读
> `claim_release_reason(kind, ref_id, agent, force)` 逐字镜像 `release` 分支谓词返回 `released` / `no_claim` /
> `not_owner`，CLI `release` 输出与事件行携带 `reason`。`claim_release_reason` 是**只读**成员（`test_dp_driven_cli_contract.py`
> 归入 `READ_OR_NO_LOCK`），与 `release` 的一致性由 `test_dp_driven_claim.py::ReleaseOutcomeDiscrimination` 的
> **全矩阵漂移锁**守死（含此前无测的 no-claim→`False` 幂等锁），非靠注释。§4.4「两层 claim 独立」不受影响。

> **[定稿·已实现 · 容器 claim（#347① · 默认不设 gate）**] **父 ticket** 的 live ticket claim 以 `covers=True`
> opt-in 后，沿 `parent_id` **覆盖整棵 fan-out 子树**：持有者可读写其中**无自身 claim 的子票**，**免逐片 claim/renew**
> （子票无独立 claim 行，`renew` 容器一次即延长全子树覆盖）。语义**只在 ticket 层内部**发生——`container_owner(ticket_id, epoch)`
> 是只读派生（沿既有 `parent_id` 列 + claim 行 `covers` 旗标计算，**容器覆盖本身不落新列**，守 §3.1/§3.2 反漂移），
> 只消费 `CLAIM_TICKET` 祖先，**从不读 plan claim**——故 §4.4「两层 claim 独立」[定稿] 依旧成立（本项**没有**折叠 ticket 门到 plan 门，
> 是父 ticket→子 ticket 的层内关系，与被 `--solo` 那条"不折叠 plan/ticket"的边界互不冲突）。抢占方向锁死：子票若被他人
> **直接 claim**（有自身 **live** claim），容器**不**越权（`_require_claim_free_or_mine` 先检子票自身 claim：同持有者或 live 他人
> 即按既有规则裁决）；但子票的直接 claim **一旦过期即惰性**——`#371⑥` 起视同「无直接 claim」，**回落容器判定**，故一个陈旧 claim
> 行不再掩蔽 live 容器的保留（容器分支在 `existing is None` **或过期**的 free 子票上生效）；容器租约过期 ⇒ 覆盖自动失效（`container_owner` 内 `_is_expired` 按注入
> `epoch` 判定）。`covers` 旗标存于 claim 行（非 ticket 行）；plan 层 claim 携带 `covers` 为 no-op。锁测试
> `test_dp_driven_claim.py::ContainerClaim`（持有者可写 / 他人被挡 / 自身 claim 抢先 / 未开 covers 不覆盖 / 过期失效 / 嵌套子树 /
> plan 层 no-op），`covers` 往返持久化锁在 `test_dp_driven_carrier.py::test_claim_round_trip`。

### 4.5 结算轮

> **[定稿]** 当 optimizer 判定 pool 中**再也凑不出满足内聚阈值的子集**（剩余 items 互相低关联、散乱），
> 触发结算轮：一个特殊 task-plan 收纳 pool 中**所有**未解决 tickets + findings，次序退化为主线顺序（blocks 拓扑
> 优先、其余按编号递增），逐个处理，不做内聚性优化。
>
> **[定稿·已实现] 依赖环闸门（`#371` ①）**：blocks 图必须是 **DAG**——「其余按编号递增」只在 pool **无环**
> 时成立；一旦 pool 内部 blocks 成环，拓扑排序剩下的节点是**环本身**而非「低关联散件」，把它们当执行序是错的。
> 故三道 `E_CYCLE` 防线：`add_blocks`（`:300`）写前用 `_blocks_path` 判「新边 `from→to` 是否闭合已有路径
> （即 `to` 已可达 `from`）」，成环即抛 `E_CYCLE` + 环路径且**不落半条边**；`validate`（`:933`）检出存量
> （fork / 手改带入）环报 `E_CYCLE`；`settlement_run`（`:558`）先对 pool 内子图检环、有环则**拒绝建 Plan**，
> 不再落到 `_topo_order_pool` 的 leftover 兜底。锁测试 `test_dp_driven_cycle.py`（含 diamond 不误判 / finding↔ticket 跨型环）。
>
> **claim 语义**：结算轮不再被 re-optimize，因此 **plan-level claim 退化**——任何 agent 可直接领取其中的 tickets
> （只需 ticket-level claim），无需独占整个结算 plan 的编排权。
>
> **[定稿·已实现] 实现唯一性**：结算轮只有 `dp_driven_model.py:578` `settlement_run` 一处实现。`settlement run`
> 命令与 optimizer 的 `settle` 步是它的两个入口（W5 收口，此前后者自带一份手写 claim/放置逻辑）；
> `Step.items` 因此**只是预览**，权威是调用时的 live pool。二者可等价的前提——`suggest` 每轮至多产出
> `new_plan` 与 `settle` 之一、且 hotplug 步先被应用——由 `test_dp_driven_wiring.py:288` 锁死。
> 详见 §10。

### 4.6 终止与收摊

```
所有 task 到终态（§5.1）
  → 总结呈现（含结算轮）
  → Human 标注：结算轮完成状态 + 整个 dp-driven 完成状态（两个独立 gate）
  → §5.2 两段式收摊（治理 md → 删 sqlite）
```

### 4.7 保留的性质

- **渐进披露**：每一步只载入"焦点 plan + 其祖先链 + 关联子图"上下文；items 正文按需从 scoped md 拉。
- **回灌的机械性**：ticket 终态沿层二图边传播 → plan 内成员全终态 → 触发总结 → task 沿层一商图投影（§3.6 F2）。
- **memoization 贯穿**：finding 处置一次处处命中（§3.5）；ticket 全局唯一、完成即辐射所有下游路径——两种路径合起来让"已做过的事不被重复编排"。

## 5. 存储与生命周期

### 5.1 完成判据
> **[定稿]** **所有 task 均到终态（`已完成` 或 `已放弃`）⇔ 整个动态规划完成。** 无"部分完成即收摊"的中间态。

### 5.2 两段式收摊（Q4=a）
> **[定稿]** 完成判定后按固定顺序，且**过程 sqlite 在治理期间仍可读**：
> 1. **导出关系快照**：agent 将层二图中的关键跨 plan 依赖、finding 多归属映射、物化链路等**结构性关系**
>    摘要为一份"process-summary.md"落进同目录——确保即使治理者未主动查图，也不遗漏非显式关联。
> 2. **治理 md**：Human 用 `zj-docs-ontology` 对本目录那组 md（含上述快照）做文档治理——此时 sqlite 仍在，
>    治理可引用过程图补 doc-map。
> 3. **删除 sqlite**：治理完成后，过程态 sqlite 直接删除（它是"燃料"，不是"档案"）。
> 理由：若先删再治理，治理阶段就丢失了过程图这份证据源；若不导出快照，治理者只看各独立 md 可能遗漏跨 md 的
> 隐含关联结构（因为 sqlite 的 blocks 边 / plan membership 不会自然出现在单篇 md 里）。
>
> **[定稿·已实现 · 修订]** **corpus 交叉校验（advisory，非 gating）**：marker 自声明 `corpus`，本 skill 把它与
> carrier 目录实际 `.md` 集合按 basename 比对，报 `missing_on_disk` / `undeclared_md` / `corpus_absent` 信号
> （`closeout_audit_corpus`，经 `closeout check`/`delete` 以 `corpus_check` 字段 + stderr `WARN` 呈现）。**它永不
> raise、永不阻断删除、不新增错误码**——门仍是 `is_complete + marker 存在 + governed_at`。这与 §5.3 权威边界一致：
> marker 由 zj-docs-ontology own、dp-driven 只读自家目录做本地一致性提示；「未被目标 docs map 覆盖」的
> `UNGOVERNED_CORPUS` 因需读 `docs/` 而**归 ontology**，不在本 skill（避免破坏 runtime closure）。
>
> **[定稿·已实现 · 修订]** **corpus 三种终态契约 + marker 治理抓手（#348）**：收口语料只有三种正当结局
> ——①**提升 durable**（须**先**登记进消费仓库 docs map 再保留，否则 ontology `UNGOVERNED_CORPUS` 逐页命中；
> 若 kept 却未写进 marker `corpus`，本地 `undeclared_md` 命中）②**抽取价值后删**③**直接删除**（后两者文件离开目录，
> 两信号静默）。「看似①实则 map 未覆盖」= stranded，正是 `UNGOVERNED_CORPUS` 的条件；补救是补登记 / 改判②③后再删，
> 绝不"仅凭 signal 删"。契约正文见 `dp_driven-closeout.md`「Corpus terminal states」。marker 新增**可选** `audit_ref`
> （ontology 报告路径/URL/hash），经只读 `dp_driven_model.py:1242` `closeout_audit_provenance` 以 `closeout check`
> 的 `provenance` 字段 + stderr `NOTE` **advisory 呈现**——缺失不新增错误码、不改 exit code、门（`is_complete +
> marker 存在 + governed_at`）不变；dp-driven 绝不重算/核验 hash（避免与 ontology hash 规则耦合，守 §5.4 边界）。
> **不实现 `closeout extract`**：#336 的 `UNGOVERNED_CORPUS` 已机械化「无人认领」缺口，`extract` 要新增跨 skill
> proposal 数据面、与 runtime closure 冲突，另案处理。

### 5.3 权威边界（继承的硬纪律，不复述旧 pair）
> **[定稿]**
> - **sqlite 内容不应被任何长期文档引用**——它是可删的过程态，引用它 = 引用一个注定消失的东西。
> - **只有同目录那组 md 是长期文档语料**；sqlite 内的过程信息**单向引用**这些 md 与其他长期文档。
> - 依赖方向：`sqlite 过程图 → 结构化 md →（经 ontology 治理后）长期文档`。节点/票的终态只表示**过程状态**，
>   不是产品/架构/正确性的证据。

### 5.4 过程态落点纪律
> **[定稿]** 目录**由 Human 指定**，skill 绝不默认 `~/` / 仓库根 / cwd。sqlite 进程以**当前用户权限**运行，
> **绝不写指定目录之外**——这是唯一的隔离边界（无网络、无凭证）。**[未决]** 与既有过程区约定
> （`docs/plans/`、`tmp/skills-outputs/`）如何并存——留 §8 统一谈，本轮不预设、不写死路径。

## 6. 可视化呈现（概要）

> **[定稿·已实现（左区 + R1-R6 + R7 右区）]** 一张视图，分两区（左区随 Phase-3c、右区随 Phase-4b 落地）：
> - **左区**：全局 DAG，**两层同屏**——层一 `tasks-state-graph`（task→task-plan），层二 `ticket/finding-state-graph`
>   （plan 内 tickets & findings 的父子/依赖/物化边），节点带简单状态标记；**无 task-plan 关联的 findings（orphan）
>   排在该区下方**，与主图分离呈现。
> - **[定稿] claim 可视化区分**（承 §4.4 / Q8）：被 agent claim 的 in-flight plan 与释放 claim（暂停）的 plan
>   在视觉上有明确差异（如实线边框 vs 虚线 / 高亮 vs 灰化），让 Human 一眼识别"哪些在推进、哪些挂着"。
> - **右区**：点击左区任一元素 → 以**卡片**展示该元素的详细信息（含 scoped context/memory 引用、物化关系、时间戳）。
> - **[定稿] 共享 finding 的取巧渲染**（承 §3.6 F1 全局内层图）：一个 finding 归属多个 task-plan 时，各区**各画一次**
>   并加"重叠"角标 + 异色；本视图**不**画"它与哪些 plan/区域重叠"的全局连线，也不追求表示重叠对象是谁。
> - **[定稿·已实现]** 渲染后端 = **Mermaid `flowchart TD` 文本**（stdlib 零依赖；`dp_driven_viz.py`
>   `render / render_to_file`，CLI `viz DB [--out]`）。选它而非静态 HTML+vendor JS / Graphviz dot / 终端 ASCII，
>   理由：零依赖、输出可 grep 成失败测试、GitHub/VSCode 直接渲染，且**不向旧 pair 的 viz/ 形状靠拢**。
>   R1-R6 契约 + classDef 见 `dp_driven-viz.md`；纯只读、确定性（`test_dp_driven_viz.py`）。
> - **[定稿·已实现 R7]** 右区"点击→卡片"随 Phase-4b 落地：**单文件 HTML viewer**
>   （`dp_driven_viz_html.py` `render_html:229`，CLI `viz DB --format html [--out] [--assets cdn|inline] [--now]`）。
>   图体 = 直接内嵌 `dp_driven_viz.py` `render:109` 的 Mermaid 文本（无第二套布局真相；Phase-4d 起
>   图体与 IR 共用同一 `epoch`，边框与卡片不会再对过期 claim 各说各话），节点点击数据 =
>   `build_node_ir:320` 的生成时快照（key 与 Mermaid 节点 id 逐一对齐，锁测试 `test_dp_driven_viz_html.py:58`）。
>   卡片含 scoped context/memory 引用（`md_path/context_md/memory_md`）、物化/归属/父子关系、时间戳、
>   claim（过期 claim 边框呈 paused、卡片仍显示原 agent+expired，§4.4）；blocked 一律取派生态（§3.2）。
>   **零回写**：IR/HTML 是视图快照，从不落库（`test_dp_driven_viz_html.py:121`）。Mermaid JS 默认走官方 CDN，
>   `--assets inline --js-path` 可完全离线自包含；不向旧 pair 的 `viz/` vendor-布局引擎形状靠拢。契约细节见
>   `dp_driven-viz.md` R7 节。
>   **v11 适配（issue #320）**：Mermaid v11 不再给节点写 `data-id`、id 形如
>   `mermaid-<ts>-flowchart-<mid>-<n>`，点击→卡片链路断裂；viewer 在 `await mermaid.run()` 后按
>   封闭 IR 键集回填 `data-id`（`dp_driven_viz_html.py` `_JS` 的 resolveMid、backfill），复原委托。
>   结构锁 `test_dp_driven_viz_html.py::test_html_backfills_data_id_on_render`，浏览器端到端由一次性
>   headless-Chrome 探针验证（不接 CI，套件纯 stdlib）。
>   **pan/zoom chrome（§6 R7 未决项转实现）**：左区加浮动工具条——缩放 `−/100%/+`（点百分比重置）
>   与「手型」平移模式。运行时把 `translate/scale` 施加到 `#canvas` 包裹层，**不烘焙进 HTML 字符串**
>   ⇒ 字节确定性、XSS-safe、零回写全维持。手型模式经 `view.hand` 门控屏蔽点击 inspect（避免拖拽误改
>   卡片），默认仍是选择模式（点击→卡片不变）。结构锁 `test_html_includes_pan_zoom_chrome` /
>   `test_html_click_inspect_gated_on_hand_mode`；浏览器端到端同样走一次性 headless 探针。

## 7. 本轮锁定的四条判据（Q1–Q4 决策记录）

- **Q1（`finding→ticket` 物化边表达）→ (a)**：`[定稿·已实现]` ticket 增列 `derived_from_finding: int | null`（`dp_driven_carrier.py:94`，锁测试 `test_dp_driven_carrier.py:66`），1→n 天然满足；
  物化改派即置 null。此列**覆盖 §3.5 ① "处置产物含 ticket"** 这一形态。finding 派生**新 finding（形态②）/ 新 task（形态③）**
  的溯源，Phase-3b 以同构单列落地：`finding.derived_from_finding`（`dp_driven_carrier.py:79`）、`task.derived_from_finding`
  （`dp_driven_carrier.py:64`），镜像 Q1(a) 的单父列选择（薄表、单父、1→n 天然满足）；锁测试 `test_dp_driven_derivation.py`，
   锚点见 §10。过程表越薄越好，单归属已足以推回 finding→plan 的分派。
   **`#371④` 派生幂等（可选）**：`add_ticket(idempotency_key=…)` + ticket `idempotency_key TEXT` 列——中断恢复时，同一
   `(derived_from_finding, idempotency_key)` 的重放**复用已建 ticket、零写入**，不再误产第二张子票；不同产物用不同 key，
   **1→n 派生天然保留**（省略 key ⇒ 行为不变）。锚点见 §10、CLI `ticket add --idempotency-key`。
- **Q2（blocked 存储 vs 派生 + 状态单一来源）→ (b)**：`[定稿]` `被阻塞` 一律派生（§3.2）；
  **task-plan 存储其状态、task 恒派生**（§3.1 三级链），二者同源、不双写即"确保结果一致性"的落点。
- **Q3（终态标注的边界，按推荐分层）**：`[定稿]` **ticket 完成由 agent 判**（依据交付物 / 绑定 issue 的状态）；
  **task-plan 终态由 Human 判**（战略层）；当 plan 内所有 findings∧tickets 到终态时，agent 自动生成简洁总结供
  Human 一键确认；**不新造 stale 机制**——长期未标注的 plan 自然保持 `未完成`，沿 §3.2 派生链阻塞其下游 task——
  Human 延迟即流程延迟，无需额外惩罚因子。
- **Q4（收摊顺序）→ (a)**：`[定稿]` 完成判定 → 治理 md（sqlite 仍可读）→ 删 sqlite（§5.2）。

## 8. 明确留到下一轮的未决面

> **[未决]** 以下不影响基准定位，故本轮**不预设、不自作主张**（**已实现项已划到 §10**）：
> - ~~**编排 optimizer 的算分器实现**（§3.6 F3）~~ → **Phase-3a 已实现**：种子-扩展贪心，
>   4 因子（`关联密度 / 切割面 / 解锁度 / 未标时长`），`effort` 因 §8 未定单位而剔除；见 §10
>   + `dp_driven_optimize.py` + `dp_driven-optimizer.md`。**权重仍属起手值**：其校准经 §9.1 **B 档**
>   （内聚命中率的现场分布）间接检验，未达触发条件前不改。
> - ~~**claim 超时释放 / TTL 机制**（§4.4）：agent 异常退出后如何判定"已死"而非"在思考"——heartbeat？固定 TTL？~~
>   → **Phase-4a 已实现（heartbeat 租约）**：`claim` 存 `last_seen_at`(epoch) + `lease_seconds`；
>   `expired` **读时派生、绝不存储**（沿用 §3.1/§3.2 反漂移纪律）；**过期判定从不读时钟**（作用域见
>   §10：model 的 `_now()` 只写时间戳文本，不参与判定），`epoch` 由
>   调用方（CLI 取 `time.time()`，测试传 `--now`）注入；`renew` 心跳续租区分"在思考 vs 已死"，过期
>   claim 视为 free 可被他人接管。`lease_seconds=None`(`--no-lease`) ⇒ 永不过期。见 §10 + `test_dp_driven_ttl.py`。
>   **Phase-4d-fix 补上接线**：时钟原先只到 `claim/renew/claims list`，两个 `status` 写命令与
>   `orchestrate --execute` 造的 claim 都没吃到它——过期租约在真实写路径上不生效、编排造的 plan
>   干脆永久悬挂（正是本节"已死 vs 在思考"要解决的问题）。现 `task status`/`ticket status`/
>   `orchestrate`/`viz` 统一走 `_epoch`，`test_dp_driven_wiring.py:58,108` 成对锁死（过期放行 + 未过期仍挡）。
>   默认租约 300s 仍是起手值，且**已移出 §9 校准范围**——它没有可校准的 datum，处置见 §8（已按工程参数定性收口）。
> - **claim 租约默认值：工程参数定性，`[定稿]`（§4.4，Human 决策收口原 `[未决→Human]` 项）**：
>   现实现里 `renew` 从不落事件、export 不含时长，300s 的"准不准"在 §9 口径内**不可观测**（§9.1 范围修正）。
>   曾摆出的 (a) 补 `renew` 事件 + 时长分位进脱敏产物被**否决**：同时破 export 的「无时钟/确定性」与
>   「不可跨 run 关联」两条既有锁，而跨消费者池化租约百分位会掩盖各 destination 工作节奏的异质性——
>   一个"看起来校准过"的假绿，恰是 §9.1 pooled-rate 判据要防的形状。**定性：300s 是工程经验值，
>   永不进 §9 校准面（by design，非偶然缺 datum）**；失效模式本地可观测——太短 ⇒ 过期接管 /
>   release-reclaim churn（`events.by_type` 本就含 `claim/release/reassign` 计数，随 export 流动），
>   太长 ⇒ 挂起（Phase-4d 已修崩溃悬挂）。调法 = per-destination `--lease-seconds`；**仓库默认只在
>   intake export 的 claim/release/reassign 计数呈现系统性 churn 模式时才复议**，复议记录走
>   `dp_driven-calibration.md` 的 decision_log（复用既有产物，不新造）。代价（已认）：300s 没有
>   数字化的达标退出判据——没有 evidence 却造一条数字判据，正是本仓库反对的形状。
> - **sqlite 损坏 / 进程崩溃的恢复路径**：WAL 是否足够？是否需要 backup-before-mutate？实现期验证。
> - **首次上线的渐进策略**：先自用（单人单 agent）→ 再推广（多 agent 并发场景）；渐进期间哪些功能可裁剪。
> - ~~**可视化实现契约**：渲染后端、状态标注粒度、orphan findings 的排版细节~~ →
>   **Phase-3c 已实现**：后端 = stdlib Mermaid 文本（不向 pair 的 viz/ 靠拢）；状态标注 = classDef
>   （open/done/abandoned/blocked/overlap）；orphan findings = 独立 `ORPHANS` 子图。见 §10 +
>   `dp_driven_viz.py` + `dp_driven-viz.md`。**R7 交互式 HTML 卡片已随 Phase-4b 落地**（`dp_driven_viz_html.py`
>   单文件 viewer；CLI 读命令 `task view`/`status`/`claims list` 仍是终端等价形态）。
> - **过程态落点与既有 `docs/plans/` / `tmp/skills-outputs/` 约定的并存关系**（§5.4）。
> - **命名之外的对外契约**：`SKILL.md` frontmatter、CLI 命令面、opt-in 配置名（按"共享命名根 + self-explain +
>   单复数一致"偏好统一）。
> - **`zj-composer` 与 dp-driven 的关系**：暂不评估、留待独立讨论（旧 pair 的构建期角色与处置已在
>   页首「贯穿构建期的纪律」锁定，不在此列；pair 删除时的跨引用清理属届时的一次性 PR，非设计期未决）。

## 9. 实跑观察指标（metrics 种子）

> **[定稿·已实现（采集方法）]** 以下为设计期锁定的**dp-driven 自身实跑观察指标方向**；**测量方法已随
> Phase-4c 落地**（sidecar 事件日志 + `metrics report/reflow-check`，`dp_driven_metrics.py:396` `report`），
> **阈值数值仍待现场数据**（下表 Target 列为初估值，报告里一律标 `calibrated: false`）。
> **但"怎么把现场数据变成阈值"的机制已 `[定稿]`，见 §9.1**——本节待的不再是「谁汇集 / 什么条件翻」，
> 而是那两个已写死的判据**是否已满足**。
> 目的：帮 Human 判"dp-driven 是否已在实跑中稳态可用"。**不作为 pair 删除的判据**——pair 的处置走页首
> 「贯穿构建期的纪律」，与本节解耦。

| Metric | Unit | Method | Target（初估，实现后校准） |
|---|---|---|---|
| 单 effort token 消耗 | tokens/session | 每个真实 destination 记一次 | A 档：≥2 distinct export 后由 Human 批准描述性区间（§9.1） |
| 编排轮次 | count | 每个真实 destination 记一次 | A 档：≥2 distinct export 后由 Human 批准描述性区间（§9.1） |
| 内聚命中率 | % | optimizer 产出的 plan 被 Human 标注"完成"时无人工拆分/重组 | ≥ 80%（初估） |
| 回灌正确性 | % | ticket 终态后 blocked 重算的调用次数 vs 正确值 | 100% correct |
| 结算轮触发率 | % | 整个 DP 运行中触发结算轮的占比（越低说明 optimizer 分组能力越强） | ≤ 10%（初估） |

> **实装对应（Phase-4c，方法侧已落地）**：
> - 单 effort token 消耗 → `metrics record --type token`（**外部事实**：CLI 看不见 agent 的 token 用量，只能录入）
> - 编排轮次 → `orchestrate --execute` + `settlement run` 的自动事件计数（preview 不落事件）
> - 内聚命中率 → `orchestrate` 事件里的 applied plan 集合 ∩ `metrics annotate --verdict kept|split|regrouped`；
>   **未标注的 plan 不进分母**、单列 `unannotated_plans`（不把缺数据当成绩）
> - 回灌正确性 → §9 原式（"blocked 重算调用次数"）在本实现**恒无意义**：blocked 从不缓存、每次现推（§3.2）。
>   等价可测形式 = **双记账审计** `dp_driven_metrics.py:327` `reflow_check` —— 独立从边集重推 §3.2 项级规则，
>   与 `node_view` 比对不一致数（审计范围限项级；§3.6 F2 商图由既有锁测试覆盖，二次实现易造假阳）
> - 结算轮触发率 → settlement / (orchestrate + settlement) 事件占比
>
> 事件通道 = sidecar `<db-stem>.events.jsonl`（**不进 carrier**：日志≠状态，§3.1 红线由
> `test_dp_driven_metrics.py::test_events_inert_to_state` 锁死）。详见 §10 + `dp_driven-metrics.md`。

> **[定稿（阈值数值仍待数据）]** 前两条（token / 轮次）阈值依赖真实 destination 的实跑数据，**不设先验**
> （实现里 `threshold: null`）；后三条保留初估、随实跑校准。**采集通道已就位**：`metrics export --anonymous`
> （`build_anonymous_export`，#326 P2）产出**脱敏聚合 + `calibration_targets`**，消费方可人肉带出交 owner
> （§5.4 无网络，skill 不传输）。原先留着的两个 `[未决→Human]` 占位（*谁汇集* / *收集到 N 份再定*）
> **已于 §9.1 收口**——"首份实跑数据落地" 不再是无期限等待未具名项目，而是**判据明确的可领取 TODO**。
> Exit condition 已达成**前半**（5 个 metric 均有可重复测量方法）；**后半仍未达成**——机制定稿 ≠ 数据到位，
> 现场 export 一份都还没进过 rollup，故不声称本节收口。

### 9.1 汇集机制（calibration rollup）

> **[定稿·已实现（机制；v1 批准表为空）]** 本节收口 §9 的两个 Human 口子：谁汇集、满足什么条件才把
> 阈值翻成 `calibrated`。机制与判据已拍板并落地（§9.1 末「实现落点」）；**待的只剩数据到位与 Human
> 批准**——现场 export 一份都还没进过 rollup，五项仍全 `calibrated: false`。术语登记见
> `ZJ-CONTEXT.md` 的 **Calibration rollup**。

**定位与边界**：汇集机制把 §9 出口通道产出的匿名 export 变成「Human 可批准的阈值证据」。它**不产数据**
（数据只来自消费者的真实 destination 推进）、**不传输**（§5.4 无网络，带出是人的动作）、
**不改代码**（阈值翻转须 Human 批准，然后在构建期写进 skill 常量）。

**六层管道**——每层一条不变式，逐层可锁：

| 层 | 动作 | owner | 该层的红线 |
|---|---|---|---|
| ① 发射 | `metrics export --anonymous`（`build_anonymous_export`，#326 P2） | 消费者侧 | `--anonymous` 必填，**不提供**非匿名导出这条路（不给出漏的把手） |
| ② 运输 | 贴进**常驻 intake issue**（人肉带出） | 消费者 | skill 从不自动上报 |
| ③ 接收 | raw export 落过程区（§5.4），**永不入 git** | owner | 逐项原始数据不随 install 分发 |
| ④ 汇集 | `metrics rollup <export.json>...` 纯函数：只读、无时钟、确定性 | owner（agent 代跑） | rollup **从不写阈值**，只算 pooled 分布 + 是否达档 |
| ⑤ 批准 | 决定采纳 / 修订哪些 Target，记入决策日志 | **Human 独任** | 无 Human 批准即无 `calibrated: true` |
| ⑥ 回写 | 批准值 + `calibration_key` **构建期拷贝**进代码常量 | owner | 运行时只读自家常量，从不回指 `docs/` |

**pooled-rate 判据（机制的核心，不是统计口味）**：跨 run 聚合**禁止平均百分比**——`100%` 来自 2 个 plan
与来自 200 个 plan 的证据强度不是一回事。五项都能从 export **已保留的计数**重算，所以 rollup 只吃计数、
不吃比率（这也是 §9-4 双记账那条纪律的同族：能独立重算的东西就不要信别人给的数）：

| 指标 | pooled 重算式 | 依赖的 export 字段 |
|---|---|---|
| `token_per_effort` | `Σvalue / Σeffort` | `value` / `effort` / `recorded` |
| `orchestration_rounds` | 分布（min / median / max），不给单一均值 | `breakdown` / `events.by_type` |
| `cohesion_hit_rate` | `Σkept / Σannotated` | `denominator` 的 verdict 分布 |
| `reflow_correctness` | `1 − Σviolations / Σchecked` | `checked` / `violations_count` |
| `settlement_trigger_rate` | `Σsettlement / Σ(orchestrate + settlement)` | `events.by_type` |

锁形状：canary 造两份 export，令 naive 均值 ≠ pooled 值，断言 rollup 取 pooled 而非均值。

**「几份」怎么数，以及要付的代价**：`fingerprint` 是**按内容**去重的稳定别名，不是身份标识——两个不同
消费者跑出**同形** run 会得到同一指纹。判据取 **distinct fingerprint 数**为 N（保守下限），同页并报原始
接收数。**代价（已认）**：这会低估证据多样性；宁可用一份数据多等一轮，也不把重复形态当独立佐证。

**三档触发条件**（按**证据语义**分档，不按指标编号分档）：

| 档 | 语义 | 成员 | 翻 `calibrated` 的条件 |
|---|---|---|---|
| **A 建立区间** | 初值恒 `threshold: null`（§9 明令不设先验），首份数据只为**定区间** | `token_per_effort`、`orchestration_rounds` | ≥ **2** 个 distinct 指纹含该项 datum；批准值在页与报告里**明标「描述性、非验收性」** |
| **B 检验初估** | 现场数据可**确认或修订**初估；修订属 Human 决策，入决策日志 | `cohesion_hit_rate`（≥80%）、`settlement_trigger_rate`（≤10%） | ≥ **3** 个 distinct 指纹 **且** pooled 分母 ≥ **10**（annotate 计数太薄时 80% 没有意义） |
| **C 不变式确认** | 违反 = **bug 报告**，绝不靠放宽阈值来「校准」 | `reflow_correctness`（=100%） | ≥ **1** 个 distinct 指纹且 `violations_count` 合计为 0；出现违反即走缺陷通道、**阈值不动** |

A/B/C 的划分本身要落测试（下文锁 ④）。这不是形式区分：C 若被并进 B 的方法论，最坏后果是把派生逻辑的
bug「校」成可接受基线。

**缺 datum 是允许状态，不是 0**：`token_per_effort` 依赖消费者主动 `metrics record`（CLI 看不见 agent 的
token 用量，§9 明载为外部事实）。该项无数据时恒 `threshold: null` + `calibrated: false`——
**不把缺数据当 0，也不让 A 档的迟迟不到去拖住 B/C 档收口**（分档正是为此）。

**已批准表落点 = skill 自身 `references/`（随 install 分发）**：新增 reference 页 `dp_driven-calibration.md`
承载已批准数值、各档样本计数、`calibration_key` 与决策日志；原始 export 仍留过程区。选它的理由：阈值是
skill **据以行动的事实**，按 AGENTS.md 的 cross-boundary 纪律必须「构建期内联、运行时只读自家文件」；
若放 `docs/` 侧，install 不带，消费者只能对着一句 `calibrated: true` 而无从核对证据强度——那正是本 skill
一贯反对的假绿。**代价（已认）**：其它消费者的 pooled 统计会随 skill 分发给所有安装者；因此**只发聚合值**，
不发逐项行、不发 fingerprint。

**五条机械锁（prose 不算保证）**：

 1. **一致性**：代码里的 Target 常量 == 已批准表（解析比较，漂移即红）。
 2. **不自相矛盾**：`report()` 侧，`calibrated: true` 当且仅当 `calibration_key` 非空且该项在
    `CALIBRATION_RATIFIED` 中有批准值——`report()` **不自判档位**（档位条件是否满足是 ④ 层
    rollup 的 readiness 输出，供 ⑤ 层 Human 决策；运行时只读自家常量）。
 3. **canary**：改已批准表一个数值，锁 ① 必须变红（证明真在读表，而非硬编码枚举）。
 4. **档位封闭**：A/B/C 成员集合与设计页 §9 表逐项对齐，新增 metric 未归档即红（沿用现有
    「5 指标键名集」pin 的同族纪律，`test_dp_driven_metrics.py:263`）。
 5. **未达档不得静默**：条件未满足时 `calibration_targets` 恒非空（由现有
    `AnonymousExport.test_keeps_calibration_signal` 保证——该测试未被档位联动扩展；达标与否
    的机械判定在 rollup readiness，不在 report）。

**范围修正（本轮实测发现）**：skill 的 Deferred 段原把「§9 阈值 / optimizer 权重 / claim 租约默认值」
并列成同一档，但三者证据状态不同——**权重**经 B 档内聚命中率间接检验（成立）；**租约默认值 300s**
**无任何可校准 datum**：`renew` 从不落事件（`EVENT_TYPES` 只含 `claim`/`release`），export 也不含时长
（只 `events.by_type` 计数，且「无时钟」是 export 既有的被锁属性）。给它造证据就得补 `renew` 事件并把
时长分位塞进脱敏产物，那会同时破两条既有锁。故本轮把它**移出 §9 校准范围**，改挂 §8 独立评审；
**Human 已裁决**：按工程参数定性收口（§8 `[定稿]`），不在 §9 里留一个永远翻不了绿的占位。

**实现落点（Phase-4e，`[定稿·已实现]`）**：`build_rollup(exports)` 纯函数 + `ratified_drift`
比较器（`dp_driven_metrics.py:161` / `:108`）+ 档位与构建期拷贝常量（`dp_driven_metrics.py:75-83`，
v1 批准表为空 ⇒ `report()` 行为与 Phase-4c 完全一致）；`report()` 五处 `calibrated` 改为按
`CALIBRATION_RATIFIED` 取值（`dp_driven_metrics.py:425,437,444,453,460`）、`calibration.state`
由 KEY 派生（`dp_driven_metrics.py:468`）；`_NOT_CALIBRATED` 文案改写（`dp_driven_metrics.py:66`，
占位措辞已随 #341 决策过期）；CLI `metrics rollup EXPORT...`（`cmd_metrics_rollup` +
`E_ROLLUP_INPUT`，无 DB/无锁/无时钟）；新增 evidence 页 `dp_driven-calibration.md`（fenced
`dp-driven-calibration-ratified/v1` JSON 块为比较器解析目标）+ `test_dp_driven_rollup.py`
（26 测试：pooled canary / fingerprint 去重 / 封闭 schema / 三档成对边界 / 纯读确定性 /
锁①②④ / **输入加固**——`violations_count` 缺失即 `E_ROLLUP_INPUT` 不得静默当零、
C 档零违规要求由 `CALIBRATION_TIERS["C"]["require_zero_violations"]` 真驱动）。
既有锁 **`test_dp_driven_metrics.py:266`（`calibration.state == "uncalibrated"`）在
v1 下仍成立、原样保留**——v1 批准表为空，翻档只在 Human 批准后才发生，届时该断言随批准 PR
显式改写。`test_dp_driven_metrics.py:53,111,178,224` 锚零漂移（新测试全部追加式）。

## 10. 实现回灌（Phase-1 PR #306 + Phase-2 + Phase-3a + Phase-3b + Phase-3c + Phase-4a + Phase-4b + Phase-4c + Phase-4d-fix + W5 收口 + Phase-4e 校准汇集落地 本 PR）

> **[定稿·已实现]** Phase-1 = **§2 载体 schema + §3 全部 `[定稿]` 不变式 + §5.1 完成判据 + §7 Q1(a)**；
> Phase-2 = **§4.0 init / §4.4 两层 claim（含 claim 门与 lock-free 名单）/ §4.4 单写者 / §4.5 结算轮 / §5.2 两段式收摊**；
> Phase-3a = **§3.6 F3 编排 optimizer + §4.2 内聚算分器**（种子-扩展贪心，4 因子，`effort` 剔除）；
> Phase-3b = **§3.5 形态②③ 溯源列**（`finding/task.derived_from_finding`，镜像 Q1(a) 单父列）；
> Phase-3c = **§6 可视化 R1-R6**（stdlib Mermaid 文本后端，只读+确定）；
> Phase-4a = **§4.4 claim TTL / heartbeat 租约**（`expired` 读时派生不存储；**过期判定**不读时钟，
> `epoch` 由调用方注入——Phase-4d-fix 复核：model 的 `_now()` 仍写 `created_at/completed_at/claimed_at`
> 文本戳，但从不参与任何判定）；
> Phase-4b = **§6 R7 交互式 HTML 卡片**（单文件 viewer：内嵌同一 `render()` 图体 + `build_node_ir()` 快照，点击→卡片，零回写）；
> Phase-4c = **§9 metric 测量方法**（sidecar 事件日志 + 5 指标算式 + 双记账审计；**阈值仍 `[未决]`**，
> 全部标 `calibrated: false`，本 PR 不声称 §9 exit condition 收口）；
> Phase-4d-fix = **时钟接线 + 收摊残留修正**（code review 磁盘实测发现四条 wiring 缺口：§4.4 过期租约
> 从不作用于 CLI 写路径、`orchestrate --execute` 造的 claim 无租约即永久悬挂、`viz --now` 对 `.mmd`
> 无效致两视图自相矛盾、`.governed.json` marker 逃过收摊清理；逐条落点见下表标「Phase-4d」的三列）；
> W5 收口 = **结算轮实现唯一化**（`optimize.execute` 的 `settle` 步改为委派 `settlement_run`：live pool、
> 拓扑序、哨兵 claim 行只有一处实现；附带把 §9-5 的 `settlement` 事件补齐到 optimizer 入口）。
> 锚点格式 `basename.py:line`，源在 `skills/codebase-docs/zj-dp-driven/`；每条均有可失败锁测试。
> 本节末"仍未升级"清单里的项保持原 `[目标]` / `[未决]` 标记，未对齐前不得视作已实现。

**载体表（`dp_driven_carrier.py:59` `_SCHEMA`）**：`meta`:60 · `task`:64 · `task_plan`:72 ·
`finding`:79 · `finding_membership`:89 · `ticket`:94 · `edge`:108 · `claim`:116。状态词表、
claim 层名、结算哨兵与租约常量在 `dp_driven_model.py:34-61`（`SETTLEMENT_AGENT`:59、
`DEFAULT_CLAIM_LEASE_SECONDS`:54、`NO_LEASE`:55）。

| 设计锚 | 实现落点 | 锁测试 |
| --- | --- | --- |
| §2 五实体 + 索引/归属 | `dp_driven_model.py:130,195,264` `add_task/add_finding/add_ticket` | `test_dp_driven_carrier.py:54` |
| §2 pool（派生视图，不存储） | `dp_driven_model.py:442` `pool` | `test_dp_driven_model.py:248` |
| §3.1 状态单一源（task 不落库） | `dp_driven_model.py:130,147,423` | `test_dp_driven_model.py:46,61` |
| §3.2 blocked 恒派生 / 缺席非 false | `dp_driven_model.py:359,371` `_holding_edges / node_view` | `test_dp_driven_model.py:72,91,100`；`test_dp_driven_carrier.py:86`（sqlite 不落 blocked 列） |
| §3.2.1 external_hold 正交 | `dp_driven_model.py:344,371` `set_external_hold / node_view` | `test_dp_driven_model.py:122,132` |
| §3.3 task 投影 | `dp_driven_model.py:423` `task_view` | `test_dp_driven_model.py:46,152` |
| §3.4 ticket 单归属 / finding 多归属 | `dp_driven_model.py:296,195` `assign_ticket / add_finding` | `test_dp_driven_model.py:186,202` |
| §3.5 finding 处置 = 标态 + 全归属摘除 | `dp_driven_model.py:234` `dispose_finding` | `test_dp_driven_model.py:217,229` |
| §3.6 F1 全局内层图 / F2 外层商图 | `dp_driven_carrier.py:108` · `dp_driven_model.py:389` `plan_is_blocked` | `test_dp_driven_model.py:152,163,174` |
| §5.1 完成判据 | `dp_driven_model.py:457` `is_complete` | `test_dp_driven_model.py:279,288` |
| §5.3 sqlite 仅过程态、不被长期文档反向引用 | `dp_driven_carrier.py` 模块文档 + SKILL.md §Placement & closure discipline | — 属纪律性约束，非可失败测试（治理侧由 `check-docs-dangling-refs` + ontology `UNMAPPED_PAGE` 捕获） |
| §7 Q1(a) `derived_from_finding` 物化列 | `dp_driven_carrier.py:94` | `test_dp_driven_carrier.py:66` |
| §4.0 init（destination → carrier） | `dp_driven_cli.py:cmd_init` · `dp_driven_model.py:103` | `test_dp_driven_cli.py:39` |
| §4.4 两层 claim（claim 表 + API） | `dp_driven_carrier.py:116` · `dp_driven_model.py:465,541,567` `claim/release/list_claims` | `test_dp_driven_claim.py:23`；`test_dp_driven_carrier.py:111` |
| §4.4 claim 门（status 改写受控）+ lock-free（dispose / 热插 / blocks 不受门） | `dp_driven_model.py:1055` `_require_claim_free_or_mine` · **Phase-4d**：门收到的是调用方时钟 `dp_driven_cli.py:cmd_task_status/cmd_ticket_status`（经 `_epoch`） | `test_dp_driven_claim.py:92,116,137`；`test_dp_driven_wiring.py:58`（StatusGate：过期放行 + 未过期仍挡，成对防伪） |
| §4.4 carrier 单写者原子性 | `dp_driven_lock.py:acquire` | `test_dp_driven_lock.py:45`（跨进程互斥） |
| §4.4 claim TTL（heartbeat/lease，expired 派生不存储） | `dp_driven_carrier.py:116` `last_seen_at/lease_seconds` 列 · `dp_driven_model.py:465,560,567,1055` `claim/renew/claim_owner/list_claims/_require_claim_free_or_mine`（epoch 注入；`renew`:511）· `_is_expired` 派生 · **Phase-4d**：CLI 把时钟接到 `claim/renew/claims list/task status/ticket status/orchestrate/viz` | `test_dp_driven_ttl.py`；`test_dp_driven_cli.py`（`ClaimTtlCli`，`--now` 端到端）；`test_dp_driven_wiring.py:58,108` |
| §4.4 release 判别码（`#347②` · observability 增强，非缺陷，**不改 `bool` 语义**） | `dp_driven_model.py:541` `release` 幂等 bool 原样保留 · `dp_driven_model.py:1193` `claim_release_reason` 纯只读镜像分支 · `RELEASE_OUTCOME_*` 常量 `dp_driven_model.py:1349` · CLI `dp_driven_cli.py:cmd_release` 输出 + 事件带 `reason` | `test_dp_driven_claim.py::ReleaseOutcomeDiscrimination`（no-claim→`False` 幂等锁 + 全矩阵 `reason↔release` 漂移锁 + CLI 端到端 `reason`）；`test_dp_driven_cli_contract.py`（`claim_release_reason` 入 `READ_OR_NO_LOCK`） |
| §4.4 容器 claim（`#347①` · 父 ticket live 租约沿 parent_id 覆盖 fan-out 子树，**默认不设 gate**，覆盖**不落新列**） | `dp_driven_model.py:1212` `container_owner`（只读派生，沿 `parent_id` + claim `covers` 旗标，仅 `CLAIM_TICKET` 祖先）· 门 `dp_driven_model.py:1055` `_require_claim_free_or_mine`（free 子票上容器保留）· `claim(covers=)` + `_new_claim` · `dp_driven_carrier.py:116` claim `covers` 列 · CLI `dp_driven_cli.py:cmd_claim --covers` | `test_dp_driven_claim.py::ContainerClaim`（持有者可写 / 他人被挡 / 自身 claim 抢先 / 未开 covers / 过期失效 / 嵌套子树 / **plan 层 no-op**）；`test_dp_driven_carrier.py::test_claim_round_trip`（`covers` 往返）；`test_dp_driven_cli_contract.py`（`container_owner` 入 `READ_OR_NO_LOCK`） |
| §4.5 结算轮（收纳 pool + blocks 拓扑序 + plan-claim 退化） | `dp_driven_model.py:578,1079` `settlement_run` + `_topo_order_pool` | `test_dp_driven_settlement.py:24,77`；`test_dp_driven_claim.py:174` |
| §3.2/§4.5 依赖环闸门（`#371` ① · blocks 图必须是 DAG） | 写前拒环 `dp_driven_model.py:320` `add_blocks`（借 `_blocks_path` 判 to 是否已可达 from）· 存量检出 `dp_driven_model.py:961` `validate` 末段 `E_CYCLE` · 结算拒建 `dp_driven_model.py:578` `settlement_run`（pool 内子图环检测）· 只读 helper `_blocks_adj/_blocks_path/_blocks_cycle` `dp_driven_model.py:1256,1271,1292` + `_fmt_cycle` `dp_driven_model.py:1356` | `test_dp_driven_cycle.py`（写拒 / 环不半写 / finding↔ticket 环 / diamond 不误判 / 存量环 / 结算拒建且不建 task） |
| §3.5 处置终态锁定（`#371` ③ · 已处置 finding 不可改写） | `dp_driven_model.py:234` `dispose_finding`（已终态且同目标=幂等 no-op 保留首次 `completed_at`；冲突目标抛 `E_FINDING_ALREADY_DISPOSED` 回报首次 `{status, completed_at}`） | `test_dp_driven_disposal_idempotency.py`（重试不刷新 / 冲突拒写保留首次 / 下游不重新阻塞 / guardrail force 后仍锁定 / 非法目标先于本闸门） |
| §5.2 跨代交接保依赖（`#371` ② · 已放弃前驱不得静默解锁） | `dp_driven_model.py:765` `closeout_fork`（写任何状态前）· 只读检测 `dp_driven_model.py:1323` `_carry_unmet_deps` 抛 `E_CARRY_UNMET_DEP`；已完成前驱的边丢弃仍合法（#352 决策 2） | `test_dp_driven_carry_unmet_dep.py`（已放弃前驱拒 fork / 不产出 successor 且源库不动 / 错误列受影响边 / 已完成前驱照常 / open 前驱两端搬运边保留） |
| §5.2 两段式收摊（快照→治理门→删） | `dp_driven_model.py:608,689,709` `closeout_export_summary / _verify_governed / _delete_carrier` · **Phase-4d**：step-2 marker 随 carrier 一并清除（`dp_driven_cli.py:cmd_closeout_delete`，顺序门通过后才可达） · **#348**：corpus 三终态契约（文本，落 `dp_driven-closeout.md`）+ marker 可选 `audit_ref` 治理抓手 `dp_driven_model.py:1242` `closeout_audit_provenance`（只读，`cmd_closeout_check` 以 `provenance` 字段 + `NOTE` advisory 呈现，门不变） | `test_dp_driven_closeout.py:23,78,129`；`test_dp_driven_cli.py:114`；`test_dp_driven_wiring.py:217`（CloseoutMarker：自定义 marker 路径 + 门失败时三者全存活）；`test_dp_driven_closeout.py::GovernedProvenanceAudit` + `test_dp_driven_cli.py::CloseoutProvenanceCli`（#348② 抓手：advisory、非阻断、缺失不改 exit code） |
| §3.6 F3 / §4.2 编排 optimizer（种子-扩展贪心，4 因子内聚分） | `dp_driven_optimize.py:202,287` `suggest/execute` · `:113` `score_subset` · 只读输入 `dp_driven_model.py:1143` `in_flight_plans` · **Phase-4d**：`execute:287` 造的 plan-claim 带真实租约（`epoch/lease_seconds` 透传） · **W5 收口**：`settle` 步**委派** `dp_driven_model.py:578` `settlement_run`——claim 行、拓扑序、live pool 权威只有一处实现（optimize 内已无 `data["claims"]` 写入、`_fallback_now` 已删） | `test_dp_driven_optimize.py:31,71,121`；`test_dp_driven_orchestrate.py:36,51,90`；`test_dp_driven_wiring.py:108`（OrchestrateLease：可续租 + `--no-lease`）；`test_dp_driven_wiring.py:288`（SettleDelegation：等价不变式 + 两入口状态逐字段相同 + live-pool 权威 + 空池不造空 plan + 源码级无第二实现） |
| §3.5 形态②③ / §7 Q1 溯源列（finding→finding / finding→task） | `dp_driven_carrier.py:79,64` `derived_from_finding` 列 · `dp_driven_model.py:195,130` `add_finding/add_task(derived_from=)` · `_relations` `dp_driven_optimize.py:64` | `test_dp_driven_derivation.py`；`test_dp_driven_model.py`（validate E_REF_MISSING 复用） |
| §4.2 热插资格闸门（`#371` ⑤ · 目标须持 live Plan Claim；external_hold 不得标『无阻塞』） | 只读筛选 `dp_driven_model.py:1143` `in_flight_plans(epoch)`（无 CLAIM_PLAN 或 `E`过期 → 剔除，§4.2）· 标签折入 `dp_driven_optimize.py:202` `suggest(epoch)` 的 hotplug `rationale`（`external_hold` → 写「含外部等待」而非『无阻塞』，票仍可归入）· CLI `suggest/orchestrate --now` 供时钟 | `test_dp_driven_hotplug_claim.py`（未认领拒热插 / 过期拒热插 / live 放行对照 / external_hold rationale 不含『无阻塞』且反映 hold） |
| §4.4 过期直接 claim 不掩蔽容器保留（`#371` ⑥ · 过期=惰性，等同无直接 claim 回落容器判定） | `dp_driven_model.py:1055` `_require_claim_free_or_mine`（同持有/settlement 先放行；live 他人 claim 挡；**过期或无 claim → 落 free 路走 `container_owner` 容器保留**）· 只读 `dp_driven_model.py:1212` `container_owner` | `test_dp_driven_claim_expiry.py`（子票过期直接 claim + live 容器 → 第三方写挡 / 无容器过期放行 / 原持有者放行 / live 他人 claim 仍挡 / #347 委派认领不受影响） |
| §7 Q1 派生幂等（`#371` ④ · 中断恢复重放不重复产子票，保 1→n） | `dp_driven_model.py:264` `add_ticket(idempotency_key=)`（同 `(derived_from_finding, key)` 重放返回既有 id、零写入；`None` 保持原行为）· ticket `idempotency_key TEXT` 列 `dp_driven_carrier.py:94` + save/load · CLI `ticket add --idempotency-key` | `test_dp_driven_idempotency.py`（同 key 复用 / 异 key 各建 / 无 key 恒新建 / key 按 finding 作用域 / 无 finding 全局去重 / save→open 往返仍去重） |
| §6 可视化 R1-R6（Mermaid 后端，只读+确定） | `dp_driven_viz.py:116,243` `render/render_to_file` · 消费 model 只读 API（`pool/node_view/task_view/claim_owner/_plan_inner_nodes/in_flight_plans`） · **Phase-4d**：二者收 `epoch`，`viz --now` 对 `.mmd` 同样生效（R5 过期边框不再只在 HTML 里正确） | `test_dp_driven_viz.py:32,69,125,170,211`；`test_dp_driven_viz_cli.py:14`；`test_dp_driven_wiring.py:176`（VizClock） |
| §6 R7 交互式 HTML 卡片（Phase-4b，内嵌同一 Mermaid 文本 + 节点 IR 快照，零回写） | `dp_driven_viz.py:345,378` `build_node_ir/default_html_path` · `dp_driven_viz_html.py:230,313` `render_html/render_html_to_file`（含 issue #320 v11 data-id 回填 + §6 R7 pan/zoom chrome：缩放 `−/100%/+` 与手型平移，运行时 `translate/scale` 施加 `#canvas`、不烘焙进 HTML） · CLI `viz --format html`（`dp_driven_cli.py:cmd_viz`，`--assets cdn\|inline --js-path --now`） · **Phase-4d**：内嵌图体改用同一 `epoch`（`render(model, epoch=now)`），消除「边框 inflight / 卡片 expired」的文件内自相矛盾 | `test_dp_driven_viz_html.py:57,114,230`（id 对齐 `:58` · 过期透明 `:89` · 只读 `:121` · 转义 `:159` · v11 回填结构锁 `:199,206` · pan/zoom chrome 锁 `:214,223` · CLI `:245,256,261,266`）；`test_dp_driven_wiring.py:176` |

| §9 metric 采集（5 指标可重复测量方法；sidecar 事件日志，日志≠状态） | `dp_driven_metrics.py:52,273,299,396,486` `EVENT_TYPES/append_event/read_events/report/render_report_md` · `:327` `reflow_check`（§9-4 双记账等价式） · `:161` `build_rollup`（§9.1 ④ pooled + readiness）· `:108` `ratified_drift`（锁①） · CLI `metrics record/annotate/report/reflow-check/export/rollup`（`dp_driven_cli.py:cmd_metrics_*`；写命令在锁内自动落事件，preview 不落） · **W5/D6**：经 optimizer 触发的结算轮同样落 `settlement` 事件（§9-5 分子不再依赖入口） | `test_dp_driven_metrics.py:53,111,178,224`（日志对状态惰性 `:84` · 分母诚实 `:125` · 审计可证伪 `:187` · 收摊清日志 `:322`）；`test_dp_driven_wiring.py:288`（两条成对：settle ⇒ settlement:1，new_plan ⇒ settlement:0） |

**仍未升级（校准类）**：§9.1 的汇集机制已**定稿并落地**（六层管道 ④⑥ 层 = `build_rollup` +
`metrics rollup` CLI + evidence 页 `dp_driven-calibration.md` + `report()` 按批准拷贝取值 +
锁①②④/`test_dp_driven_rollup.py`；六层中 ①②③⑤ 依设计本就不是代码——①发射/②运输/③接收/
⑤批准分别是既有 CLI、常驻 intake issue（#340）、§5.4 过程区纪律与 Human 独任）。
本节**仍未升级**的只剩一件，且**不是代码**：

- **数据的到位**（`[未决]`）：A/B/C 三档各自的 distinct-fingerprint 与分母条件目前都是 0——
  校准数据只能来自真实 destination 的推进与消费者带出的 export，**不属于本 skill 的代码范围**。
  v1 批准表为空 ⇒ `report()` 全 `calibrated: false`，与 Phase-4c 行为一致。

`optimizer` 权重经 B 档间接校准（§8）；**`claim` 租约默认值已移出 §9 校准范围**（§9.1 范围修正），
并已按工程参数定性收口（§8 `[定稿]`），不再挂在本节。

## Source map

- [zj-docs-ontology SKILL.md](../../skills/codebase-docs/zj-docs-ontology/SKILL.md) — §5.2 收摊阶段治理 md 语料的下游执行者；本页"过程即燃料"落地的运行时依赖权威。
- [ADR 0010 — 本地文件持久化约定](../zj-adr/0010-local-file-persistence-convention.md) — §5.4 过程态落点纪律的上游约定；sqlite + md 双载体的落点必须遵循。
- [dp_driven_model.py](../../skills/codebase-docs/zj-dp-driven/scripts/dp_driven_model.py) — §3 全部不变式与派生态核心的实现（Phase-1 已落，锚点汇总见 §10）。
- [dp_driven_carrier.py](../../skills/codebase-docs/zj-dp-driven/scripts/dp_driven_carrier.py) — §2 五实体 SQLite 载体 schema 的实现。
- [dp_driven_viz.py](../../skills/codebase-docs/zj-dp-driven/scripts/dp_driven_viz.py) — §6 可视化 Mermaid 渲染（只读+确定，Phase-3c）+ R7 节点 IR 快照 `build_node_ir`（Phase-4b）。
- [dp_driven_viz_html.py](../../skills/codebase-docs/zj-dp-driven/scripts/dp_driven_viz_html.py) — §6 R7 单文件交互式 HTML viewer（内嵌图体+IR，点击→卡片，零回写，Phase-4b）。
- [dp_driven_metrics.py](../../skills/codebase-docs/zj-dp-driven/scripts/dp_driven_metrics.py) — §9 metric 采集 + §9.1 汇集：sidecar 事件日志、5 指标算式、双记账审计、`build_rollup`/`ratified_drift`/`CALIBRATION_*`（Phase-4c + Phase-4e；v1 批准表为空，阈值待 Human 批准）。

> **本页性质**：本 skill 已有代码目录（Phase-1，PR #306），故自身实现锚点见 §10 及上述 skill 实现链接；
> 前两条仍是本页实现所依赖的外部权威。§10"仍未升级"清单里的 `[目标]` / `[未决]` 断言尚未对齐源码，
> 不得升级为"与实现对齐"。

## Related authority

- [skill 运行期闭包自包含](zj-skill-runtime-closure.md) — `design.skill-runtime-closure`：本设计页不被任何运行时 skill 反向依赖，仅 reviewer 留痕。

## 基准轮边界声明

`[定稿]` 本页确立**定位 + 功能模型 + 概要设计**基准，分阶段回灌代码：

- **Phase-1（PR #306）**：创建 `skills/codebase-docs/zj-dp-driven/`（`dp_driven_carrier.py` +
  `dp_driven_model.py` + 35 测试 + `SKILL.md` + `dp_driven-data-model.md`），落地 §2 schema + §3 全部
  不变式 + §5.1 + §7 Q1(a)；登记进 `scripts/zagentic-skills-list`、bucket 与顶层 `README.md`、
  `ZJ-CONTEXT.md`、`zj-guide`。本设计页也已进 [`docs/README.md`](../README.md) Design 索引与
  [`docs/ontology/model.json`](../ontology/model.json)。
- **Phase-2**：新增 `dp_driven_cli.py` + `dp_driven_lock.py` + claim 表 + `dp_driven_model.py`
  的 claim/settlement/closeout API + 5 个新测试文件（累计 87 测试）；落地 §4.0 / §4.4 两层 claim（单写者
  flock）/ §4.5 结算轮 / §5.2 两段式收摊（`.governed.json` 治理门 + 显式 force 删）。
- **Phase-3a**：新增 `dp_driven_optimize.py`（种子-扩展贪心 + 4 因子 `density/cut/unlock/`
  `staleness`，`effort` 因无单位定义剔除）+ `in_flight_plans` 只读 helper + CLI `suggest` / `orchestrate`
   + `dp_driven-optimizer.md` + 2 个新测试文件（累计 105 测试）；落地 §3.6 F3 / §4.2。
  `suggest` 纯只读、从不落库（§3.1 建议≠状态，`test_suggest_is_pure_readonly` 锁死）。
- **Phase-3b**：`finding` / `task` 表各加 `derived_from_finding` 单父列（镜像 Q1(a)，
  `dp_driven_carrier.py:79,64`）+ `add_finding/add_task` 新增 `derived_from_finding=` 参 +
  `validate` 溯源悬空检查 + closeout 快照新增「Finding derivation」节 + optimizer `_relations`
  纳入 finding→finding / finding→task 邻接（向后安全）+ CLI `--derived-from-finding` +
  `test_dp_driven_derivation.py`（累计 117 测试）；落地 §3.5 形态②③ / §7 Q1 扩展。
- **Phase-3c**：新增 `dp_driven_viz.py`（stdlib Mermaid `flowchart TD` 文本后端，纯只读 +
  确定；R1 层一商图边 / R2 层二 per-plan 子图 + blocks/parent/derived 边 / R3 状态 class /
  R4 orphan 子图 / R5 claim inflight·paused·settlement / R6 共享 finding 各区各画 + `⟲` 角标 + 无
  跨区重叠连线）+ CLI `viz` + `dp_driven-viz.md` + `test_dp_driven_viz.py` / `test_dp_driven_viz_cli.py`
  （累计 140 测试）；落地 §6 R1-R6。
- **Phase-4a（PR #312）**：`claim` 表加 `last_seen_at`(epoch) + `lease_seconds`（`dp_driven_carrier.py:116`）
  两列实现 §4.4 **claim TTL / heartbeat 租约**——`expired` 是**读时派生**（`_is_expired`，绝不存储，
  沿用 §3.1/§3.2 反漂移纪律）、**过期判定从不读时钟**（`epoch` 由调用方注入，只有 CLI 取
  `time.time()`；model 的 `_now()` 仍写时间戳文本，Phase-4d-fix 已把这一作用域写进 SKILL.md 与
  三份 reference，不再笼统声称"model 从不读时钟"）。
  `claim` 支持租约 + 过期接管、新增 `renew`（心跳续租）、`claim_owner`/`list_claims`/claim 门按
  `epoch` 判过期、`validate` 校验租约合法；CLI `claim --lease-seconds/--no-lease/--now` + `renew` +
  `claims list --now`；`test_dp_driven_ttl.py` + `ClaimTtlCli`（累计 160 测试）。
- **Phase-4b（PR #313）**：§6 **R7 交互式 HTML 卡片**——新增 `dp_driven_viz_html.py`（单文件 viewer：
  内嵌 `render()` 的 Mermaid 图体（无第二套布局真相）+ `build_node_ir()` 节点快照（key 与 Mermaid
  节点 id 逐一对齐）+ 原生 JS 点击→右区卡片，卡片值全部经 `textContent` 写入）；`dp_driven_viz.py`
  尾部追加 `build_node_ir / _node_card / _plan_card / default_html_path`（既有 `render:109` 等
  函数体未动，本 PR 内已把引用其行号的锚点重定位：`108→109`、`216→217` 系 `_plan_claim_class`
  加 epoch 文档 2 行所致）；`_plan_claim_class` 增 epoch 形参（过期 claim 边框呈 paused、卡片透明
  保留原 agent + `claim_expired`，§4.4 显示语义）。CLI `viz --format html --assets cdn|inline
  --js-path --now`，新增业务码 `E_VIZ_ASSETS`（inline 缺 JS 文本；缺文件仍走 exit 3 既有 I/O 路径）。
  视图**零回写**（不变式 10 延伸到 IR/HTML，`test_render_html_is_pure_readonly` 锁死 carrier 字节）。
  `test_dp_driven_viz_html.py`（累计 182 测试）。**未 vendor 任何 JS 进仓库**——cdn 为默认，
  inline 由调用方自备文件，避免向旧 pair 的 `viz/` 形状靠拢。
- **Phase-4c（PR #314）**：§9 **metric 采集**（只交付"可重复测量方法"这半个 exit condition）——
  新增 `dp_driven_metrics.py`：sidecar 事件日志 `<db-stem>.events.jsonl`（**不进 carrier**，让
  「日志≠状态」§3.1 可被 `test_events_inert_to_state` 机械锁死）、5 指标算式 `report`、
  §9-4 的双记账审计 `reflow_check`。**事件由 CLI 层写**（决策 2：model 仍是纯状态机，库调用者
  不产事件属刻意留白）；五个写命令在单写者锁内 `m.save()` 后各追加一行，**preview 不落**
  （`suggest` / `orchestrate` 无 `--execute` / 非终态 `task status`）。内聚命中率 = 事件证据 +
  Human `annotate` 判定，未标注项**不进分母**；token 为外部事实只能 `metrics record` 录入。
  阈值一律 `calibrated: false`，token / 轮次 `threshold: null`（§9 明令不设先验）。
  CLI 新增 `metrics record/annotate/report/reflow-check` + 业务码 `E_METRICS_LOG` / `E_REFLOW_STALE`；
  §5.2 收摊按决策 5 以**独立** `metrics.md` 进语料（`closeout_export_summary` 的 §10 锚点因此零漂移），
  `cmd_closeout_delete` 同时清理事件日志（顺序门未过时什么都不删）。`test_dp_driven_metrics.py`
  （累计 212 测试）。
  附带修正两处既有缺陷：`finding membership add|remove --task` 的 argparse dest 与 handler 读的
  `args.task_id` 不一致（Phase-2 起该命令一调用即 AttributeError，此前无 CLI 级测试覆盖）；
  argparse 原生 usage 退出码是 2，`main` 现只在 parse 阶段映射为 1，使实现与本文档既定的
  「1=usage / 2=业务码」契约一致。

- **Phase-4d-fix（PR #316）**：一次 `zj-code-review` 之后的 wiring 修正，四条缺口全部来自磁盘实测而非推测——
  (1) `task status` / `ticket status` 从不传 `epoch` ⇒ §4.4「过期 claim 视为 free」在 CLI 真实写路径上
  不生效；(2) `orchestrate --execute` 经 `optimize.execute` 造 claim 时不带 `epoch` ⇒ `last_seen_at=None`
  ⇒ 永不过期，自动化主循环恰好复现了 §8 想解决的"崩溃后永久悬挂"（比 (1) 更严重）；(3) `viz --now` 被
  解析却从不进入 `render()` ⇒ `.mmd` 把过期租约画成 in-flight，且与同一份 HTML 内的卡片自相矛盾；
  (4) step-2 的 `.governed.json` marker 逃过 `closeout delete` 的清理。
  修复形状：`render/render_to_file/execute` 增 `epoch` 形参（默认 `None` ⇒ Python API 仍不吃时钟，向后
  兼容由 `test_python_api_stays_clock_free` 锁死）、CLI 统一经 `_epoch` 注入、marker 清理放 CLI 层
  （故 model 的 §10 锚点零漂移）、optimize 结算 claim 与 `settlement_run` 同键形（该项在 W5 收口 PR 里
  被升级为直接委派，见下一条）。顺带把「model 从不读
  墙钟」这句**过度声称**在 SKILL.md + 3 份 reference + 2 处代码 docstring 收窄为「过期判定从不读时钟」
  （事实：`dp_driven_model.py:83` `_now()` 有 12 处调用写时间戳文本），由 `DocScope` 防回退。
  `test_dp_driven_wiring.py` 19 测试（累计 231），其中每组"过期放行"都配一条"未过期仍挡"防伪阳。

- **W5 收口（本 PR）**：把结算轮从两处实现收成一处。`optimize.execute` 的 `settle` 步原先自己
  `add_task` + 手写 claim dict + 自排放置顺序，是 `settlement_run` 的复制品；现改为直接委派，
  `Step.items` 降级为**预览**、权威归调用时的 live pool。
  **性质澄清（避免误读为行为变更）**：`suggest` 每轮至多产出 `new_plan` 与 `settle` 之一，且 hotplug
  步先被应用，所以走到 settle 时 `pool() == st.items`——委派与旧路径吸收的集合、顺序、claim 行完全一致，
  等价前提由 `test_settle_step_items_equal_live_pool` 锁死。真实增益三条：live-pool 权威（手搓/过期
  Step 不再能左右结果）、空池抛 `E_POOL_EMPTY` 而非造空 plan（旧路径会造）、拓扑序与哨兵行只剩一处定义。
  同时删除因此变为死码的 `_fallback_now()`（第二套墙钟 helper，正是 #316 教训的那类东西）与
  `SETTLEMENT_AGENT` 冗余 import；源码级锁 `test_optimize_has_no_second_settlement_implementation`
  断言 optimize 内不再出现 `data["claims"]`。
  **D6（§9-5 口径）**：`orchestrate --execute` 走 settle 时补记 `settlement` 事件，结算轮触发率不再
  依赖入口（`settle ⇒ settlement:1` / `new_plan ⇒ settlement:0` 成对锁）。
  `test_dp_driven_wiring.py` +9（累计 240）。锚点：本 PR 只改 `optimize.py:276` 之后的行与 import 块
  同行内容，`suggest:202`/`execute:287`/model/carrier 全部被引锚**零漂移**（151-anchor 扫描复验）。

**刻意留待实跑**（见 §10"仍未升级"）：§9 阈值与 optimizer 权重的**实跑校准**——**机制已定稿（§9.1）**，
待的是 A/B/C 档各自的现场 export 计数达标；数据只能来自真实 destination 的推进，不属本 skill 的代码范围。
claim 租约默认值不在此列（已按工程参数定性收口，见 §8 `[定稿]`）。各 Phase 均不假装做了后续项。
