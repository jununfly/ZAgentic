---
doc-kind: design
authority: primary
authority-id: design.dp-driven-skill
model-elements: [entity.design]
---

# zj-dp-driven 设计文档（定位与概要设计 · 基准）

> **本页性质：基准设计页。** `zj-dp-driven` 把一次复杂任务当作「动态规划在一张部分可观测状态图上的一次运行」——
> 本页确立其定位、五实体功能模型（§2）、核心不变式（§3）、编排循环（§4）、存储与收摊（§5）、可视化（§6）、
> 实跑校准机制（§9）的**契约**。设计锚 ↔ 实现的逐条映射（含锁测试名）汇总于 §10；本页正文只述契约，
> 不记构建编年史。install 侧「场景 → 命令序列」的可执行视图不在本页——见 §6.5 与 `dp_driven-workflows.md`。
>
> **贯穿纪律**：dp-driven 按本页定位与功能模型**独立实现**，不引用 `zj-wayfinder` / `zj-roadmap-driven`
> 的实现细节；旧 pair 只作 Human 卡壳时翻检的**参考资料**，无继承意图、无兼容 shim、无 legacy 保留义务。
>
> **标记约定**：`[定稿]` = 锁定的基线判据；`[目标]` = 已定方向、待实现的具体机制；`[未决]` = 明确留待后续（见 §8）；
> `[定稿·已实现]` = 该机制已在代码落地，锚点见 §10。

## 1. 定位

> **[定稿]** 把一次复杂任务当作**动态规划（DP）在一张部分可观测状态图上的一次运行**：
> **规划 = 展开**未观测状态、**发现 = 从 findings 生成新状态**、**执行 = 推进 tickets 到终态**——
> 三者是**同一次编排调度循环（§4）的不同侧面**。过程态活在运行时 sqlite，
> **执行完即删除**；沉淀的是它引用过的一组 markdown，由 `zj-docs-ontology` 治理成长期文档。

**差异化判据**（相对任何"任务树/路线图"工具，也是基准立得住的硬标准）：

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

> **[定稿·已实现]** 字段级 schema 已落地（载体表与列见 §10）；实体语义与关系如下。状态列一律
> 取四态词表：`未完成 / 被阻塞 / 已完成 / 已放弃`，其中 `被阻塞` 为派生态、不落库（§3.2）。

| 实体 | 角色（DP 语义） | 关键属性 | 索引 / 归属 |
| --- | --- | --- | --- |
| **task** | **层一状态节点**（粗粒度） | `name`（据 scoped context 总结的简单清晰 self-explain 一句话）、`created_at`、`completed_at`、**scoped context**（md）、**scoped memory**（md） | 自增 `0,1,2…`；`status` **不存储、查询派生** |
| **task-plan** | task 的求解计算单元 = **层二状态图的子问题区域** | 编排一组 findings + tickets（运行时可增删改）、到终态时的简洁总结 | 与 task **1:1**（索引即 task 编号）；`status` **存储**（唯一状态源，见 §3.1） |
| **finding** | **层二 memoized 子问题状态节点** | 原子化、彼此不耦合的观察/发现（结论 / 灵感 / 新问题 / 新细节 / 遗漏细节皆可是）；**不预设已成结论或已可执行**（详见 §3.5）；新发现即追加；关联 scoped md 存放其内容与处置记录；携判别列 **`kind ∈ {observation, guardrail}`**（默认 `observation`，两型生命周期相反，见 §3.5「发现分两型」） | 自增 `0,1,2…`；可归属 **0..n 个 task-plan**；可无归属（orphan，待未来 task） |
| **ticket** | **层二原子动作状态节点** | 绑定 github/gitlab issue 或本地 md；`json-string` 内 kv 记录；ticket↔ticket 有**父子关系 + 依赖关系**；`derived_from_finding`（见 §7 Q1）；关联 scoped md 存放其详情与执行记录 | 自增 `0,1,2…`；同一时间**只归属一个 task-plan**（单归属） |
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
>    **绝不并入 `blocked` 语义**。展示态由 `shown_blocked = derived_blocked ∨ (external_hold ≠ null ∧ status = 未完成)` 合成（**[定稿·已实现]**：终态项的残留 hold 是历史事实、非 live wait，故不投影为 blocked；raw `external_hold` 字段仍正交保留，仅投影口径按 status 收窄。两层同规则——终态 plan 与已完成成员上的残留 hold 同样不计入 `plan_shown_blocked`）；
>    存储与语义上两套来源**始终可区分**（`derived_blocked` 是图上事实，`external_hold` 是世界事实的旁路注记）。
>    外层 `shown_blocked` 由**两条正交路径**合成：
>    - `derived_blocked`（plan/task 级）：沿 §3.6 F2 商图规则从内层 `blocks` 边投影；
>    - `external_hold`（plan 级聚合）：`∃ 该 plan 内任一 item 的 external_hold ≠ null`（取 any，非边投影）。
>    两条路径结构不同、语义独立，合起来才得 plan/task 的 `shown_blocked`。
>
> **禁止**：把外部阻塞**直接写入** `status = 被阻塞`。那会让 `blocked` 从"纯派生"退化为"部分存储 + 部分派生"，
> 破坏 §3.1 的单一状态源——正是本设计根除的目标。

### 3.3 task 派生投影（示例规则）
> **[定稿·已实现]** task.status 由 1:1 的 task-plan 投影（"派生"性质 `[定稿]`，实现见 §10 `task_view`）：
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
> - **判别列**：finding 携 `kind ∈ {observation, guardrail}`，默认 `observation`（既有 finding 与调用零改）。取名 `guardrail` 而非 `constraint`，为避开 ZJ-CONTEXT 既有 `kind: constraint`（context-entry 非功能约束）与 `RC`（关系约束）的三重撞名。
> - **生命周期相反**：护栏型**不入 available pool、不被 settlement 吸收**（它不是待收纳的未解工作项，见 §2 pool 派生 / §4.5）；`is_complete()`（§5.1）只看 plan，本就不受其未处置影响。
> - **处置 = 显式退役、非自动摘除**：护栏型停 `未完成` = active；`dispose_finding` 对护栏型**默认拒绝**（错误码 `E_GUARDRAIL_NOT_DISPOSABLE`），须显式 `force` 才"标态+摘除" = 退役。复用 §5.2 closeout 的 explicit-force 范式，且仍 lock-free（处置不设 claim）。
> - **不得作 `blocks` 前驱**：护栏型永不 `已完成`，作依赖会造成下游永久阻塞 → 由 `validate()` 检出为一致性违例（错误码 `E_GUARDRAIL_NOT_PREREQ`，§3.2 blocked 派生对护栏型的限定）。写入侧 `add_blocks` 不强制拦截（护栏是护栏、不是任务，可被引用），收口/CI 的 `validate` 兜底。
> - **可视化**：§6 护栏型在**原位加角标**（`guardrail` class + `⟐` 标记），退役（已完成/已放弃）回落 done/abandoned 色仍带角标；未挂任何 plan 的护栏型单列 `CONSTRAINTS` 子图，**不**混入 orphan「待收纳」桶；不改 F1「共享发现各区各画一次」视图口径。
> - **durable 归宿**：护栏内容天然持久，`closeout` 摘要（§5.2）**单列一节**列出护栏型及其 scoped md、标注"须提升为 durable 决策记录（ADR / 架构页）"——衔接 §5.3「只有 md durable」，构成"carrier 内常驻、收口时毕业"的闭环。
> - **schema（无迁移）**：carrier `finding` 表增列 `kind TEXT NOT NULL DEFAULT 'observation'`，仅加进 `CREATE TABLE`。carrier 是「执行完即删」的过程态（§5.3），**不支持跨版本旧库续跑**，故不做 `ALTER`/软迁移——旧 carrier 读出缺列属预期外，由 §5.2 closeout 删除兜底。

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

