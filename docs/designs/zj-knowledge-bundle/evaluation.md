---
doc-kind: reference
authority: supporting
authority-id: eval.knowledge-bundle-skill
model-elements: [entity.evaluation]
status: living
created: 2026-12-12
---

# zj-knowledge-bundle 长期功能评测

> **用途**：这是 skill 的**长期功能评测台账**，不是一次性报告。每次真实使用后追加一节
> use-case 记录，持续跟踪七个动作的契约符合度、边界行为与回归风险。体验层面的主观反馈
> 单列在 `feedback.md`，本文只记**可机械验证的功能事实**。
>
> 评测口径以 `design.md` §1.4 口径冻结表 / §7.1 裁决表为 SoT；任何"偏差"必须先判断是
> 实现层 bug 还是设计翻转，禁止静默归入"已接受偏差"。

## 1. 评测动作与断言表

对每个动作，评测只看**可观测输出**（exit code、stdout、磁盘产物），不解析文本语义。
评测基线与断言来源：`skills/productivity/zj-knowledge-bundle/tests/`（仓库源）与 `SKILL.md`；安装态副本在 `~/.codex/skills`、`~/.workbuddy/skills`、`~/.claude/skills`，以仓库源为 SoT。

| 动作 | 成功码 | 失败码 | 关键断言 | 反目标（不应发生） |
|---|---|---|---|---|
| `orchestrate` | 0（链完成） | 2（gate 阻塞/机械失败）/ 1（透传 audit） | 默认摄入链六刀串接；gate 阻塞 → `GATE` 提示 + 修复 hint、无 `ERROR:`；幂等重入 | 不抓网页；不自动标注；不自动建模；不落编排状态；不输出 `ERROR:` |
| `check-input` | 0 | 2 | 机械失败 → stderr 逐条 `<path>: <problem> -> <fix>`；语义项 stdout 待确认清单；无 `ERROR:` | 不自动修复；不裁决语义；不改材料 |
| `ingest` | 0 | 2 | 落 `sources/<slug>.fulltext.md`（+ `--emit-raw` 的 `.raw.md`）；撞 slug 且 URL 不同 → 2 | 不抓网页；不判语义；不改 git 历史 |
| `curate` | 0 | 2 | 每个含 `x-zj-opm` 的 entry 派生块被重生成；输出 `curated: N entry(ies)` | 不改 graph；不新建 entry；不建模；不上传/导出 |
| `verify` | 0 | 2 | 重算 trust tier / freshness，产出 generated/verified 事件；raw 漂移 → `STALE:` advisory | 不把 tier 落库为字段或缓存列；stale 不发 `ERROR:` |
| `audit` | 0（通过）/ 1（校验失败带 `ERROR:`） | 2（运行时异常） | 报告含 `checked: N`；结构性错误（边引用缺失节点、未登记字段、方向错、effect 状态非法、bundle 内 assets 缺失）为 ERROR；外链断链仅 WARN | 不自动修复；不静默跳过；不读缓存 |
| `rebuild_index` | 0 | 2 | 输出 `rebuilt`；缓存 digest 写入 meta；缓存名写入 `.gitignore` | 不覆盖目录树；不输出 `ERROR:` |

**exit code 是唯一契约**：调用方据码分支，不读文案。

## 2. 长期跟踪指标

| 指标 | 定义 | 当前基线（2026-12-12） | 目标 |
|---|---|---|---|
| 契约字段数 | persisted_fields 白名单长度 | 16（与 design §1.4 逐字段一致） | 变更须先过 §1.4 登记，保持不变或显式增补 |
| `checked` 覆盖 | audit 检查的 entry+edge+opd 计数 | 20（10 entry + 9 edge + 1 opd） | 每次摄入后应 > 0，空库 = 0 为预期 WARN |
| 派生块一致率 | 含 x-zj-opm 的 entry 中派生块与结构一致的比例 | 100%（9/9，curate 后 audit 0 ERROR） | 恒 100%；手改派生块 = ERROR |
| 缓存入库 | sqlite 缓存是否被 git 跟踪 | 否（`.gitignore` 自动追加 `.zj-kb-cache.sqlite3`） | 恒否（裁决 #9） |
| 摄入自动化度 | 从原始材料到可 audit 库所需的手动步骤 | **低**：需手工建 entry + graph（curate 不建 entry） | 见 §4 改进项 |

## 3. Use-case 记录（追加式，最新在上）

### UC-004 · 2026-12-20 · 正式过程编排（裁决 #36）

