# Docs system skills 升级 · 候选 task list（待 Human 增删改）

> 来源：`tmp/skills-outputs/zj-show-me/` 下两份报告（全景图 + 五类诊断）。
> 状态：**已对齐并物化**（2026-12-08）。T0 已完成；T1/T2/T3/T6/T7/T11 六条无决策闸门的 task
> 已写入 carrier（含 9 observation finding + 7 guardrail finding + blocks 边）。
> T4/T5/T9/T10 带 Human 决策闸门，仍未入 carrier；T8 收尾依赖上述任务完成后才建。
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
| T6 | write-a-skill 并入 writing-for-agents | D | `create-flow.md` 收编创建流程；guide 路由改名；测试 | — | 删除薄壳后无功能丢失、路由不悬空 |
| T7 | Source map 解析收口 | D | architecture 侧单一解析实现；metrics 改 best-effort 消费者；双份 fixture 对齐 | — | 三处分叉（inline 正则 / `/` 前缀 / section 定位）消除 |
| T8 | 全量回归 + closeout | 收尾 | 五套测试 + ontology/dangling-refs/closure 门禁；governed marker；导出 summary | T1–T7（按实际纳入项） | `complete-check` 通过，corpus 可交 ontology |
| T9 | debrief / neat-freak / ontology 合并可行性裁决 | D（待裁决） | 决策记录：三者维持现状 / debrief+neat-freak 合并 / 两者并入 ontology；含边界与迁移成本 | — | ADR 或明确的"维持现状"结论；Human 签字 |
| T10 | 三项重命名：skill / 词汇表 / ADR 目录 | 重构（待裁决） | `zj-domain-modeling`→`zj-docs-domain-modeling`；`ZJ-CONTEXT.md`→`CONTEXT.md`；`docs/zj-adr/`→`docs/adr/`（含别名期与全链路同步） | T9 之后（避免与合并裁决交叉） | 新名全链路一致；ontology/check-adrs/doc-map/CI 全绿；别名期结束后旧名零引用 |
| T11 | develop-guides 指针可达性修复 | A（可达性缺陷） | ① AGENTS.md 与 CLAUDE.md 双入口都挂 `## Agent skills` 指针；② 指针加触发分支（写代码前/收尾时/改 skill 时），不只写 "See X"；③ 不重复正文，遵守 one-owner-per-rule | —（可与 T10 的 AGENTS.md 改动合并执行） | 注入 AGENTS.md 的 harness 能看到指针；指针 wording 列出触发分支；正文仍唯一在 docs/agreements/develop-guides.md |

## 候选 finding（layer-2 observation，可多归属）

| ID | 观察 | 归属 task |
| --- | --- | --- |
| F1 | 11 处 Source map 目标无法解析（实证清单见诊断报告） | T1, T7 |
| F2 | 四个 CI workflow 均不跑 skill 内 `tests/`——失败在 CI 隐形 | T1 |
| F3 | domain-modeling 持词汇 SSOT（18 处引用）却零 scripts / 零 tests | T2 |
| F4 | debrief 无 `extracted-to` receipt，抽取链路不可机查 | T3 |
| F5 | ontology 设计 §13 明写"无周期复审引擎" | T4 |
| F6 | capability spec Open decision：知识炼制工具/schema/仓库未定 | T5 |
| F7 | write-a-skill 仅 20 行骨架，三处 "Why" 单向引用 writing-for-agents | T6 |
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

## T9 判定材料（合并可行性，供裁决，不预设结论）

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

## T10 判定材料（三项重命名，供裁决）

**引用面实测**（`grep` 全仓，排除 .git/ 与 tmp/）：

| 旧名 | 文件数 | 命中数 | 难改点 |
| --- | --- | --- | --- |
| `zj-domain-modeling` | 28 | 54 | skill 目录名 + 装机三副本 + 桶 README + 顶层 README + guide 路由 + ADR 0002/0004 正文 |
| `ZJ-CONTEXT.md` | 79 | 185 | 根级文件名；`ZJ-CONTEXT-MAP.md` 另有 14/18；写进 AGENTS.md、capability spec、本体 model.json 的规则 statement、6+ skill 的 SKILL.md/references/scripts |
| `docs/zj-adr/` | 37 | 84 | `zj-adr/` 泛引用 46/160；本体 schema/ONTOLOGY/model.json 14 条 ADR path；check-adrs.py；doc-map 14 条索引；历史 ADR 正文引用 |
| 机器硬编码文件 | — | 18 | ontology.extract/schema/model、check-adrs、check-private-naming、2 个 validator、根 tests 4 份、skill 运行时 12 份 |

**治理约束（不是单纯文本替换）**：
- capability spec：`ZJ-CONTEXT.md` 与 `ZJ-CONTEXT-MAP.md` 明确"继续留在仓库根目录"，改名不违反位置约束，但改了 spec 里点名的文件名。
- AGENTS.md：新领域词 merge 前写入 `ZJ-CONTEXT.md` 是硬约定，改名须同步改约定。
- ADR 是历史权威，正文里的旧路径引用属于史据——按既有惯例**保留旧名加注**（参考 metrics 改名时"3 个 roadmap 引用保留旧名加注"），不做全文替换。
- skill 改名触发 1-3-3-1 A-only checklist：递归注册 / safe git / 桶计数 / ZJ-CONTEXT 词汇同步；还要同步三处装机副本（按"删-重装"规则）。

