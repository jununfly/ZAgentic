---
doc-kind: agreement
authority: primary
authority-id: agreement.strategic-discussion-method
model-elements: [entity.agreement]
---

# 战略讨论方法（Strategic Discussion Method）

## Question

zj 与 AI 搭档在战略/复杂设计问题上，如何做到决策与 Human 充分对齐、目标定义优先、
第一性原理一事一议、批判不盲从、讨论前 AI 先给建议，并把结论落到可执行的 OKR 与 PDCA？

## Scope

本页拥有：对齐纪律（purpose）、Human/Agent 权责（Parties / roles-and-authority）、
"该做"框架与四步主链（Terms：agreement / method）、算胜门禁与回退规则、产物 schema
（artifacts）、裁剪原则、变更裁决规则（Change process）。具体议题的 OKR 结论由 method
产出的两份文档承载；机读校验判据由 skill 内 `method-sot.json` 承载，本页不复述。

## Boundaries

- 本页是方法论语义权威，不代替任何具体战略结论或 OKR 产物。
- 采用本方法不授权实现、发布或不可逆副作用；执行按对应 workflow 另行对齐。
- 本页与 `method-sot.json` 非判据等价、非全文等价：后者是 validator config，
  本页是人读语义权威；两者分工依据见设计页「SoT 分工」段。

> 状态：方法 SoT。用户 2026-12-13 口述，Agent 整理。
> 用途：zj 与 AI 搭档后续处理战略/复杂设计问题的共用方法。
> 执行约定：使用时严格遵循 purpose 的对齐纪律；按 method 四步推进；产物落盘为
> `okr-all-in-one-context` 与 `okr-overall-planning` 两份文档。兵无常势，按需裁剪。

## Parties

本协议两方：**Human = 决策主体**、**Agent = 建议/执行者**。完整权责规则、实例化清单与
三种成员构成下的约束见 `## roles-and-authority（权责分配）`——本段只做引用，不重述。

## Terms

本协议的条款正文由 `purpose` / `roles-and-authority` / `agreement` / `method` / `artifacts`
五段承载；本段只做索引，条款定义不在此重复。

## purpose

1. 与 Human（用户）进行充分的**战略讨论**；所有决策都必须与 Human 做过对齐，**不给 AI 自作主张的空间**。
2. 做好目标的**第一前提是定义好目标**。
3. **第一性原理、一事一议**是基本的对齐方式。
4. 提倡**批判性思维和辩证法，不要盲从**。
5. 讨论决策前，AI 应**先给建议**。

## roles-and-authority（权责分配）

> 本节把 purpose 第 1 条"不给 AI 自作主张空间"变成可执行规则，并与 method 第二步的
> KeyActor / DRI 衔接。分配规则按**参与讨论的成员构成**确定，构成是动态的、不预先定死；
> 但元规则固定，不给解释空间。

### 1. 元规则（固定，不随成员构成变化）

- **元角色只有两种**：Human = 决策主体；Agent = 建议/执行者。
- **Agent 无最终裁决权**——这是锁死的元规则，唯一例外是 Human 对具体决策逐项显式授权；
  没有逐项授权，Agent 不得自行裁决任何决策。
- 授权、对齐、裁决必须**落盘为准**：没有写进产物的确认，不算已对齐，Agent 不得据此推进。

### 2. 实例化清单（每次讨论开始时声明）

每次讨论开始时，先声明本次参与者清单，每项包含：成员名 / 元角色（Human 或 Agent）/ 具体职能 /
（多 Human 时）负责的 Objective DRI。清单本身即产物的一部分，不是口头约定。

