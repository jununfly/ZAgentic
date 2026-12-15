---
doc-kind: plan
authority-id: plan.b-deterministic-bundle
status: frozen
created: 2026-12-15
---

# B 路线落地 · Work Contract（冻结 Plan）

> 本 Plan 由 `/zj-to-plan` 生成，Human 已于 2026-12-15 确认（阈值处理一并认可），**已冻结**。
> 执行期对验收标准的修正走 `<topic>.mod.jsonl`，不得原地改写本文。
> 来源：strategic-discuss 真实闭环（`slice3_closeout.json`, status=accepted, route=B）；
> 交接契约见 `g5_g6_signed.json`（gitignored 临时区，非本仓持久文档）。

## Context / Background

- 稳定 ID：`okr-planning.raw-to-bundle`（原 draft authority-id，draft 已归档至 gitignored 区）。
- 北极星（P1 签发）：让 bundle 的 `raw/` 成为可读写、持续更新的唯一输入真相源，模型可从它 e2e 可复算地重新生成——把"原文不可变"换成"原文可演进、结果可重算"。
- 路线由来：第三条路 POC 实测 A（端内小模型）"地"不可承受（三个 Python 环境均无 ML 栈、真实 decisions 数据 0 条、16GB 内存存疑），Human 裁定转 B。
- 前提：zj-knowledge-bundle 已有确定性基础设施（curate / rebuild_index / verify / audit 四脚本 + bundle-contract），可复用。
- 约束：DRI 全归 Human（F-15，已回写 SoT）；Agent 仅作 KeyActor 成员，不担 DRI。
- 放弃项已定（P1）：离线全文检索、effect 边精细状态建模、"原文不可变"前提。

## Goals

每个目标可验证，不含"改进 / 更好"类模糊词：

1. raw/ 变更可声明显式实验条件，定量与条件声明分离，留痕可追（对应 B-KR1）。
2. Human 知识以 Harness 规则固化，Provider 生成 decisions 时 Human 零介入（B-KR2 / B-KR3）。
3. 固定 raw/ 的 AB test 可复现；Provider 可替换而不改生成逻辑（B-KR3 / B-KR4）。

## Non-goals

硬刹车，防止越界：

- 离线全文检索；effect 边精细状态建模；"原文不可变"前提——以上 P1 已裁放弃。
- 不做端内小模型训练 / 蒸馏（A 路线，POC 已实测否决）。
- 不替 Human 定召准率阈值——阈值是 Verification 的 Human 判定点，不是实现目标。
- 不改公共 bucket 计数、不动不可删 golden 夹具。

## Scope / Impacted Files

- `skills/productivity/zj-knowledge-bundle/`：新增 Provider 适配层、Harness 规则库、条件声明格式；该 skill 的 `bundle-contract.md` 参考页增 decisions / 条件声明字段契约。
- `skills/productivity/zj-knowledge-bundle/tests/`：新增契约测试。
- 落点遵守 ADR 0010：项目输出产物 → `tmp/skills-outputs/zj-knowledge-bundle/<topic>/`（gitignored）；过程材料 → `docs/plans/zj-knowledge-bundle/<topic>/`（tracked，close-out 清理）。
- 不触碰：`skills/research/zj-research/tests/golden/`、`skills/research/zj-code-research/tests/golden/`、`skills/research/zj-tech-research-report/tests/golden/` 三个不可删夹具。

## Implementation Steps

原子步骤，每步自带验证；新接手人可执行任一步：

- [ ] S1 定义 raw/ 定量固化 + 实验条件声明格式（元层 ≠ 对象层），写入 bundle-contract。
      验证：`verify` 对含声明的 bundle 通过，对缺声明的报 fail。
- [ ] S2 实现 Provider 可替换适配层（接口契约：raw + 条件声明 + Harness 规则 → decisions）。
      验证：替换两个 mock provider，相同输入产出的 decisions schema 一致。
- [ ] S3 从 Human 基线 decisions 提取首批 Harness 规则，落规则库。
      验证：规则条数 > 0 且每条可追溯到一条基线 decisions（无凭空规则）。
- [ ] S4 实现固定 raw/ 的 AB test 评估脚本（节点级召准 + 事实级抽检）。
      验证：固定 raw 跑两次结果一致（确定性）；换 provider 可跑通。
- [ ] S5 端到端：Provider 生成 decisions → e2e 重放一致。
      验证：Human 零介入生成，重放产物 byte-equal。

## Risks & Edge Cases

- 大模型不为 specific 场景优化、API 不可定制（B 的"天"存疑，算胜中唯一存疑项）→ 靠 Harness 规则对冲；规则库覆盖率是 S3 的风险点。
- Provider 运行时不可用 → 重放期不调 provider（只读落盘 raw + decisions），这是确定性保证的关键边界，不得退化。
- 原文编辑与 provider 生成版本混淆 → 条件声明 + decisions 版本隔离（待回灌项 Q12）。
- 召准率阈值未定 → 不是风险而是待裁决项，见 V4；执行期不得由 Agent 自行填数（SoT 第 161 行）。

## Verification / Test Plan

C 阶段锚点；`/zj-debrief` 在 C/A 阶段逐条核对证据：

- **V1**：`verify` + `audit` 全绿，`rebuild_index` byte-equal（确定性基础设施不回退）。
- **V2**：Provider 替换测试——两个 provider 产出 decisions schema 一致、重放 byte-equal。
- **V3**：Harness 规则库每条可追溯到基线 decisions（无凭空规则）。
- **V4（Human 判定点）**：召准率（节点级 + 事实抽检）通过阈值——由 Human 在执行期实测后裁定，Plan 不预填数值。
- **V5**：Human 零介入确认——固定 raw 生成 decisions 全程无 Human 输入。
