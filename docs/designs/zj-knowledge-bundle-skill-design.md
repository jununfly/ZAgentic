---
doc-kind: design
authority: primary
authority-id: design.knowledge-bundle-skill
model-elements: [entity.design]
---

# zj-knowledge-bundle skill 设计文档（OPM + OKF 驱动的本地资料库策展层）

> **状态：设计已收敛 / 未实现。** 本文固化 2026-12-11 对 Open Knowledge Format、Knowledge Catalog、
> 本地资料库落点的讨论，以及同日追加的 OPM 语义层、sqlite 索引层与深度追问结论，作为后续实现的
> SoT。§7.1 列出全部已裁决项；**§7.2 无剩余开放问题**。本文不描述任何已落地的代码，因此不含
> commit、文件行号或 SHA 断言。

## 1. Know Why：为什么不是"另一个资料库 skill"

### 1.1 第一性原理

资料库 skill 的价值不在"把文件放进去"，而在**让知识可复用、可追责、可迁移、可统一表达**。
拆成四条约束：

1. **可迁移**：Skill 是安装态单元，只携带自身目录；任何运行时依赖外部目录或客户端能力的方案
   都违反本仓 `docs/designs/zj-skill-runtime-closure.md` 的闭包原则。
2. **可追责**：一个结论必须能回答"从哪来、谁确认、什么时候过期"，否则 agent 维护的语料会随着
   重写次数增加而不可信。
3. **可复用**：知识必须能脱离产生它的会话与客户端被再次读取；绑定单一客户端的存储不满足此条。
4. **语义统一**：结构与行为不能用两套互不相认的模型——否则"系统由什么组成"和"系统做什么"
   之间的连接只能靠人脑补全。OPM 正是为消掉这道缝而存在。

**关键修正（zj 2026-12-11 拍板）**：WorkBuddy 资料库只能在 WorkBuddy 内使用，**不在本 skill 范围**。
bundle 指向 **Human 指定的外部本地 git 目录**，不是 ZAgentic 仓内路径；ZAgentic 的 `tmp/` 只作
scratch，永不作为 SoT。目录树是唯一 SoT，sqlite 是可重建派生索引，git 版本化发生在那个外部仓库。

### 1.2 四个事实源

| 源 | 定位 | 对本设计的意义 |
|---|---|---|
| **OPM（Object-Process Methodology，ISO/PAS 19450:2015 / ISO 19450:2024）** | Dov Dori 提出的概念建模方法；极简本体 = 有状态对象 + 改变对象的过程；图形 OPD 与文本 OPL **语义等价双模态**；OPD 层级可放大/下钻 | **语义层**：用一个模型统一表达系统结构与行为；过程连接表达消耗/产生/状态变化，结构连接表达聚合-参与、泛化-特化 |
| `GoogleCloudPlatform/open-knowledge-format` | **已 deprecated**，迁至 `open-knowledge-format/open-knowledge-format`，现行 spec **v0.3** | **表示层**：字段契约（来源/信任/新鲜度/索引/链接图），不是可照搬的旧仓 |
| `GoogleCloudPlatform/knowledge-catalog` | 云平台工具集（原 Dataplex），活跃维护 | **流程参照**：Metadata-as-Code 双向同步状态基线、`kcagent enrich` 的可插拔资料源；平台 API 不进本 skill |
| WorkBuddy 内置资料库能力 | 空间/节点树/语义检索/剪藏/发布入库 | **不在本 skill 范围**：只能在 WorkBuddy 内使用，不导入、不导出、不作为运行时依赖 |

**结论**：**OPM 给语义，OKF 给表示，Knowledge Catalog 给流程，外部 git 仓库 + sqlite 派生索引给落点。**
四者不能混成一层。

### 1.3 术语对齐（OPM）

zj 的表述是「对象 - 过程 - 状态：用一个模型，统一表达系统结构与行为」。对应 ISO 19450 的
标准本体是「**有状态对象**（stateful objects）+ **转换它们的过程**（processes that transform
them）」：状态是对象的属性，而非与对象、过程并列的一等实体。

