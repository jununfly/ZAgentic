---
doc-kind: design
authority: primary
authority-id: design.zj-strategic-discuss-skill
model-elements: [entity.design]
---

# zj-strategic-discuss — 战略讨论 skill 设计

> 状态：设计已收敛（产品形状、讨论过程、执行机制）；slice1-5 已实现并验证，
> 正式 skill 已提升（2026-12-15）；F-5 校准回路已裁决，见文末两份 Amendment 2026-12-15。
> 方法 SoT 在 [`../agreements/strategic-discussion-method.md`](../agreements/strategic-discussion-method.md)，
> 本文只定义它如何产品化为一个 skill，不复述方法内容。
> 讨论过程参照 [zj-discuss 设计](zj-discuss/design.md) §3.3 的"固定议程 + 动态议程 + Human 逐轮拍板"范式；
> 执行机制以 **ReAct（Reasoning + Acting）为核心**，**借鉴** [zj-dp-driven 设计](zj-dp-driven-skill-design.md)
> 的状态机思想但**不与其耦合**（2026-12-14 真机验证后裁决，见执行机制章）。
> 本文记录的判决是多轮对齐的结果；改动形状须走裁决，不由此页自行演化。

## Question

战略讨论方法已有完整 SoT，但只是规范：没有触发点、没有机械校验、没有真实裁决闭环。
把它做成什么产品形状、讨论过程如何编排、状态转换由谁驱动、用什么机制跑起来，
才能把方法的不变量（Human 裁决、落盘为准）变成可执行结构？

## Decision

**薄 skill，不是 agent。** 方法继续留在 SoT 页，skill 只做三件事：触发、导航、调校验器。

产品形状判据 = "谁驱动状态转换"的三层分工（详见同名章节）：固定议程由方法不变量推进，
动态议程由状态评估函数导航（只给建议、不改实质），实质决策由 Human 逐项拍板落盘。
agent 化会把"不裁决"退化成提示词约束并漂移；skill 化能把它落到脚本的硬失败上。
形态要跟不变量对齐，不跟名词对齐。

**执行机制 = ReAct 为核心 + 借鉴 dp-driven 设计思想、不耦合。**
ReAct 的"推理→行动→观察"是每个议程的本体节奏，**一个循环 = 一个固定议程的推进**；
dp-driven 只作为**设计参照**（状态单一源、派生态、前置依赖、memoization、两段式收摊），
不调用其 CLI、不共用 carrier、不接受其 optimizer。
裁决依据：真机验证证明 optimizer 会新建层一 task（F-9），在别人引擎外套准入闸门是"复杂度归我、控制权不在我"——
直接解耦，让 ReAct 自己持有状态机。

## 讨论过程：固定议程 + 动态议程 + Human 拍板

参照 [zj-discuss 设计](zj-discuss/design.md) §3.3 的议程范式，但换掉内核：zj-discuss 编排
"角色独立视角"，本 skill 编排"方法四步 + 算胜回环"。两者共享同一条纪律——
**固定议程是底线不可跳过，动态议程只在框架内依状态加深覆盖，Human 逐拍板点裁决**。

### 固定议程 G1–G6（底线，不可跳过）

映射方法四步主链，外加首尾两道门：

| 议程 | 内容 | 对应方法步骤 | 不可跳过的理由 |
|---|---|---|---|
| G1 启动 | 声明参与者清单 / 元角色 / 职能 /（多 Human）Objective DRI | roles-and-authority §2 | 权责是后续所有对齐的前提 |
| G2 战略讨论 | 想做 ∩ 可做 → 北极星 + 四个 Backlogs | 第一步 | 定义目标的第一前提 |
| G3 行动能力 | 能做 → KeyActors / KeyActions / Results Backlogs | 第二步 | 把理论可选收敛到现实可做 |
| G4 落地路径 | 该做 → OKR / Projects / Roadmap | 第三步 | 形成可算胜的完整链 |
| G5 算胜门禁 | 五事核对 + 红线 + 回退路由 | 第三步结束门禁 | 没算过不允许进 PDCA |
| G6 交接 | 算胜通过 → 移交给 zj-to-plan（冻结在下游 skill 完成） | PDCA 的 P | 结论须可执行（zj-discuss 硬规则 5） |

固定议程保证"方法的每一步都真实发生过"，对应校验器的红线检查。

### 动态议程 D1–D5（依状态选择下一步，不删固定阶段）

借 zj-discuss 的状态模型思想，但状态量换成方法原生概念（全部从产物机械提取）：

| 状态量 | 取值来源 |
|---|---|
| 对齐完成度 | decisions 中 resolved / 总数 |
| 北极星清晰度 | context 页北极星字段是否 resolved |
| DRI 覆盖率 | Objective / KeyAction / Project 有 DRI 的比例 |
| 算胜健康度 | 五事真/否/存疑分布 + 回退轮次 |
| 张力 | KeyAction 之间事务性冲突（影响同一 KR 反向）数量 |