- **[定稿·已实现 F3｜值函数 V 的角色重定义]** 旧框架问"V 选下一个 plan / ticket"；
  §4 编排调度模型下这个问法不成立——plans 由 optimizer 按需创建/热插、多 plan 可并行、plan 内次序由 blocks
  拓扑约束决定。V 的实际角色 = **编排 optimizer 评估候选子集的内聚得分**（"选哪批 items 做本轮最优"），非逐票
  排序。实现采用**种子-扩展贪心**（`dp_driven_optimize.py`），内聚 = 连通性，算分因子取 §8 候选中的
  **4 个** `关联密度 / 切割面 / 解锁度 / 未标时长`；**`effort` 剔除**——§8 未定义其单位，纳入需新增存储列、
  与 §3.1 状态单一源冲突，待 §9 实跑数据出现再议。`suggest()` 纯只读、从不落库（建议≠状态，§3.1）。

## 4. 运行时循环（编排调度）

> **[定稿]** DP 主循环发生在**编排层**——每轮从 available pool 选出高内聚子集、定内部拓扑序、产出一个 task-plan。
> 这不是"V 逐票排序"，而是**带抢占 + 并发 + 热插的编排调度循环**，直到 §5.1 完成判据成立。
>
> 消费侧"场景 → 命令序列 → 不变量自查"的 agent 全景图见 install 侧 `skills/codebase-docs/zj-dp-driven/references/dp_driven-workflows.md`；
> 本页 §4/§5 只定契约与状态语义，§6.5 给与之对偶的 Human readiness 视图，均不复述命令编排。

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
> **优化器热插资格（§4.2）**：optimizer 的 hotplug 目标必须是**持 live Plan Claim 的 in-flight plan**——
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
| **plan-level claim** | 一个 agent 持有一个 plan | 防两个 agent 同时对同一个 plan 做**重编排**（re-optimize 其结构） | plan 终态 / 主动释放（优先级抢占时） / agent 会话结束 / **超时释放**（`[定稿·已实现]` heartbeat 租约 + 时钟接到 `task/ticket status`、`orchestrate --execute` 两条写路径；`expired` 读时派生、`epoch` 由调用方注入，见 §10） |
| **ticket-level claim** | 一个 agent 持有一张 ticket | 防两个 agent 重复执行同一张 ticket | ticket 到终态 / agent 释放 / **超时释放**（`[定稿·已实现]` heartbeat 租约，同上） |

**不受 claim 约束的操作（lock-free）**：
- **finding 处置**：幂等，任何 agent 可直接处置（摘除 + 标态 + 分派下游），即使被触及的 plan 被另一 agent claim——因为 finding 是多归属全局节点，它的处置不是"修改某个 plan 的编排结构"，而是"更新层二图的一个节点 + 从其所有归属 plan 中摘除"。
- **热插 add**：向 in-flight plan 追加 items 不需要 plan claim（见 §4.3）。

> **[定稿] 并发原子性保证**：finding 处置和热插 add 的原子性由 **carrier 单写者**保证——
> sqlite 的串行化写入天然确保"同一 finding 不会被两个 agent 同时处置成功"（第二个写入读到已摘除状态即 no-op）。
> 无需额外分布式锁或乐观并发控制。若未来引入并行写（如 WAL 并行写多连接），需重审此假设。

> **[定稿 · 独席用法不新增语义]** 单执行者 + Human 直发时，claim/lease 的门与 renew 是纯 ceremony（并发控制层，
> 与图语义正交）。`--solo` 只是**参数糖**：在调 model 前翻译成既有默认（claim→钉死租约、status→`agent=None`
> 走 §3.5 Human direct），矛盾组合（solo + `--agent` / solo + 非默认 `--lease-seconds`）按 usage 拒。
> **它不引入 carrier profile、不折叠 ticket 门到 plan 门**——故 §4.4「两层 claim 独立」[定稿] 原样保持。

> **[定稿 · release 判别只显式化、不改布尔语义]**（observability，**不设 gate**）`release()` 的三态
> 本就互可区分——`True`＝释放了一条在租 claim、`False`＝无状态可释放（幂等 no-op，§4.1 优先级抢占据此保留）、
> wrong-owner＝抛 `E_CLAIM_NOT_OWNER`。本项**不动 `bool` 返回、不动抛出**，只把「判别」落成显式业务码：只读
> `claim_release_reason(kind, ref_id, agent, force)` 逐字镜像 `release` 分支谓词返回 `released` / `no_claim` /
> `not_owner`，CLI `release` 输出与事件行携带 `reason`。`claim_release_reason` 是**只读**成员，与 `release` 的一致性
> 由**全矩阵漂移锁**守死（含 no-claim→`False` 幂等锁），非靠注释。§4.4「两层 claim 独立」不受影响。