**本设计处理**：保留 zj 的三元组表述作为面向人的说法；落到 sqlite 表结构时，state 通过
`state_of` 外键指向 `kind=object` 的 `thing` 行，由 `procedural_link` 的 `from_state`/`to_state`
记录过程对对象状态的改变。这是**对齐而非推翻**——若后续确认要把状态提升为一等实体，改 §5.2
的表结构并在 §7.1 增补裁决，不静默漂移。

## 2. Do What：定位与硬边界

### 2.1 一句话定义

**zj-knowledge-bundle 是一个平台无关的知识策展层：用 OPM 的完整 OPD 层级与 OPL 双模态统一表达
资料的结构与行为，用 OKF 承载可移植的表示契约，把原始资料编译到 Human 指定的外部本地 git 目录
（目录树 SoT + sqlite 派生索引，含 OPM 表与 FTS5 全文索引），提供校验与重建；不含导出，不依赖
任何客户端存储与权限能力。**

### 2.2 分层图（zj 原始骨架，去掉我曾擅自加入的 export 箭头）

```
原始资料（网页 / 文档 / 表格）
        │
        ▼
[zj-knowledge-bundle]
   ├─ OPM + OKF
   ├─ 对象 - 过程 - 状态：用一个模型，统一表达系统结构与行为
   ├─ 策展与校验：来源 / 信任 / 新鲜度 / 索引 / 链接图
   └─ 本地落盘：相对路径 / 隔离区
        │
        ▼
本地资料库：sqlite（资料库版本号 + OPM 表 + FTS5）+ 目录树 + git 版本化
```

> **图注**：git 版本化发生在 Human 指定的**外部本地仓库**，不是 ZAgentic 仓；sqlite 是派生索引，
> 不入 git；没有 export 节点。两者共同保证「可迁移、可 diff」。

### 2.3 四个动作（每刀独立可测）

| 动作 | 输入 | 输出 | 不做什么 |
|---|---|---|---|
| `curate` | 给定的网页/文档/表格 | OKF 条目 + OPM 三元组 + OPD 层级 + OPL 文本，落外部仓库目录树 | 不上传、不建空间、不导出 |
| `verify` | 条目 + 人或机器的确认事件 | `generated` / `verified` 事件，重算 trust tier | 不把 tier 写死成 frontmatter 字段或表列 |
| `audit` | bundle 根（目录树为唯一权威输入）+ sqlite | 校验报告：`checked > 0`，ERROR 非零退出；含 OPM 引用完整性、OPD/OPL/表一致性、sqlite/树语义等价、外部目录的 git 状态 | 不自动修复、不静默跳过 |
| `rebuild_index` | bundle 根 | 从目录树重建 sqlite（OPM 表 + FTS5 虚表）+ 更新 `library_meta` | 不做 curate/verify 的语义修改，不覆盖目录树 |

### 2.4 反目标（写进 SKILL.md）

- 不含 export 刀，不接 WorkBuddy 资料库、不写任何客户端 adapter。
- 不把 ZAgentic 仓内 `tmp/` 当 SoT：它只作 scratch。
- 不做 OPM 可视化 UI：OPD 层级与 OPL 文本以文件和表表达，渲染交给外部工具。
- 不把 OPM 退化成标签字典：必须同时保留结构连接、过程连接、OPD 层级与 OPL 双模态，否则
  "统一表达结构与行为"落空。
- 不把证据堆进成品正文：正文只给读者内容，来源与决策链留在 bundle 的证据区。
- 不把"未知类型/断链/缺索引/缺 OPM 声明"当 fatal。此处「缺 OPM 声明」专指**缺 `x-zj-opm` 扩展键**；
  `type` 仍是 OKF 自由字段，三选一不是强制。

### 2.5 OPM + OKF 的分层契约

OKF 负责**每个条目怎么表示**，OPM 负责**条目之间如何构成结构与行为**。

