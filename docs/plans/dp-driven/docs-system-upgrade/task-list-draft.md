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
> （归入候选 4 切片，**已执行落地**）。T12 登记 debrief 重设（独立于 T9）。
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

**下一步**：zj 显式发起 T12 的完整讨论切片后，走 grilling 收敛设计决策，再决定是否
物化进 carrier 与是否写 ADR。本轮仅登记，不展开。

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