> **[定稿·已实现 · 容器 claim（默认不设 gate）]** **父 ticket** 的 live ticket claim 以 `covers=True`
> opt-in 后，沿 `parent_id` **覆盖整棵 fan-out 子树**：持有者可读写其中**无自身 claim 的子票**，**免逐片 claim/renew**
> （子票无独立 claim 行，`renew` 容器一次即延长全子树覆盖）。语义**只在 ticket 层内部**发生——`container_owner(ticket_id, epoch)`
> 是只读派生（沿既有 `parent_id` 列 + claim 行 `covers` 旗标计算，**容器覆盖本身不落新列**，守 §3.1/§3.2 反漂移），
> 只消费 `CLAIM_TICKET` 祖先，**从不读 plan claim**——故 §4.4「两层 claim 独立」[定稿] 依旧成立（本项**没有**折叠
> ticket 门到 plan 门）。抢占方向锁死：子票若被他人**直接 claim**（有自身 **live** claim），容器**不**越权
> （`_require_claim_free_or_mine` 先检子票自身 claim：同持有者或 live 他人即按既有规则裁决）；但子票的直接 claim
> **一旦过期即惰性**——视同「无直接 claim」、**回落容器判定**，故一个陈旧 claim 行不再掩蔽 live 容器的保留；容器租约
> 过期 ⇒ 覆盖自动失效（`container_owner` 内 `_is_expired` 按注入 `epoch` 判定）。`covers` 旗标存于 claim 行（非 ticket 行）；
> plan 层 claim 携带 `covers` 为 no-op。

### 4.5 结算轮

> **[定稿]** 当 optimizer 判定 pool 中**再也凑不出满足内聚阈值的子集**（剩余 items 互相低关联、散乱），
> 触发结算轮：一个特殊 task-plan 收纳 pool 中**所有**未解决 tickets + findings，次序退化为主线顺序（blocks 拓扑
> 优先、其余按编号递增），逐个处理，不做内聚性优化。
>
> **[定稿·已实现] 依赖环闸门**：blocks 图必须是 **DAG**——「其余按编号递增」只在 pool **无环**
> 时成立；一旦 pool 内部 blocks 成环，拓扑排序剩下的节点是**环本身**而非「低关联散件」，把它们当执行序是错的。
> 故三道 `E_CYCLE` 防线：`add_blocks` 写前用 `_blocks_path` 判「新边 `from→to` 是否闭合已有路径
> （即 `to` 已可达 `from`）」，成环即抛 `E_CYCLE` + 环路径且**不落半条边**；`validate` 检出存量
> （fork / 手改带入）环报 `E_CYCLE`；`settlement_run` 先对 pool 内子图检环、有环则**拒绝建 Plan**，
> 不再落到 `_topo_order_pool` 的 leftover 兜底。
>
> **claim 语义**：结算轮不再被 re-optimize，因此 **plan-level claim 退化**——任何 agent 可直接领取其中的 tickets
> （只需 ticket-level claim），无需独占整个结算 plan 的编排权。
>
> **[定稿·已实现] 实现唯一性**：结算轮只有 `settlement_run` 一处实现。`settlement run`
> 命令与 optimizer 的 `settle` 步是它的两个入口；`Step.items` 因此**只是预览**，权威是调用时的 live pool。
> 二者可等价的前提——`suggest` 每轮至多产出 `new_plan` 与 `settle` 之一、且 hotplug 步先被应用——由锁测试守死。详见 §10。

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
> **[定稿·已实现] corpus 交叉校验（advisory，非 gating）**：marker 自声明 `corpus`，本 skill 把它与
> carrier 目录实际 `.md` 集合按 basename 比对，报 `missing_on_disk` / `undeclared_md` / `corpus_absent` 信号
> （`closeout_audit_corpus`，经 `closeout check`/`delete` 以 `corpus_check` 字段 + stderr `WARN` 呈现）。**它永不
> raise、永不阻断删除、不新增错误码**——门仍是 `is_complete + marker 存在 + governed_at`。这与 §5.3 权威边界一致：
> marker 由 zj-docs-ontology own、dp-driven 只读自家目录做本地一致性提示；「未被目标 docs map 覆盖」的
> `UNGOVERNED_CORPUS` 因需读 `docs/` 而**归 ontology**，不在本 skill（避免破坏 runtime closure）。
>
> **[定稿·已实现] corpus 三种终态契约 + marker 治理抓手**：收口语料只有三种正当结局
> ——①**提升 durable**（须**先**登记进消费仓库 docs map 再保留，否则 ontology `UNGOVERNED_CORPUS` 逐页命中；
> 若 kept 却未写进 marker `corpus`，本地 `undeclared_md` 命中）②**抽取价值后删**③**直接删除**（后两者文件离开目录，
> 两信号静默）。「看似①实则 map 未覆盖」= stranded，正是 `UNGOVERNED_CORPUS` 的条件；补救是补登记 / 改判②③后再删，
> 绝不"仅凭 signal 删"。契约正文见 install 侧 `dp_driven-closeout.md`「Corpus terminal states」。marker 新增**可选**
> `audit_ref`（ontology 报告路径/URL/hash），经只读 `closeout_audit_provenance` 以 `closeout check` 的 `provenance`
> 字段 + stderr `NOTE` **advisory 呈现**——缺失不新增错误码、不改 exit code、门不变；dp-driven 绝不重算/核验 hash
> （避免与 ontology hash 规则耦合，守 §5.4 边界）。**不实现 `closeout extract`**：`UNGOVERNED_CORPUS` 已机械化
> 「无人认领」缺口，`extract` 要新增跨 skill proposal 数据面、与 runtime closure 冲突，另案处理。

### 5.3 权威边界（继承的硬纪律）
> **[定稿]**
> - **sqlite 内容不应被任何长期文档引用**——它是可删的过程态，引用它 = 引用一个注定消失的东西。
> - **只有同目录那组 md 是长期文档语料**；sqlite 内的过程信息**单向引用**这些 md 与其他长期文档。
> - 依赖方向：`sqlite 过程图 → 结构化 md →（经 ontology 治理后）长期文档`。节点/票的终态只表示**过程状态**，
>   不是产品/架构/正确性的证据。

### 5.4 过程态落点纪律
> **[定稿]** 目录**由 Human 指定**，skill 绝不默认 `~/` / 仓库根 / cwd。sqlite 进程以**当前用户权限**运行，
> **绝不写指定目录之外**——这是唯一的隔离边界（无网络、无凭证）。**[定稿]** 与过程区的并存关系
> 由 ADR 0018 裁决：过程区即 canonical-preset `categories.process` 四前缀（plans / specs /
> debriefs / burn），本 skill 默认落点定为 `docs/burn/dp-driven/<topic>/`（燃烧区，预设空）；
> 目标仓缺该目录时自动创建，其收摊即 closeout 删除机制；目标仓无 `docs/` 树时回落
> `tmp/skills-outputs/` 并说明（D-018-8，不沿用 ADR 0010「非项目输出必须问 Human」）。

## 6. 可视化呈现（概要）

