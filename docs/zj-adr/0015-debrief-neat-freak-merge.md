---
doc-kind: adr
authority: historical
status: accepted
superseded-by: 0016
model-elements: [entity.adr]
---
> 状态：**accepted，但已被 ADR 0016 整体 supersede（2026-12-09）**。本页 Decision 全部作废：
> zj 在 T9 方向重估中裁定删除 `zj-neat-freak`，故「debrief 并入 neat-freak」失去落点。
> 本页保留为历史权威（不删页、不改写正文），现行方向见 ADR 0016。过程材料（候选表裁决
> 记录、T9 判定材料）在 dp-driven 过程区的 draft 页（按 ADR 0010 过程区纪律，
> close-out 后清理）。

# 把 zj-debrief 并入 zj-neat-freak，推翻 C1 的正交裁决

## Context

现行 capability spec 在两处钉死了 debrief 与 neat-freak 的正交关系：

- C1 topology（第 58 行）：`rejects ... a monolithic documentation skill that absorbs domain modeling, debrief and workspace governance`。
- §Process-material Lifecycle（第 226 行）：`zj-debrief and zj-neat-freak remain orthogonal capabilities in this loop. Neither becomes an automatic event handler.`

2026-12-08 的 T9 判定材料按「被完全覆盖 ∨ 零真实消费者」的奥卡姆判据给出三选项：
① 维持现状（只改路由措辞）；② debrief+neat-freak 合并；③ 两者并入 ontology。当时推荐 ①，
理由是 debrief 被 14 份文档引用、neat-freak 10 份，且实现体量差 20 倍以上，合并不减表面积。

2026-12-09 zj 裁决改选 **②（debrief+neat-freak 合并）**，显式推翻 C1 与正交裁决。本 ADR 记录
该翻案及其约束；翻案不等于删掉 debrief 的语义——retro 写作要作为 section 收进 neat-freak，
其「过程材料 / 待 ontology 抽取 / 可删」的生命周期随之迁移。

## Decision

1. **合并方向**：`zj-debrief` 的 retro 写作能力并入 `zj-neat-freak`，作为其六面完成合同里的
   一个 section；`zj-debrief` 技能退役（改名/吸收的具体形态在 T9 开工前定，不在本 ADR 预设）。
2. **生命周期迁移**：neat-freak 的六面完成合同加时间维度，承接 debrief 的「最近一次
   /zj-grilling 输出 → docs 下 retro 过程材料 → 后续治理 pass 抽取 → 可删」链路；T3 已落地的
   `extracted-to` 回执机制随 debrief 迁入 neat-freak，不得失落。
3. **护栏退役**：G3 guardrail（`debrief ⊥ neat-freak` 保持正交）随本裁决退役；closeout 时
   promote-to-decision-record 的内容以本页为准，不再提升 G3。
4. **权威修订**：capability spec C1（第 58 行）与 §Process-material Lifecycle（第 226 行）
   原文按本裁决修订；这两处是翻案的落点，不是可选项。
5. **引用面同步**：14+10 份反向引用、三处装机副本、验收 fixture 必须同批更新，避免
   「裁决已翻、引用未动」的假绿。

## Consequences

- 合并不一定减表面积：neat-freak 的实现体量会增长，六面完成合同加时间维度后复杂度上升；
  这是翻案的已知代价，zj 在裁决时接受。
- **执行顺序与已知偏差**：候选 4（retro 过程目录 → `docs/debriefs/`，doc-kind `retro` →
  `debrief`，signal 码 `RETRO_NOT_EXTRACTED` → `DEBRIEF_NOT_EXTRACTED`）先于 T9 合并执行，
  因为 `docs/debriefs/` 的立名依据（与 `zj-debrief` 一一对应）只在 debrief 仍存在时成立。
  该顺序意味着 **T9 合并完成后 `docs/debriefs/` 与已退役的 `zj-debrief` 不再一一对应**——
  作为已知偏差记录，不重开候选 4、不二次改名。
- 本 ADR 翻的是「正交裁决」，不是「C1 全部」。domain-modeling / workspace governance 的
  单体吸收禁令仍然有效；zj-docs-ontology 仍是 Human-invoked 治理入口。
- ADR 0013（two-references-not-one-baseline）、0014（open-item carry）不受本裁决影响。

## Sign-off

- zj 签字：**zj**（日期：**2026-12-09**，显式指令「签 ADR 0015」）
- 签字后动作（尚未执行，待单独切片）：按 Decision 4/5 执行 capability spec C1 / §Process-material
  Lifecycle 原文修订与 14+10 引用面、三副本、验收 fixture 同步；按执行顺序先做候选 4 再 T9 合并。