决策函数（每轮依状态选一个动作，**不允许跳过 G1–G6**）：

| 触发状态 | 动态议程动作 |
|---|---|
| 参与者清单未声明 | D1 回到 G1 补声明 |
| 北极星未 resolved / 上游 decisions 未全 resolved | D2 停在该拍板点，回 G2 补对齐（**禁推下游**） |
| DRI 覆盖不全 | D3 回 G3 补 KeyActor / 指 DRI |
| 算胜红线不过（将/法不足） | D4 回 G3；道/北极星问题回 G2；OKR 推不出北极星回 G4 重排 |
| 五事存疑 > 1 或某存疑无依据 | D5 聚焦轮：只补该存疑项的证据，不重跑全链 |
| 全过 | 推进下一固定议程 |

护栏（对齐 zj-discuss §3.3）：只加深覆盖、不删固定阶段、不为凑数加视角；
**动态议程不得产生新 decisions**——它的输出是"下一步去哪"，不是"结论是什么"。

**`mode: mvp` 与"不可跳过"的边界（已定稿，F-11）**：裁剪只能删减**议程内部的产出项**（如 KeyPoints /
Strategys 两个 Backlog 可合并进 Objectives，五事软核对可只留红线），
**不得删减 G1–G6 议程本身**——六步骨架是全量/MVP 共有的底线。
"结算轮"（线性收尾）只用于议程**已全过**之后的散乱剩余项归位，不是跳过议程的通道。
Human 已拍板（2026-12-14）：MVP = 六步骨架不变、只精简每步产出。此边界为设计定稿。

### Human 拍板点（对齐锚点，落盘为准）

zj-discuss 是"Human 逐轮拍板"，本方法只需**逐拍板点**拍板（更省 Human 注意力），但落盘纪律相同：

| 拍板点 | 触发条件 | 必须落盘什么 |
|---|---|---|
| P1 方向 | G2 出北极星 / 三列交集 / 放弃什么 / 阶段优先级 | context 页 decisions 逐项 resolved |
| P2 认领 | G3 KeyActions 成形 | DRI 指派 + 凭据写入 KeyActors Backlogs |
| P3 算胜 | G5 五事核对完成 | 算胜结论（通过 / 回退事由 / 交 Human 裁决） |
| P4 超轮兜底 | 回退 ≥ 3 轮仍未通过 | 北极星调整 或 接受风险进 PDCA（SoT 第 161 行） |

每个拍板点未落盘 → 动态议程在该点硬停，不得自行推进。这是"落盘为准"的过程化。

## 谁驱动状态转换：三层分工

这是重新设计的核心。原表述"每次转换由 Human 对齐动作触发"过粗——
它分不清"谁决定往下走一步"和"谁裁决这一步的内容"，导致要么 Human 被当成调度员，
要么 Agent 借"推进流程"之名实质拍板。拆成三层，权责正交：

| 层 | 驱动者 | 驱动什么 | 不得做什么 |
|---|---|---|---|
| **流程层** | 固定议程 G1–G6 + 动态议程 D1–D5（确定性代码 + SoT 规则） | 决定"下一步去哪个议程 / 是否回退 / 停在哪个拍板点" | 不得产生 decisions、不得替 Human 裁决 |
| **裁决层** | Human（P1–P4 拍板点） | 决定"方向 / 认领 / 算胜结论 / 超轮兜底"——写进 decisions 才算数 | 不参与调度（不必回答"下一步调哪个脚本"） |
| **生产层** | Agent（研究 / 设计 / 评审） | 在给定议程内产出候选：SWOT / Backlogs / OKR / 算胜证据 | 无最终裁决权；多 Agent 建议直呈 Human，彼此不得自行收敛 |

三层的关系：**流程层驱动状态机，裁决层授权状态跃迁，生产层填充状态内容**。
关键不变量——**流程层只能把状态机开到拍板点门前，无法越过；越过所需的钥匙（decisions）只由裁决层签发**。
这把 SoT 元规则"Agent 无最终裁决权"从一句禁令变成状态机的物理结构：不是"叫它别裁决"，
而是"它手里没有裁决所需的那把钥匙"。

与 zj-discuss 的对应：其流程层 = 固定/动态议程引擎，裁决层 = Human 逐轮拍板，生产层 = 跨会话独立角色视角。
差别只在 zj-discuss 的独立视角是"真隔离的结构错位"，本 skill 的生产层是"同会话的方法步骤执行"——
因此本 skill 不继承 zj-discuss 的"防回声承重警告"规则（无角色扮演，无需隔离），
但继承"结论须可执行"和"停规则"（覆盖拍板点即推进，不无限加轮）。

## 执行机制：ReAct 为核心，自研状态机

三层分工回答"谁有权做什么"，本节回答"用什么机制跑起来"。
**ReAct（Reasoning + Acting）是本体节奏，不是外挂包装**：每个固定议程就是一次 ReAct 循环，
循环推进即议程推进。状态机自研，只借鉴 dp-driven 的设计思想（见下表），不依赖其任何运行时组件。