> **[定稿·已实现]** 一张视图，分两区：
> - **左区**：全局 DAG，**两层同屏**——层一 `tasks-state-graph`（task→task-plan），层二 `ticket/finding-state-graph`
>   （plan 内 tickets & findings 的父子/依赖/物化边），节点带简单状态标记；**无 task-plan 关联的 findings（orphan）
>   排在该区下方**，与主图分离呈现。
> - **[定稿] claim 可视化区分**（承 §4.4）：被 agent claim 的 in-flight plan 与释放 claim（暂停）的 plan
>   在视觉上有明确差异（如实线边框 vs 虚线 / 高亮 vs 灰化），让 Human 一眼识别"哪些在推进、哪些挂着"。
> - **右区**：点击左区任一元素 → 以**卡片**展示该元素的详细信息（含 scoped context/memory 引用、物化关系、时间戳）。
> - **[定稿] 共享 finding 的取巧渲染**（承 §3.6 F1 全局内层图）：一个 finding 归属多个 task-plan 时，各区**各画一次**
>   并加"重叠"角标 + 异色；本视图**不**画"它与哪些 plan/区域重叠"的全局连线，也不追求表示重叠对象是谁。
> - **[定稿·已实现]** 渲染后端 = **Mermaid `flowchart TD` 文本**（stdlib 零依赖；`dp_driven_viz.py`
>   `render / render_to_file`，CLI `viz DB [--out]`）。选它而非静态 HTML+vendor JS / Graphviz dot / 终端 ASCII，
>   理由：零依赖、输出可 grep 成失败测试、GitHub/VSCode 直接渲染。R1–R6 契约 + classDef 见 install 侧
>   `dp_driven-viz.md`；纯只读、确定性。
> - **[定稿·已实现] 右区交互式 HTML 卡片**：**单文件 HTML viewer**（`dp_driven_viz_html.py`
>   `render_html`，CLI `viz DB --format html [--out] [--assets cdn|inline] [--now]`）。图体直接内嵌左区同一
>   `render()` 的 Mermaid 文本（**无第二套布局真相**，且与节点 IR 共用同一 `epoch`，边框与卡片不会对过期 claim
>   各说各话），节点点击数据 = 生成时的 IR 快照（key 与 Mermaid 节点 id 逐一对齐）。卡片含 scoped context/memory
>   引用、物化/归属/父子关系、时间戳、claim（过期 claim 边框呈 paused、卡片仍显示原 agent + expired，§4.4）；blocked
>   一律取派生态（§3.2）。**零回写**：IR/HTML 是视图快照，从不落库。Mermaid JS 默认走官方 CDN，
>   `--assets inline --js-path` 可完全离线自包含。契约细节见 install 侧 `dp_driven-viz.md`。
> - **左区 pan/zoom chrome**：浮动工具条——缩放 `−/100%/+`（点百分比重置）与「手型」平移模式，运行时把
>   `translate/scale` 施加到包裹层、**不烘焙进 HTML 字符串** ⇒ 字节确定性、XSS-safe、零回写全维持。

## 6.5 Human readiness 视图（与 install 侧全景图对偶）

> install 侧 `dp_driven-workflows.md` 是**命令编排的唯一真相源**（agent 视角：场景 → 命令序列 →
> 不变量自查）。本节**不复制任何命令**，只把同一批场景翻成**人的视角**：每个阶段系统给出什么就绪信号、哪一步
> 必须 Human 拍板、何为可推进 / 可收摊。命令怎么写一律指回该全景图（单一命令真相源）。

| 场景（对齐全景图 W#） | 系统给的就绪信号 | 必须 Human 拍板 | 可推进 / 收摊判据 |
|---|---|---|---|
| **W1 标准执行** | `complete-check` 通过、`is_complete`、pool 快照 | task-plan 终态（战略层由 Human 判，§7 Q3） | 所有 task 到终态（§5.1） |
| **W2 执行中发现新工作** | finding 入 pool / dispose 回执 / `E_FINDING_ALREADY_DISPOSED`（终态锁定） | finding 处置形态（§3.5 ①–⑤）、observation↔guardrail 判别 | 该 finding 已从所有归属摘除 |
| **W3 编排 / 热插 / 结算** | `suggest` 只读预览、`Step.items` | 采纳 / 拆分 / 重组（`annotate --verdict`）；optimizer 路由确认（§4.2） | 内聚命中且无未决阻塞 |
| **W4 两段式收摊** | `closeout check` 的 `corpus_check` + `provenance`（advisory） | 手写 `.governed` marker；corpus 三终态择一（durable / 抽取后删 / 直接删，§5.2） | `is_complete ∧ marker 存在 ∧ governed_at` |
| **W5 三条执行姿态** | `--solo` 免门 / 容器 claim / `SETTLEMENT_AGENT` 哨兵 | 选独席 / 多 agent / 结算三姿态之一（§4.4） | 见 §4.4 对应门 |
| **W6 反例 / 易混点** | `WARN`（仅信号）vs `ERROR`（exit 2 阻断） | 不得把 WARN 当阻断、不得手改 receipt 救 carry gate | 见 §0 决策门（fork vs form-③） |

> **为什么是"对偶"而非"第二份"**：全景图随 skill 安装、面向 agent 敲命令；本节是仓库侧面向人的就绪手册。
> 二者场景键（W1–W6）对齐，但本节只引用、不复述命令——命令表漂移时只有全景图需改，本节不随之变动。
> 契约与不变量的权威仍以本页 §3 为准。

## 7. 核心判据（Q1–Q4 决策）

- **Q1（`finding→ticket` 物化边表达）→ (a)**：`[定稿·已实现]` ticket 增列 `derived_from_finding: int | null`
  （1→n 天然满足），物化改派即置 null。此列**覆盖 §3.5 ① "处置产物含 ticket"** 这一形态。finding 派生
  **新 finding（形态②）/ 新 task（形态③）** 的溯源，以同构单列落地（`finding.derived_from_finding`、
  `task.derived_from_finding`），镜像 Q1(a) 的单父列选择（薄表、单父、1→n 天然满足）。过程表越薄越好，
  单归属已足以推回 finding→plan 的分派。
  **派生幂等（可选）**：`add_ticket(idempotency_key=…)` + ticket `idempotency_key` 列——中断恢复时，同一
  `(derived_from_finding, idempotency_key)` 的重放**复用已建 ticket、零写入**，不再误产第二张子票；不同产物用
  不同 key，**1→n 派生天然保留**（省略 key ⇒ 行为不变）。
- **Q2（blocked 存储 vs 派生 + 状态单一来源）→ (b)**：`[定稿]` `被阻塞` 一律派生（§3.2）；
  **task-plan 存储其状态、task 恒派生**（§3.1 三级链），二者同源、不双写即"确保结果一致性"的落点。
