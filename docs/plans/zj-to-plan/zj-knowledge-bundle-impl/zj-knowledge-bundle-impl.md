---
doc-kind: plan
status: frozen
source-why-what: design.knowledge-bundle-skill
---

# Plan: 落地 zj-knowledge-bundle skill

> **冻结合约**：本 Plan 经 Human 确认后冻结，执行期不得原地改写验收标准。执行中的计划修正写入
> 同目录 `.mod.jsonl`（`source_why_what` 必须引用 `docs/plans/zj-knowledge-bundle-spec.md` 的稳定
> US-/D- ID）；执行偏差写入 `.diff.jsonl`。收摊由 `/zj-debrief` 按 mod → diff 顺序消费两份日志。

## Context / Background

- SoT：`docs/designs/zj-knowledge-bundle-skill-design.md`，authority-id `design.knowledge-bundle-skill`，
  20 项裁决全关闭、`§7.2` 无开放问题；上游 commit `90ca88c`（未 push）。
- Spec：`docs/plans/zj-knowledge-bundle-spec.md`（draft，Human 指定路径），含 35 条 `US-<slug>` +
  21 条 `D-<slug>` 稳定 ID，作为本 Plan 修正日志的合法引用源。
- 目标产物是 `productivity/` 桶下的**公共 skill**，遵循 runtime closure：安装态只带自身目录，外部
  仓库根仅由 `--repo-root` 运行时传入，不写死、不进 tracked 文件。
- 门禁现实：新增公共 skill 需同步 8 处索引 + `docs/architecture` 桶计数**两处**；docs 改动需
  `docs/ontology/tests/` 全绿 + dangling-refs 无新增 ERROR。
- 测试 seam = 四个 CLI 入口（seam A，Human 已确认）；测试夹具 = 临时外部 git 仓库。

## Goals

1. 新增可安装的 `skills/productivity/zj-knowledge-bundle/`，含 SKILL.md、两份契约、四个脚本、三组测试。
2. 四刀 `curate / verify / audit / rebuild_index` 全部可执行，exit code 严格遵循 `0/1/2` 码表（裁决 #20）。
3. 设计文档 §5.4 的 **31 条红测全部实现且全绿**，其中 25–31 为设计新增（字段登记、边方向/state、
   nodes 违规、exit code）。
4. 用真实外部 git 仓库做一次端到端演练，验证节点在 `.md`、边在单一 `graph.opm.yaml`、派生文本可重建、
   缓存可重建。

## Non-goals

- **不做 export / 不接 WorkBuddy 资料库 / 不写任何客户端 adapter**（裁决 #4/#5）。
- **不做 OPM 可视化渲染器**；只产出 Mermaid + OPL 文本源（裁决 #15）。
- **不把 sqlite 做成 SoT 或审计对象**；无 tampered / 状态机 / blocked-reason（裁决 #9）。
- **不新增 `nodes[]` 字段**；节点集合由扫描条目 `.md` 得出（裁决 #19）。
- 不在本计划内跑 `/zj-to-tickets` 之外的 tracker 操作，不 push。

## Scope / Impacted Files

| 类型 | 路径 / 边界 |
|---|---|
| 新增（skill） | `skills/productivity/zj-knowledge-bundle/`：`SKILL.md`、`references/bundle-contract.md`、`references/opm-contract.md`（含 `persisted_fields` 白名单）、`scripts/{curate,verify,audit,rebuild_index}.py`、`tests/{test_bundle_contract,test_audit_contract,test_opm_graph}.py` |
| 修改（索引） | 顶层 `README.md`、`skills/productivity/README.md`、`skills/engineering/zj-guide/SKILL.md`、`ZJ-CONTEXT.md` |
| 修改（计数） | `docs/architecture/ta-zagentic-overview.md`、`docs/architecture/ta-skill-bucket-productivity.md`（13 → 14） |
| 修改（doc-map） | `docs/README.md`（skill 入口行） |
| 不改 | `docs/designs/zj-knowledge-bundle-skill-design.md`（冻结 SoT；执行偏差走 mod 日志） |
| 派生 | `docs/ontology/graph.json`（gitignored，重跑生成） |
| 外部演练区 | Human 指定的外部 git 仓库根（不落任何绝对路径进 tracked 文件） |

## Implementation Steps

**S1 — 骨架与契约**
- [ ] S1.1 创建 skill 目录与 frontmatter（`name` 必须等于目录名、以 `zj-` 开头）
  - 验证：`/Users/bilibili/anaconda3/bin/python3 scripts/validate-skill-frontmatter.py skills/productivity/zj-knowledge-bundle/SKILL.md` → 退出 0
- [ ] S1.2 写 `references/bundle-contract.md`：OKF 字段子集 + `x-zj-opm` 扩展键定义
  - 验证：`grep -c "x-zj-opm" references/bundle-contract.md` ≥ 1
- [ ] S1.3 写 `references/opm-contract.md`：节点/边/OPD/OPL/Mermaid 模板 + `persisted_fields` 白名单（与 §1.4 登记表逐字段一致）
  - 验证：白名单含 `kind,id,opd_id,states,edges,opds,type,source,target,from_state,to_state,schema_version,topics,okf_version`；**不含** `nodes`