### 为什么解耦 dp-driven（真机验证后的裁决）

曾用 dp-driven CLI 真机跑 G2 映射（destination=北极星、task=G2、三个 ticket 覆盖 SWOT/交集/拍板）。
多数映射成立，但**两条证明耦合路线不可行**：

| 真机发现 | 后果 |
|---|---|
| `orchestrate --execute` **新建了 task1（结算轮）**——optimizer 会另起层一 task | "固定议程锁死层一"在 dp-driven 上只能靠外部 whitelist 准入；复杂度归本 skill，控制权却在引擎手里 |
| 三个 ticket 全完成后 task 仍"未完成"，须显式 `task status --set 已完成` | "议程通过"要记两套状态（ticket 完成 + task 终态）；这是引擎的状态模型强加的，不是方法需要的 |

裁决：**不在别人引擎外套闸门，直接解耦**。ReAct 自己持有状态机，
议程序列由固定议程锁死（没有 optimizer，不存在另起 task 的问题），
"议程通过"由方法语义直接定义（见下文双判据），不被外部状态模型绑架。
真机验证的价值是证伪耦合、锚定自研需求，不是保留映射——原始记录见 F-9 / F-10。

### 借鉴什么 / 不借鉴什么

从 [zj-dp-driven 设计](zj-dp-driven-skill-design.md) 借鉴**设计思想**，用自己的轻量载体实现：

| 借鉴的思想 | 本 skill 的落地（自研） |
|---|---|
| 状态单一源、越往上越派生（§3.1） | 产物文档是唯一状态源；议程完成度、卡点、轮次全部派生读取，不另存 |
| 被阻塞派生、从不落盘（§3.2） | 拍板点的"被阻塞"由上游 decisions 未 resolved 派生，不写字段 |
| finding memoization（§3.5） | 已 resolved 的 decisions 不重问 Human；已落盘结论不重做 |
| scoped context / memory（§2） | 每个议程在产物文档对应 section，就地承载该轮的上下文与结论 |
| 两段式收摊（§5.2） | 过程快照（resume 用）可随时删；产物文档永久留存 |
| 渐进披露 | 每轮只读当前议程 section + 前序依赖，不全量载入 |
| 结算轮（§4.5） | 议程全过之后散乱剩余项退化为线性收尾，不做分组合并（**不是跳过议程的通道**，见 F-11 定稿） |

**不借鉴/不耦合**：不调用 dp-driven CLI、不共用 carrier schema、不接受 optimizer 编排、
不在执行期与本 skill 共享过程态。dp-driven 仍可用于**算胜通过之后**的执行期（见"与现有链的接口"），
那是独立用途，与本 skill 的讨论期机制无关。

### ReAct 循环的四步定义

| ReAct 步 | 本 skill 语义 | 谁执行 | 落点 |
|---|---|---|---|
| **Reasoning（Thought）** | 读五个状态量 → 查动态议程 D1–D5 → 得出"当前议程 + 下一步动作类型" | 流程层（确定性代码 + 路由表） | 不落盘（派生计算） |
| **Acting（Action）** | 三类动作：内容生产 / 机械校验 / 拍板请求 | 生产层 Agent（前两类）+ 裁决层 Human（拍板类） | 内容写产物候选；校验出结果；拍板出 decisions |
| **Observation** | 动作结果回灌：新事实 / 校验结果 / Human 票决 | 流程层读回 | 写进产物文档（decisions / findings / 算胜记录） |
| **收敛判定** | 双判据：**拍板 decisions 已落盘 且 议程状态显式置终态** | 流程层（校验器） | decisions 字段（条件 1）+ 议程 section 的 `agenda-status` 字段（条件 2） |

**Thought 必须是确定性状态评估，不是 Agent 自由推理。** 若让 Agent 的自由推理当 Thought，
它会把"推理出该拍板"变成"替 Human 拍板"——正是三层分工要杜绝的越权。
生产层 Agent 只在 Acting 阶段被调用填内容，不产出裁决。

### 议程通过的双判据（吸收真机教训）

真机证明"ticket 全完成 ≠ task 完成"。自研机制不做两套状态，但仍需**两个条件同时成立**才允许推进：

1. 该拍板点的 decisions 已全部落盘（钥匙已签发）；
2. 该议程 section 的 status 被**显式**置为 `已完成`（不是靠子任务完成隐式推导）。

理由：条件 1 保证裁决发生，条件 2 保证"这一步真的走完了"是显式事实、可审计、可 resume 读取。
缺一不可——只有 1 会停在伪完成态，只有 2 是无裁决越权。校验器加此门禁，canary 锁住两种残缺态。

**Thought 路由必须与收敛判据口径一致**（Slice 2 实跑暴露）：初版骨架里 Thought 只看 decisions 与状态量，
在"decisions 全签发但议程未显式终态"时仍输出 `ADVANCE`，与收敛闸门的拦截矛盾。
修正后 Thought 的 `ADVANCE` 分支也要求议程已显式终态——
**闸门能拦住还不够，路由本身不能给出与闸门相反的指令**。记为 F-12 并锁为 canary。

