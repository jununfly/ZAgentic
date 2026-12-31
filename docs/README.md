---
doc-kind: doc-map
---

# ZAgentic documentation map

> **本仓库文档化系统以【统一本体 + 知识图谱】驱动**（见 [`ontology/ONTOLOGY.md`](ontology/ONTOLOGY.md)）。
> 概念主干（实体/属性/关联/规则，含 Module G 治理层 + Module P 产品域层）在
> [`ontology/ONTOLOGY.md`](ontology/ONTOLOGY.md)；机器可读本体在
> [`ontology/ontology.schema.json`](ontology/ontology.schema.json)；知识图谱与约束校验在
> [`ontology/validate.py`](ontology/validate.py)（一次覆盖 Module G 的 `MAP_*` 与 Module P 全部规则）。
> 本文档地图是**按实体类型组织的导航层**，不重述各页内容。

本地图区分长生命周期权威、过程材料与证据面；导航顺序不确立全局真值优先。每个 `authority-id`
用独立条目绑定到恰好一页（治理契约 `rule.G1-docmap-binding`）。

## Start here

| 问题 | 入口 | 边界 |
| --- | --- | --- |
| 文档化系统的概念主干是什么？ | [`docs/ontology/`](ontology/ONTOLOGY.md) | 实体/属性/关联/规则 + 推理校验 + 保鲜工作流 |
| ZAgentic 用什么词汇？ | [ZJ-CONTEXT.md](../ZJ-CONTEXT.md) | 根级外部文档入口；术语表拥有词汇 |
| 该用哪个技能/流程？ | [根 README](../README.md) 与 [`zj-guide`](../skills/engineering/zj-guide/SKILL.md) | 公共技能目录与路由，非架构权威 |
| Agent 在本仓库须怎么工作？ | [AGENTS.md](../AGENTS.md) | 即时仓库规则；协议按需惰性创建 |
| 如何策展可迁移的本地资料库？ | [`zj-knowledge-bundle`](../skills/productivity/zj-knowledge-bundle/SKILL.md) | 外部 git 目录树 SoT；OPM 一份图统一结构与行为 |

## 文档实体清单（按本体类型）

下面每一类对应本体中的一种 `DocPage` 子类型（`ArchitectureView` / `Design` / `ADR` /
`Agreement` / `CapabilitySpec` / `Contract` / `DocMap`）。地图把每个 `authority-id` 绑到一页。

### ArchitectureView（架构手册主视图，authority: primary）
- [architecture/README.md](architecture/README.md) — 当前架构是什么、哪页答哪问？; role: primary; authority-id: `architecture.map.zagentic`
- [architecture/ta-zagentic-overview.md](architecture/ta-zagentic-overview.md) — ZAgentic 是什么/不是什么？; role: primary; authority-id: `architecture.overview.zagentic`
- [architecture/ta-zagentic-layers.md](architecture/ta-zagentic-layers.md) — 层间允许/禁止哪些依赖？; role: primary; authority-id: `architecture.layers.zagentic`
- [architecture/ta-zagentic-pipelines.md](architecture/ta-zagentic-pipelines.md) — 安装/校验/治理流程端到端？; role: primary; authority-id: `architecture.flow.install-and-docs-governance`
- [architecture/ta-skill-bucket-boundary.md](architecture/ta-skill-bucket-boundary.md) — 单一共享桶纪律是什么？; role: primary; authority-id: `architecture.cross-cutting.bucket-discipline`
- [architecture/ta-skill-bucket-engineering.md](architecture/ta-skill-bucket-engineering.md) — engineering 桶拥有什么？; role: primary; authority-id: `architecture.subsystem.bucket.engineering`
- [architecture/ta-skill-bucket-codebase-docs.md](architecture/ta-skill-bucket-codebase-docs.md) — codebase-docs 桶拥有什么？; role: primary; authority-id: `architecture.subsystem.bucket.codebase-docs`
- [architecture/ta-skill-bucket-productivity.md](architecture/ta-skill-bucket-productivity.md) — productivity 桶拥有什么？; role: primary; authority-id: `architecture.subsystem.bucket.productivity`
- [architecture/ta-skill-bucket-misc.md](architecture/ta-skill-bucket-misc.md) — misc 桶拥有什么？; role: primary; authority-id: `architecture.subsystem.bucket.misc`
- [architecture/ta-skill-bucket-research.md](architecture/ta-skill-bucket-research.md) — research 桶拥有什么？; role: primary; authority-id: `architecture.subsystem.bucket.research`
- [architecture/ta-skill-bucket-ui.md](architecture/ta-skill-bucket-ui.md) — ui 桶拥有什么？（2026-10-23 新增，见 ADR 0006）; role: primary; authority-id: `architecture.subsystem.bucket.ui`
- [architecture/ta-zagentic-personal-tree.md](architecture/ta-zagentic-personal-tree.md) — personal 树拥有什么？; role: primary; authority-id: `architecture.subsystem.personal-tree`