- **来源**：`/zj-grilling` 三轮定案后实现；过程编排 topic 的唯一权威为 `design.md` §8.9（本文只记评测事实）。
- **TDD**：红态 8 tests（7 failure + 1 error：`orchestrate.py` 缺失）→ 实现后 8/8 全绿；skill 全量 132→140 tests OK。
- **执行链**：`orchestrate --repo-root --material-dir --url --slug` → subprocess 串 `check-input → [GATE image] → ingest --emit-raw → [GATE model] → curate → verify → audit → rebuild_index`。

| 断言 | 期望 | 实测 | 结论 |
|---|---|---|---|
| 图片 gate 无决策串 | exit 2 + `image` 提示；无 `ERROR:`；ingest 未落盘 | 8 tests 内 PASS | PASS |
| 图片 gate 部分覆盖 | 仍阻塞（缺 imgIndex） | PASS | PASS |
| 图片 gate 放行 + 建模未做 | ingest 落盘；model gate 阻塞 exit 2 | PASS | PASS |
| 两 gate 满足 | 链完成 exit 0；`curated`/`checked`/`rebuilt` 均出现 | PASS | PASS |
| 纯文本材料 | 图片 gate 自动跳过；model gate 仍生效 | PASS | PASS |
| 幂等重入 | 两次运行均 exit 0；source entry 仅一对 | PASS | PASS |
| bundle 内无编排状态 | 无 orchestration 文件落 bundle | PASS | PASS |
| 离线不变量 | 无网络 import | PASS | PASS |

- **提交**：分支 `feat/kb-process-orchestration`，未 commit（截至记录时）。

### UC-003 · 2026-12-20 · Elad Gil 长文摄入 + 文档事实核对

- **来源**：摄入 `https://mp.weixin.qq.com/s/MS6OnCeOHLnia08P-ift_g`（BeforeAGI 编译，Elad Gil《AI 10X acceleration in 2027》），repo-root 为 Human 指定的外部 git 仓库（经 `--repo-root` 传入，路径不写进 tracked 文件）。
- **执行链**：WebFetch 抓正文 → `check-input`（exit 0，图片 advisory）→ `ingest --emit-raw`（slug=`elad-gil-ai-10x-2027`）→ `curate`（9 entry 幂等）→ `audit`（26 checked / 0 ERROR）→ `rebuild_index`。全部 exit 0。
- **摄入默认边界（实证，非 bug）**：WebFetch 不返回图片 URL → 无 `images.json` → 图片标注 gate 未触发；`curate` 不建模 → 文章只落 source 层，未建 OPM 节点。过程编排的唯一权威见 `design.md` §8.9。
- **文档事实核对**：比照代码修正 design.md §2.3 动作数（五→六）、§7.1 裁决数（33→35）、§8.1 快照标注、§8.7 widget 退役注记、补 §8.8（#34/#35 落地 + 当前产物基线）；修正 evaluation.md §1 动作数（四→六）、动作表补全、断言源绝对路径改仓库相对、§4-1 陈旧改进项。feedback.md 全部条目现状正确，未改。
- **提交**：文档改动在分支 `feat/kb-process-orchestration`，未 commit（截至记录时）。

### UC-002 · 2026-12-16 · 网文全文+图片存档产品化（裁决 #25–#29 落地）

- **来源**：UC-001 的真实痛点延伸——web 过期后无法回看原文，且文中图片有语义。
- **环境**：macOS；改动落仓库源 `skills/productivity/zj-knowledge-bundle/`；测试用 anaconda3 python3（PyYAML）。
- **执行链**：`check-input <material>` 预检 → `ingest --url --fulltext --assets --repo-root` 落全文 entry + 资产 → `curate` → `audit` → `rebuild_index`。
- **TDD**：红态 14 tests（11 RED：ingest/check-input seam 缺失 + assets ERROR 规则未实现；3 对照绿）→ 实现后 105 tests 全绿。

| 断言 | 期望 | 实测 | 结论 |
|---|---|---|---|
| check-input 缺 fulltext | exit 2 + stderr `->` 修复提示，无 `ERROR:` | 5/5 tests PASS | PASS |
| ingest 默认路径 | `sources/<slug>.fulltext.md` 一等 entry + assets 注册 | 5/5 tests PASS | PASS |
| assets 缺图 | bundle 内 assets 缺失 → audit exit 1 + `ERROR:` | 4/4 tests PASS | PASS |
| 外链断链 | 仍非 ERROR | control test PASS | PASS |
| 白名单不漂移 | persisted_fields 16 不变、无 nodes 字段 | 契约页 16 / 实现 16 | PASS |
| 全量回归 | 既有测试无回归 | 105 tests OK（原 91 + 14） | PASS |
| closure gate | 0 ERROR / 0 WARN | 实测 0/0 | PASS |