### 一个循环的边界示例（G2 战略讨论）

```
Thought  读状态量：北极星 unresolved、decisions 0/4 → D2 停在 G2、禁推下游
Action   生产层：铺 SWOT → 三列交集 → 北极星候选（写产物候选）
Observe  findings 追加：原文可变 / decisions 是唯一入口…
Action   裁决层：P1 拍板点请求 —— Human 签发 decisions
Observe  decisions 落盘 4/4 resolved → 状态量刷新
收敛     decisions 全落盘 + G2 section status 显式置 已完成 → 推进 G3
```

Human 的拍板不是循环外的中断，而是**循环内的一个 Action + Observation**——
这是把"钥匙在裁决层"接到 ReAct 节奏上的关键：ReAct 是整个流程的本体节奏，但 Thought 永远不碰钥匙。

## 架构：壳-骨-状态三层分离

方法的三种成分寿命与性质不同，混在 SKILL.md 散文里是所有软肋的根源。拆开：

| 层 | 承载 | 形态 | 改动权 | 对应驱动层 |
|---|---|---|---|---|
| 壳（编排） | 固定议程 G1–G6 + 动态议程 D1–D5 的推进规则、何时停在哪个拍板点、ReAct 四步的调用顺序 | `SKILL.md`，薄 | 日常可改 | 流程层 |
| 骨（判据 + 执行） | ReAct 状态机（自研）、状态量提取、D1–D5 路由、双判据门禁、算胜红线、存疑≤1、回退≤3、schema 冻结、id 闭合、上游未对齐禁推下游 | `scripts/` 校验器 + `tests/` canary | 改动须走裁决 | 流程层（执行体 = 自研） |
| 状态（现场） | 对齐了什么、没对齐什么、回退几轮、decisions 是否签发、议程 status | **两份产物文档本身**，不另造状态存储 | 只能由裁决层落盘推进 | 裁决层的钥匙孔 |

状态层是关键决策：**产物即状态机**。context 页里"待对齐"标记就是未决态，planning 页的算胜核对记录就是回退轮次计数。
校验器读文档判状态、输出"卡在哪 / 下一步等谁 / 等哪个拍板点"。"落盘为准"由实现保证，不靠承诺；
skill 无状态，任何新会话都能接管现场。三层驱动与壳-骨-状态是同一结构的不同切面：
**驱动分工回答"谁有权做什么"，壳-骨-状态回答"这部分放在哪个文件"**——
流程层 = 壳 + 骨，裁决层 = 产物里的 decisions 字段，生产层 = 会话内的即时产出（不落盘为独立状态）。

**没有 carrier**。过程态就是产物文档的当前版本 + 可随时重生的现场快照（见 Resume 章）；
状态全部落在 durable 产物里，不存在"引擎崩了要从缓存重建"的问题——因为根本没有独立引擎进程。
这是解耦 dp-driven 后的直接收益：状态模型从两套（引擎 carrier + 产物）收敛回一套（产物）。

职责分工：讨论质量交给 [`zj-grilling`](../skills/productivity/zj-grilling/SKILL.md) /
[`zj-discuss`](../skills/productivity/zj-discuss/SKILL.md)（已有，不重写）；
流程纪律交给骨层（机器判形式与路由）；实质裁决留给裁决层 Human（机器判不了战略真伪，只验"存疑必须带依据"的格式）。

## 确定性代码置换清单

### 可置换（收益从高到低）

1. **五事核对拆成 3 机检 + 2 人判**：道（DRI 存在 + 北极星 resolved）、将（凭据非空可解析）、法（OKR 链完整）的数据全在产物字段里，可机检；天 / 地的真伪只能验"有内容、有依据引用"。人工判断面从五项缩到两项。
2. **status 流转 CLI 化**：`draft → accepted` 不许手改，只能由校验器在 gate 全过后 promote。
3. **id / decisions 条目 CLI 生成**：避免手写冲突与格式漂移。
4. **回退路由查表**：失败事由 → 回退步骤是固定表，校验器直接给回退指令。
5. **结构化 SoT + 渲染**：人只改结构化源，markdown 是生成物，byte-equal 校验防"两处漂移"（`shared-conventions` 已验证的模式）。
6. **`mode: full | mvp` 白名单**：裁剪由校验器白名单钉死，不给临场裁量。
7. **上游未对齐禁推下游**：decisions 未全 resolved 时，下游 section 必须为空。
8. **议程双判据门禁**：decisions 全落盘 + 议程 status 显式终态，两者缺一即红（canary 锁两种残缺态）。

### 不可置换（诚实边界）

SWOT 内容质量、三列交集的判断本身、北极星表述合理性、天 / 地的真伪、放弃什么的取舍。
这些是方法的肉，不是流程的骨；强行机检假绿比不检更坏。

## Resume：接管与跨天现场

原弱点"AI 第一步记不记得跑命令"已被重构：用户新开会话时带着意图，缺的不是机会，是把模糊指代解析到唯一 checkpoint。