- **Q3（终态标注的边界，按推荐分层）**：`[定稿]` **ticket 完成由 agent 判**（依据交付物 / 绑定 issue 的状态）；
  **task-plan 终态由 Human 判**（战略层）；当 plan 内所有 findings∧tickets 到终态时，agent 自动生成简洁总结供
  Human 一键确认；**不新造 stale 机制**——长期未标注的 plan 自然保持 `未完成`，沿 §3.2 派生链阻塞其下游 task——
  Human 延迟即流程延迟，无需额外惩罚因子。
- **Q4（收摊顺序）→ (a)**：`[定稿]` 完成判定 → 治理 md（sqlite 仍可读）→ 删 sqlite（§5.2）。

## 8. 未决面

> **[未决]** 以下不影响基准定位，故**不预设、不自作主张**：
> - **sqlite 损坏 / 进程崩溃的恢复路径**：WAL 是否足够？是否需要 backup-before-mutate？实现期验证。
> - **首次上线的渐进策略**：先自用（单人单 agent）→ 再推广（多 agent 并发场景）；渐进期间哪些功能可裁剪。
> - ~~**过程态落点与既有过程区约定的并存关系**（§5.4）~~——已由 ADR 0018 裁决定稿，移出未决面。
> - **命名之外的对外契约**：`SKILL.md` frontmatter、CLI 命令面、opt-in 配置名（按"共享命名根 + self-explain +
>   单复数一致"偏好统一）。
> - **`zj-composer` 与 dp-driven 的关系**：暂不评估、留待独立讨论（旧 pair 的构建期角色与处置已在
>   页首「贯穿纪律」锁定，不在此列；pair 删除时的跨引用清理属届时的一次性动作，非设计期未决）。
> - **§9 阈值与 optimizer 权重的实跑校准**：机制已定稿（§9.1），待的是现场数据到位；数据只能来自真实
>   destination 的推进，不属本 skill 的代码范围。

## 9. 实跑观察指标（metrics）

> **[定稿·已实现（采集方法）]** 以下为 dp-driven 自身实跑观察指标方向；**测量方法已定稿**，
> **阈值数值仍待现场数据**（下表 Target 列为初估值，报告里一律标 `calibrated: false`）。
> **但"怎么把现场数据变成阈值"的机制已 `[定稿]`，见 §9.1**——本节待的不再是「谁汇集 / 什么条件翻」，
> 而是那两个已写死的判据**是否已满足**。
> 目的：帮 Human 判"dp-driven 是否已在实跑中稳态可用"。

| Metric | Unit | Method | Target（初估，实现后校准） |
|---|---|---|---|
| 单 effort token 消耗 | tokens/session | 每个真实 destination 记一次 | A 档：≥2 distinct export 后由 Human 批准描述性区间（§9.1） |
| 编排轮次 | count | 每个真实 destination 记一次 | A 档：≥2 distinct export 后由 Human 批准描述性区间（§9.1） |
| 内聚命中率 | % | optimizer 产出的 plan 被 Human 标注"完成"时无人工拆分/重组 | ≥ 80%（初估） |
| 回灌正确性 | % | ticket 终态后 blocked 重算的调用次数 vs 正确值 | 100% correct |
| 结算轮触发率 | % | 整个 DP 运行中触发结算轮的占比（越低说明 optimizer 分组能力越强） | ≤ 10%（初估） |

> **实装对应（方法侧已落地）**：
> - 单 effort token 消耗 → `metrics record --type token`（**外部事实**：CLI 看不见 agent 的 token 用量，只能录入）
> - 编排轮次 → `orchestrate --execute` + `settlement run` 的自动事件计数（preview 不落事件）
> - 内聚命中率 → `orchestrate` 事件里的 applied plan 集合 ∩ `metrics annotate --verdict kept|split|regrouped`；
>   **未标注的 plan 不进分母**、单列 `unannotated_plans`（不把缺数据当成绩）
> - 回灌正确性 → 原式（"blocked 重算调用次数"）在本实现**恒无意义**：blocked 从不缓存、每次现推（§3.2）。
>   等价可测形式 = **双记账审计** `reflow_check`——独立从边集重推 §3.2 项级规则，与 `node_view` 比对不一致数
>   （审计范围限项级；§3.6 F2 商图由既有锁测试覆盖，二次实现易造假阳）
> - 结算轮触发率 → settlement / (orchestrate + settlement) 事件占比
>
> 事件通道 = sidecar `<db-stem>.events.jsonl`（**不进 carrier**：日志≠状态，§3.1 红线由锁测试守死）。
> 详见 §10 + install 侧 `dp_driven-metrics.md`。

> **[定稿（阈值数值仍待数据）]** 前两条（token / 轮次）阈值依赖真实 destination 的实跑数据，**不设先验**
> （实现里 `threshold: null`）；后三条保留初估、随实跑校准。采集通道已就位：`metrics export --anonymous`
> （`build_anonymous_export`）产出**脱敏聚合 + `calibration_targets`**，消费方可人肉带出交 owner
> （§5.4 无网络，skill 不传输）。Exit condition 已达成**前半**（5 个 metric 均有可重复测量方法）；
> **后半仍未达成**——机制定稿 ≠ 数据到位，现场 export 一份都还没进过 rollup，故不声称本节收口。

### 9.1 汇集机制（calibration rollup）

> **[定稿·已实现（机制；v1 批准表为空）]** 本节收口 §9 的两个 Human 口子：谁汇集、满足什么条件才把
> 阈值翻成 `calibrated`。机制与判据已拍板并落地（见 §10）；**待的只剩数据到位与 Human 批准**——现场 export
> 一份都还没进过 rollup，五项仍全 `calibrated: false`。术语登记见 `ZJ-CONTEXT.md` 的 **Calibration rollup**。

**定位与边界**：汇集机制把 §9 出口通道产出的匿名 export 变成「Human 可批准的阈值证据」。它**不产数据**
（数据只来自消费者的真实 destination 推进）、**不传输**（§5.4 无网络，带出是人的动作）、
**不改代码**（阈值翻转须 Human 批准，然后在构建期写进 skill 常量）。

**六层管道**——每层一条不变式，逐层可锁：

| 层 | 动作 | owner | 该层的红线 |
|---|---|---|---|
| ① 发射 | `metrics export --anonymous`（`build_anonymous_export`） | 消费者侧 | `--anonymous` 必填，**不提供**非匿名导出这条路（不给出漏的把手） |
| ② 运输 | 贴进**常驻 intake issue**（人肉带出） | 消费者 | skill 从不自动上报 |
| ③ 接收 | raw export 落过程区（§5.4），**永不入 git** | owner | 逐项原始数据不随 install 分发 |
| ④ 汇集 | `metrics rollup <export.json>...` 纯函数：只读、无时钟、确定性 | owner（agent 代跑） | rollup **从不写阈值**，只算 pooled 分布 + 是否达档 |
| ⑤ 批准 | 决定采纳 / 修订哪些 Target，记入决策日志 | **Human 独任** | 无 Human 批准即无 `calibrated: true` |
| ⑥ 回写 | 批准值 + `calibration_key` **构建期拷贝**进代码常量 | owner | 运行时只读自家常量，从不回指 `docs/` |

