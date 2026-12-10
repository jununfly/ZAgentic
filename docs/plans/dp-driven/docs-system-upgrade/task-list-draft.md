# Docs system skills 升级 · 候选 task list（待 Human 增删改）

> 来源：`tmp/skills-outputs/zj-show-me/` 下两份报告（全景图 + 五类诊断）。
> 状态：**已对齐并物化**（2026-12-08）。T0 已完成；T1/T2/T3/T6/T7/T11 六条无决策闸门的 task
> 已写入 carrier（含 9 observation finding + 7 guardrail finding + blocks 边）。其中 **T6 已于
> 2026-12-09 裁决撤销**，carrier 保留历史遗留未动，详见「已撤销项」段；**T11 已于
> 2026-12-09 执行完成**（tk9 + f13/f14/f15 处置，见 T11 判定材料段）。
> T4/T5/T9/T10 带 Human 决策闸门，仍未入 carrier；T8 收尾依赖上述任务完成后才建。
> **2026-12-09 裁决已收敛**（详见「Human 裁决结果」段）：T4/T5 纳入（本轮立 task + 闸门，
> 设计后续定）；**T9 方向已重估：删除 neat-freak（ADR 0016 草稿待签），ADR 0015 合并方案
> 整体作废**；T10 三项全做；候选 4 仍改 `debriefs/`、signal 码同改 `DEBRIEF_NOT_EXTRACTED`
> （归入候选 4 切片，**已执行落地**）。T12 登记 debrief 重设（独立于 T9），**设计已收敛**：新建 `zj-to-plan` 强 P 锚点 skill（详见 T12 判定材料段）；本轮只固化设计，不物化 carrier / 不建 skill。
> T1 本轮只出只读提案：`t1-source-map-proposal.md`（11 处分两类：3 改页 / 8 归 T7）。
> 下方候选表保留原始草案供追溯，carrier 现状以 `dp_driven.sqlite` 为准。
> 改法：直接在这份 md 上增删改、调序号、改依赖；然后告诉我"按 draft 重建"。

## 判定口径（沿用诊断报告）