**关键做法**：代码识别 resume 后，不注入"请先跑状态"这类静态 prompt，而是直接把本 skill 的 `okr status` 命令输出（现场快照）投影进上下文。
AI 不需要执行任何动作就拿到现场。prompt 只是运输工具，货是代码生成的快照。
由于状态全在产物文档（无 carrier），快照就是产物的派生读取，永远与现场一致。

### checkpoint 解析三分支

| 场景 | 代码行为 | 裁决者 |
|---|---|---|
| 活跃 checkpoint 恰 1 个 | 直接锁定，投影现场 | 代码（无歧义） |
| 多个活跃 checkpoint | 枚举候选：议题名 / 最后活动 / 未决项数 / 卡点 | **Human 指认** |
| 0 个 | 明确报"无活跃 checkpoint"，不猜 | 代码 |

多候选时**不给 AI 语义猜测权**：代码只枚举事实，Human 一指认就锁定。
这跟 SoT 元规则"Agent 无最终裁决权"同构——产品入口是方法不变量的投影，
因此不存在"AI 识别不出来"的降级分支，从设计上就不给它识别的权力。

### resume 识别判据（可完全确定性）

`status=draft` + decisions 未全 resolved + 最后一条决策记录距今 > N 小时 → 跨天 resume（额外跑 `diff --since` 对账）；
同样条件但时间近 → 中断 resume（只投影现场）。时间源用**产物文档里 append-only 决策记录的末条时间**，
不用文件 mtime，也不用可删除的现场快照——快照是派生视图，删了不影响判据。

### 入口位置

| 位置 | 评价 |
|---|---|
| CLI 入口 `okr resume`（推荐） | 用户一个固定动作换来必然到场的快照；零平台依赖，非侵入 |
| SKILL.md description 兜底 | 静态提示，降低绕过概率，不保证 |
| SessionStart / UserPromptSubmit hook | 最自动但最重，依赖平台支持，且绕过入口即失效 |

### 剩余软肋

- 单 checkpoint 但用户想说另一个：代码按唯一命中锁定，用户口头纠正，代价几秒。不值得为它加确认步骤。
- 快照生成器自身 bug 会让 AI"自信地拿错现场"：这是新增的确定性债，快照生成必须带 canary 测试。

## 与现有链的接口

skill 负责到"算胜通过"为止，往下不重造执行载体：

算胜通过 → [`zj-to-plan`](../skills/engineering/zj-to-plan/SKILL.md)（七段 work contract，Human 确认后冻结）
→ [`zj-to-tickets`](../skills/engineering/zj-to-tickets/SKILL.md) → [`zj-dp-driven`](../skills/codebase-docs/zj-dp-driven/SKILL.md)（执行编排）
→ [`zj-debrief`](../skills/codebase-docs/zj-debrief/SKILL.md)（PDCA 的 C/A）。

交接契约：北极星 / Objective / KeyAction / KR / 放弃项 → 分别落到 Plan 的 Context / Goals / Non-goals / Verification，
人只核对不重抄。

边界声明：SoT 里的"动态规划过程"是**战略层**回退重生成 OKR，由本 skill 的 ReAct 循环承载；
[`zj-dp-driven`](../skills/codebase-docs/zj-dp-driven/SKILL.md) 只在**算胜通过之后**驱动已冻结 Plan 拆出的 tickets。
两期职责清晰、无共享状态：本 skill 到**算胜通过**为止（G6 只是移交动作，Plan 冻结在下游完成），
产物文档是唯一交接物；执行期由 dp-driven 自己开 carrier，与讨论期无关。
也不新建 roadmap-like skill（退役合并后的 `UNDECLARED_RETIREMENT` 门禁）。

## 产物字段增补

为支持"枚举候选可指认"和 ReAct 收敛判定，产物 frontmatter / section 增补：
`title`（议题名，机械提取）、`last-active`（末条 decisions 时间）、`open-decisions`（未决计数）、
`blocker`（卡在谁 / 哪一步）、`mode`（full | mvp）、**`agenda-status`（当前议程 未完成 | 已完成，显式写）**。
全部可由校验器从产物机械提取或生成，无 AI 自由裁决。

## 产品化加固（后续 slice，非首版）

- `okr init <topic>` 生成产物骨架 + 参与者清单模板。
- 四步 + 算胜状态图渲染成内嵌 Mermaid 的 HTML，标当前位置（复用文档库可视化链路）。
- `okr diff --since` 给"上次确认后发生了什么"的人类可读摘要。
- **算胜校准回路（最有价值）**：PDCA 后对账"算胜预判 vs 实际执行偏差"并存档，积累后五事判据从拍脑袋变成有据可依。这是方法自身的知识复利。
- 裁决审计页：append-only decisions log 渲染成决策史（谁 / 何时 / 确认了什么）。
- 多议题 Portfolio：跨产物的 Objective 父子 / 相关关系看板。

## 实施 slices