**pooled-rate 判据（机制的核心，不是统计口味）**：跨 run 聚合**禁止平均百分比**——`100%` 来自 2 个 plan
与来自 200 个 plan 的证据强度不是一回事。五项都能从 export **已保留的计数**重算，所以 rollup 只吃计数、
不吃比率（能独立重算的东西就不要信别人给的数）：

| 指标 | pooled 重算式 | 依赖的 export 字段 |
|---|---|---|
| `token_per_effort` | `Σvalue / Σeffort` | `value` / `effort` / `recorded` |
| `orchestration_rounds` | 分布（min / median / max），不给单一均值 | `breakdown` / `events.by_type` |
| `cohesion_hit_rate` | `Σkept / Σannotated` | `denominator` 的 verdict 分布 |
| `reflow_correctness` | `1 − Σviolations / Σchecked` | `checked` / `violations_count` |
| `settlement_trigger_rate` | `Σsettlement / Σ(orchestrate + settlement)` | `events.by_type` |

**「几份」怎么数，以及要付的代价**：`fingerprint` 是**按内容**去重的稳定别名，不是身份标识——两个不同
消费者跑出**同形** run 会得到同一指纹。判据取 **distinct fingerprint 数**为 N（保守下限），同页并报原始
接收数。**代价（已认）**：这会低估证据多样性；宁可用一份数据多等一轮，也不把重复形态当独立佐证。

**三档触发条件**（按**证据语义**分档，不按指标编号分档）：

| 档 | 语义 | 成员 | 翻 `calibrated` 的条件 |
|---|---|---|---|
| **A 建立区间** | 初值恒 `threshold: null`（§9 明令不设先验），首份数据只为**定区间** | `token_per_effort`、`orchestration_rounds` | ≥ **2** 个 distinct 指纹含该项 datum；批准值在页与报告里**明标「描述性、非验收性」** |
| **B 检验初估** | 现场数据可**确认或修订**初估；修订属 Human 决策，入决策日志 | `cohesion_hit_rate`（≥80%）、`settlement_trigger_rate`（≤10%） | ≥ **3** 个 distinct 指纹 **且** pooled 分母 ≥ **10**（annotate 计数太薄时 80% 没有意义） |
| **C 不变式确认** | 违反 = **bug 报告**，绝不靠放宽阈值来「校准」 | `reflow_correctness`（=100%） | ≥ **1** 个 distinct 指纹且 `violations_count` 合计为 0；出现违反即走缺陷通道、**阈值不动** |

A/B/C 的划分本身要落测试。这不是形式区分：C 若被并进 B 的方法论，最坏后果是把派生逻辑的
bug「校」成可接受基线。

**缺 datum 是允许状态，不是 0**：`token_per_effort` 依赖消费者主动 `metrics record`（CLI 看不见 agent 的
token 用量，§9 明载为外部事实）。该项无数据时恒 `threshold: null` + `calibrated: false`——
**不把缺数据当 0，也不让 A 档的迟迟不到去拖住 B/C 档收口**（分档正是为此）。

**已批准表落点 = skill 自身 `references/`（随 install 分发）**：reference 页 `dp_driven-calibration.md`
承载已批准数值、各档样本计数、`calibration_key` 与决策日志；原始 export 仍留过程区。选它的理由：阈值是
skill **据以行动的事实**，按 cross-boundary 纪律必须「构建期内联、运行时只读自家文件」；
若放 `docs/` 侧，install 不带，消费者只能对着一句 `calibrated: true` 而无从核对证据强度——那正是本 skill
一贯反对的假绿。**代价（已认）**：其它消费者的 pooled 统计会随 skill 分发给所有安装者；因此**只发聚合值**，
不发逐项行、不发 fingerprint。

**五条机械锁（prose 不算保证）**：

1. **一致性**：代码里的 Target 常量 == 已批准表（解析比较，漂移即红）。
2. **不自相矛盾**：`report()` 侧，`calibrated: true` 当且仅当 `calibration_key` 非空且该项在
   `CALIBRATION_RATIFIED` 中有批准值——`report()` **不自判档位**（档位条件是否满足是 ④ 层
   rollup 的 readiness 输出，供 ⑤ 层 Human 决策；运行时只读自家常量）。
3. **canary**：改已批准表一个数值，锁 ① 必须变红（证明真在读表，而非硬编码枚举）。
4. **档位封闭**：A/B/C 成员集合与 §9 表逐项对齐，新增 metric 未归档即红。
5. **未达档不得静默**：条件未满足时 `calibration_targets` 恒非空（达标与否的机械判定在 rollup readiness，
   不在 report）。

**范围修正**：`claim` 租约默认值 **无任何可校准 datum**（`renew` 从不落事件，export 也不含时长）。给它造
证据就得补 `renew` 事件并把时长分位塞进脱敏产物，那会同时破两条既有锁。故把它**移出 §9 校准范围**，
改按工程参数定性收口（见下）；不在此留一个永远翻不了绿的占位。

> **[定稿] claim 租约默认值**：现实现里 `renew` 从不落事件、export 不含时长，300s 的"准不准"在 §9 口径内
> **不可观测**。**定性：300s 是工程经验值，永不进 §9 校准面（by design）**；失效模式本地可观测——太短 ⇒
> 过期接管 / release-reclaim churn，太长 ⇒ 挂起。调法 = per-destination `--lease-seconds`；**仓库默认只在
> intake export 的 claim/release/reassign 计数呈现系统性 churn 模式时才复议**，复议记录走
> `dp_driven-calibration.md` 的 decision_log。代价（已认）：300s 没有数字化的达标退出判据——没有 evidence
> 却造一条数字判据，正是本仓库反对的形状。

## 10. 设计锚 ↔ 实现可追溯

> 逐条设计不变式对应到实现落点（`basename.py · 符号名`，源在 `skills/codebase-docs/zj-dp-driven/`）
> 与至少一条可失败锁测试。**不含行号**（行号随增删漂移，非稳定锚）。`[定稿·已实现]` 项以本表为落地证据。

**载体表（`dp_driven_carrier.py · _SCHEMA`）**：`meta` · `task` · `task_plan` · `finding` ·
`finding_membership` · `ticket` · `edge` · `claim`。状态词表、claim 层名、结算哨兵与租约常量在
`dp_driven_model.py` 顶部常量块（`SETTLEMENT_AGENT`、`DEFAULT_CLAIM_LEASE_SECONDS`、`NO_LEASE`）。