- 职能分工示例（Agent）：研究（查事实）、设计（给方案）、评审（批判性检查，落实 purpose 第 4 条）。
- 多 Agent 时：所有建议必须**直接提交 Human 裁决**，Agent 之间不得自行达成结论绕过 Human。
- 多 Human 时：**按 Objective 指派 Human DRI**——该 Objective 的对齐以这位 DRI 的确认为准；
  其他 Human 参与讨论，但不当然拥有该 Objective 的裁决权。此 DRI 与 method 第二步
  "Objective 指派 KeyActor 作为 DRI"自然衔接：讨论期 DRI 可转为执行期 KeyActor，
  但须重新满足"能为行动结果负责"的准入标准（讨论中有发言权 ≠ 执行中能担责）。

### 3. 三种成员构成下的权责示例

| 构成 | 决策主体（对齐锚点） | Agent 分工 | 关键约束 |
|---|---|---|---|
| 1 Human + 1 Agent | 唯一 Human，无歧义 | 建议 + 执行，无需分工 | 默认场景；文档其余部分按此假设书写 |
| 1 Human + 多 Agent | 仍是唯一 Human | 按职能分工（研究/设计/评审） | Agent 之间不得自行达成结论绕过 Human；建议直呈 Human |
| 多 Human + 多 Agent | 按 Objective 指派的 Human DRI | 按职能分工 + 按 Objective 绑定 DRI | 每个 Objective 的对齐以其 DRI 确认为准；无 DRI 的 Objective 不得推进 |

## agreement

基本方法论：曾鸣的"该做"战略核心框架 + OKR，驱动从战略构思到落地执行的全过程。

**"该做" = 能做 ∩ 想做 ∩ 可做**

> 术语中的"你"指代个人或组织，是陈述者视角的通配主语，不特指某个具体的人。

- **想做**：[主体]有热情、愿意投入的事，是内在驱动力的来源。
- **可做**：符合趋势、有市场或外部机会的事，是"顺势而为"的判断。
- **能做**：[主体]的能力、资源和条件能支撑的事，是现实可行性的边界。
- 三者能共识的事，就是"该做"。

**怎么判断"该做"**：

1. **先找交集**：把三件事各写一列，看哪些事同时出现在三列里，交集就是候选方向。
2. **排序优先级**（不同阶段侧重点不同）：

   **动态框架（基准）**：想做 = 目的地，能做 = 船的状况，可做 = 天气——三者都看清，航线才稳。
   决策时用三问罗盘：**如果不做这件事，几年后我会后悔吗？我现在的能力支撑得了吗？此刻的外部环境适合出发吗？**
   时间维度的侧重：短期内兼顾 `能做 + 可做` 先稳住；中期提升 `能做`、靠近 `想做`；长期让三者交集越来越大。

   **参考锚点**（下方三阶段公式是上述框架的简化启发式，非硬规则，冲突时以动态框架为准）：
   - 初创团队：`能做 > 可做 > 想做`，先活下来；
   - 成熟团队：`想做 > 能做 > 可做`，做创新突破；
   - 大厂稳健打法：`可做 > 能做 > 想做`，抢市场不留机会。

   > Amendment 2026-12-14（F-13，Human 裁决）：来自真实议题验证——静态三选一被否决为唯一判据，动态框架为基准。
3. **用"放弃什么"反向验证**：问"有什么、要什么、放弃什么"，能答清这三个问题，方向通常更清晰。

OKR 采用行业标准定义。

## method

四步主链：**战略讨论 → 行动能力讨论 → 落地路径讨论 → PDCA**。
其中前三步为正向推演，"算胜"评估触发逆向回环，整体是一个动态规划过程。

### 第一步：战略讨论

对应 **想做**（先点亮各种驱动力，再从驱动力中筛选/融合/精炼找到"北极星"）与
**可做**（参与的 Human & AI 成员认知到的 SWOT 被充分铺开，再结合"北极星"筛选/融合/精炼一批可选的 RequiredActions）。

**产出**：
- 一份对整个讨论过程做了全面整理和适度精炼的 `okr-all-in-one-context` 文档，作为后续步骤的参考；
- `okr-overall-planning` 文档中的四个 Backlogs section：Objectives / KeyPoints / Strategys / RequiredActions。