1. ~~**dp-driven 映射可跑性验证**~~ **已完成**（2026-12-14）：真机跑 G2 映射，证伪耦合路线、锚定解耦裁决（见执行机制章），未写 skill 代码。
2. ~~**ReAct 状态机骨架**~~ **已完成**（2026-12-14）：临时脚本（gitignored）跑通 G2 单议程空转——Thought 五状态量 + D1–D5 路由、Action 三类、Observation 回灌、双判据收敛、两种残缺态 canary 全过；暴露并修正"Thought 与闸门口径不一致"（F-12）。无真实内容、不含校验器、未写 skill 代码。
3. ~~**真实闭环验证**~~ **全流程完成**（2026-12-14）：真实议题（raw-to-bundle A/B）按 G1–G6 走 ReAct 循环，含跨期 POC 实测 → 转 B → 重算胜通过 → G6 交接。10 项 Human 签发、三次正确 HOLD、Agent 零越权，6 canary 全过。产物 status=accepted（`slice3_closeout.json`）移交 zj-to-plan。暴露 5 个 finding：F-13/15/16 已回写 SoT、F-14 闭环、F-17 新立项线索。
4. **骨层**：结构化 SoT + 校验器 + canary；缺陷态必红、修复后必绿，含"上游未对齐禁推下游"与"双判据"守卫；加 canary 证明"流程层无法签发 decisions"。
5. **入口与 session 投影**：CLI resume + 现场快照 + canary；SKILL.md 描述兜底。
6. **执行衔接与加固**：算胜通过 → Plan 骨架自动生成 → 交给执行期 dp-driven；再按价值追加校准回路等扩展。

## 风险

- **重流程被绕过**：10+1 section 每次全填撑不过两周 → `mode: mvp` 白名单 + 按需展开，不靠口号。
- **算胜主观化**：存疑可随手标 → 每个存疑必须写依据，canary 锁死数量与格式。
- **动态议程越权**：流程层借"推进流程"之名产生 decisions → 靠"钥匙只由裁决层持有"的物理结构 + canary 锁死，不靠提示词约束。
- **ReAct 主体漂移**：实现时把 Thought 交给 Agent 自由推理 → 裁决越权复发 → canary 锁死"Thought 只读状态量 + 查路由表"，SKILL.md 写明生产层不产裁决。
- **自研状态机退化成另一套引擎**：借鉴 dp-driven 时把它的 carrier/optimizer 又搬回来 → 违背解耦裁决 → 借鉴清单以"设计思想"为限，明令不调用其 CLI、不共用 schema；评审时核对。
- **双判据被简化**：只查 decisions 落盘就推进 → 伪完成态 → canary 锁两种残缺态（decisions 全但议程未置终态 / 议程终态但 decisions 未全）。
- **信任锚的极限**：落盘为准防漂移、防遗忘、防狡辩，防不了伪造的语义改动；分级 confirm 缓解（关键裁决由 Human 亲自落命令），剩余风险接受，不建更多机制。

## Amendment (2026-12-15) — 正式 skill 提升裁决与 SoT 分工

> 经 zj-grilling 设计树逐节点裁决（Q1–Q4/Q7/Q8 全部收敛），把 slice4/5 原型提升为
> 正式 public skill（`productivity/zj-strategic-discuss/`）；slice6 留作后续增量。
> 本节记录裁决与事实，不改上文任何设计判决。

### 裁决摘要
- **Q1 时机边界**：现在只提 slice4+5（最小可用形态），slice6 后续增量。
- **Q2 bucket**：`productivity/`（与 zj-discuss/zj-grilling 讨论族同桶；用途定气质，非实现定）。
- **Q3 SoT 分工（本 Amendment 核心）**：见下「SoT 分工」。
- **Q4 索引漂移**：先单独 chore 重生成修复 `zagentic-skills-list` 的既存漂移，再做提升 feat。
- **Q7 命令面**：正式 SKILL.md 只写已实现的 `okr resume`，未实现的 init/status/diff 不写入（诚实边界）。
- **Q8 commit**：chore① regen list → chore② docs 事实修复（本 Amendment + PRD frontmatter + F-4）→ feat skill 提升。

### SoT 分工（Q3=A 分工制）
机械比对证明 `method-sot.json` 与 `strategic-discussion-method.md` **既非判据等价、也非全文等价**：
前者是 agenda/route/threshold 模型的**校验器配置**（validator config），后者是方法规范正文
（purpose 五条、三种成员构成、该做动态框架、五事表、四条红线、五行回退表、跨期回路、
E-E-E 归并、三条 Amendment 理由——JSON 全无；结构上 PDCA 缺失、算胜在 JSON 是独立 G5
而非第三步门禁）。故"合并到 JSON 再从 JSON 生成 PRD"与"从 PRD 派生 JSON"两案均不成立。