| 设计锚 | 实现落点 | 锁测试 |
| --- | --- | --- |
| §2 五实体 + 索引/归属 | `dp_driven_model.py · add_task/add_finding/add_ticket` | `test_dp_driven_carrier.py` |
| §2 pool（派生视图，不存储） | `dp_driven_model.py · pool` | `test_dp_driven_model.py` |
| §3.1 状态单一源（task 不落库） | `dp_driven_model.py · add_task/task_view` | `test_dp_driven_model.py` |
| §3.2 blocked 恒派生 / 缺席非 false | `dp_driven_model.py · _holding_edges / node_view` | `test_dp_driven_model.py`；`test_dp_driven_carrier.py`（sqlite 不落 blocked 列） |
| §3.2.1 external_hold 正交 | `dp_driven_model.py · set_external_hold / node_view` | `test_dp_driven_model.py` |
| §3.3 task 投影 | `dp_driven_model.py · task_view` | `test_dp_driven_model.py` |
| §3.4 ticket 单归属 / finding 多归属 | `dp_driven_model.py · assign_ticket / add_finding` | `test_dp_driven_model.py` |
| §3.5 finding 处置 = 标态 + 全归属摘除 | `dp_driven_model.py · dispose_finding` | `test_dp_driven_model.py` |
| §3.5 处置终态锁定（已处置 finding 不可改写） | `dp_driven_model.py · dispose_finding`（同目标 no-op / 冲突抛 `E_FINDING_ALREADY_DISPOSED` 回报首次） | `test_dp_driven_disposal_idempotency.py` |
| §3.6 F1 全局内层图 / F2 外层商图 | `dp_driven_carrier.py · edge` · `dp_driven_model.py · plan_is_blocked` | `test_dp_driven_model.py` |
| §5.1 完成判据 | `dp_driven_model.py · is_complete` | `test_dp_driven_model.py` |
| §5.3 sqlite 仅过程态、不被长期文档反向引用 | `dp_driven_carrier.py` 模块文档 + SKILL.md 闭包纪律 | 纪律性约束；治理侧由 `check-docs-dangling-refs` + ontology `UNMAPPED_PAGE` 捕获 |
| §7 Q1(a) `derived_from_finding` 物化列 | `dp_driven_carrier.py · ticket` | `test_dp_driven_carrier.py` |
| §7 Q1 派生幂等（重放不重复产子票，保 1→n） | `dp_driven_model.py · add_ticket(idempotency_key=)` · `dp_driven_carrier.py · ticket.idempotency_key` · CLI `ticket add --idempotency-key` | `test_dp_driven_idempotency.py` |
| §4.0 init（destination → carrier） | `dp_driven_cli.py · cmd_init` · `dp_driven_model.py · init` | `test_dp_driven_cli.py` |
| §4.4 两层 claim（claim 表 + API） | `dp_driven_carrier.py · claim` · `dp_driven_model.py · claim/release/list_claims` | `test_dp_driven_claim.py`；`test_dp_driven_carrier.py` |
| §4.4 claim 门（status 改写受控）+ lock-free | `dp_driven_model.py · _require_claim_free_or_mine` · `dp_driven_cli.py · cmd_task_status/cmd_ticket_status`（经 `_epoch`） | `test_dp_driven_claim.py`；`test_dp_driven_wiring.py`（StatusGate：过期放行 + 未过期仍挡） |
| §4.4 carrier 单写者原子性 | `dp_driven_lock.py · acquire` | `test_dp_driven_lock.py`（跨进程互斥） |
| §4.4 claim TTL（heartbeat/lease，expired 派生不存储） | `dp_driven_carrier.py · claim.last_seen_at/lease_seconds` · `dp_driven_model.py · claim/renew/claim_owner/list_claims/_is_expired` · CLI 接时钟到写命令 | `test_dp_driven_ttl.py`；`test_dp_driven_cli.py`（ClaimTtlCli）；`test_dp_driven_wiring.py` |
| §4.4 release 判别码（observability，**不改 `bool` 语义**） | `dp_driven_model.py · release / claim_release_reason` · `RELEASE_OUTCOME_*` 常量 · `dp_driven_cli.py · cmd_release` | `test_dp_driven_claim.py::ReleaseOutcomeDiscrimination`（全矩阵漂移锁）；`test_dp_driven_cli_contract.py` |
| §4.4 容器 claim（父 live 租约沿 parent_id 覆盖子树，覆盖**不落新列**） | `dp_driven_model.py · container_owner`（只读派生）· `_require_claim_free_or_mine` · `claim(covers=)` · `dp_driven_carrier.py · claim.covers` · CLI `claim --covers` | `test_dp_driven_claim.py::ContainerClaim`；`test_dp_driven_carrier.py::test_claim_round_trip` |
| §4.4 过期直接 claim 不掩蔽容器保留（过期=惰性，回落容器判定） | `dp_driven_model.py · _require_claim_free_or_mine`（过期/无 claim → free 路走 `container_owner`）· `container_owner` | `test_dp_driven_claim_expiry.py`（含 #347 委派认领不受影响对照） |
| §4.5 结算轮（收纳 pool + blocks 拓扑序 + plan-claim 退化） | `dp_driven_model.py · settlement_run + _topo_order_pool` | `test_dp_driven_settlement.py`；`test_dp_driven_claim.py` |
| §3.2/§4.5 依赖环闸门（blocks 图必须是 DAG） | 写前拒环 `dp_driven_model.py · add_blocks`（借 `_blocks_path`）· 存量检出 `validate` · 结算拒建 `settlement_run` · helper `_blocks_adj/_blocks_path/_blocks_cycle/_fmt_cycle` | `test_dp_driven_cycle.py`（写拒 / 环不半写 / 跨型环 / diamond 不误判 / 存量环 / 结算拒建且不建 task） |
| §4.2 热插资格闸门（目标须持 live Plan Claim；external_hold 不标『无阻塞』） | 只读筛选 `dp_driven_model.py · in_flight_plans(epoch)` · 标签折入 `dp_driven_optimize.py · suggest(epoch)` 的 hotplug `rationale` · CLI `suggest/orchestrate --now` | `test_dp_driven_hotplug_claim.py` |
| §3.6 F3 / §4.2 编排 optimizer（种子-扩展贪心，4 因子内聚分） | `dp_driven_optimize.py · suggest/execute · score_subset` · 只读输入 `dp_driven_model.py · in_flight_plans` | `test_dp_driven_optimize.py`；`test_dp_driven_orchestrate.py`；`test_dp_driven_wiring.py`（OrchestrateLease / SettleDelegation） |
| §4.5 / §3.6 F3 结算实现唯一性（settle 步委派 settlement_run，无第二实现） | `dp_driven_optimize.py · execute` 的 `settle` 步委派 `dp_driven_model.py · settlement_run` | `test_dp_driven_wiring.py::SettleDelegation`（等价不变式 + 源码级无第二实现） |
| §3.5 形态②③ / §7 Q1 溯源列（finding→finding / finding→task） | `dp_driven_carrier.py · finding/task.derived_from_finding` · `dp_driven_model.py · add_finding/add_task(derived_from=)` · `dp_driven_optimize.py · _relations` | `test_dp_driven_derivation.py` |
| §5.2 两段式收摊（快照→治理门→删） | `dp_driven_model.py · closeout_export_summary / _verify_governed / _delete_carrier` · CLI `cmd_closeout_delete`（marker 随 carrier 清除） | `test_dp_driven_closeout.py`；`test_dp_driven_wiring.py`（CloseoutMarker） |
| §5.2 跨代交接保依赖（已放弃前驱不得静默解锁） | `dp_driven_model.py · closeout_fork`（写前）+ 只读 `_carry_unmet_deps` 抛 `E_CARRY_UNMET_DEP`；已完成前驱丢弃合法 | `test_dp_driven_carry_unmet_dep.py` |
| §5.2 corpus 三终态契约 + marker 治理抓手 | 文本落 `dp_driven-closeout.md` · `dp_driven_model.py · closeout_audit_provenance`（只读，advisory，门不变） | `test_dp_driven_closeout.py::GovernedProvenanceAudit`；`test_dp_driven_cli.py::CloseoutProvenanceCli` |
| §6 可视化 R1–R6（Mermaid 后端，只读+确定） | `dp_driven_viz.py · render/render_to_file`（收 `epoch`，`viz --now` 对 `.mmd` 生效） | `test_dp_driven_viz.py`；`test_dp_driven_viz_cli.py`；`test_dp_driven_wiring.py`（VizClock） |
| §6 R7 交互式 HTML 卡片（内嵌同一 Mermaid + IR 快照，零回写） | `dp_driven_viz.py · build_node_ir/default_html_path` · `dp_driven_viz_html.py · render_html/render_html_to_file` · CLI `viz --format html` | `test_dp_driven_viz_html.py`（id 对齐 / 过期透明 / 只读 / 转义 / pan-zoom chrome / CLI） |
| §9 metric 采集（5 指标可重复测量方法；sidecar 事件日志，日志≠状态） | `dp_driven_metrics.py · append_event/read_events/report/reflow_check/build_rollup/ratified_drift` · CLI `metrics record/annotate/report/reflow-check/export/rollup` | `test_dp_driven_metrics.py`（日志惰性 / 分母诚实 / 审计可证伪 / 收摊清日志）；`test_dp_driven_wiring.py`（settle 事件成对） |
| §9.1 汇集机制（六层管道 ④⑥ = `build_rollup` + `metrics rollup` + 按批准拷贝取值） | `dp_driven_metrics.py · build_rollup/ratified_drift/CALIBRATION_*` · evidence 页 `dp_driven-calibration.md` | `test_dp_driven_rollup.py`（pooled canary / fingerprint 去重 / 封闭 schema / 三档成对边界 / 输入加固 / 锁①②④） |