> **保鲜提示**：架构视图的桶清单由 `ontology/validate.py` 自动核对活树 `skills/`；桶计数以 `ta-zagentic-overview.md` 为唯一真相源，其余页面只链接、不复述。

### Design（设计权威，authority: primary）
- [designs/zj-cross-stage-skills.md](designs/zj-cross-stage-skills.md) — 跨阶段检查点模型; authority-id: `design.cross-stage-checkpoints`
- [designs/zj-skill-frontmatter-schema.md](designs/zj-skill-frontmatter-schema.md) — 技能 frontmatter schema; authority-id: `design.skill-frontmatter-schema`
- [designs/zj-discuss/product.md](designs/zj-discuss/product.md) — zj-discuss 产品模型; authority-id: `design.zj-discuss-product`
- [designs/zj-discuss/architecture.md](designs/zj-discuss/architecture.md) — zj-discuss 架构; authority-id: `design.zj-discuss-architecture`
- [designs/zj-discuss/design.md](designs/zj-discuss/design.md) — zj-discuss 设计; authority-id: `design.zj-discuss-spec`
- [designs/zj-composer-plan-product-form.md](designs/zj-composer-plan-product-form.md) — composer plan/product form; authority-id: `design.composer-plan-product-form`
- [designs/zj-skill-runtime-closure.md](designs/zj-skill-runtime-closure.md) — skill 运行期闭包自包含（源仓 docs 不得运行时依赖、SSOT 不迁单 skill）; authority-id: `design.skill-runtime-closure`
- [designs/zj-docs-convention-distillation-playbook.md](designs/zj-docs-convention-distillation-playbook.md) — 跨仓文档规范蒸馏 playbook（不建 skill 的判决 + 五段法）; authority-id: `design.docs-convention-distillation`
- [designs/zj-docs-ontology-skill-design.md](designs/zj-docs-ontology-skill-design.md) — zj-docs-ontology skill 设计文档（四层：健康检查→治理→生成知识图谱→遵照 Ontology 设计；既是分层架构也是「做下文档治理」的闭环流程，与实现对齐）; authority-id: `design.docs-ontology-skill`
- [designs/zj-dp-driven-skill-design.md](designs/zj-dp-driven-skill-design.md) — zj-dp-driven 基准设计页（把复杂任务当作动态规划在部分可观测状态图上的一次运行：两层嵌套状态图 / 编排调度循环 / memoization 双路径 / 状态单一源 / 两段式收摊 / 验证方向种子）; authority-id: `design.dp-driven-skill`
- [designs/zj-docs-architecture-skill-design.md](designs/zj-docs-architecture-skill-design.md) — zj-docs-architecture skill 设计文档（页面级权威绑定与 doc-map 契约的检查器）; authority-id: `design.docs-architecture-skill`
- [designs/zj-docs-metrics-skill-design.md](designs/zj-docs-metrics-skill-design.md) — zj-docs-metrics skill 设计文档（文档健康度度量与审计阈值）; authority-id: `design.docs-metrics-skill`
- [designs/zj-knowledge-bundle/design.md](designs/zj-knowledge-bundle/design.md) — zj-knowledge-bundle skill 设计（已收敛：OPM 节点在条目 + 边/视图在单一 graph.opm.yaml / 外部 git 仓库目录树 SoT / sqlite 仅可选缓存 / 七刀、无 export / productivity 桶）; authority-id: `design.knowledge-bundle-skill`
- [designs/zj-knowledge-bundle/evaluation.md](designs/zj-knowledge-bundle/evaluation.md) — zj-knowledge-bundle 长期功能评测（reference，supporting）; authority-id: `eval.knowledge-bundle-skill`
- [designs/zj-knowledge-bundle/feedback.md](designs/zj-knowledge-bundle/feedback.md) — zj-knowledge-bundle 体验反馈与持续改进（reference，supporting）; authority-id: `feedback.knowledge-bundle-skill`
- [designs/zj-knowledge-bundle/the-life-of-a-webpage.md](designs/zj-knowledge-bundle/the-life-of-a-webpage.md) — 一个网页在知识库里的一生（reference，supporting）; authority-id: `lifecycle.webpage-to-bundle`
- [designs/zj-strategic-discuss-skill-design.md](designs/zj-strategic-discuss-skill-design.md) — zj-strategic-discuss skill 设计（壳-骨-状态三层 / 产物即状态机 / 算胜可机检置换 / resume 现场投影 + Human 指认 checkpoint / 不重造执行链）; authority-id: `design.zj-strategic-discuss-skill`
- [designs/engineering-best-practice/zj-repo-init-skill-design.md](designs/engineering-best-practice/zj-repo-init-skill-design.md) — zj-repo-init skill 设计文档（prompt-driven 协作入口配置：三 surfaces / 目标仓库协议 seam / 三 tracker adapter / doc-map 硬前置）; authority-id: `design.repo-init-skill`
- [designs/engineering-best-practice/human-coding-with-ai-best-practices.md](designs/engineering-best-practice/human-coding-with-ai-best-practices.md) — Human coding with AI 第一性原理共识（六条原理 / 工作单元七段概念模型 / 量化与定性度量 / 示例；self-verifying-step 判据 + 生命周期分层 + CI 闸门防假绿实例；是递归循环的改进对象）; authority-id: `design.human-coding-with-ai-best-practices`
- [designs/engineering-best-practice/human-coding-with-ai-best-practices-screening-criteria.md](designs/engineering-best-practice/human-coding-with-ai-best-practices-screening-criteria.md) — 蒸馏候选项目筛选标准（六维度 + A/B/C/D 分级 + f(x,y) 复合判定器 + 三递归改进循环 + D3 强证据门槛/外链权威页证据边界 + 生成环境/流程诊断取证 + 与 capability-fit 边界声明 + 蒸馏处理口径（维度判弱只记录）/ D5 反例判据）; authority-id: `design.human-coding-with-ai-screening-criteria`

