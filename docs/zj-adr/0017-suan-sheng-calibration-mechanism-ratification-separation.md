---
doc-kind: adr
authority: historical
status: accepted
model-elements: [entity.adr]
---
> 状态：**accepted（zj 已于 2026-12-15 签字）**。本页记录 2026-12-15 对 F-5「算胜校准回路」
> 的裁决：机制形状借鉴 `zj-dp-driven` §9.1 但 clean-room 不耦合，机制与「Human 批准」分离。
> 裁决经 zj-grilling 设计树 4 轮 8 节点收敛（Q1–Q8），细节见
> `docs/designs/zj-strategic-discuss-skill-design.md` 的 F-5 Amendment；本页固化可复用的决策形状。

# 算胜校准回路：机制算 readiness、Human 批准 Target，借鉴形状不复用运行时

## Context

战略讨论方法的「算胜」门禁在第五事核对后给出通过/回退判断，但判断依据（五事真伪、存疑≤1、
回退≤3）目前来自方法规范与拍脑袋，没有跨 run 的实际执行偏差反馈。设计页「产品化加固」把
算胜校准回路列为最有价值的扩展：PDCA 后对账「算胜预判 vs 实际执行偏差」并存档，积累后
五事判据从主观变有据可依——这是方法自身的知识复利。

F-5 因此要求跨 run 数据存储，并指出该需求与 `zj-dp-driven` §9.1 的 calibration rollup 机制
同构：其 `calibrated=true` 须 Human ratified、机器不自行定阈值。机械核查确认了几点事实：
§9.1 的 rollup 只算 pooled 分布与逐档 readiness、从不写阈值；`calibrated:true` 仅表示
Human ratified 了某个 Target 值，不表示数据达档；档位阈值（A≥2 distinct / B≥3 且分母≥10 /
C≥1 且零违规）是机制固定常量、由测试钉死，不是 ratified 对象；ratified 门禁是纯 dict 比较、
无外部 import，可 clean-room 移植。

同时存在两条硬约束。其一，战略讨论 skill 的设计基线明令不调用 dp-driven CLI、不共用
carrier schema、不接受其 optimizer——真机曾证伪把 dp-driven 前移为讨论期引擎的耦合路线
（设计页 F-8/F-9）。其二，ADR 0010 要求持久化分为过程区（gitignored、closeout 清理）与
durable（构建期内联、随包发布），逐 run 原始数据与 ratified 判据不能混放。

## Decision

1. **机制形状全借鉴，运行时零耦合**：照搬 §9.1 的骨架——sidecar 事件通道、匿名 export +
   fingerprint 去重、pooled/readiness 汇总、Human ratified 门禁——但以 clean-room 方式在
   `zj-strategic-discuss` 内自研实现：不调用 dp-driven CLI、不共用其 carrier / schema、
   不接受 optimizer。`ratified_drift` 式的比较是纯 dict 比较可移植；metrics 模块整体 import
   `dp_driven_model`、抛其专有错误的部分必须替换为自研错误类型，并重命名全部
   `CALIBRATION_*` / schema 串 / 工具名。

2. **机制与批准分离（本 ADR 核心不变量）**：
   - 机制侧只计算并报告 readiness（样本是否达档）与 pooled 分布，**永不写阈值、永不自行判定
     判据松紧**。
   - `calibrated=true` 当且仅当 Human ratified 了对应指标 Target 值；数据达档但 Target 未批准
     时仍为 `calibrated=false`。批准表为空是合法状态，不是缺陷。
   - 批准动作由 Human 独任：ratified Target 写入 skill 自带的 calibration 参考页的结构化
     块，并与代码常量同 PR 更新、由 drift 检测锁死（页面与常量不一致即失败）。

3. **两类阈值区别对待**：只有**指标 Target 值**（如算胜预判准确率目标）需要 Human ratified；
   **档位阈值**（A≥2 / B≥3 且分母≥10 / C≥1 且零违规）属机制固定常量，随代码由测试钉死，
   不进批准表。这与 §9.1 同构——档位是「样本够不够」的统计事实，Target 是「判据松紧」的
   价值判断，后者才需要签字。

4. **两层存储，对齐 ADR 0010**：逐 run 的原始对账（预判 vs 实际偏差）落
   `tmp/skills-outputs/zj-strategic-discuss/calibration/<topic>/`（gitignored、过程区）；ratified
   判据与累积汇总落 skill 自带的 calibration 参考页（git-tracked、随包发布、运行时只读
   自家文件）。跨 run 存活的只有后者——events sidecar 与 sqlite carrier 均在 closeout 删除，
   不可作为校准数据的家。

5. **拆解与时序**：校准回路从执行衔接票中拆出为独立 ticket（`design#slice6-calibration`），
   挂在 skill 实现 task 下并依赖执行衔接票——对账需要先有「算胜通过→Plan 骨架→执行期」
   通路把预判送达执行期，才有实际偏差可量。执行衔接与校准实现分轮 TDD，不被文档裁决稀释。

## Consequences

- 校准回路获得跨 run 知识复利通道，且五事判据的调整必须经 Human 签字——「机器不自行放宽
  判据」这一贯穿方法的纪律以结构保证，不靠提示词。
- clean-room 自研意味着与 dp-driven 有两套相似代码；这是为「讨论期与执行期零共享状态」付出的
  显式代价，与 F-8/F-9 的解耦裁决一致。若日后出现第三消费者，再评估是否抽取共享核心。
- 全形状借鉴（Q2=A）把为跨设备匿名汇总设计的 export / fingerprint / pooled 引入单项目纵向
  场景，实现中会存在「单项目不需要匿名汇总」的冗余分支；这是 Human 明确选择，接受其复杂度。
- 批准表初始为空、所有指标 `calibrated=false` 是合法起点；进入 ratified 状态须一次独立的人为
  批准动作（页面 + 常量同 PR），不可由 rollup 自动触发。
- 本 ADR 只固化决策形状，不含实现；校准回路的机制实现与首批 Target 值批准均为后续独立切片。