**唯一待项（不是代码）**：§9 / §9.1 的汇集机制已定稿并落地；v1 批准表为空 ⇒ `report()` 全 `calibrated: false`。
待的只剩**现场校准数据到位**（A/B/C 三档各自的 distinct-fingerprint 与分母条件目前都是 0），属 §8 未决面，
不属本 skill 的代码范围。

## Source map

- [zj-docs-ontology SKILL.md](../../skills/codebase-docs/zj-docs-ontology/SKILL.md) — §5.2 收摊阶段治理 md 语料的下游执行者；本页"过程即燃料"落地的运行时依赖权威。
- [ADR 0010 — 本地文件持久化约定](../zj-adr/0010-local-file-persistence-convention.md) — §5.4 过程态落点纪律的上游约定；sqlite + md 双载体的落点必须遵循。
- [dp_driven_model.py](../../skills/codebase-docs/zj-dp-driven/scripts/dp_driven_model.py) — §3 全部不变式与派生态核心的实现；逐条锚点见 §10。
- [dp_driven_carrier.py](../../skills/codebase-docs/zj-dp-driven/scripts/dp_driven_carrier.py) — §2 五实体 SQLite 载体 schema 的实现。
- [dp_driven_workflows.md（install 侧全景图）](../../skills/codebase-docs/zj-dp-driven/references/dp_driven-workflows.md) — agent 视角的「场景 → 命令序列 → 不变量自查」；§6.5 是与之对偶的 Human readiness 视图（引用，不复制命令）。
- [dp_driven_viz.py](../../skills/codebase-docs/zj-dp-driven/scripts/dp_driven_viz.py) — §6 可视化 Mermaid 渲染（只读+确定）+ R7 节点 IR 快照 `build_node_ir`。
- [dp_driven_viz_html.py](../../skills/codebase-docs/zj-dp-driven/scripts/dp_driven_viz_html.py) — §6 R7 单文件交互式 HTML viewer（内嵌图体+IR，点击→卡片，零回写）。
- [dp_driven_metrics.py](../../skills/codebase-docs/zj-dp-driven/scripts/dp_driven_metrics.py) — §9 metric 采集 + §9.1 汇集：sidecar 事件日志、5 指标算式、双记账审计、`build_rollup`/`ratified_drift`/`CALIBRATION_*`。

> **本页性质**：本 skill 已有代码目录，自身实现锚点见 §10 及上述 skill 实现链接；前两条仍是本页实现所依赖的
> 外部权威。§8 里的 `[目标]` / `[未决]` 断言尚未对齐源码，不得升级为"与实现对齐"。

## Related authority

- [skill 运行期闭包自包含](zj-skill-runtime-closure.md) — `design.skill-runtime-closure`：本设计页不被任何运行时 skill 反向依赖，仅 reviewer 留痕。

## 基准轮边界声明

`[定稿]` 本页确立**定位 + 功能模型 + 概要设计**基准，分阶段回灌代码（各阶段的锚点汇总见 §10，此处不逐阶段记史）。
**刻意留待实跑**：§9 阈值与 optimizer 权重的**实跑校准**——机制已定稿（§9.1），待的是 A/B/C 档各自的现场 export
计数达标；数据只能来自真实 destination 的推进，不属本 skill 的代码范围。claim 租约默认值不在此列（已按工程
参数定性收口，见 §9.1 末）。各阶段不假装做了后续项。