### Reference（共享规则单一权威，authority: primary）
- [skill-conventions/skill-conventions.json](skill-conventions/skill-conventions.json) — 命名语法核心与 doc-kind/authority 值域由谁单一拥有？; authority-id: `reference.skill-conventions`

> 该权威为机器优先 JSON，fresh-authored，非从 ontology schema 派生；schema 与消费技能按指针引用，不重述。绑定依据见 `zj-adr/0007-unified-ontology-module-g-and-p.md` 的 2026-11-18 Amendment。

### Contract（ui-agent-skills 子系统机器可读契约/清单/账本等）
机器可读契约：`skills/ui/zj-ui-core/contracts/`（随 skill 安装，closure 合规）。
决策收敛（毕业裁定 CONDITIONAL_ADOPTION）：ADR 0008 — `zj-adr/0008-ui-agent-skills-graduation-verdict.md`。
子契约（含 `adapter-boundary-v1`、`canonical-schema`、`resolver-contract`、`hard-gates`、`verification-receipt`、`fixture-manifest`、`skill-capability-manifest` 等）详见 `skills/ui/zj-ui-core/contracts/`；完整实例见知识图谱。

### ADR（已接受的不易逆转决策，authority: historical — 史据非冻结快照：数量/路径/状态陈述截至各页时点说明，现行规则以架构与契约为准）
ADR 是历史权威，**不取代**现行架构或规则，也不拥有 `authority-id`。
- [0001](zj-adr/0001-explicit-setup-pointer-only-for-hard-dependencies.md) — 哪些技能必须要求 `/zj-repo-init` 配置？
- [0002](zj-adr/0002-stage-skill-pair-key-decisions.md) — 一次跨仓 skill-pair 如何处理/命名/归档？
- [0003](zj-adr/0003-khazix-wave-absorb-key-decisions.md) — 整波吸收第三方技能的规则？
- [0004](zj-adr/0004-research-report-improvement-scope.md) — research-skills 重架构的范围？
- [0005](zj-adr/0005-composer-authority-and-plan-contract.md) — Composer 的权威与 Plan 契约？
- [0006](zj-adr/0006-ui-public-bucket-addition.md) — 新增 `ui` 公共桶（6+1 模型）？
- [0007](zj-adr/0007-unified-ontology-module-g-and-p.md) — zj-docs-ontology 扩展为统一本体（Module G + Module P，部署二分）？
- [0008](zj-adr/0008-ui-agent-skills-graduation-verdict.md) — ui-agent-skills 毕业裁定（CONDITIONAL_ADOPTION）与治理页退役？
- [0009](zj-adr/0009-ui-agent-skills-discussion-retirement.md) — 退役 `discussions/ui-agent-skills-complete-solution/` 讨论记录，将其风险矩阵与毕业闸门沉淀为 `zj-ui-core` 契约（guarantee-boundary / graduation-gates），使 skill 与 discussions/ 解耦（supersede 0008 Decision 3）
- [0010](zj-adr/0010-local-file-persistence-convention.md) — 会本地落盘的技能统一用相对路径 + 隔离目录（升华 #169）？
- [0011](zj-adr/0011-docs-governance-quality-contract-and-rejected-defaults.md) — 文档质量契约落在治理层而非运行时、被拒默认值显式记录？
- [0012](zj-adr/0012-scene-anchored-cross-project-alignment.md) — 跨项目对齐单位为何从节点语义等价改为固定场景集（场景锚定）？
- [0013](zj-adr/0013-two-references-not-one-baseline.md) — 治理基线为何取「canonical preset + HEAD 快照」两个参照系而非单一 baseline（issue #264）？
- [0014](zj-adr/0014-open-item-carry-fork-on-closeout.md) — open finding/ticket 为何用 fork-on-closeout 跨 run 接续而非跨 run 台账文档（issue #352）？
- [0015](zj-adr/0015-debrief-neat-freak-merge.md) — debrief 为何并入 neat-freak、C1 正交裁决为何被推翻（accepted，已被 0016 supersede）？
- [0016](zj-adr/0016-retire-neat-freak.md) — 为何删除 neat-freak、整理意图为何由 ontology 单一承接（accepted，supersede 0015）？
- [0017](zj-adr/0017-suan-sheng-calibration-mechanism-ratification-separation.md) — 算胜校准回路为何机制算 readiness、Human 批准 Target、借鉴 §9.1 形状但 clean-room 不耦合（accepted）？
- [0018](zj-adr/0018-doc-placement-three-zones-burn-zone.md) — 文档落点为何扩为三区、燃烧区为何必须预设空必烧回空（accepted，supersede 0010 Decision 2/4 的 plans 专项句）？