- 健康度以实测为准：ontology 280/OK、architecture 78/**1 FAILED**、metrics 17/OK、doc-collab 26/OK。
- A = 定位对、功能缺；B = 真缺口需新建；C = 可删（结论 0）；D = 可合并；E = 健康不动。
- 已裁决边界（C1 拓扑、metrics 独立、debrief⊥neat-freak、不跨图合并、删除需 Human 确认）不重开。

## 候选 task（layer-1）

| ID | 名称 | 类别 | 交付物 | 依赖 | 可验证终点 |
| --- | --- | --- | --- | --- | --- |
| T1 | 修 source map 漂移 + CI 接入 | A | 11 处链接修复提案（走 ontology L2）；`test_this_repository_source_maps_*` 进 required check | T7 | architecture 78/78 绿；CI 能拦住该失败 |
| T2 | domain-modeling 词汇机械守卫 | A | 轻量 checker（audit signal，不升格门禁）+ 测试 | — | 新增领域词未登记 ZJ-CONTEXT 时报 signal |
| T3 | debrief 抽取回执 | A | retro 条目加 `extracted-to:` 字段 + ontology L1 检查 + 测试 | — | 未抽取 retro 可被机查 |
| T4 | 周期复审引擎（新建） | B | `zj-docs-review-cycle`：Human-invoked / report-only，产到期复审清单交 ontology L2 | Human 决策纳入 | 能列出过期 ADR/agreement，不自动裁决 |
| T5 | 跨项目知识炼制决策 | B | 决策记录（工具 / unit schema / 发布仓），**本轮不建 publisher** | Human 决策纳入 | 决策落 ADR 或明确继续 defer |
| T7 | Source map 解析收口 | D | architecture 侧单一解析实现；metrics 改 best-effort 消费者；双份 fixture 对齐 | — | 三处分叉（inline 正则 / `/` 前缀 / section 定位）消除 |
| T8 | 全量回归 + closeout | 收尾 | 五套测试 + ontology/dangling-refs/closure 门禁；governed marker；导出 summary | T1–T7（按实际纳入项） | `complete-check` 通过，corpus 可交 ontology |
| T9 | debrief / neat-freak / ontology 合并可行性裁决 | D（待裁决） | 决策记录：三者维持现状 / debrief+neat-freak 合并 / 两者并入 ontology；含边界与迁移成本 | — | ADR 或明确的"维持现状"结论；Human 签字 |
| T10 | 三项重命名 + 候选 4：skill / 词汇表 / ADR 目录 / debrief 产物目录 | 重构（待裁决） | `zj-domain-modeling`→`zj-docs-domain-modeling`；`ZJ-CONTEXT.md`→`CONTEXT.md`；`docs/zj-adr/`→`docs/adr/`（含别名期与全链路同步）；候选 4 `docs/zj-retros/`→`docs/debriefs/` + doc-kind `retro`→`debrief`（self-explained，详见 T10 判定材料） | T9 之后（避免与合并裁决交叉） | 新名全链路一致；ontology/check-adrs/doc-map/CI 全绿；别名期结束后旧名零引用 |
| T11 | develop-guides 指针可达性修复 | A（可达性缺陷） | ① AGENTS.md 与 CLAUDE.md 双入口都挂 `## Agent skills` 指针；② 指针加触发分支（写代码前/收尾时/改 skill 时），不只写 "See X"；③ 不重复正文，遵守 one-owner-per-rule | —（可与 T10 的 AGENTS.md 改动合并执行） | 注入 AGENTS.md 的 harness 能看到指针；指针 wording 列出触发分支；正文仍唯一在 docs/agreements/develop-guides.md |
| T12 | debrief 重新设计：从事后复盘到贯穿式 PDCA 复利协议 | B（设计假设错误，非修补） | 重新设计 debrief 的记录时机与协议：P 阶段带 Evaluate（定义预期/成功标准）、D 阶段做差分记录（相比预期产生差距即记）、C 阶段 Evaluate、A 阶段 Evolve；核心是"叮嘱 AI 在 P/D 做足记录且只记录有价值的部分" | 独立于 T9（无论合并与否都要重设）；与 T3 extracted-to 链路衔接 | 高频复利场景跑通：一次任务结束后 C/A 阶段有足够素材；记录不全时 C/A 能显式报素材不足而非编造 |

## 候选 finding（layer-2 observation，可多归属）

| ID | 观察 | 归属 task |
| --- | --- | --- |
| F1 | 11 处 Source map 目标无法解析（实证清单见诊断报告） | T1, T7 |
| F2 | 四个 CI workflow 均不跑 skill 内 `tests/`——失败在 CI 隐形 | T1 |
| F3 | domain-modeling 持词汇 SSOT（18 处引用）却零 scripts / 零 tests | T2 |
| F4 | debrief 无 `extracted-to` receipt，抽取链路不可机查 | T3 |
| F5 | ontology 设计 §13 明写"无周期复审引擎" | T4 |
| F6 | capability spec Open decision：知识炼制工具/schema/仓库未定 | T5 |
| F8 | metrics 自带第二份 `## Source map` 解析，无测试拉住漂移 | T7 |
| F9 | 三者都含"收尾"语义：debrief=单任务复盘写 retro；neat-freak=六事实面一致性审计+清场；ontology=Human 治理 pass。语义相邻导致路由混淆 | T9 |
| F10 | 已裁决边界明确反对合并：C1 拒绝单体吸收 debrief/workspace governance；spec §Process-material Lifecycle 写"debrief 与 neat-freak 保持正交，ontology 仅在 Human 请求时编排" | T9（guardrail 关联） |
| F11 | 三项重命名的引用面：`zj-domain-modeling` 28 文件/54 次；`ZJ-CONTEXT.md` 79/185（+MAP 14/18）；`docs/zj-adr` 37/84、`zj-adr/` 46/160 | T10 |
| F12 | 三个名字都进入机器面：AGENTS.md 硬约定、ontology.schema/model.json/extract.py、`check-adrs.py`、`check-private-naming.sh`、两个 validator 脚本、根 tests 4 份、skill 内运行时 12 份 | T10 |
| F13 | 本 harness 注入 `AGENTS.md`，其中只有 `docs-map: docs/README.md`，无 `## Agent skills` 块；develop-guides 指针只写在未被注入的 `CLAUDE.md` → AI 启动时看不到 | T11 |
| F14 | 指针措辞只有 "See `docs/agreements/develop-guides.md`"，无触发分支；按 zj-writing-for-agents 的 context-pointer 原则，wording 决定何时触发 → "必要时拓展阅读"不发生。实证：T0 多轮工作中我从未主动读该手册，直到 Human 点名 | T11 |
| F15 | `zj-repo-init` 规则是"优先 CLAUDE.md，否则 AGENTS.md"，本仓两者并存故只写 CLAUDE.md；写入优先级与 harness 注入优先级错配，是设计缺陷 | T11 |

## guardrail finding（layer-2，常驻边界，closeout 提升为决策记录）

| ID | 边界 | 来源 |
| --- | --- | --- |
| G1 | 拒绝单体合并（ontology 不吸收 domain-modeling / debrief / neat-freak） | capability spec C1 |
| G2 | 拒绝重复 router（guide 不做第二层 docs 路由） | capability spec C1 |
| G3 | debrief ⊥ neat-freak 保持正交 | capability spec §Process-material Lifecycle |
| G4 | metrics 保留独立（承接 ontology rejected default） | metrics 设计 §10.1 |
| G5 | doc-collab / ui-core documented-not-migrated，不移动、不合并、不内联 | capability spec §Portability |
| G6 | architecture 与 ontology L3 不跨图合并 | architecture 设计 §10 |
| G7 | 删除须 Human 显式确认；治理仅 Human 显式请求启动 | capability spec Non-goals |

## 已撤销项（审计留痕）

### T6 — write-a-skill 并入 writing-for-agents（2026-12-09 撤销）

**来源**：评估报告（诊断报告）称 `zj-write-a-skill`"20 行骨架、3 处 Why 单向引用 writing-for-agents"，
据此判 D（可合并）并登记为 task。Human 登记时未明确要做什么、怎么做。

**撤销依据（黑信号，双方实物价证）**：
- **事实前提证伪**：write-a-skill 技能文档实为 126 行，含 6 块目标 skill 不具备的创建操作
  内容（Process 三步 / 目录结构 / SKILL.md 模板 / Description Requirements / When to Add Scripts /
  Review Checklist）；3 处 "Why" 是单向原则佐证、非重复正文。"20 行骨架 / 被完全覆盖"不成立。
- **判据不满足**：按本仓奥卡姆判据（被完全覆盖 ∨ 零真实消费者），两者均不满足——A 有 8 处
  外部引用、B 有 9 处 + A 自身 3 处单向引用；依赖单向（A→B 3 处、B→A 0 处），pointer 已足够。
- **Gray 项不足以翻盘**：description 触发词重叠（"create new skill" vs "creating or editing skills"）
  与 guide 同段路由属**路由冗余**，有更轻解法（收窄 description / 改 guide 措辞），不推出合并。
- **Human 裁决**：zj-grilling 强对齐后判 **"不适合合并"**，处置方式选 **撤销（b）** + **只改 draft、
  carrier 不动（a）**。全程未把任何分析/建议当作已授权动作。

**处置**：候选表 T6 行与 F7 finding 删除；决策项 3（alias）、G7 删除显式确认、验收标准三分支
随撤销关闭——无删除动作、无 alias、无三副本重装、无桶计数变更。评估报告 merge 建议标注为
**事实前提证伪**，不再作为任何后续裁决依据。

**carrier 现状**：`tk7` / `task4` / `finding4` 保留未完成状态作为"曾登记、后证伪"的审计痕迹，
不标"已完成"（撤销 ≠ 完成）；closeout 时按 open-item carry（#352）移交 successor。

## T9 判定材料（合并可行性，供裁决，不预设结论）

> **2026-12-09 方向重估结论（已拍板，待签 ADR 0016）**：下方三选项的推演保留作史据，
> 但裁决跳出三选项——**删除 neat-freak**。触发证据：先前用「memory log 7 天命中」论证它有
> 真实消费者是错的（逐条核对 7 处 = 1 登记编排 + 1 技能维护 + 5 提名字，0 次六面审计）；
> 同期 zj 显式触发 ontology 做整理/治理 3 次（09-29 / 10-22 / 11-10），同类意图全落 ontology。
> 定性：neat-freak 是「能力设计完整、真实消费者为零」的技能，删除而非合并或维持。
> 三面（运行态/记忆/工作区）不迁移——零消费者能力搬进 ontology 只会扩边界。
> debrief 独立保留并进 T12 重设。详见 ADR 0016。

**实质差异（来自 SKILL.md 原文）**：

| 维度 | zj-debrief | zj-neat-freak | zj-docs-ontology |
| --- | --- | --- | --- |
| 触发 | 单任务结束 | 知识收尾 / 漂移 / 交接意图 | Human 显式发起的治理 pass |
| 输入 | 最近一次 `/zj-grilling` 输出（无则跳过） | 六事实面（代码/运行态/文档/规则/记忆/工作区） | doc-map + 长期文档 + 过程目录 |
| 产出 | `docs/zj-retros/` 过程材料 | 就地修正 + 授权后清场 | 提案 / 迁移 / 绑定 / 图谱 |
| 实现 | 仅 SKILL.md（无 scripts/tests） | 4 references + audit 脚本 + 11 eval fixtures | 3 scripts + 22 fixtures + 22 test 文件（280 项） |
| 生命周期 | 过程材料，待 ontology 抽取 | 收敛到唯一现役答案 | 治理闭环本身 |

**已有裁决（重开需 Human 显式动作）**：
- capability spec C1：`rejects ... a monolithic documentation skill that absorbs domain modeling, debrief and workspace governance`
- capability spec §Process-material Lifecycle：`zj-debrief and zj-neat-freak remain orthogonal capabilities ... Neither becomes an automatic event handler`
- 按奥卡姆判据，两者都不满足"被完全覆盖 / 零真实消费者"：debrief 被 14 份文档引用、neat-freak 10 份，且实现体量差 20 倍以上，合并不减表面积。

**三种选项与代价**：
1. **维持现状（推荐）**：只改 `zj-guide` 路由措辞，把"单任务复盘"与"跨面一致性收尾"分流；成本最低，不动任何实现。
2. **debrief + neat-freak 合并**：把 retro 写作收进 neat-freak 成一个 section。代价：neat-freak 的六面完成合同要加时间维度，debrief 的过程材料生命周期（待 ontology 抽取/删除）会混进写动作技能；需同步 14+10 份反向引用、装机副本、验收 fixture。
3. **两者并入 ontology**：直接违反 C1 与 正交裁决，且把 280 项测试的治理器变成日常收尾入口；除非推翻原裁决并写 ADR，不建议。

## T7 判定材料（source map 解析收口，2026-12-09 执行）

**决策项 4 的新事实**：原问题设为"三处分叉已消除，是否让 metrics import architecture 实现"。实物核查推翻前提——`LINK_RE` / `INLINE_PATH_RE` / `HEADING_RE` 三处正则字节相同、`/` 前缀解析已对齐（metrics `resolve()` 注释标 T7），但 **section 定位未对齐**：architecture `section()` 按标题层级（同级或更高级才截断），metrics `source_map_targets` 内嵌逻辑遇下一个任意标题即截断。`## Source map` 下有 `###` 子标题时 metrics 漏 target。

**zj 裁决 = a（先修分叉，不谈 import）**：依赖顺序上先完成 T7 本身交付物（三处分叉真正消除），再谈架构选择；且 a 不引入跨 skill import，保住 metrics "组内唯一零跨 skill import"与"不跨图合并"的已裁决边界。

**落地**：metrics 技能的度量脚本新增 `section_body(text, title)`，与 architecture `section()` 字节等价（6 组 case 对拍全过）；`source_map_targets` 改用它。测试先行：新增 `test_h3_subheading_does_not_truncate_source_map` 先红（漏 second）后绿，22/22 通过。三副本同步，门禁全绿（closure 0/0、ontology 4/4、dangling 0/68、diff-check 干净）。

**carrier 收口（2026-12-09）**：tk8 已完成，zj 裁定"三处分叉真正消除 → plan5 标已完成"，已 claim → `task status 5 已完成` → release，viz 中 T5 显示已完成。决策项 4 的 import 部分按 a 不引入（保持零跨 skill import）。finding1（F1，T1+T7 多归属）随后由 zj 指令处置——dispose 前实跑复核（`checked=159, unresolved=0`，architecture+metrics 98 项测试全过），确认 11 处缺陷态已消除，才 dispose 为"已完成"（8 类关联 ticket 3/4/8/10 均已完成）。open_items 随之从 10 降到 9。

## T10 判定材料（四项重命名候选，供裁决）

**引用面实测**（`grep` 全仓，排除 .git/ 与 tmp/）：

| 旧名 | 文件数 | 命中数 | 难改点 |
| --- | --- | --- | --- |
| `zj-domain-modeling` | 28 | 54 | skill 目录名 + 装机三副本 + 桶 README + 顶层 README + guide 路由 + ADR 0002/0004 正文 |
| `ZJ-CONTEXT.md` | 79 | 185 | 根级文件名；`ZJ-CONTEXT-MAP.md` 另有 14/18；写进 AGENTS.md、capability spec、本体 model.json 的规则 statement、6+ skill 的 SKILL.md/references/scripts |
| `docs/zj-adr/` | 37 | 84 | `zj-adr/` 泛引用 46/160；本体 schema/ONTOLOGY/model.json 14 条 ADR path；check-adrs.py；doc-map 14 条索引；历史 ADR 正文引用 |
| `docs/zj-retros/` → `docs/debriefs/`（候选 4，zj 2026-12-08 追加） | 实测 0 tracked（目录惰性创建，从未在仓库落地）；仅 ontology fixture 1 份随改名迁移 | — | **不止目录名**：doc-kind 封闭词表 `retro`→`debrief` 两处（`skill-conventions.json`、`canonical-preset.json`）；本体 ONTOLOGY.md §96 与 capability spec §115 的 17 值词表；3 处机器常量（metrics 的 `PROCESS` 元组、domain-modeling 的 `PROCESS_PREFIXES`、closure 检查脚本的抑制清单）；doc-map/README/architecture 索引；ADR 0013 历史正文（加注不替换） |
| 机器硬编码文件 | — | 18 | ontology.extract/schema/model、check-adrs、check-private-naming、2 个 validator、根 tests 4 份、skill 运行时 12 份 |

**治理约束（不是单纯文本替换）**：
- capability spec：`ZJ-CONTEXT.md` 与 `ZJ-CONTEXT-MAP.md` 明确"继续留在仓库根目录"，改名不违反位置约束，但改了 spec 里点名的文件名。
- AGENTS.md：新领域词 merge 前写入 `ZJ-CONTEXT.md` 是硬约定，改名须同步改约定。
- ADR 是历史权威，正文里的旧路径引用属于史据——按既有惯例**保留旧名加注**（参考 metrics 改名时"3 个 roadmap 引用保留旧名加注"），不做全文替换。
- skill 改名触发 1-3-3-1 A-only checklist：递归注册 / safe git / 桶计数 / ZJ-CONTEXT 词汇同步；还要同步三处装机副本（按"删-重装"规则）。

**候选 4 的判定材料（self-explained 命名，zj 2026-12-08 追加待裁决）**：

- `retro` 的自解释性缺陷：①缩写且是敏捷圈内黑话（`prd`/`adr` 也是缩写但属行业硬通货，`retro` 需猜）；②与触发词不同名——用户敲 `/zj-debrief`、产物却叫 `retro`，多一次映射；③不编码生命周期（过程材料 / 待抽取 / 可删），不过按仓库惯例目录名只表内容类型、生命周期由 doc-map 表达，这条不构成硬伤。
- 候选对比：`debriefs/`（推荐，与 skill 名一一对应，消除同义双名）；`retrospectives/`（展开缩写但更长，仍与 `/zj-debrief` 不同名）；`session-notes/`/`journal/`（❌太泛且暗示永久历史，与可删生命周期冲突）；`pending-extractions/`（编码了生命周期但抽取后目录名失真）。
- **关键判断**：真正成本不在目录名而在 doc-kind 词表——`retro` 是 17 值封闭词表里的语义角色，四处权威（conventions / preset / ONTOLOGY / capability spec，其中后两者是 prose 词表需单独改）。目录改了词表不改即新漂移源，必须同批。
- **连带收益**：若改名，文件名 `YYYY-MM-DD-retro.md` 可简化为 `YYYY-MM-DD.md`（一天多次靠 H2 时间戳区分）。T3 的 `RETRO_NOT_EXTRACTED` signal 码是否同改属 breaking change，已单独挂为「待 Human 决策」第 9 项，**与候选 4 同批裁决、不得漏项**。
- **前置**：T9 若决定把 debrief 并入 neat-freak / ontology，本项失去对象，故排在 T9 之后；与 T10 其他三项同批裁决、可单独 commit。

**收益与代价**：
- 收益：`zj-docs-domain-modeling` 与 codebase-docs 桶命名一致（桶内其他都是 `zj-docs-*`）；`CONTEXT.md` 去掉 ZJ- 前缀更中性；`docs/adr/` 去掉项目前缀更符合通用约定；`debriefs/` 消除 debrief/retro 同义双名、提升自解释性。
- 代价：约 200+ 处引用、18 个机器文件、3 处装机副本、AGENTS/spec/本体三处权威、doc-map 14 条绑定、ADR 历史加注；候选 4 另加 19 tracked 文件 + 2 处 doc-kind 词表 + 3 处机器常量。**四项一起做比分开做省全仓 sweep，但回滚面也更大**；候选 4 可单独 commit 以隔离风险。

**建议做法（若裁决执行）**：
1. 分三个独立 commit，每改名一个 + 全链路同步 + 门禁全绿后再下一个，避免一个大 diff 无法定位回归。
2. skill 改名走 `git mv` 保历史；先改仓库、再重装副本（不手改副本）。
3. ADR 正文旧路径只加注，不替换（史据纪律）。
4. 别名期：旧 skill 名留 `ALIAS.md` 或 guide 路由Redirect 一个周期，再删除——但 ADR 0004 已有"runtime alias 例外退役"先例，别名期须有时限。
5. 前置：T9 若决定把 debrief/neat-freak 并入 ontology，`zj-domain-modeling` 的改名范围会随之变化，故 T10 排在 T9 之后。候选 4 同理：debrief 若被合并则无对象可改。
6. 候选 4 若执行：`zj-retros/`→`debriefs/` 与 doc-kind `retro`→`debrief` 同批；`RETRO_NOT_EXTRACTED` signal 码是否随之改为 `DEBRIEF_NOT_EXTRACTED` 一并裁决（breaking change，确认所有消费者）；ADR 0013 正文旧路径只加注。独立 commit，不动其他三项。

## T11 判定材料（指针可达性）

**两层缺陷**：

| 层 | 现状 | 后果 |
| --- | --- | --- |
| 落位 | 指针写在 `CLAUDE.md`；本 harness 注入 `AGENTS.md`，后者只有 `docs-map` 一行 | AI 启动时根本看不到手册存在 |
| 措辞 | `See \`docs/agreements/develop-guides.md\`` 只说"是什么"，无触发分支 | 即使看到，也不会在写代码/收尾/改 skill 时自行判断该读 |

**根因**：`zj-repo-init` 写入优先级（CLAUDE.md 优先）与 harness 注入优先级（AGENTS.md）错配。两者并存时只写前者。capability spec 说 "AGENTS.md or CLAUDE.md remains the immediate Agent rule surface"——按此两者都该挂指针。

**约束**：只加指针，不复制正文——one-owner-per-rule，手册正文仍唯一在 `docs/agreements/develop-guides.md`。措辞按 `zj-writing-for-agents` 的 context pointer 原则：front-load leading word、一个触发一个 branch、砍掉正文已有的身份描述。

**与 T10 的关系**：T10 会改 AGENTS.md 的领域词约定（`ZJ-CONTEXT.md`→`CONTEXT.md`）。若 T10 执行，T11 的 AGENTS.md 改动应与之一并提交，避免同一文件两次全仓 sweep。

**执行结果（2026-12-09）**：tk9 完成。AGENTS.md 新增 `## Agent skills` 块 + develop-guides 指针；CLAUDE.md 原指针改写为同款强措辞；两入口字节一致，措辞 front-load `Read` 并列三个触发分支（写代码前 / 收尾时 / 改 skill 时），正文仍唯一在手册。f13/f14/f15 相应处置为"已完成"。门禁回到基线：dangling 0 link/68 WARN、closure 0/0、ontology 4/4。T10 尚未执行，故 AGENTS.md 改动单独落地；若后续 T10 执行，仍需 sweep 领域词约定。

**指针第三分支的后续裁决（2026-12-09 grilling，zj 定）**：grill 起因是我把"改 skill 时"的依据指向手册 §1.3，而 §1.3 写"promoted → README + plugin manifest 双登记"，与本仓 AGENTS.md 的"plugin.json is legacy and not required"正面冲突。核实物后确认三个命题并存：plugin.json 文件仍 required（validator 强制，内容为 `skills: ./skills/` 递归指针）、不需逐 skill 登记（ADR 0002 Rule 1 撤销）、§1.3 双登记来自外部蒸馏（mattpocock/skills）在本仓无对应物。裁决链：
1. 定性 = 外部蒸馏残留，本仓 authority 优先 → 修 §1.3，不修 AGENTS.md；
2. 修改范围 = **只改模板**（`zj-repo-init` 技能内 agent conventions topic 页），不改 docs 实例——实例是 zj 用 zj-repo-init skill 预置的生成物，模板是源，后续重跑 skill 会以模板覆盖实例；
3. 措辞 = 抽象化：表头"是否进 manifest"→"是否进仓库索引"，值"README + manifest 双登记"→"按本仓 AGENTS.md 约定的发现/登记机制"；不写死载体，原则归手册、载体归各仓 AGENTS.md（one-owner-per-rule）。

4. **重跑前追加裁决（同日 zj 定 a）**：SKILL.md `:64` 的 "Update a pre-existing `## Agent skills` block in place" + `:82` 弱措辞占位符，会在重跑时把 T11 的强措辞就地覆盖回 F14 缺陷。故把 `:82` 占位符改为 T11 同款强措辞（front-load `Read` + 三触发分支），使模板源本身正确。SKILL.md 四份 sha256 一致 `8645d984…70cfb8a7b`；topic 页四份 `f3dbd507…bf9b0cc`，整个 skill 目录与三副本逐文件零差异。

模板改动已同步三副本（codex/workbuddy/claude），门禁回归全绿。

**重跑 zj-repo-init 落地（2026-12-09，zj 显式发起）**：zj 重启 WorkBuddy 后以 `/zj-repo-init` 对本仓重跑。三个决策逐项确认——Q1 issue tracker = GitHub 沿用、Q2 triage labels = 五个 canonical 沿用、Q3 develop-guides baseline = 接受（选 a：保留 ontology frontmatter）。**写入形态收窄为 2 行**：skill 字面"from the bundled templates"整文件覆盖会把实例里 Human 已填的 tracker 槽位 / labels / doc-map / 本仓不可从代码推断的事实抹回占位符（违背 skill Step 2 "fill slots from tracker decision, do not invent facts"），故只同步 §1.3 两行，其余全保留。落地后复核：实例 §1.3 与模板字节一致、§1.3 diff 零差异、已填事实仍在；两个入口文件（`AGENTS.md` 与 `CLAUDE.md`）的强措辞因模板 `:82` 已改而未被覆盖。门禁全绿：closure 0/0、ontology validate 无阻断 + 4/4、dangling 0 link/68 WARN、diff-check 干净。`docs/agreements/agent-workflow/` 三份为既有配置，按 skill §4 保留不删（historical residue 由 Human 自行 review）。

## T12 判定材料（debrief 重新设计，2026-12-09 zj 提出，待完整讨论）

> 本 task 由 zj 在 T9 重开讨论中提出。**不预设设计结论**——本节只钉根因、模型与待解张力，
> 具体协议形态留给专门的讨论切片。本轮对 debrief 的改动（signal 码改名、过程目录改名、
> extracted-to 回执）属顺手还债，不是重设；两者边界在此划清。

**根因：事后性假设错误，不是实现不好。** 现行 `zj-debrief` 在任务结束后才开始收集素材，
依赖两件脆弱物：① 最近一次 `/zj-grilling` 输出当 plan baseline（SKILL.md 明写无输出则
"skip this step entirely"，多数任务因此没有 drift）；② 事后回忆还原实际路径。信息在
P（计划）/ D（执行）阶段已经流失，C（检查）阶段再完整也拿不到足够价值。这是设计假设
的错，不是字段/触发词/模板层面的修补能解决。

**zj 提出的高频复利模型（agent-native PDCA 变体）**：

- **P = Plan(Evaluate)**：计划阶段就带评估——定义预期与成功标准，不只是列动作。
- **D = 相比预期，可能产生差距即记录**：执行阶段做差分记录，不是流水账。
- **C = Evaluate**：用 P 定义的锚点 + D 留下的差分做检查。
- **A = Evolve**：把检查结论演进为可复用规则 / 长期权威。

关键叮嘱（zj 原意）：必须从 P 阶段就叮嘱 AI 做好记录，P/D 过程中"做足记录且只记录
有价值的部分"，否则 C/A 拿不到足够价值。这是把记录协议前置到任务生命周期，而非
事后补一个复盘技能。

**待解张力（不预设解法，留给讨论切片）**：

1. **"只记录有价值的部分"的判断时机**：AI 在 D 阶段对"价值"的判断必然不完整——
   当时无关的可能是事后关键；全量记录则淹没信号。候选方向之一是把价值判断推迟到
   C 阶段（D 围绕 P 的评估锚点做结构化捕获，不当场定罪价值），但需在讨论中验证。
2. **记录载体与触发**：记录写在哪（grilling 产出物 / 独立 process material / carrier）、
   由谁触发（用户显式 / skill description 意图触发 / harness 注入），与 T3 的
   `extracted-to` 链路如何衔接。
3. **与 T9 的边界**：T9 讨论 debrief/neat-freak/ontology 的合并与否；T12 独立于 T9——
   无论合并结论如何，"事后性"这个假设错误都存在。合并形态改变的是 debrief 的落位，
   不改变它需要在 P/D 阶段记录这一事实。
4. **复利的可验证性**：如何机械验证"高频复利场景跑通"而非又一次假绿——候选判据是
   C/A 阶段素材不足时要显式报缺，不得编造（与本项目 anti-fake-green 纪律一致）。

### 设计收敛结果（2026-12-10 zj 逐节点拍板，取代上方「待解张力」的候选状态）

四个张力逐一收敛，全程 grilling 逐节点裁决、不预设结论：

| 节点 | 决策 | 关键依据 |
| --- | --- | --- |
| 1 · 成果形态 | **C：新建独立 skill `zj-to-plan`**，定位 = 强 P 锚点，不是又一个转换器 | 现行 debrief 两个脆弱物（grilling baseline 可选 / 事后回忆）。七段工作单元强制完整、Verification 段机械可查、Non-goals 是开工刹车片、Human 确认后才执行 → anchor 从「讨论记录」升级为「工作合同」，切断事后性第一因 |
| 2 · 价值判断时机 | **D 只按七段槽位做结构化差分，不当场定罪价值；判断推迟到 C** | D 当场判价值必然不完整（当时无关可能事后关键），全量记录又淹没信号；结构化捕获 + 延后判断兼顾两者 |
| 3 · 载体与触发 | **独立过程材料，`jsonl` 追加式，命名与 Plan 强关联（同 stem、同过程区）** | 锚点只读不污染；同名差分日志从 Plan 一步定位，C/A 零拼接。`extracted-to` 回执不冲突——抽取是追加一条事件行，不是改既有行 |
| 4 · 显式报缺 | **b：逐条对照 Plan 的 Verification，某锚点无差分/证据即报该项缺，不得编造** | 报缺绑定 C 阶段真正需要的判据（Verification 逐条可判），而非记录数量；「顺利执行无偏差」不误判为缺素材 |

**to- 工具链定位**：`zj-to-plan`（产出七段工作单元 = 强 P 锚点）→ `zj-to-tickets`（吃 plan 拆 tracer-bullet，带 blocking edges）→ 执行 → C/Evaluate → A/Evolve。命名规律为 "Turn X into Y" 的转换器链，`zj-to-plan` 是此前缺的上游锚点生成器，与 `zj-to-spec` 不重叠（spec 是 conversation→spec 的规格综合，plan 是开工合同）。

**差分日志每行 schema（建议）**：时间戳 / 阶段（D）/ 七段槽位 / 锚点原文 / 实际发生 / 证据（命令输出或观察）。append-only。

**裁决过程中撤回的两个风险（留痕，不删）**：①「只做 P、病根在 D」——撤回，强 P 锚点本身就是切断事后性第一因的解法前半；②「命名与 to-spec 重叠」——撤回，放进工具链后定位清晰。**保留的实现约束**：参照的七段权威定义在仓库级约定目录，技能安装态只带自身目录 → 七段 schema 必须内联进 skill 自身文件（build-time copy, never runtime reference），运行时不读仓库级 docs。

**边界**：T12 独立于 T9 合并结论（无论 neat-freak/debrief 如何落位，事后性假设错误都存在）。

**下一步**：本轮只固化设计决策，**不物化 carrier、不写 ADR、不建 skill**。待 zj 显式发起物化切片后，再按此设计建 task/finding/ticket 与 `zj-to-plan` skill。

## T12 完整方案（待讨论盘点，2026-12-10）

> 本节汇总 T12 全部讨论，供 zj 就着完整方案逐条裁决。
> **A = 已收敛**：默认成立，除非显式重开。
> **B = 待讨论**：悬而未决，逐条编号，每条给选项与我的倾向。
> **C = 存疑**：证据不足或我自纠的错误，必须显式处理，不得静默带过。

### A. 方案总览（已收敛）

**四个设计节点**：

| 节点 | 决策 |
|---|---|
| 1 成果形态 | C：新建独立 skill `zj-to-plan`，定位 = 强 P 锚点（参照协作约定「工作单元七段」），不是转换器 |
| 2 判断时机 | D 只按七段槽位做结构化差分，不当场定罪价值；价值判断推迟到 C |
| 3 载体 + 触发 | 独立过程材料，`jsonl` 追加式，命名与 Plan 同 stem；**user-invoked**（`disable-model-invocation: true`），靠人显式调用 + 强 description，不要求必然、无硬检查无豁免（B1 裁决） |
| 4 报缺 | b：C 逐条对照 Verification，锚点无差分/证据即报该项缺、不得编造 |

**工具链定位**：`zj-to-plan`（产七段工作单元 = 强 P 锚点）→ `zj-to-tickets`（吃 plan 拆 tracer-bullet）→ 执行 → C/Evaluate → A/Evolve。`zj-to-plan` 是此前缺的上游锚点生成器，与 `zj-to-spec`（conversation→spec 综合）不重叠。

> ⚠️ **2026-12-10 覆盖度审计发现两个未取证盲区（A 区此前当成既定事实，现降为待讨论）**：
> - **G1 · `extracted-to` 契约冲突（2026-12-10 已裁决 Q1=b，见 E3）**：A 区原写「抽取是追加事件行、不改既有行」，但实物核查——ontology 的 `scan_debrief_receipts()`（原 `scan_retro_receipts()`，同日改名统一）只扫 `docs/debriefs/` 下 **markdown H2 条目的 `extracted-to:` 行**（`RETRO_H2_RE` + `RETRO_RECEIPT_RE`），ontology scripts 零处 `jsonl` 处理。裁决：jsonl 只管 D 差分；C/A 结论由 `zj-debrief` 落成 debrief markdown H2 进抽取链。A 区原描述作废。
> - **G2 · Human 确认后「冻结」无先例**：A 区写「P 写七段锚点（Human 确认后冻结）」，但 develop-guides §3 写前闸门是「Human 确认工作单元与 Agent 草案；未确认不写」——确认的是**开工许可**，不是**内容冻结**。D 阶段差分要写进同名 jsonl（不改锚点），所以冻结合理，但「冻结」这个词把约定语义扩大了，需明确：锚点 md 冻结、差分 jsonl 追加，二者是两份文件。


**运行链路**：P 写七段锚点（Human 确认后冻结）→ D 按槽位 append 差分到同名 jsonl → C 读 jsonl + Verification 逐条检查 → A 沉淀为规则 → ontology 抽取回写 `extracted-to`。append-only 与回执不冲突：抽取是追加事件行，不改既有行。

**边界**：T12 独立于 T9 合并结论；强 P 锚点切断事后性第一因（现行 debrief 依赖可选 grilling baseline + 事后回忆）。

### B. 待讨论项（逐条编号）

| # | 问题 | 裁决 / 状态 |
|---|---|---|
| **B1** | 「都会调用」要必然还是高概率？ | ✅ **zj 裁决：不要求必然，user-invoked**（2026-12-10）。与 to- 家族现役形态一致——链上除 grilling 外全是 `disable-model-invocation: true`，由人显式驱动。依据见 F5-①。 |
| **B2** | 硬检查级别 | ⛔ **随 B1 消解**——不要求必然则无硬检查可做；代码级 assert / prompt 级强指令均不引入。 |
| **B3** | 豁免规则 | ⛔ **随 B1 消解**——无硬检查即无「豁免开关」，C 区曾讨论的规模/可逆性判据不落地。 |
| **B4** | 收窄 `zj-to-tickets` 输入契约 | ⛔ **随 B1 消解**——保留 "or the current conversation" 原样；不改 `zj-to-tickets`，零跨 skill 改动。 |
| **B5** | 触发机制落位 / 随不随 skill 安装 | ✅ **收敛**：user-invoked 的 frontmatter（`disable-model-invocation: true`）+ 强 description 随 skill 走；AGENTS.md 强指针与 develop-guides 约定是**本仓库可选补强**（装到目标 Agent 后失效，见 D 区），非必要条件。C4（单 skill 退化）在 user-invoked 下不成立。 |
| **B6** | 节点 3「触发」半段落位 | ✅ **已补进 A 区**：`zj-to-plan` 为 user-invoked；触发靠人显式调用 + 强 description（高概率可见），不靠结构约束。生效范围见 D 区。 |

### C. 存疑项 / 我自纠的错误（必须显式处理）

| # | 存疑内容 | 状态 |
|---|---|---|
| **C1** | AGENTS.md 指针**不随 skill 安装**——它是 `zj-repo-init` 生成到目标仓库的文件，装了 skill 但没跑 zj-repo-init 的 Agent 拿不到 | 我上轮错判为「随 skill 走」，已纠正；影响 B5 |
| **C2** | `zj-to-tickets` 的 description 允许 "plan, spec, **or the current conversation**" 直接拆 ticket | ⛔ **随 B1 消解**——不要求必然则无需收窄契约，`zj-to-tickets` 零改动 |
| **C3** | `zj-to-tickets` 是纯 prompt skill，SKILL.md 的「拒收」是指令不是 assert | ⛔ **随 B1 消解**——不引入硬检查，此存疑不再适用 |
| **C4** | 只装 `zj-to-plan` 单 skill 时「必然」退化 | ⛔ **随 B1 消解**——user-invoked 本就不追求必然，单 skill 可独立工作 |
| **C5** | 节点 1 我撤回「病根在 D、只做 P 没用」这个风险，理由是强 P 锚点本身切断事后性第一因——但**这个撤回本身尚未实证**，尚未跑过一次高频复利场景 | 未验证；不推翻当前设计，但标记为待观测 |
| **C6** | 七段权威定义在仓库级约定目录，skill 安装态只带自身目录 → 七段 schema 必须内联进 skill 自身文件（build-time copy, never runtime reference） | 已确认为实现约束，非方向问题；物化切片时落实 |

### D. 生效范围矩阵

| 机制 | 落位 | 装到目标 Agent 后生效？ |
|---|---|---|
| 去 `disable-model-invocation` + 强 description | skill 的 SKILL.md frontmatter | 是，随 skill 走 |
| 下游硬检查 / 上游交接 | `zj-to-tickets` / `zj-grilling` 的 SKILL.md | 是，但需目标同装对应 skill |
| AGENTS.md 强指针 | 目标仓库 AGENTS.md（zj-repo-init 生成） | 否，仅跑过 zj-repo-init 的仓库 |
| develop-guides §2 约定 | 目标仓库仓库级约定目录（zj-repo-init 播种） | 否，同上；需改模板 + 目标仓库重跑 |

### E0. T12 议题总账（scope 闭合清单，2026-12-10）

> 按「T12 要回答的完整问题集」排列，不按讨论时间顺序。目的：把逐步拓展引入的 scope 在纸面上闭合，暴露未盘项。

| 层 | 议题 | 来源 | 状态 |
|---|---|---|---|
| L1 根因 | 事后性假设错误 vs 修补 | T12 初始 | ✅ 收敛 |
| L2 产物 | 形态 / 时机 / 载体 / 报缺 / 触发（+B1 触发） | 四节点 + B1 | ✅ 收敛 |
| L3 链定位 | to-plan 在 idea→debrief 链位置、spec/plan/tickets 边界、grill-with-docs 退役 | zj 逐步拓展 | ✅ 收敛（F1–F5） |
| L4 可达性 | 必然 vs user-invoked、生效范围、豁免 | B1 追问 | ✅ 收敛（user-invoked） |
| **L5 衔接** | ① jsonl 差分如何进 `extracted-to` 抽取链 ②「冻结」语义边界 | 选 jsonl 后必然带出 | ❌ **未盘，A 区曾当事实写入** → 见 G1/G2 |
| **L6 落地** | 桶归属（engineering vs productivity）、ZJ-CONTEXT 新词、三副本、桶计数门禁 | 新建 skill 必然带出 | ❌ **未盘** → 见 G3/G4 |
| **L7 收尾** | T12 入 carrier 后与 T8 收尾依赖、closeout carry 关系 | draft 结构 | ✅ **已收敛（grilling Q21–Q23）** |
| **L8 元问题** | grill-with-docs 退役后 grilling+domain-modeling 组合无载体（整链公共病） | F5-3 | ✅ **原问题已证伪关闭（E5）；衍生新问题另立独立 task** |

**闭合判据**：L1–L4 已收敛；L5–L8 为「拓展进来的 scope」，需逐条裁决后才算 T12 问题集完整。

### E2. 覆盖度审计（2026-12-10，zj「整个 scoped context 有没有 canvasing 清晰」）

> 结论：**不清晰**。历史 `SCOPED-CONTEXT.md`（2026-11-18 codebase-docs bucket 重构，497 行）在 repo 内三链零命中（find / git ls-files / status），已按 closeout 归档删除——不属当前 scope。当前 T12 方案的覆盖审计如下。

| 维度 | 覆盖状态 | 证据 / 缺口 |
|---|---|---|
| 设计四节点（形态/时机/载体+触发/报缺） | ✅ 已覆盖 | A 区 |
| 触发机制与生效范围 | ✅ 已覆盖 | B1/B5/D 区 |
| 三个 to-* skill 形状 + 工作流六环 | ✅ 已覆盖 | F1–F4 |
| 存疑与自纠 | ✅ 已覆盖 | C1–C6 |
| **`extracted-to` 与 jsonl 载体的衔接契约** | ✅ **已裁决 Q1=b（见 E3）** | ontology `scan_debrief_receipts()` 只认 markdown H2 + `extracted-to:` 行；scripts 零 jsonl 处理。裁决：jsonl 管 D、debrief md 管 C/A 结论，zj-debrief 桥接 |
| **「冻结」语义边界** | ❌ **盲区 G2** | develop-guides §3 确认 = 开工许可，非内容冻结；须明确锚点 md 冻结 / 差分 jsonl 追加是两份文件 |
| **`zj-to-plan` 的桶归属** | ❌ **盲区 G3** | to-spec/to-tickets 在 `engineering/`，to-questionnaire 在 `productivity/`；新 skill 落哪个桶未定 → 影响桶 README / 顶层 README / 桶计数门禁 / ZJ-CONTEXT 登记 |
| **新术语登记** | ❌ **盲区 G4** | AGENTS.md 硬约定「新领域词 merge 前写入 ZJ-CONTEXT.md」；`zj-to-plan` / 强 P 锚点 / 差分日志 / 工作单元合同 均零命中 → 物化切片必做 |
| **T12 与 T8 收尾的 carrier 关系** | ✅ **已收敛（E4）** | Q21 plan4 标「已放弃」解锁 closeout；Q22 T12 入 carrier（1 task + 5 ticket）；Q23 T8 不入 carrier（closeout 人工触发） |
| **`grill-with-docs` 退役后的组合载体** | ✅ **已裁决（E5）** | 原「无载体」证伪关闭；「指引分散/强度不足」另立独立 task |

**G1/G2 已回写 A 区为「待讨论」标记；G3/G4/T8/grill-with-docs 未决项待 zj 逐条裁决。**

### E3. L5 抽取契约 grilling 进展（2026-12-10）

**已裁决**：
- **Q1 = b（zj）**：jsonl 只管 D 差分；**`zj-debrief` 负责依据 Plan 消费差分 jsonl**——完成既定处理（drift / concepts / actions）后，在 C/A 结论中**同时抽取 jsonl 中的有价值信息**，落 `docs/debriefs/*.md`（H2 条目带 `extracted-to: pending`），随后**删除该 jsonl**。抽取链沿用 T3 现有机制、零改动 ontology 扫描逻辑。
- **函数改名（zj 指令，已执行）**：`scan_retro_receipts()` → `scan_debrief_receipts()`，源码 + 调用点 + 三安装副本 sha256 一致 `d7aabe51…`；ontology skill 289/289 测试绿。draft 中旧名仅作史据保留并标改名。

**第二轮裁决（zj 用「换问题间接回答」解掉 Q4，再逐条裁 Q7/Q8/Q9）**：

- **Q4 被重构取代（zj 间接回答）**：Plan **不是冻结的**——执行中会改，而「改 Plan」本身是最有价值的信号（揭示 Why/What→How 的疏漏）。我推荐的 a（约定不改）被此模型吃掉：若约定不改，mod-log 永远为空。冻结语义不再需要，改为「Plan 修改留痕 + 溯源」。
- **载体从一份 jsonl 变两份**：
  - **jsonl #1 = Plan 修改日志**（`mod-log`）：记录执行中对 Plan md 的修改，含义 = 上游 Why/What→How 推进有疏漏；debrief **先消费**。
  - **jsonl #2 = 执行差分日志**（`diff-log`）：相对确定 Plan 的执行偏差，含义 = 执行过程有问题；debrief **后消费**。
  - 消费顺序 = Evolve 优先级：先修根因（规划方法），再修枝叶（执行习惯）。
- **Q7 = b**：mod-log 每条 `\{old, new, reason, source_why_what\}`——额外记「对应 spec/grilling 的哪条原始判定」，否则无法定位上游哪里漏了。severity 不在执行中判断（节点 2 纪律），推迟到 debrief 消费时算。
- **Q8 = a**：diff-log 基线 = **最终 Plan**（含所有 mod-log 应用后）——两类信号正交（Plan 质量归 mod-log，执行质量归 diff-log），避免把 Plan 改动引起的连带偏差误算成执行问题。
- **Q9 = b**：debrief 产出**两 H2/任务**（`## Plan 修改复盘` + `## 执行差分复盘`），各自 `extracted-to`——与两类信号一一对应，保住「先修规划再修执行」的复利方向。现行 debrief 模板（Drift/Concepts/Actions 三段）要拆成两套。

**第三轮裁决**：
- **Q13 = c（显式声明稳定 ID）**：spec/grilling 产物里给每条判定打作者写的稳定 ID（如 `US-07-login-retry`），mod-log 的 `source_why_what` 引用它。理由：唯一同时满足跨会话稳定 + 人可读 + 不随编辑漂移；序号会漂、文本哈希不可读且文本一改就漂。**连带代价（显式记下）**：改 spec 模板（User Stories 每条加 ID）+ grilling 设计树输出格式（每个判定节点加 ID）——跨 skill 改动，用户写判定时要填 ID。这是 T12 的重设成本，不是额外范围。
- **Q12 = b（各含专属段）**：`## Plan 修改复盘` = 疏漏清单（old/new/source_why_what/severity）+ Evolve 动作（修规划方法）；`## 执行差分复盘` = 差分清单（锚点/实际/证据）+ Evolve 动作（修执行习惯）。Concepts 只在执行差分里提（术语在执行中涌现）。理由：两类信号语义不同，强套同一套三段模板会削掉差异。severity 在此阶段算（执行中不判断，节点 2 纪律）。
- **Q10 + Q11 = 命名 a + 删除 a**：两份日志 = `<plan>.mod.jsonl` / `<plan>.diff.jsonl`（同 stem + 后缀，与 `.events.jsonl` 惯例一致）；debrief 消费两份后**都删**——md 已完整承载 old/new/source/severity + 差分/证据，过程材料使命完成。
- **Q6 = 默认 a + Human 可覆盖**：默认落 `docs/plans/zj-to-plan/<topic>.md`（tracked 过程区，可 review，两份 jsonl 同目录同 stem）；Human 调用时可显式指定目标路径覆盖默认值。这是「默认 + 显式覆盖」形态，非二选一。

**第四轮裁决（L5 收口）**：
- **Q5 = c（单码 + entry 名区分）**：两 H2 共用 `DEBRIEF_NOT_EXTRACTED`，靠 scanner 已有的 `entry` 字段区分（`## Plan 修改复盘` / `## 执行差分复盘`）——**零改动 ontology**。
- **Q14 = b（debrief 消费时校验，signal-only）**：mod-log 的 `source_why_what` 若在上游产物找不到对应 ID → 报 `UNRESOLVED_SOURCE_ID` signal（signal-only，不升格 gate，与 T3 doc-slop 纪律一致）。只保证「引用不悬空」，不保证唯一性。
- **Q15 = b（severity 绑定可判据）**：不写形容词，写 `rework: true/false`（是否导致返工）+ 影响的 Verification 锚点数（数值），debrief 从两份 jsonl 机械算出。三档枚举否掉（假精确）。

**L5 抽取契约：frontier 已空，全部分支走完。**

### L6 落地裁决（2026-12-10 grilling 进行中）

| # | 决策 | 裁决 / 依据 |
|---|---|---|
| Q16 | `zj-to-plan` 桶归属 | ✅ **a = engineering/**。与链路直接邻居 `to-spec`/`to-tickets` 同桶；桶判据是「谁调用它/什么工作流」，不是「重设了谁」。计数 `engineering/ 20→21`（overview 一处）。 |
| Q17 | 稳定 ID 落点 | ✅ **a = 只加在 spec**。grilling 是纯对话 skill 不写文件 → 「给 grilling 判定加 ID」无落点；改为判定进 spec 时带 ID（User Story / Implementation Decision slug），`source_why_what` 只指向 spec ID。零改 `zj-grilling`。 |
| Q18 | ZJ-CONTEXT 新词 | ✅ **b = 只登记概念词**：强 P 锚点 / 两层差分（mod-log / diff-log）/ `source_why_what` 共 4 个。skill 名由 README 索引承载；signal code（`UNRESOLVED_SOURCE_ID`）与字段名（`rework`）是实现细节，不进词汇表。 |

**第五轮裁决（L6 收口）**：
- **Q20 = a（正式 signal）**：`UNRESOLVED_SOURCE_ID` 进 ontology diagnostic 系统（signal-only，不升格 gate）。登记 **2 处**：`docs_governance.py:SIGNAL_CODES`、`gate-rules.json:never_gate_signals`；加 `test_gate.py` 的「所有 signal 已登记」一致性覆盖。依据：Q14=b 说的 signal-only 就是「进 diagnostic 不升格 gate」，prose 告警退化成机械不可查（违背 T12 纪律）。
  > **【2026-12-10 物化时更正】** 原契约写「4 处登记（含 `validate_ontology_model.py:SIGNAL_CODES`、`ontology-meta-schema.json:signal_codes`）」是**事实错误**：ontology 有两条独立一致性轴——L1–L3 文档治理（`docs_governance.py`，17 signals + gate-rules 登记）与 L4 模型结构（`validate_ontology_model.py`，2 signals：`CONTENT_UNCOVERED`/`ANCHOR_RECEIPT_DRIFT`，不进 gate-rules）。`DEBRIEF_NOT_EXTRACTED` 先例只登记前轴。`UNRESOLVED_SOURCE_ID` 治理「过程材料引用完整性」属前轴，按先例 2 处。ontology 双轴设计本身合理，不改。Module D 两 signal 未进 gate-rules 另记独立 finding（见 E6），不在 T12 内处理。
- **Q19 = a（只同步被改的 skill）**：物化时同步 `zj-to-plan`（新装）+ `zj-to-spec`（Q17=a 模板加 ID）+ `zj-docs-ontology`（Q20=a signal）到 codex/workbuddy/claude 三 root。按 `git show main:<path>` sha256 + 逐 skill `rsync -a --exclude '__pycache__'` + python 逐文件比对；副本测试串行。禁全量覆盖（有真实风险）、禁依赖 `link-skills.sh`（有 rm -rf 风险）。

**L6 落地契约：frontier 已空。物化清单（改动面）**：
| 文件/技能 | 改动 | 同步点 |
|---|---|---|
| `skills/engineering/zj-to-plan/`（新） | skill 本体：user-invoked frontmatter + 七段内联 schema + 两份 jsonl + 消费协议 | 三副本新装 + `scripts/zagentic-skills-list` + `skills/engineering/README.md` + 顶层 `README.md` |
| `docs/architecture/ta-zagentic-overview.md` | `engineering/ 20→21` | `rule.bucket-inventory-consistent` 门禁（validate.py 比对 skills/ 树） |
| `skills/engineering/zj-to-spec/SKILL.md` | User Stories / Implementation Decision 模板加稳定 ID 字段（Q17=a） | 三副本 |
| `skills/codebase-docs/zj-docs-ontology/`（Q20=a，已更正 2 处登记） | 2 处 signal 登记 + `test_gate.py` 覆盖 + `docs_governance.py` 发 `UNRESOLVED_SOURCE_ID` | 三副本 + ontology tests |
| `ZJ-CONTEXT.md` | 4 个概念词登记（Q18=b） | 无副本（仓库级） |


**L5 完整契约汇总（物化输入）**：
| 项 | 定论 |
|---|---|
| 载体 | 两份 jsonl：`<plan>.mod.jsonl`（Plan 修改，先消费）+ `<plan>.diff.jsonl`（执行差分，后消费） |
| mod-log 每条 | `{old, new, reason, source_why_what}`；`source_why_what` = 上游判定稳定 ID（Q13=c，spec/grilling 产物要加 ID 字段，跨 skill 改动） |
| diff-log 基线 | 最终 Plan（含所有 mod-log 应用后），两类信号正交（Q8=a） |
| 消费后 | debrief 消费两份 → 删两份 jsonl（Q10/11=a），md 完整承载结论 |
| debrief 产物 | 两 H2/任务（Q9=b）：`## Plan 修改复盘`（疏漏清单+severity+Evolve 修规划）/ `## 执行差分复盘`（差分清单+Concepts+Evolve 修执行），各带 `extracted-to: pending` |
| severity | `rework: bool` + 影响锚点数，机械算出（Q15=b） |
| 抽取链 | 沿用 `scan_debrief_receipts()` + `DEBRIEF_NOT_EXTRACTED`，靠 entry 名区分两类 H2（Q5=c），零改 ontology |
| 溯源校验 | `UNRESOLVED_SOURCE_ID` signal-only（Q14=b） |
| Plan 落位 | 默认 `docs/plans/zj-to-plan/<topic>.md`，Human 可显式指定覆盖（Q6） |
| 触发 | user-invoked（B1） |

### E4. L7 收尾契约 grilling（2026-12-10，frontier 空）

**发现的结构性死局（事实）**：`is_complete()` 只判所有 plan 到终态（已完成/已放弃）；`closeout_fork` 只搬 layer-2（finding/ticket）不搬 plan；T6 撤销遗留的 `plan4` 是「未完成」，draft 原写「撤销≠完成，carrier 保留历史遗留未动」——按此 plan4 永不到终态 → `E_NOT_COMPLETE` → closeout 永远到不了 carry 门。

**裁决**：
- **Q21 = a（plan4 标「已放弃」）**：`task status 4 --set 已放弃`。「撤销≠完成」约束的是不能标「已完成」（伪造成功），未禁止「已放弃」——那是撤销的正确状态。零信息丢失、零重建。closeout 解锁。
- **Q22 = b（T12 入 carrier，1 task + 5 ticket）**：task T12 + tickets 对应 L6 的五项改动面（新 skill / 计数 / spec ID 模板 / ontology signal / ZJ-CONTEXT 词汇）；与 T1–T7 同形态，complete-check 能追踪全部工作。L7/L8 未决项留 draft（尚未收敛成可执行 ticket）。
- **Q23 = a（T8 不入 carrier）**：closeout 是「删除 carrier」的终结动作，让它成为 carrier 内 task 是自指矛盾；T8 的回归部分由各 task 的 Verification 覆盖，closeout 由人显式触发。T12 入 carrier 不改变此结论。

**L7 完整契约**：closeout 前置 = plan4 已放弃 + T12 task/5 ticket 完成 + governed marker + #352 carry（open item → sealed successor）。T8 在 carrier 外。

### E5. L8 证伪与衍生立项（2026-12-10，T12 scope 闭合）

**F5-3 原断言**：grill-with-docs 退役后 grilling × domain-modeling 组合调用无载体（整链公共病）。

**证伪事实（三条链）**：引导技能文档第 38/185/193 行 三处明确写「pair `/zj-grilling` with `/zj-domain-modeling`」「zj-triage / zj-improve-codebase-architecture 内部也跑 grilling」；`zj-debrief` Step 2 调 domain-modeling。载体一直在，只是 guide 里的路由 prose 而非 wrapper skill。**F5-3 撤回**——与「Grep 查 wrapper 没查 guide」同类坑。

**裁决**：
- **Q1 = a（L8 原问题关闭）**：「无载体」不成立，且 B1 已裁 user-invoked 不要求必然——「靠人显式调用」是设计选择非缺陷。
- **Q2 = b（衍生问题独立立项）**：**新问题 = 「grilling × domain-modeling 组合指引分散/强度不足」**（指引散在 guide 3 处 + debrief 1 处、措辞不一、prose 软指引）——**另开独立 task，不进 T12 carrier**。注意：这是 F5-3 证伪后**新定义**的问题（原 Q1=c 的描述），不是 L8 原问题的延续；两者不可混为一谈。

**T12 scope 闭合**：L1–L8 全部收敛（L1–L4 设计、L5 抽取契约、L6 落地、L7 收尾、L8 证伪关闭）。T12 的物化范围 = L6 五项改动面 + L7 carrier 契约；衍生问题在 T12 外独立跟踪。

### E6. 独立 finding（不在 T12 物化范围）

**F-ONTO-01 · Module D 两个 signal 未进 gate-rules.json**（2026-12-10 物化时发现，zj 裁决独立记录、不在 T12 处理）：
- **事实**：ontology model 校验脚本的 `SIGNAL_CODES = {CONTENT_UNCOVERED, ANCHOR_RECEIPT_DRIFT}` 两个 signal **未登记**进 gate 规则页（ontology 技能内的 gate-rules 配置）；`test_gate.py` 的「所有 signal 已登记」一致性测试只覆盖文档治理脚本那套 17 个。`DEBRIEF_NOT_EXTRACTED` 等 L1–L3 signal 都进了 gate-rules，Module D 的两个游离在外。
- **为何可能是问题**：若消费者想 gate 这两个 signal，gate-rules 无登记 → 行为未定义；若设计意图是「Module D 只输出 stdout diagnostic、永不进 gate 层」，则当前无机制表达这个意图（没有 never-gate 声明）。
- **为何不在 T12 修**：它与 `UNRESOLVED_SOURCE_ID`（过程材料引用完整性，L1–L3 轴）不同轴，是 ontology model 结构校验轴（L4）的独立问题；且 ontology 双轴设计本身合理。混入 T12 会扩大 scope。
- **待判定**：这是设计意图（diagnostic-only）还是漏登记？需单独查 SKILL.md / Module D 设计页与 gate 消费方，再决定补 gate-rules 还是显式声明 diagnostic-only。**独立拾起，不占用 T12 carrier。**

### E. 下一步

~~本轮只固化讨论，不物化 carrier / 不写 ADR / 不建 skill。~~ **【2026-12-10 物化切片已完成】**：

- **物化落地**：新建 `zj-to-plan` skill（七段内联 schema + 两份 jsonl + 消费协议）；`zj-to-spec` 加稳定 ID + 改本地草稿 `docs/specs/<slug>.md`（tracker 发布降为 Human 显式触发）；`zj-repo-init` 依赖描述弱化；`zj-guide` 登记新 skill + 路由；ontology 加 `UNRESOLVED_SOURCE_ID`（2 处登记 + scanner + specs process category + 5 测试红转绿）；索引/计数/ZJ-CONTEXT 4 词；三副本 393 文件哈希零差异、副本 294/294。
- **契约更正（物化时发现，已回写）**：①Q20 从「4 处登记」更正为 2 处（ontology 双轴，Module D 不属此 signal）——Module D 未进 gate-rules 另记 F-ONTO-01；②`UNRESOLVED_SOURCE_ID` 的硬伤（spec 在 tracker 无法机查）由 zj 裁决「spec 本地化到 docs/specs/」解掉；③debrief md 的 `source_why_what` 表格列格式已写进 zj-to-plan consumption contract，与 scanner 对齐。
- **carrier 迁移**：plan4 标「已放弃」（Q21 解锁 closeout）；新建 task T12（id 7）+ 5 ticket（12–16，对应 L6 五项改动面）并全部标完成；`is_complete: true`，8 plan 全终态。open_items 9 为历史遗留（T6 撤销 + 7 guardrail），留 #352 carry。
- **门禁**：closure 0/0、dangling 0 link/68 WARN、ontology 294/294、validate 无阻断、plugin 65 skills 通过、diff-check 干净。
- **未 push**（zj 未触发）。剩余：C5（强 P 锚点高频复利实测）、F-ONTO-01、衍生 finding（指引一致性）——均为 T12 外独立跟踪。

### F. findings 延展（2026-12-10，zj 扩大 scope 后的观察，待讨论）

> 触发：zj 指出「要解决讨论中发现的问题，客观上要扩大 scope」，要求延展四组形状 + 既有工作流。以下均为实物取证，非推测。

**F1 · zj-to-spec 的形状**：conversation → spec，发布到 tracker（打 `ready-for-agent` 标签）。**七个模板段**：Problem Statement / Solution / User Stories（长编号清单）/ Implementation Decisions / Testing Decisions / Out of Scope / Further Notes。（初稿误写「六段」，2026-12-10 核对模板实为七段。）硬约束：不写具体文件路径与代码片段（会 stale）；例外——prototype 产出若编码了决策（状态机 / reducer / schema / type shape），可内联进对应 Decision 并注明来源。前置依赖：`zj-repo-init` 提供的 tracker + triage vocabulary。**user-invoked**（`disable-model-invocation: true`）。

**F2 · zj-to-tickets 的形状**：plan / spec / conversation → tracer-bullet 垂直切片，每片声明 blocking edges，发布到 tracker。五步：Gather context（可接 spec path / issue no / URL）→ Explore（optional）→ Draft slices（每片穿过全层、独立可验证、单个 fresh context window 可容纳；wide refactor 走 expand–contract 例外）→ Quiz user（粒度 / 边 / 合并拆分，迭代到批准）→ Publish（本地 `.scratch/` 一票一文件 或 真 tracker 原生 blocking；打 `ready-for-agent`）。同样禁具体路径 / 代码片段，同样有 prototype 内联例外。**user-invoked**。

**F3 · zj-to-questionnaire 的形状**：把「你独自答不了的决策」→ 交给单一收件人填写的问卷。核心纪律 **"Grill the send, not the subject"**——只 grill 发送（给谁、要拿回什么），不 grill 主题（收件人才有知识）。三步：问收件人角色 / 专长 → 问要拿回的具体决策或事实 → 写文档（Purpose / From-To-How used / Context / How to answer / 主题分节 / Anything else），落到当前目录 `to-questionnaire-<slug>.md`。**user-invoked**。

**F4 · 既有工作流（zj 给出，逐环实物核对）**：

```
idea → skill[grill-with-docs] <--需验证--> skill[prototype] --一次会话做不完--> skill[to-spec]
     → skill[to-tickets] → 实现过程 → skill[code-review] → 实现过程 → skill[debrief]
```

| 环 | 实物核对结果 |
|---|---|
| `grill-with-docs` | **不是现役 skill**。曾是 `skills/codebase-docs/zj-grill-with-docs/`——1 行 wrapper（`/zj-grilling` 设计树追问 + `/zj-domain-modeling` 术语纪律）。2026-11-18 zj 裁决「1 删」；ADR 0012 里的 `zj-grill-with-docs` 是历史会话名（时点 2026-11-08）。三安装根 grill 目录只有 `zj-grilling`。**链首已退役**，现役等价物 = grilling + domain-modeling 两个显式调用。 |
| `prototype` | 现役。throwaway code 回答一个设计问题；两个分支（LOGIC 单 HTML 状态机推演 / UI 单路由多变体），二选一错则整个 prototype 白费。六条通则：day one 标记 throwaway、trivial to run、默认无持久化、跳 polish、surface state、完成后把验证过的决策折回真代码 + prototype 作为 primary source 存 throwaway branch 并留 context pointer 到实现 issue。无测试。 |
| `<--需验证-->` | prototype 的 question 来自 grilling 的设计树分支——**grilling 产出的待验证判定 → prototype 回答它 → 答案折回 spec 的 Implementation Decisions 或推翻原判定**。这是双向箭头的原因：答案可能否掉 grilling 结论（ADR 0012 即此形态）。 |
| `--一次会话做不完-->` | to-spec 是**规模溢出闸门**：prototype 验证完、确认工作跨多个 fresh context window 时，才需要 spec 固化 + tickets 切片。小规模实现不需要 spec/tickets。 |
| `to-spec → to-tickets` | 直接衔接：spec 是 tickets 的合法输入之一（F2 第 1 步明确接受 spec path）。 |
| `code-review` | 现役但**双轴**：Standards（仓库文档标准 + Fowler smell baseline）/ Spec（对照 origin issue/spec），两轴并行 sub-agent。前置 fixed point（commit/branch/tag/merge-base）由人给出。 |
| `debrief` | 现役，user-invoked，事后复盘（drift / concepts / actions + `extracted-to` 回执）。**这正是 T12 要重设的一环**。 |

**F5 · 对 B/C 区的影响（延展推论，待 zj 裁决）**：
1. **B1/B5 的新变量**：整条链除 `grilling` 外全是 `disable-model-invocation: true`（user-invoked）。「必然调用」在既有工作流里**从来不是设计目标**——链上每一步都靠人显式驱动。若 `zj-to-plan` 要求「必然」，它在链里的地位会与所有邻居不一致；这是 B1 选 b（高概率）的新论据。
2. **`prototype` 有可复用的「产物留痕」模式**：throwaway branch + context pointer + 答案折回 decision——可用于 C5（强 P 锚点撤回未实证）：跑一次真实高频复利场景当 prototype，结论折回 A 区，不靠空想验证。
3. ~~**F4 暴露链的结构性缺口**：`grill-with-docs` 退役后，grilling 与 domain-modeling 的**组合调用没有载体**（靠人记得两者都调）。这与 T12 的触发问题同构——不是 `zj-to-plan` 独有，是整条链的公共问题。~~ **【2026-12-10 证伪撤回】**：实物核查发现组合指引一直由 引导技能文档第 38/185/193 行 三处承载（"pair it with `/zj-domain-modeling`"），`zj-debrief` Step 2 也调 domain-modeling——「无载体」是把「没有包装 skill」错当成「没有任何指引」。F5-3 撤回；衍生问题（指引分散/强度不足）见 E5 独立立项。
4. **to-questionnaire 在链外的定位**：F3 不在这条实现链上；它是「决策所需知识在别人脑子里」的旁路。若 T12 的 Human-ratification 决策需要外部输入，它是候选工具，但当前无触发点。

## 依赖说明（blocks 边语义：A 被阻塞直到 B 完成）

- **T7 → T1**：先统一 source-map 解析实现，再用它验证并修 11 处漂移；否则修完可能因解析器变更返工。
- **T8 ← 所有纳入的 task**：收尾必须等实质工作完成。
- T2 / T3 相互独立，可并行；T4 / T5 各有一个 Human 决策闸门。（T6 已撤销，见「已撤销项」）

## Human 裁决结果（2026-12-09 zj 拍板，原「待 Human 决策」段已收敛）

> 下表逐项记录裁决。1/4/5/6/9 项为本次新裁；2/3/7/8 项沿用既有结论，保留编号维持交叉引用稳定。
> 裁决已固化，但**未执行实现、未重建 carrier**——T9 翻案须先签 ADR 0015。

| # | 项 | 裁决 | 约束 / 后续 |
|---|---|---|---|
| 1 | T4 / T5 纳入 | **两项都纳入**，形态 = 本轮立 task + 闸门，设计后续定 | 决策人 = zj，闸门时点 = 各任务开工前；本轮只物化 task 与闸门，不预设设计结论 |
| 2 | T1 11 处修复 | 沿用：只读提案 → 确认 → 执行 | 已执行完毕（`t1-source-map-proposal.md`），无变化 |
| 3 | T6 别名触发 | 已撤销关闭 | 见「已撤销项」段 |
| 4 | T7 metrics import | 沿用裁决 a（fixture 对齐、不共享代码） | 已完成（tk8），metrics 保持零跨 skill import |
| 5 | T9 方向裁决 | **删除 neat-freak，保留 debrief + ontology**（2026-12-09 重估） | 推翻 ADR 0015 的合并方案（已加 superseded-by 注）；ADR 0016 草稿待签；签字后才执行删除 |
| 6 | T10 三项重命名 | **三项全做** | 分 3 个独立 commit；ADR 旧路径只加注；skill 改名走 git mv + 重装副本 |
| 7 | T11 确认 | 沿用：已纳入且已完成 | tk9 完成，无变化 |
| 8 | 增减任务 | 无新增/删除 | 候选表维持现状 |
| 9 | signal 码随改名 | **同改为 `DEBRIEF_NOT_EXTRACTED`**，归入候选 4 切片 | breaking change：同步 `SIGNAL_CODES` 白名单、gate never-gate 登记、两处 pin 测试、escalation 拒绝名单；与候选 4 同 commit |

**执行顺序裁决**：候选 4 → T9。理由：候选 4 立名依据（与 `zj-debrief` 一一对应）只有在 debrief 仍存在时成立，故必须先改 `debriefs/` 与 doc-kind 词表，再做 T9 合并。这解除了原前置条件「T9 合并令候选 4 失去对象」的冲突——但该顺序使 T9 合并后 `debriefs/` 与 skill 名不再一一对应，作为已知代价写入 ADR 0015，不重开候选 4。

**T9 合并的连带影响（不得遗漏）**：① G3 guardrail（debrief ⊥ neat-freak）退役；② T3 已落地的 `extracted-to` 回执机制迁入 neat-freak；③ 同步 14+10 份反向引用、三副本、验收 fixture；④ capability spec C1（第 58 行）与 §Process-material Lifecycle（第 226 行）原文修订。

## 删除/重命名提示

CLI 无 `task delete` / `ticket delete`。所以：**本轮不把 T1–T8 写进 carrier**，只写 T0 和这份 draft。你改完 draft 后，我按最终版一次性建 task/finding/ticket/blocks；若建完还要删，只能重建 carrier（会丢失过程态，但 `.md` corpus 保留）。