| OPM 概念 | 承载位置 | 约束 |
|---|---|---|
| Object / Process / State | OKF 条目 + 扩展键 `x-zj-opm`（`kind` / `id` / `state_of` / `opd_id`） | `type` 是 OKF 自由字段，**不强制三选一**；OPM 声明 = 存在 `x-zj-opm` 且 `kind` ∈ {object, process, state}。本 skill 的 consumer 必须忽略未知扩展键而不拒绝；不要求外部 OKF 工具理解 |
| 结构连接（聚合-参与 / 泛化-特化） | sqlite 结构连接表 + 正文 OPL 句子 | 表达不随时间变化的关系 |
| 过程连接（消耗 / 结果 / 影响 / 使能 / 控制） | sqlite 过程连接表 + 正文 OPL 句子 | 表达状态变化；state 必须经 `state_of` 归属某 object |
| OPD 层级（首刀完整实现） | `index.md` 逐级展开 + sqlite `opd` 表 `parent_id` | 支持放大/下钻；父子环与断链由 audit 报 ERROR |
| OPL 文本（首刀自动生成） | 条目正文中由模型生成的段落 | 与 OPD/表/连接**语义等价**，是同一模型的权威表达之一；不得手写。三方不一致时 audit 报 ERROR，以目录树为准重建 |
| 全文检索 | sqlite 内 FTS5 虚表 | 派生索引，随 `rebuild_index` 与 OPM 表同源重建；不是独立索引文件，不是 SoT |

术语借用边界：`x-zj-opm` 是**本 skill 的扩展键**，不写进 OKF 核心规范，也不要求其他 OKF 工具理解。

## 3. Trade-off：关键取舍

### 3.1 本地资料库 vs 客户端资料库（已决）

选外部本地 git 目录。理由：runtime closure 要求安装态自包含；目录树 + git 提供 diff/blame/PR，
承接 OKF「知识像代码一样维护」的主张；sqlite 提供 OPM 结构化查询与全文检索；客户端资料库
只能在客户端内使用，不在本 skill 范围。

代价：没有开箱即用的云端语义检索。缓解手段是 OPM 图查询 + FTS5 全文索引 + `index.md` 逐级展开。

### 3.2 bundle 根、git 与 sqlite 的分工（已决）

- **bundle 根** = Human 指定的**单个外部本地 git 仓库根** + 其下的 `<topic>/` 子目录。单仓多 topic
  保住跨 topic 的 OPM 链接图；每 topic 一仓会把图切碎，不采用。
- **非 git 目录 → ERROR**：`audit` 与 `rebuild_index` 必须检查 `git rev-parse`，不是 git 仓库就
  报错并要求 Human 初始化，禁止静默降级为"无版本化的资料库"（那是假绿）。
- **配置**存外部仓库根的自描述文件（被该仓库跟踪、随库迁移），只写相对路径；**ZAgentic 的 tracked
  文件内禁写外部绝对路径**。
- **sqlite 不入 git**：二进制入库使 diff/blame/PR 失效。目录树是唯一 SoT；sqlite（含 FTS5 虚表）
  是可重建派生索引。
- **资料库版本号** = `schema_version` + `okf_version` + `tree_digest`（三者组成，不是一列）。
  `tree_digest` 只覆盖受版本控制的目录树文本文件（OKF 条目、`index.md`、`log.md`），
  **排除 sqlite 自身、gitignored 产物与 `.git`**，否则重建改变摘要 → 自指循环、索引永远过期。
- **audit 的二级检测**：digest 只判"是否需要重建"；篡改由**语义等价校验**判定——从目录树重建到
  临时库，逐表比对 `thing` / 连接 / `entry` / FTS5 命中集，不比对字节（B-tree page 布局不稳定）。
- **推翻条件**：若人直接改 sqlite、不再写 markdown，它就成了 SoT，「不入 git」变成权威数据裸奔，
  必须另立切片；解法应是事件日志或逐表文本作 SoT、sqlite 仍保持派生，不得同时维护两份权威。

### 3.3 采用 OKF 的哪些契约