### Agreement（方法论 SSOT，authority: primary）
- [agreements/strategic-discussion-method.md](agreements/strategic-discussion-method.md) — 战略讨论方法 SoT（人读语义权威；机读判据在 zj-strategic-discuss skill 内 method-sot.json）; authority-id: `agreement.strategic-discussion-method`
- [agreements/develop-guides-baseline-entry.md](agreements/develop-guides-baseline-entry.md) — Baseline 预置唯一入口：zj-repo-init（不得另起独立预置脚本）; authority-id: `agreement.develop-guides-baseline-entry`
- [agreements/open-source-capability-fit-decision-model.md](agreements/open-source-capability-fit-decision-model.md) — 开源能力契合决策模型; authority-id: `agreement.open-source-capability-fit-decision-model`
- [agreements/product-project-graphical-cross-comparison-model.md](agreements/product-project-graphical-cross-comparison-model.md) — 产品项目图式横比模型（以固定场景集对齐多项目结构差异）; authority-id: `agreement.product-project-graphical-cross-comparison-model`
- [agreements/agent-workflow/issue-tracker.md](agreements/agent-workflow/issue-tracker.md) — 本仓 issue tracker 的具体命令与约定？; authority-id: `agreement.agent-workflow.issue-tracker`
- [agreements/agent-workflow/triage-labels.md](agreements/agent-workflow/triage-labels.md) — 五个 canonical triage role 映射到哪些实际 label？; authority-id: `agreement.agent-workflow.triage-labels`
- [agreements/agent-workflow/domain-docs.md](agreements/agent-workflow/domain-docs.md) — skill 如何进入文档系统、先读哪个 map？; authority-id: `agreement.agent-workflow.domain-docs`
- [agreements/develop-guides.md](agreements/develop-guides.md) — 常驻手册的入口与不可推断事实是什么？; authority-id: `agreement.develop-guides`
- [agreements/develop-guides/entry-agent-conventions.md](agreements/develop-guides/entry-agent-conventions.md) — Agent 必须遵守的工程约束与 issue 协议？; authority-id: `agreement.develop-guides.agent-conventions`
- [agreements/develop-guides/entry-human-agent-collaboration.md](agreements/develop-guides/entry-human-agent-collaboration.md) — Human 与 Agent 如何分工、交接、验收？; authority-id: `agreement.develop-guides.human-agent-collaboration`
- [agreements/develop-guides/entry-human-roles.md](agreements/develop-guides/entry-human-roles.md) — Human 以什么 Role 参与、follow 什么 PlayBook？; authority-id: `agreement.develop-guides.human-roles`