- **提交**：本 use-case 属 `plan.kb-webpage-ingest`，实现未 commit（截至记录时）。

### UC-001 · 2026-12-12 · 摄入微信公众号长文（AINMM 五级成熟度模型）

- **来源**：`https://mp.weixin.qq.com/s/VBbr0jqHSQQn1W-iwRuG8g`（大淘宝技术，木直，2026-07-15）。
- **环境**：macOS；repo-root 为 Human 指定的外部 git 仓库（运行时 `--repo-root` 传入，路径不写进 skill tracked 文件）。
- **前置**：目标目录为空且非 git → 手工 `git init` + 建最小骨架（config / index.md / graph.opm.yaml）。
- **建模**：10 entry（1 source + 9 节点：6 object + 3 process）；graph 9 边（agent/instrument/result）
  + 1 root OPD（9 members）。刻意避开 effect 边，规避 `from_state/to_state` 必须取自 source states 的校验。
- **执行链**：curate → audit → rebuild_index，三次均 exit 0。

| 断言 | 期望 | 实测 | 结论 |
|---|---|---|---|
| curate 重生成派生块 | N=9 | `curated: 9 entry(ies)` | PASS |
| audit 无 ERROR/WARN | checked>0, 0 ERROR | `checked: 20`, 0 WARN | PASS |
| audit 校验失败码 | 1 + `ERROR:` | 本轮未触发 | NOT EXERCISED（见 §4） |
| rebuild 缓存 | `rebuilt` + gitignore | 均满足 | PASS |
| 空库 audit | WARN checked==0 | 骨架阶段实测 WARN，exit 0 | PASS |

- **提交**：`6249677` chore（骨架）/ `4b7750e` feat（摄入，11 files 631 insertions）；未 push。

## 4. 发现的改进项（功能层）

按"是否设计缺陷"分类，避免把实现层问题误记为设计问题。

| # | 观察 | 分类 | 建议 |
|---|---|---|---|
| 1 | `curate` 不建 entry、不建模；网页摄入后默认只落 `source-fulltext`/`source-raw`，OPM 建模需人工从材料切分节点、写 frontmatter、写 graph | **设计如此**（裁决 #15/#26/#32/#35：语义判断留 Human/Agent，不机械化；已由 `ingest`/`check-input` 刀承接材料侧，见 UC-002） | 已落地材料侧脚手架（ingest/check-input/build_images_manifest + 标注模板）；OPM 建模刻意保留人工，不新增自动建模刀——若未来降低门槛，走 §7.1 增补裁决，不改 curate 语义 |
| 2 | 边类型选择有方向/状态陷阱：effect 需 `from_state/to_state` 且在 source `states` 内；方向按 ISO 19450 | 设计约束，非 bug | 在 SKILL.md 增加常见错误示例（尤其 effect 与 consumption/result 的 state 禁区） |
| 3 | `opd_id` 必须指向真实存在的 OPD，否则语义悬挂（audit 当前不强制校验引用存在） | 潜在校验缺口 | audit 增一条：entry 的 `opd_id` 若给出须在 `opds[].id` 集合内（记忆点：本次人工修正过） |
| 4 | 外部 git 仓库需人工 `git init`；audit 对非 git 报 ERROR 但无 init 辅助 | 设计如此（裁决 #14 Human 提供仓库） | SKILL.md 明示"首次需 git init"作为前置步骤 |
| 5 | 空库 audit 仅 WARN checked==0，无 ERROR | 设计如此 | 可接受；CI 场景若要强制非空，调用方检查 `checked>0` |

> 改进项只登记，不在评测文档内直接改设计。若要推翻裁决，走 `design.md` §7.1 增补。

## 5. 回归检查清单（每次 skill 变更后重跑）

- [ ] 31 条红测先全 FAIL、实现后全绿（design §5.4）
- [ ] exit 码表：audit 失败 1 + `ERROR:`；curate/verify 业务失败 2 无 `ERROR:`；rebuild 成功 0 + `rebuilt`
- [ ] persisted_fields 16 字段与 §1.4 逐字段一致，无 `nodes`
- [ ] 手改派生文本 → audit exit 1；curate 还原 → audit 0
- [ ] 删缓存 → verify 结果一致
- [ ] 本次 UC 的端到端链：建库 → curate → audit → rebuild 全 0