**组织原则**：
- 以 **Objective 为基本单元**，促进聚焦；
- 过程中点亮的关键 findings 若价值足够，可晋升为 Objective；
- Objective 之间可能存在相关性关系，也可能存在父子从属关系；
- 每个 Objective 作为单独主题是一个 section，对应一套：
  `from-to + scope + context + decisions + related-objectives + related-keypoints + related-strategy`。

### 第二步：行动能力讨论

对应 **能做**（在能力、资源和条件等现实约束之下，实际上能开展的行动）。

- 设 RequiredActions = 理论上可选择的行动；Actions = 现实中可开展的行动；
  则 **KeyActions = RequiredActions 与 Actions 对齐后选出的最关键一批**。

**产出**：`okr-overall-planning` 中的 KeyActors Backlogs / KeyActions Backlogs / Results Backlogs。

**关键规则**：
- **KeyActor** 可以是 Human，也可以是 Agent；关键准入标准是**能为行动结果负责**；
- **DRI（直接负责人）一律由 Human 担任**：Agent 可作 KeyActor 成员参与行动，但不担 DRI。
  DRI 是"直接负责人"而非"裁决者"，但担责边界与元规则"Agent 无最终裁决权"耦合，故归属收紧为 Human；
- 多人组织中，KeyAction 由某 KeyActor 作为 **DRI（直接负责人）**、连同若干 KeyActors 作为成员组成行动组合认领；
  不同组合能使用的资源、能力、Strategy 不同，对哪些 KeyResults 的实际影响也不同；
  > Amendment 2026-12-14（F-15，Human 裁决）：真实议题中裁定 DRI 全归 Human，Agent 仅作成员。
- KeyAction 之间可能存在相关性或父子从属关系；
- **拆分关键**：是否事务性地影响了一组 KeyResults。KeyAction1 导致指标 +10%、KeyAction2 导致 -2%
  这类冲突在复杂系统/复杂问题中是客观存在的，表征的是**工作摩擦**；
  关键点不是在两者间二选一，而是**回到 Objective 做 tradeoff**。

### 第三步：落地路径讨论

对应 **该做**。

**产出**：`okr-overall-planning` 中的 OKR section / Projects section / Roadmap section。

- **OKR section**：`Objective → KeyActions → KeyResults`。避免 `Objective → KeyResults`（缺乏严谨性）。
- **Projects section**：`KeyActions → Projects`。实际落地工作的载体是 Project。

**结束门禁："算胜"**

前三步是正向思维，一路推演下来的 OKR 有时能实现"北极星"，有时即便全部达成也不能实现。
因此需要一个衡量标准作为"落地路径讨论"能否结束的门禁，借鉴《孙子兵法·始计篇》的"算胜"：
通过战前周密计算和谋划预判胜负，多算胜、少算不胜，强调"先胜而后求战"——真正的胜负往往在行动前已注定。

- 深层逻辑：先胜而后求战（先确保不被战胜，再等可胜时机）；实力为本（奇谋妙计是锦上添花）；多算者赢在行动前（把风险、资源、退路反复推演）。
- 现代应用：商业（客户/毛利/现金流/退出机制）、投资（盘后计算胜过临时起意）、人生（重大决定先推演长期代价与应对变数）。

#### 算胜门禁（可操作判据）

把"算胜"从口号变成可执行的结束判据，由三部分组成：算什么、什么算过、不过怎么回退。

**算什么——五事核对表**（映射《孙子兵法》五事，对应本方法已有概念）：

| 五事 | 核对项 | 数据来源 |
|---|---|---|
| 道 | 北极星清晰、每个 Objective 有 DRI 且被认同 | okr-all-in-one-context / Objective DRI |
| 天 | 时机与趋势成立（可做） | agreement 的"可做"列 + SWOT |
| 地 | 现实约束与地形已铺开（可做/能做） | SWOT + 资源条件 |
| 将 | KeyAction 的 DRI 能为结果负责（能做） | KeyActors Backlogs |
| 法 | 资源/能力/流程可支撑，OKR 链完整（Objective→KeyActions→KeyResults） | KeyActions / OKR section |