| 契约 | 采用 | 理由 |
|---|---|---|
| 唯一必填 `type`，未知类型不得拒绝 | 是 | 最小互操作面，扩展性强 |
| `sources[].id` 作脚注 join key | 是 | 按数组位置归因会在 agent 重写后错指；稳定 id 才能机械校验 |
| `generated.at` / `verified[].at` 比较得 current events | 是 | 防止人确认后代理重写仍冒充已审 |
| trust tier 由 consumer 计算 | 是 | 写成字段或表列会随内容变化而腐化 |
| `stale_after` 唯一决定 freshness | 是 | 不可解析值不得当新鲜 |
| `status: draft/stable/deprecated` + `superseded_by` | 是 | 生命周期表达完整且成本低 |
| `index.md` / `log.md` 保留文件名且永不作条目 | 是 | 渐进披露，避免把目录当知识 |
| `x-<producer>-<name>` 扩展键 | 是 | `x-zj-opm` 依此命名，与 OKF 未来版本不撞名 |
| `Attested Computation` 需 `runtime` + `attester` | 暂缓 | 首刀不做数值可信链；但 audit 必须能识别"缺 attester 却声称已验证" |
| OSI+G 语义模型 / Knowledge Catalog aspect | 暂缓 | 属于平台侧契约；OPM 承担本设计的语义层，两者不得叠床架屋 |

### 3.4 本地落点约束（ADR 0010）

- bundle 根是**非项目产物**：必须由 Human 指定路径，禁止默认到 ZAgentic 仓内。
- ZAgentic 仓内 `tmp/` 只作 scratch，永不作为资料库 SoT；不把外部绝对路径写进任何 tracked 文件。
- 若本 skill 自身产生 plan/过程材料，落 `docs/plans/` 下 skill 目录（tracked，收摊时清理）。
- 外部仓库内只写**相对路径**；配置随外部仓库迁移。

### 3.5 信任分级的取舍

只认 `human:` scheme 为 `human-reviewed`；`team:` 只算 `machine-confirmed`（team 名不指向具体人）；
`process:` 与非标准 scheme 均为非人。tier 是 advisory signal，不是访问控制，也不落进 sqlite 表。

## 4. Who：角色与责任

| 角色 | 责任 | 拥有的信号 |
|---|---|---|
| Human | 指定外部 git 仓库根、初始化非 git 目录、确认事件、裁定 §7.1 裁决的推翻 | `human:<id>` → 可产生 `human-reviewed` |
| Agent（策展方） | 生成条目、归因来源、构建 OPM 三元组/OPD/OPL 与连接、维护索引 | `generated.by`，`process:` / `<producer>/<version>` |
| 机器校验 | 重算 tier、检测过期、检查 OPD/OPL/表一致性、sqlite/树语义等价、外部目录 git 状态 | 不写结论，只出 `audit` 报告 |
| Consumer | 按 OPD 层级与 bundle 图导航，逐条引用来源 | 必须自己算 tier，不得信硬编码值或表列 |

## 5. How：实现轮廓

### 5.1 建议目录与落地同步

```
skills/productivity/zj-knowledge-bundle/     # bucket 与命名已定，见 §7.1
├── SKILL.md
├── bundle-contract.md（拟置于 references/）  # OKF 字段子集 + 本地差异
├── opm-contract.md（拟置于 references/）     # OPM 三元组/OPD/OPL/连接映射
├── scripts/
│   ├── curate.py
│   ├── verify.py
│   ├── audit.py
│   └── rebuild_index.py
└── tests/
    └── test_bundle_contract.py
```

落地为公共 skill 时需同步：bucket README 与顶层 README 的 name-linked 条目、`zj-guide` 技能名、
`docs/architecture` 的 productivity 计数（13 → 14）与 ontology 派生图、`ZJ-CONTEXT.md` 术语。
设计页已在 `docs/README.md` 登记 authority-id。

### 5.2 bundle 根、配置与 sqlite 表草案（逻辑模型，非最终 DDL）

**bundle 根** = Human 指定的外部 git 仓库根下的 `<topic>/` 子目录。仓库根有自描述配置文件
`.zj-knowledge-bundle.json`（只含相对路径，随库迁移）；缺失即 ERROR，不回落到 ZAgentic 仓内路径。