- [ ] S1.4 索引同步：顶层 README、bucket README、zj-guide、ZJ-CONTEXT、doc-map、桶计数两处
  - 验证：`env -u NODE_OPTIONS git diff --name-only` 包含上述全部路径；`bash scripts/validate-plugin.sh` 退出 0

**S2 — 红测先行（不写实现）**
- [ ] S2.1 写 `tests/test_bundle_contract.py` 覆盖 §5.4 契约层 #1–10 + 治理层 #30–31
  - 验证：anaconda3 python 跑该文件 → 全部 FAIL（红）
- [ ] S2.2 写 `tests/test_opm_graph.py` 覆盖 #11–16、#27–29
  - 验证：全部 FAIL（红）
- [ ] S2.3 写 `tests/test_audit_contract.py` 覆盖 #17–18、#20–26
  - 验证：全部 FAIL（红）

**S3 — 实现四刀**
- [ ] S3.1 `curate.py`：产出条目 `.md`（节点 + 派生 OPL/Mermaid）+ 更新 `graph.opm.yaml`（边/OPD，无 `nodes`）
  - 验证：S2.1/S2.2 中对应测试转绿
- [ ] S3.2 `verify.py`：写 `generated`/`verified`，从 current events 重算 tier
  - 验证：契约层 #2/#8 转绿
- [ ] S3.3 `audit.py`：唯一 `ERROR:` owner；exit 1 校验失败；含字段登记 canary、边方向/state 校验、断链 WARN vs 边引用 ERROR
  - 验证：S2 全部相关测试转绿；`audit` 退出码实测 0/1 符合码表
- [ ] S3.4 `rebuild_index.py`：缓存重建，正常 exit 0 + 状态行；异常 exit 2 无 `ERROR:`
  - 验证：#17/#18/#31 转绿

**S4 — 门禁与演练**
- [ ] S4.1 三组测试全绿：`discover -s skills/productivity/zj-knowledge-bundle/tests`
  - 验证：31 条全 OK（anaconda3 python3）
- [ ] S4.2 runtime closure：项目 closure 门禁入口
  - 验证：0 ERROR / 0 WARN（外部路径只在 `--repo-root` 参数中出现）
- [ ] S4.3 ontology + dangling：`extract.py > graph.json` + `validate.py` + `check-docs-dangling-refs.py`
  - 验证：无阻断；dangling 0 link、prose WARN 不高于基线 68
- [ ] S4.4 真实外部 git 仓库端到端演练
  - 验证：curate→verify→audit(exit 0)→rebuild(exit 0)；手改派生文本后 audit exit 1；无缓存时 consumer 现算结果一致

## Risks & Edge Cases

- **R1 外部路径违反 closure-lint**：`--repo-root` 是运行时参数，必须确认 linter 只拦截写死的外部路径，
  不把参数当违规。若 S4.2 红，需回 §1.4 例外边界而非偷偷改路径策略。
- **R2 OPM 方向/state 语义**：`consumption`/`result` 是存在性变化、不带 state；`effect` 才带
  `from_state`/`to_state`（ISO 19450:2024）。实现时易回退到"所有边都带 state"的旧错——S2.2 红测必须钉死。
- **R3 `source_why_what` 稳定 ID（已闭合）**：spec 已生成于 `docs/plans/zj-knowledge-bundle-spec.md`，
  含 35 个 `US-*` + 21 个 `D-*` 稳定 ID。执行期写 `.mod.jsonl` 必须逐字引用其中一个，禁止新造或重编号。
  注意 debrief 消费契约通常读 `docs/specs/*.md`；若出现 `UNRESOLVED_SOURCE_ID` signal，是位置问题而非 ID
  问题—— relocate 而非重编号（signal-only，不阻断）。
- **R4 桶计数双处腐化**：历史实证改一处 CI 仍红；S1.4 必须两处同改并重跑 ontology。
- **R5 缓存与权威混同**：sqlite 一旦被当 SoT 就破坏可迁移性；S3.4 只做静默重建，禁止引入
  tampered/审计逻辑。

## Verification / Test Plan

| 锚点 | 命令 / 动作 | 预期 |
|---|---|---|
| V1 frontmatter | `validate-skill-frontmatter.py` | exit 0 |
| V2 插件契约 | `bash scripts/validate-plugin.sh` | exit 0 |
| V3 31 条测试 | `anaconda3 python3 -m unittest discover -s .../tests -p "test_*.py"` | 31 OK、0 FAIL |
| V4 closure | 项目 closure 门禁入口 | 0 ERROR / 0 WARN |
| V5 docs | ontology extract+validate、dangling-refs | 无阻断；dangling 0 link、WARN ≤ 68 |
| V6 exit code | 对演练仓库分别触发成功/校验失败/运行时异常 | 实测 0 / 1 + `ERROR:` / 2 且无 `ERROR:` |
| V7 端到端 | 外部 git 仓库走完四刀；手改派生文本与缓存 | audit exit 1；重建后一致；无缓存结果一致 |
| V8 索引同步 | `git diff --name-only` + bucket 计数 grep | 8 处 + 计数两处齐全 |