### CapabilitySpec（产品/能力边界，authority: supporting）
- [prds/codebase-docs-capability.md](prds/codebase-docs-capability.md) — 单代码库文档治理技能的能力边界；当前技能行为仍为准

## 过程材料（ProcessMaterial）
| 问题 | 位置 | 生命周期 |
| --- | --- | --- |
| 已完成会话揭示了什么？ | `docs/debriefs/`（由 `zj-debrief` 惰性创建） | 待持久抽取、权威审计、显式确认删除 |
| 哪些跨仓工单已就绪？ | `.scratch/knowledge-compounding-slice1/`（已退役，见 `6c5781b`） | 该 roadmap 关闭前为本地执行源 |
| 活跃执行计划的生命周期？ | 按 ADR 0010（经 ADR 0018 修订为三区），`docs/plans/` 下页面为临时过程材料，持久文档不引用；由治理 pass 逐项审阅 | 关联 issue 全部关闭并完成抽取后才进入退役 |
| 一次性执行脚手架何处去？ | `docs/burn/`（燃烧区，惰性创建；缺失即合规） | 先抽出持久价值（fork/promote），随后整区销毁（ADR 0018） |

## 证据面（EvidenceSurface）
`skills-outputs/` 是 skill 运行产出的临时证据缓存，按 ADR 0010 永不入库（gitignored）；现行输出落在 gitignored 的 `tmp/skills-outputs/`。