"先为不可胜"= 五事中任一为否，先视为有不能承受之风险；"以待天时"= 五事全真才进入落地。

**什么算过——两层判据**：

1. **红线（硬，任一不过即不通过）**：每个 Objective 有 DRI；每个 KeyAction 有 DRI 且认领；OKR 链无 `Objective→KeyResults` 短路；每个 Project 有 DRI。
2. **五事核对（软）**：五表逐项判断，允许标"存疑"但必须写明依据；**存疑项不得超过 1 项**。红线全过且五事存疑 ≤1 才算通过。

**不过怎么回退——按失败事由定向回退 + 收敛上限**：

| 失败事由 | 回退到 |
|---|---|
| 道 / 北极星不清 | 第一步 战略讨论 |
| 天 / 地不成立（可做有问题） | 第一步 战略讨论（重选方向） |
| 将 / 法不足（能做有问题） | 第二步 行动能力讨论 |
| 五事全真但 OKR 推不出北极星 | 第三步 落地路径讨论，重排 KeyActions |
| **前置执行条件未满足**（如"先做 POC 测代价"这类门槛尚未执行，非方案本身有问题） | **跨期回路**：派执行期工作完成该前置 → 拿结论回第三步重算胜；不重选方向、不重排 OKR |

- **跨期回路说明**：算胜不过的根因若是"前置执行未做"而非方向/能力缺陷，合法路径是跨到执行期补做再回来重算——
  这是讨论期 ↔ 执行期的双向回路，不改变北极星。跨期等待**不计入**下方"最多 3 轮"的收敛上限
  （它不是同一讨论内的推演回退，而是等外部事实）。由 Human 裁定何时触发，不得由 AI 自行放宽判据。
  > Amendment 2026-12-14（F-16，Human 裁决）：来自第三条路验证——算胜门禁前移至 POC 之后，原回退表未覆盖此情形。
- **收敛上限：最多 3 轮**。每轮回退留痕：失败事由、回退到哪一步、重生成哪一版 OKR。
- **超过 3 轮仍未通过，不得由 AI 自行放宽判据**，必须交 Human 裁决：要么调整北极星，要么接受风险进入 PDCA。这是"不给 AI 自作主张空间"的具体落地。

**逆向回环**：算胜评估不通过时，从逆向思维出发，为完成"北极星"回到前面某个步骤再走一遍，重新生成一版 OKR。

> 完整循环：`战略讨论 → 行动能力讨论 → 落地路径讨论 <==> 算胜评估`（动态规划过程）。

**Project 归并思路**：
- 优先基于 **Evidenc + Evaluate + Evolve** 的原子模型，组装可长期复利的项目；
- 然后归并一次性的项目；
- Projects 构成的全景 Roadmap，就是 OKR 的整个落地路径。

**DRI 指派**：OKR 中的 Objective 指派 KeyActor 作为 DRI；Roadmap 中的 Project 指派 KeyActor 作为 DRI。

### 第四步：PDCA

`战略讨论 → 行动能力讨论 → 落地路径讨论 → PDCA`

- 公司场景：预算 → 执行 → 管报/财报 → 赏罚；
- 个人/组织场景：计划 → 执行 → 检查 → 处理。

## artifacts（产物 schema）

> 两份产物均带 YAML frontmatter（`doc-kind / authority-id / status / created`），
> 与 ZAgentic 仓文档约定一致。字段名在本文冻结，改动须走裁决。
> 贯穿规则：所有 `related-*` 用 **id 引用**（不写文本名，可机械校验、可追责）；
> `decisions` 字段是 purpose"已对齐"的唯一判据——没写进 decisions 的确认不算对齐；
> Objective / KeyAction / Project 的父子与相关关系统一用 `parent` / `related` 字段表达，不靠正文描述。

### 文档 A：`okr-all-in-one-context`