定案为**分工制**，两份是不同职责而非同一事实的两份拷贝：
- **Agreement `strategic-discussion-method.md` = 人读方法语义权威**：`doc-kind: agreement` /
  `authority: primary` / `authority-id: agreement.strategic-discussion-method`，已在 doc-map
  Agreement 段绑定（2026-12-15 落位归正：从 `docs/prds/` 移入 `docs/agreements/`，类别未变）；
  承载 why / 裁决史 / 完整方法规范。
- **skill 内 `method-sot.json` = 机读判据（validator config）**：只装校验器实际执行的
  agenda/decision/threshold/status-token/diagnostic-code；**不再称 SoT**（避免第三重虚假权威声明）。
- 两者无生成器同步；漂移由人工在改方法时同步判据，属纪律而非机械门禁（当前仅一个消费者 skill，
  DRY×runtime-closure 的 generate-time inline 管道是多消费者才需要的成本）。

### 提升形态
`skills/productivity/zj-strategic-discuss/SKILL.md` + `scripts/`（validate.py / adjudication.py /
scene.py / cli_resume.py + 两个 JSON）+ `tests/`（16+14 canary）。运行时仅读 skill 自身文件
（`Path(__file__).resolve().parent`），不依赖 `docs/`，closure 合规。

## Amendment (2026-12-15) — F-5 算胜校准回路裁决

> 经 zj-grilling 设计树 4 轮 8 节点收敛（Q1–Q8 全部裁决），F-5 从"待裁决"定案。
> 本切片只固化裁决 + 从 tk2 拆出校准回路 ticket；执行衔接与校准回路实现均留后续轮次。

### 裁决矩阵
| 节点 | 裁决 |
|---|---|
| Q1 边界 | 本轮裁 F-5 + 拆 B 票；tk2 只做执行衔接（代码另轮） |
| Q2 同构程度 | 全形状借鉴：sidecar 事件通道 + 匿名 export + fingerprint 去重 + pooled/readiness + Human gate |
| Q3 存储 | 两层分离：逐 run 原始落 gitignored `tmp/skills-outputs/zj-strategic-discuss/calibration/<topic>/`；ratified 判据 + 累积汇总落 skill 自带的 calibration 参考页（git-tracked、随包） |
| Q4 门禁 | 照搬 §9.1：机制只报 readiness、不写阈值；ratified 才可 `calibrated` |
| Q5 拆票 | 新票挂 task0、`blocks` 从 tk2 来，ref `design#slice6-calibration`（对账需先有执行衔接送达预判） |
| Q6 落位 | F-5 行更新 + 本 Amendment + 另开 ADR 0017（机制/批准分离） |
| Q7 阈值类别 | 只 ratify 指标 Target 值；档位阈值（A≥2 / B≥3 且分母≥10 / C≥1 且零违规）机制固定、测试钉死，与 §9.1 同构 |
| Q8 本轮范围 | 只文档固化 + 拆票；执行衔接实现另轮 |

### 事实依据（机械核查）
- §9.1 的 `calibrated:true` 仅表示 Human ratified（`CALIBRATION_KEY`/`CALIBRATION_RATIFIED`），不表示数据达档；rollup 从不写阈值，只算 pooled 分布 + 逐档 readiness。
- 档位是机制固定常量、测试钉死；只有指标 Target 值经 Human 批准。
- ratified 门禁是纯 dict 比较、无 import，可 clean-room 移植；但 metrics 模块整体 import dp_driven_model，需替换错误类型 + 重命名全部 `CALIBRATION_*`/schema 串——**不调用 CLI、不共用 carrier、不接受 optimizer**。
- 跨 run 存活的只有 git-tracked ledger（如 dp-driven 技能自带的 calibration 参考页）；events sidecar 与 sqlite carrier 在 closeout 删除。ADR 0010 要求逐 run 原始落 gitignored 过程区、ratified 值构建期内联进 skill references。

## Findings（临时区，处理完后删除本 section）

> 这些是对齐过程中浮现的事实与待办，不属设计结论。逐项处理后整段删除。