`docs/evidences/` 则是**已入库的客观证据综述**（如 `docs/evidences/human-coding-with-ai-best-practices-evidence.md`）：提炼外部学术/权威来源、带证据分级与出处，供共识/设计文档引用；它不是权威页、不设 `authority-id`、不进 Design 索引——`doc-kind: reference`。与临时缓存的分界是前者持久入 git、后者 gitignored。

三个不可变 golden 夹具归各自 skill 所有：`controlled-quality-v1` → `skills/research/zj-research/tests/golden/`、`code-research-quality-v1` → `skills/research/zj-code-research/tests/golden/`、`multi-device-agent-context` → `skills/research/zj-tech-research-report/tests/golden/`。它们由 `research-compiler-contract.yml` 与契约测试钉死，须永不静默删除。ui-agent-skills 证据包的结论已纳入 ADR 0008。

## 惰性目录（Lazy categories）
仅在仓库有对应有界问题的文档时才创建：当前空目录为 `methods/`、`testing/`、`benchmarks/`、`references/`。创建时须在此声明生命周期、有界问题与权威边界。新架构页遵循 `zj-docs-architecture` 视图契约。

## 关联速查（推理用）
- `Skill —belongsTo→ SkillBucket —installedTo→ Platform`
- `ArchitectureView —routesTo→ Design/ADR/CapabilitySpec`（只路由不重述）
- `Design —references→ ADR`（ADR 为史据，非现行权威）
- `Contract —validatedBy→ Validator`；`Pipeline —uses→ Validator`；`CapabilitySpec —constrains→ Pipeline`
- `DocMap —docMapBinds(authority-id)→ DocPage`（每 id 恰绑一页，否则 `MAP_AUTHORITY_CONFLICT`）

完整关联与实例由 [`ontology/extract.py`](ontology/extract.py) 从活树生成，由 [`ontology/validate.py`](ontology/validate.py) 校验（一次覆盖 Module G + Module P）。

## 审计例外（doc-slop）

页面健康度审计的命中是提议项，不是待删清单。以下三类命中经 2026-11-08 治理 pass
裁定为合法例外，内容不得静默改写；回归守卫见 `tests/test_docs_residual_slop.py`。
`doc-slop-checklist` 仍是审计清单，不因本登记变成运行时门禁。

| 命中类别 | 对象 | 理由 |
| --- | --- | --- |
| spec-speak | agreement 的规范性模态句（`docs/agreements/` 内的「不得 / 必须 / 一律」） | 规范性契约：模态词承载权责与后果，降级为建议语气会改变 primary SSOT 语义 |
| status-annotation | ADR 历史台账（`docs/zj-adr/` 内的 ✅ 迁移记录） | 史据：记录当时落地项，是 ADR 的证据价值，不是实现进度标注 |
| status-annotation | PRD 验收清单（`docs/prds/` 内的 `- [ ]`） | 验收标准：未勾选项是可复核的接受条件，不是待办进度 |
| duplicate-heading | `codebase documentation`：`ZJ-CONTEXT.md` × `skills/engineering/zj-guide/SKILL.md` | 两页 bounded question 不同：前者是词汇定义 SSOT（Codebase docs / Document map / Long-lived document），后者是技能路由表（"该用哪个技能"），不定义词。工具是 coarse filter，remedy 是选 home 而非删页，此处两页皆需保留 |
| duplicate-heading | `ui delivery`：`ZJ-CONTEXT.md` × `skills/engineering/zj-guide/SKILL.md` | 同上：前者定义词汇（UI delivery chain / Experience Version），后者只路由。合法例外，不删页、不改语义 |