| 表 | 关键列 | 作用 |
|---|---|---|
| `library_meta` | `schema_version`、`okf_version`、`tree_digest`、`rebuilt_at` | 资料库版本号的四个组成列；判索引是否过期 |
| `opd` | `id`、`parent_id`、`title` | OPD 层级（父子关系），支持放大/下钻；父子环由 audit 拒绝 |
| `thing` | `id`、`kind`(object/process/state)、`name`、`opd_id`、`state_of` | OPM 事物统一表；`state_of` 仅 state 使用，→ `thing.id` 且被引用行 `kind=object` |
| `structural_link` | `from_id` → `thing.id`、`to_id` → `thing.id`、`type` | 聚合-参与 / 泛化-特化 |
| `procedural_link` | `process_id` → `thing.id`(kind=process)、`thing_id` → `thing.id`、`from_state` → `thing.id`(kind=state)、`to_state` → `thing.id`(kind=state)、`type` | 消耗 / 结果 / 影响 / 使能 / 控制；记录状态改变前后值 |
| `entry` | `id`、`path`、`type`、`source_ids`、`thing_id` → `thing.id` | OKF 条目与 OPM thing 的绑定 |
| `fts_entry` | FTS5 虚表，内容来自 `entry` 与正文 | 全文检索；随 `rebuild_index` 同源重建，不落独立文件 |

**id 统一契约（三套 id 必须归一）**：`x-zj-opm.id` **必须等于** OKF 条目 id（条目文件相对 bundle 根
的路径去 `.md` 后缀）；sqlite `entry.id` 与 `thing.id` **复用同一 id**，禁止另设内部 id。
所有连接表一律引用该 id。这样「条目 ↔ OPM 事物 ↔ 表行 ↔ FTS5 命中」可机械对账。

**不落表**：trust tier、freshness 判定结果（由 consumer 现算）；OPL 文本（由模型生成，存于条目正文）。

### 5.3 Consumer 规则（必须机械验证）

- 解析相对路径与 `/` 根路径两种 in-bundle 形式；解析到 bundle 外的不得从本地系统读取。
- 不把 `index.md` / `log.md` 当条目；不因未知 key、未知 `type`、断链、缺 `index.md`、缺 `x-zj-opm` 拒绝 bundle。
- 空值、空串、空列表等同缺失；`tags` / `sources` / `verified` 的单标量按单元素列表处理，不按逗号切分。
- 过滤 current knowledge 时排除 `status: deprecated`；遇到 `superseded_by` 应跟随并给出替代条目；
  未知 `status` 值不按 `stable` 处理，显示原值并排除。
- trust tier **只从 current verification events 计算**（`generated` 缺失，或 `event.at >= generated.at`）；
  早于最后变更的验证事件保留为历史，不得计入 tier。
- 逐条归因必须用 `sources[].id` 作脚注 label，不得用数组位置。
- 无法解析的 `stale_after` 不得当新鲜；缺 `runtime` 或 `attester` 不得显示 attested。
- OPD / OPL / 表 / 连接 / FTS5 命中集是同一模型的等价表达；任一方不一致时 audit 报 ERROR，
  以目录树为准重建，不得静默选边。
- sqlite 与目录树不一致时以目录树为准，并出 audit ERROR；不得静默使用过期索引。
- 回答必须带来源引用，引用指向 bundle 内条目 id 或外部 source id。
- 外部目录不是 git 仓库或配置缺失 → ERROR，不静默降级。

### 5.4 验证策略（TDD + 防假绿）

先写红测，再实现到绿。最小红态集合：

1. 缺 `type` → `audit` ERROR 且非零退出。
2. `human:` 验证后代理重写正文（新 `generated.at` 晚于 `verified[].at`）→ tier 必须降级。
3. 坏 `stale_after` → 不得判为 fresh。
4. 标称已验证但缺 `attester` → 禁止显示 attested。
5. `x-zj-opm.kind=state` 但 `state_of` 指向非 object → ERROR；完全不声明 OPM → 按普通 OKF 条目接受。
6. `library_meta` 版本号与目录树摘要不匹配 → 触发 `rebuild_index`，重建后必须与树**语义等价**。
7. 版本号匹配但 sqlite 表内容与从树重建结果不一致（手工改表）→ audit ERROR，以目录树为准并重建。
8. `status: deprecated` 条目被排除；`superseded_by` 被跟随；未知 status 不当 stable。
9. 验证事件 `at` 早于 `generated.at` → 不计入 tier。
10. OPD 父子环 / 断链 → ERROR；OPL 与表/连接分歧 → audit ERROR，重建后三方一致。
11. FTS5 命中集与目录树正文不一致 → 重建；FTS5 查询返回的 entry id 必须能对账回条目。
12. 外部目录非 git → ERROR 要求 Human 初始化；配置文件缺失 → ERROR，不回落到 ZAgentic 仓内路径。
13. `canary`：注入一个 `human:` 事件后改变行为，若 tier 不变则说明是硬编码，测试必须失败。
14. **反导出 canary**：SKILL.md / scripts 中不得出现 export 刀或客户端 adapter 调用，出现即测试失败。