| id | 发现 | 状态 | 去向 |
|---|---|---|---|
| F-1 | `zj-roadmap-driven` 与 `zj-wayfinder` 已于 `619a6e3`（#321）退役并合并到 `zj-dp-driven`；项目记忆里的旧不变量条目已更新为现行执行链 | 已处理 | 无需再动；若架构页仍有活体引用，另开治理切片 |
| F-2 | 两份 draft 未跟踪、内容已被真实闭环取代 | **已清理** | 2026-12-15 Human 裁决"清理掉"：两份 draft 以 `mv` 备份到 gitignored 归档区（可恢复），未用 `rm`；git status 归零。SoT 修订已 commit，未推 origin |
| F-3 | 两份 draft 违反元规则（上游全"待对齐"却推到算胜、DRI 全待指派） | **已闭环** | 真实闭环的 6 canary（含 dual-criteria A/B、F-12）已实现"上游未对齐禁推下游"守卫，draft 不再承担 canary 素材角色 |
| F-4 | 方法 SoT 自身无 frontmatter `doc-kind`，在文档地图里是 `UNMAPPED_PAGE` 警告；新设计页已按 Design 页约定注册 | **已处理**（2026-12-15） | 归类为 `doc-kind: agreement`（方法论 SSOT），补 `authority-id: agreement.strategic-discussion-method` 并在 doc-map Agreement 段绑定；见本页 Amendment 2026-12-15 |
| F-5 | 算胜校准回路需要跨 run 数据存储，与 `zj-dp-driven` 的 §9.1 calibration rollup 机制同构（其 `calibrated=true` 须 Human ratified，机器不自行定阈值） | **已裁决**（2026-12-15，zj-grilling 8 节点收敛） | 全形状借鉴 §9.1 机制形状、clean-room 不耦合；两层存储（逐 run 原始 gitignored + ratified 值 skill references）；只 ratify 指标 Target、档位固定；见本页 F-5 Amendment + ADR 0017。校准回路已从 tk2 拆为 `design#slice6-calibration` 票（依赖 tk2） |
| F-6 | 文档地图预存一条 dangling link：知识 bundle 设计页条目指向的文件不存在，与本设计无关 | 已知，不处理 | 归属既有治理债，不在此任务修 |
| F-7 | 本设计参照 zj-discuss 范式，但明确不继承其"防回声承重警告"（本 skill 无角色扮演、无隔离视角），只继承"结论须可执行"与"停规则"；两技能同处 productivity/discussion 语义族，边界需防止后续被误合并 | 已在本页界定 | 实现 SKILL.md 时确认无角色扮演语义即可，无需额外动作 |
| F-8 | 曾考虑把 dp-driven 前移为讨论期引擎、两期共用 carrier——已由 F-9 真机证据否决 | **已裁决（否决）** | 解耦：ReAct 自研状态机，dp-driven 退回执行期专用；本页已按此定稿 |
| F-9 | optimizer 层二启发式 vs 固定议程层一的层级张力——真机验证 `orchestrate --execute` 新建 task1（结算轮） | **已验证并触发解耦** | 证伪耦合路线；Solution = 移除 optimizer 依赖（ReAct 无 optimizer），非外部 whitelist 补丁 |
| F-10 | 真机中三个 ticket 全完成后 task 仍"未完成"，须显式 `task status --set 已完成` | **已内化为设计** | 双判据门禁：decisions 全落盘 + 议程 status 显式终态；canary 锁两种残缺态 |
| F-11 | `mode: mvp` 的"可裁剪"与固定议程 G1–G6"不可跳过"存在语义张力 | **已确认（定稿）** | Human 拍板：MVP = 六步骨架不变、只精简每步产出；边界已固化在讨论过程章护栏段，无遗留 |
| F-12 | Slice 2 实跑暴露：Thought 路由表只看 decisions/状态量，在双判据未满足时仍输出 `ADVANCE`，与收敛闸门矛盾 | **已修正并内化** | Thought 的 `ADVANCE` 分支加"议程已显式终态"前提；锁为 canary（路由给出与闸门相反的指令即红） |
| F-13 | Slice 3 真实闭环中，Human 在 P1-4 否决了 SoT agreement 的静态优先级公式，给出动态框架 | **已裁决并回写 SoT** | 2026-12-14 Human 裁决"保留示例+加动态框架"；SoT agreement §怎么判断该做 第 2 条已加 Amendment，动态框架为基准、三阶段公式降为参考锚点 |
| F-14 | Slice 3 真实闭环**全流程走通**：P1/P2/P3/G5/G6 共 10 项 Human 签发，ReAct 在 P1/P2/P3 三次正确 HOLD，全程 Agent 零越权裁决；6 canary 全过；跨期 POC 实测→转 B→重算胜通过→G6 交接 | **全闭环完成** | 快照 `slice3_closeout.json` status=accepted；产物移交 zj-to-plan；draft 去向按 F-2 由 Human 定 |
| F-15 | P2 裁决「DRI 全归 Human」收窄了 SoT「KeyActor 可为 Human 或 Agent」——Agent 可为成员但不可担 DRI | **已裁决并回写 SoT** | 2026-12-14 Human 裁决"明确 DRI 全归 Human"；SoT method 第二步关键规则已加 DRI 归属条 + Amendment |
| F-16 | P3 裁决「认跨期回路」：算胜不过的根因若是执行期前置（如第三条路的 POC 未跑），合法路径 = 派执行期 POC → 拿代价结论回 G5 重算胜 | **已裁决并回写 SoT** | 2026-12-14 Human 裁决"加一行跨期回路"；SoT 回退表已加行 + 跨期回路说明（不计入 3 轮上限）+ Amendment；与 F-5 算胜校准回路相关 |
| F-17 | 跨期 POC 实测 A 的地不可承受（ML 栈全缺 + decisions 数据 0 条 + 16GB 存疑），Human 裁定转 B；POC 结论是「当前代价」，若愿投 ML 栈+积累数据则 A 可改善 | 已记录（新立项线索） | 落 `poc_feasibility.json`；A 的重启属新立项、非本次闭环裁定，不在本设计范围 |