**收益与代价**：
- 收益：`zj-docs-domain-modeling` 与 codebase-docs 桶命名一致（桶内其他都是 `zj-docs-*`）；`CONTEXT.md` 去掉 ZJ- 前缀更中性；`docs/adr/` 去掉项目前缀更符合通用约定。
- 代价：约 200+ 处引用、18 个机器文件、3 处装机副本、AGENTS/spec/本体三处权威、doc-map 14 条绑定、ADR 历史加注。**三项一起做比分开做省一次全仓 sweep，但回滚面也更大**。

**建议做法（若裁决执行）**：
1. 分三个独立 commit，每改名一个 + 全链路同步 + 门禁全绿后再下一个，避免一个大 diff 无法定位回归。
2. skill 改名走 `git mv` 保历史；先改仓库、再重装副本（不手改副本）。
3. ADR 正文旧路径只加注，不替换（史据纪律）。
4. 别名期：旧 skill 名留 `ALIAS.md` 或 guide 路由Redirect 一个周期，再删除——但 ADR 0004 已有"runtime alias 例外退役"先例，别名期须有时限。
5. 前置：T9 若决定把 debrief/neat-freak 并入 ontology，`zj-domain-modeling` 的改名范围会随之变化，故 T10 排在 T9 之后。

## T11 判定材料（指针可达性）

**两层缺陷**：

| 层 | 现状 | 后果 |
| --- | --- | --- |
| 落位 | 指针写在 `CLAUDE.md`；本 harness 注入 `AGENTS.md`，后者只有 `docs-map` 一行 | AI 启动时根本看不到手册存在 |
| 措辞 | `See \`docs/agreements/develop-guides.md\`` 只说"是什么"，无触发分支 | 即使看到，也不会在写代码/收尾/改 skill 时自行判断该读 |

**根因**：`zj-repo-init` 写入优先级（CLAUDE.md 优先）与 harness 注入优先级（AGENTS.md）错配。两者并存时只写前者。capability spec 说 "AGENTS.md or CLAUDE.md remains the immediate Agent rule surface"——按此两者都该挂指针。

**约束**：只加指针，不复制正文——one-owner-per-rule，手册正文仍唯一在 `docs/agreements/develop-guides.md`。措辞按 `zj-writing-for-agents` 的 context pointer 原则：front-load leading word、一个触发一个 branch、砍掉正文已有的身份描述。

**与 T10 的关系**：T10 会改 AGENTS.md 的领域词约定（`ZJ-CONTEXT.md`→`CONTEXT.md`）。若 T10 执行，T11 的 AGENTS.md 改动应与之一并提交，避免同一文件两次全仓 sweep。

## 依赖说明（blocks 边语义：A 被阻塞直到 B 完成）

- **T7 → T1**：先统一 source-map 解析实现，再用它验证并修 11 处漂移；否则修完可能因解析器变更返工。
- **T8 ← 所有纳入的 task**：收尾必须等实质工作完成。
- T2 / T3 / T6 相互独立，可并行；T4 / T5 各有一个 Human 决策闸门。

## 待 Human 决策（请逐项勾选）

1. **T4 / T5 是否纳入本轮？** 两项都是"新建"，诊断报告明确标注需先决策。若纳入，需指定决策人/时点；若不纳入，本轮只做 A + D + 收尾。
2. **T1 的 11 处修复走"只读提案 → 你确认 → 执行"还是本轮只出提案？** 能力 spec 要求迁移两阶段，默认只出提案。
3. **T6 删除 `zj-write-a-skill` 后是否需要保留别名触发？** 涉及 guide 路由与装机副本同步。
4. **T7 的解析收口是否接受"metrics 调用 architecture 实现"（引入跨 skill import）？** 现状 metrics 是组内唯一零跨 skill import 的技能；若不接受，退化为 fixture 对齐 + 文档声明，不共享代码。
5. **T9 裁决**（新增）：维持现状 / debrief+neat-freak 合并 / 两者并入 ontology？后两项需推翻 capability spec C1 与正交裁决并写 ADR。
6. **T10 裁决**（新增）：三项重命名是否一起做？建议分 3 个独立 commit、ADR 旧路径只加注、skill 改名走 git mv + 重装副本。若只做其中一项，请指明。
7. **T11 确认**（新增）：已按你的指令加入。执行时若 T10 也做，AGENTS.md 改动合并为一个 commit。
8. **增减任务**：直接改上表，或告诉我加/删哪几个。

## 删除/重命名提示

CLI 无 `task delete` / `ticket delete`。所以：**本轮不把 T1–T8 写进 carrier**，只写 T0 和这份 draft。你改完 draft 后，我按最终版一次性建 task/finding/ticket/blocks；若建完还要删，只能重建 carrier（会丢失过程态，但 `.md` corpus 保留）。