定位：战略讨论全过程的整理+精炼，后续步骤的参考底稿。

```
# <主题> · OKR 讨论上下文
## 元信息          date / 参与者清单(见 roles-and-authority §2) / 北极星
## 驱动力与 SWOT    想做驱动力[] / 可做机会[] / 能做约束[] / SWOT 四方
## 该做判定         三列交集 / 放弃什么 / 阶段优先级依据
## Findings        每个 finding: id + 陈述 + 依据 + 是否晋升为 Objective
## 精炼说明         从原始讨论砍掉了什么、为什么
```

### 文档 B：`okr-overall-planning`

按 method 三步的 Backlogs + 落地三段组织，共 10+1 个 section：

| section | 来源步骤 | 每条记录的字段（骨架） |
|---|---|---|
| Objectives Backlogs | 一 | `id + from-to + scope + context + decisions + related-objectives + related-keypoints + related-strategy + DRI` |
| KeyPoints Backlogs | 一 | `id + 陈述 + 依据 + related-objective` |
| Strategys Backlogs | 一 | `id + 陈述 + 适用条件 + related-objective` |
| RequiredActions Backlogs | 一 | `id + 陈述 + 理论可选性 + related-objective` |
| KeyActors Backlogs | 二 | `id + Human\|Agent + 职能 + 可为结果负责的凭据` |
| KeyActions Backlogs | 二 | `id + 陈述 + DRI + 成员[] + 认领的资源/Strategy + 事务性影响的 KRs[] + related-required-action + parent/related` |
| Results Backlogs | 二 | `id + KR 陈述 + 度量 + 基线/目标` |
| OKR section | 三 | `Objective → KeyActions[] → KeyResults[]`（禁止 Objective→KeyResults 直连）+ Objective DRI |
| Projects section | 三 | `id + 由哪些 KeyAction 归并 + 原子模型(E-E-E)或一次性 + DRI` |
| Roadmap section | 三 | `全景 Projects 排序 + 依赖 + 每个 Project 的 DRI` |
| 算胜核对记录 | 三 | `轮次 + 五事逐项(真/否/存疑+依据) + 红线检查 + 结论 + 失败事由 + 回退到哪步 + 重生成版本` |

Objective 的 `from-to + scope + context + decisions + related-objectives + related-keypoints + related-strategy` 套件字段名在此冻结；后续按此产出，改名须走裁决。

## 裁剪原则

整个方法**不需要完全照搬**。兵无常势，水无常形：
- 复杂如公司 → 应用最完整实践，充分求解复杂性问题；
- 简单如个人 → 应用 MVP 实践，简单、清晰、有效就足够。

## Change process

本页条款（含 purpose 五条、roles-and-authority 元规则、算胜判据与收敛上限、
artifacts 冻结字段名）只能由 **Human 显式裁决** 修改；Agent 不得自行放宽判据、
改字段名或把"未落盘的口头对齐"当作已对齐。改动以文内 `Amendment <日期>（编号，Human 裁决）`
形式追加，并同步 skill 内 `method-sot.json` 的机读判据（人工同步纪律，非生成器：
单一消费者，见设计页 SoT 分工段）。

## Source map

- 权威来源：zj 2026-12-13 口述；Amendments 2026-12-14（F-13 / F-15 / F-16，Human 裁决）。
- 机读判据：[`../../skills/productivity/zj-strategic-discuss/scripts/method-sot.json`](../../skills/productivity/zj-strategic-discuss/scripts/method-sot.json)（validator config，非本页副本）。
- 产品化设计：[`../designs/zj-strategic-discuss-skill-design.md`](../designs/zj-strategic-discuss-skill-design.md)（SoT 分工、提升形态）。
- 文档地图：[`../README.md`](../README.md)（`agreement.strategic-discussion-method` 绑定）。

## Related authority

- [zj-strategic-discuss skill 设计](../designs/zj-strategic-discuss-skill-design.md) — 产品化裁决史，不重述本页方法。