`checked == 0` 不得判 PASS；`ERROR:` 伴随 exit 0 视为假绿；字节相等不是语义等价的判据。

## 6. 证据与出处

- OPM 标准：ISO/PAS 19450:2015（公开可用规范）、ISO 19450:2024（正式标准，取代前者）；
  国标 **GB/T 39470-2020 等同采用 ISO/PAS 19450:2015**；概念由 Dov Dori 提出。
  一手规范以 ISO 官方标准文本与 Dov Dori 著作为准，本文未引用在线全文。
- 二手中文综述（OPD/OPL 双模态、图查询）：`https://www.uml.org.cn/modeler/202611164.asp`、
  `https://www.edgepedia.org/zh/object-process-methodology`
- Open Knowledge Format v0.3 spec：`https://github.com/open-knowledge-format/open-knowledge-format`（SPEC.md §3–§11）
- 已废弃的旧仓（仅用于确认迁移）：`https://github.com/GoogleCloudPlatform/open-knowledge-format`
- Knowledge Catalog 工具集：`https://github.com/GoogleCloudPlatform/knowledge-catalog`
- 本机事实（2026-12-11 实测）：anaconda3 python 的 sqlite 3.51.0 支持 FTS5；全仓无既有 FTS 实现。
- 本仓约束：`docs/designs/zj-skill-runtime-closure.md`、`docs/zj-adr/`（ADR 0010 本地持久化）

## 7. 裁决记录

### 7.1 已裁决项（全部，frontier 为空）

| 裁决 | 结论 | 依据 |
|---|---|---|
| 命名与 bucket | **`zj-knowledge-bundle`，`productivity/`** | 贴 OKF bundle 术语、避开与客户端「资料库」混淆；日常非代码工作流，非研究方法 |
| bundle 根 | **Human 指定的单个外部本地 git 仓库根 + 多 topic 子目录**；非 git → ERROR；配置存外部仓库根 | 单仓保跨 topic 链接图；非 git 报错防假绿；配置随库走；不写绝对路径进 ZAgentic |
| WorkBuddy 资料库 | **不在本 skill 范围**：无 import、无 export、无 adapter | 只能在 WorkBuddy 内使用，与 runtime closure / 可迁移冲突 |
| export 功能 | **删除**：无 export 刀、无导出合同面、无 WorkBuddy adapter | zj 原始分层图无此节点；我曾擅自加入，已撤回 |
| sqlite 是否入 git | **不入**：目录树唯一 SoT，sqlite 为派生索引；版本号 = `schema_version` + `okf_version` + `tree_digest`，digest 排除 sqlite 自身 | 二进制入库使 diff/blame/PR 失效 |
| OPM 首刀粒度 | **完整 OPD 层级 + OPL 自动生成 + 三方一致性校验**，不做可视化 UI | 三元组不足以表达行为，会把 OPM 退化为标签字典，违反 §2.4 反目标 |
| 检索形态 | **sqlite 内 FTS5 虚表**，随 `rebuild_index` 与 OPM 表同源重建；不产生独立索引文件 | 单一派生层、零额外依赖；FTS5 本机可用 |

### 7.2 剩余开放问题

**无。** 五项原开放问题与追问中新增的三项裁决均已关闭。实现时若需推翻任一项，必须在 §7.1
增补新裁决并说明推翻条件，不得静默漂移。
