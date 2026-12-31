---
doc-kind: design
authority: primary
authority-id: design.knowledge-bundle-skill
model-elements: [entity.design]
---

# zj-knowledge-bundle skill 设计文档（OPM + OKF 驱动的本地资料库策展层）

> **状态：设计已收敛 / 已实现。** 本文固化 2026-12-11 至 12-12 对 Open Knowledge Format、
> Knowledge Catalog、OPM 数据形状与 sqlite 性能的调研和五轮追问结论，作为后续实现的 SoT。
> §1.4 是**口径冻结表**（一个概念只定义一次，其余章节只引用，含字段登记元规则）；§7.1 列出全部
> 已裁决项（含 2026-12-16 增补的 #21–#24、2026-12-20 增补的 #36 过程编排）；**§7.2 无剩余开放问题**。实现落地情况见 §8；本文不含 commit、文件行号或 SHA 断言。
>
> **路径口径覆盖（2026-12-23）**：`## Amendment (2026-12-23)` 是三层目录 layout、源/制品定义与 `inprogress/` 隔离的唯一现行口径；§1.4、§2.3、§7.1、§8 中出现的旧 `sources/<slug>.*`、`root/graph.opm.yaml` 与「根下皆 entry」均为历史决策记录，由该 Amendment 整体替换，不作为现行实现指令。
>
> **标准口径覆盖（2026-12-24）**：`## Amendment (2026-12-24)` 是 OPM 术语与标准版本的唯一现行口径；本设计以 **ISO 19450:2024** 为唯一引用标准，§1.3 的 zj 三元组表述与「对齐而非推翻」条款、§2.2 分层图对应行已删除，§6 中「follow GB/T 39470-2020 / ISO/PAS 19450:2015」的旧 follow 版本声明由该 Amendment 替换（与 GB/T 39470-2020 语义兼容，裁决 #24 四类结构连接结论及契约/实现不变）。
>
> **全标准对齐口径覆盖（2026-12-24c）**：`## Amendment (2026-12-24c)` 是 OPM 契约、字段表、§9–§14 能力与快速渲染单一权威的唯一现行口径，承接 `## Amendment (2026-12-24b)` 并解决其两项执行期偏差（§10.3 结构角色方向未机械校验、快速渲染路径 Scope 漏列）；§1.3/§1.4/§3/§5/§6/§7.1/§7.2/§8 中与本 Amendment 冲突的旧口径均由其整体替换。Evidence 为公开等价来源（Dov Dori OPL 句法 + 公开 OPM 规范整理 + ISO 19450:2024 官方 §3 术语与章节目录），**非 ISO 全文逐条核验**。

## 1. Know Why：为什么不是"另一个资料库 skill"

### 1.1 第一性原理

资料库 skill 的价值不在"把文件放进去"，而在**让知识可复用、可追责、可迁移、可统一表达**。
拆成四条约束：

1. **可迁移**：Skill 是安装态单元，只携带自身目录；任何运行时依赖固定外部路径或客户端能力的
   方案都违反本仓 `docs/designs/zj-skill-runtime-closure.md` 的闭包原则。**例外边界**：外部仓库根
   是 Human 在运行时经 `--repo-root` 显式传入的参数，参数值不写入 skill 文件、不写进 ZAgentic 的
   tracked 文件。closure-lint 约束的是「写死的外部依赖」，不是「Human 运行时提供的目标路径」——
   后者与 ADR 0010 的非项目产物问 Human 规则一致。
2. **可追责**：一个结论必须能回答"从哪来、谁确认、什么时候过期"，否则 agent 维护的语料会随着
   重写次数增加而不可信。
3. **可复用**：知识必须能脱离产生它的会话与客户端被再次读取；绑定单一客户端的存储不满足此条。
4. **语义统一**：结构与行为不能用两套互不相认的模型——否则"系统由什么组成"和"系统做什么"
   之间的连接只能靠人脑补全。OPM 正是为消掉这道缝而存在；其 single-model 哲学要求**一份图数据
   同时表达结构与行为**，不是两套各自维护的视图。

**关键修正（zj 2026-12-11 拍板）**：WorkBuddy 资料库只能在 WorkBuddy 内使用，**不在本 skill 范围**。
bundle 指向 **Human 传入的外部本地 git 目录**，不是 ZAgentic 仓内路径；ZAgentic 的 `tmp/` 只作
scratch，永不作为 SoT。目录树是唯一 SoT，sqlite 只是可选性能挂件（§1.4）。

### 1.2 四个事实源

| 源 | 定位 | 对本设计的意义 |
|---|---|---|
| **OPM（Object-Process Methodology，ISO 19450:2024）** | Dov Dori 提出的概念建模方法；极简本体 = 有状态对象 + 改变对象的过程；本体 = things + typed links + OPD 层级；图形 OPD 与文本 OPL **语义等价双模态** | **语义层**：用一个模型统一表达系统结构与行为；边是独立实体、无所有者（不属于 source 也不属于 target） |
| `GoogleCloudPlatform/open-knowledge-format` | **已 deprecated**，迁至 `open-knowledge-format/open-knowledge-format`，现行 spec **v0.3** | **表示层**：字段契约（来源/信任/新鲜度/索引/链接图）；markdown link 是 untyped，类型化语义必须走扩展数据 |
| `GoogleCloudPlatform/knowledge-catalog` | 云平台工具集（原 Dataplex），活跃维护 | **流程参照**：Metadata-as-Code 双向同步状态基线、`kcagent enrich` 的可插拔资料源；平台 API 不进本 skill |
| WorkBuddy 内置资料库能力 | 空间/节点树/语义检索/剪藏/发布入库 | **不在本 skill 范围**：只能在 WorkBuddy 内使用，不导入、不导出、不作为运行时依赖 |

**结论**：**OPM 给语义，OKF 给表示，Knowledge Catalog 给流程，外部 git 仓库目录树给落点。**
四者不能混成一层。

### 1.3 术语对齐（OPM，ISO 19450:2024）

本节术语以 **ISO 19450:2024** 定义为唯一权威：

- **Thing = Object | Process**。基本本体是「**有状态对象**（stateful objects）+ **转换它们的过程**
  （processes that transform them）」。**State 是 Object 的属性**，不是与 Object、Process 并列的
  一等实体；existence 与 state 正交（不存在 `non-existent` 状态）。
- **连接（links）**是独立实体、无所有者，分过程连接（consumption / result / effect）、使能连接
  （agent / instrument）、控制连接（event / condition 作为 §3.14 control modifier 修饰基础边；
  exception / invocation 为独立过程连接）与结构连接（aggregation-participation /
  exhibition-characterization / generalization-specialization / classification-instantiation，
  四类标准全名直接作为 `type` 枚举；见 §1.4 与 `opm-contract.md`）。
- **双模态**：图形 OPD 与文本 OPL 语义等价，Annex A 给出 OPL 的规范性 EBNF 语法。

**本设计落点**：状态内联为 object 的 `states` 列表（§1.4），结构连接取四类标准全名与 §10 语义
（Amendment 2026-12-24b #37，推翻裁决 #24 的缩写枚举与两端 object 限制），边方向按标准语义存
（§1.4 字段登记表）；标准版本与兼容性说明见 §6。术语判据为公开等价来源，**非 ISO 全文逐条核验**。

### 1.4 口径冻结表（单一定义源）

> 五轮审核证明：同一概念在多处各写一遍会反复引入矛盾。**下表是这些概念的唯一定义**；§2–§5
> 只引用，不复述、不改口径。要改口径必须改本表并在 §7.1 增补裁决。

| 概念 | 冻结口径 |
|---|---|
| 唯一 SoT | 仓库目录树中的**文本**：OKF 条目 `.md`（节点与正文）+ 仓库根**单一** `graph.opm.yaml`（所有边 + OPD 视图）+ 配置 + 根 `index.md`。sqlite 与渲染文本均非 SoT |
| 节点（thing） | **只在条目 `.md` 的 `x-zj-opm` 定义一次**（`kind`/`id`/`opd_id`/`states`）；节点集合 = 扫描目录树中所有含 `x-zj-opm` 的 `.md`，**无独立节点清单**；`graph.opm.yaml` 只按 id 引用，不重复定义 |
| 状态（state） | **内联**为 object 的 `states: [...]` 列表，不独立成文件、不是独立 thing。**existence 与 state 正交**：consumption/result 是存在性变化，不占用 state 字段（ISO 19450:2024：无 `non-existent` 状态） |
| 边（link） | **只在仓库根单一 `graph.opm.yaml` 定义一次**。边无所有者，不写进条目、不按 topic 拆文件——跨 topic 边天然落在同一文件。`source`/`target` **按 ISO 19450:2024 方向语义存**（见字段登记表），不是无向端点 |
| OPD 视图 | 同在 `graph.opm.yaml`（`opd_id`/`parent_id`/members）；条目正文的 Mermaid 图是其派生文本表达。派生映射（裁决 #24）：object→`["id"]`、process→`("id")`、类型化边标签、state note、按 opd_id 的 subgraph；每 entry 画局部邻域（自身 + 直连边），全图为独立关注点 |
| OPL / Mermaid 文本 | **纯派生渲染物**：由 `curate` 从结构化定义按 `opm-contract.md` 模板生成，存条目正文；**不是权威**、不手写。手工编辑导致分歧 → audit ERROR，以结构化定义为准重建 |
| okf_version | 从 bundle 根 `index.md` 的 OKF 原生 `okf_version` frontmatter 读，不另造权威 |
| schema_version | 配置 `.zj-knowledge-bundle.json`（受 git 跟踪）是唯一权威；指 OPM 模板/schema 版本，变更须提升并重建全部派生渲染物。**裁决 #24/R2**：它是外部 bundle 配置的模板版本**标记**，由 Human 提升；渲染器 `render_derived`/`curate` 不读它、不按版本分派（能力协商靠人读契约页）；缓存 meta 同步该值。**现行值 4**（Amendment 2026-12-24c #43；1→3→4，见本节字段表） |
| sqlite | **可选性能挂件（纯缓存）**：不进 git、不审计、`tree_digest` 不匹配即静默重建。无 tampered 概念、无状态机、无 blocked-reason、无语义等价校验 |
| bundle 边界 | `--repo-root` 传入的仓库根；条目 id = 相对仓库根路径去 `.md`；topic 仅命名空间 |
| ERROR 语义 | 仅 `audit` 输出 `ERROR:` 校验报告并以 exit 1 表达校验失败；`rebuild_index` 只输出状态行 |
| exit code 统一码表 | `0` = 成功（含 `rebuilt`/`skipped-no-change`）；`1` = **校验失败**（仅 `audit`，必须伴随 `ERROR:` 报告）；`2` = **运行时异常**（任何刀的未捕获异常/输入不可读/配置不可解析，不输出 `ERROR:`）。`curate`/`verify` 业务失败一律走 `2`，调用方据码区分而非解析文本 |
| 断链 | markdown 链接按仓库根解析后目标不存在 → 断链，按 OKF 规则允许存在、不拒绝 bundle、audit 只 WARN。**边引用的节点 id 不存在**是结构化完整性错误 → audit ERROR（两者不同） |
| freshness（裁决 #22） | `stale_after` 是从 `generated.at` 起算的时长；`generated.at + stale_after < now` → `not-fresh`，否则 `fresh`。缺/空 `stale_after` → `fresh`（不作新鲜度声明）；不可解析值或有 `stale_after` 却无 `generated.at` → `not-fresh`。时长单位 `h/d/w/m`（`m` = 30 天）。`now` 可注入供测试确定性，verify 路径取系统时钟；**不新增 `--now` CLI flag**（裁决 R6）。freshness 与 trust tier 正交：前者衡量内容新鲜度（锚 `generated.at`），后者衡量确认有效性（锚 current events） |

**元规则（机械，不可绕过）**：任何持久化字段（条目 frontmatter、`graph.opm.yaml`、配置）**必须先在本表登记归属**才能进入契约；未登记字段出现即 `audit` ERROR + 非零退出。机器可读白名单维护在 `opm-contract.md` 的 `persisted_fields` 段，必须与本登记表逐字段一致——白名单与登记表不一致本身也是契约违规。本规则的目的：阻断五轮审核中反复出现的「事实双定义」。

**已登记字段清单（截至本版；清单外一律违规）**：

| 持久化位置 | 字段 | 归属与约束（Amendment 2026-12-24b §D） |
|---|---|---|
| 条目 `x-zj-opm` | `kind`、`id`、`opd_id`、`states` | 节点唯一权威（见上表「节点」行）；`states` 只允许 object，process 带 `states` → ERROR（§3.3 / §3.69） |
| `graph.opm.yaml` 顶层 | `edges`、`opds` | 图文件结构；**无 `nodes` 字段**（节点集合由条目 `.md` 扫描得出，见上表「节点」行） |
| `graph.opm.yaml.edges[]` | `type`、`source`、`target` | 边唯一权威；`type` ∈ 程序连接 {`consumption`, `result`, `effect`, `agent`, `instrument`, `invocation`, `exception`} ∪ 结构连接四类标准全名（`aggregation-participation` / `exhibition-characterization` / `generalization-specialization` / `classification-instantiation`）；独立 `event`/`condition` 及缩写 `characterization` → `unknown type` ERROR。方向：`consumption`/`effect`/`agent`/`instrument` object→process；`result` process→object；`invocation`/`exception` process→process；结构连接两端可为 object 或 process（§10.1），须带 `source_role`/`target_role` 显式声明语义角色并按合法角色对机械校验，且结构连接子图无反向矛盾与有向环（§10.3 公开等价来源，**非 ISO 全文逐条核验**，见 Amendment 12-24c #43） |
| `graph.opm.yaml.edges[]` | `from_state`、`to_state` | **仅** `effect` 边可用，值取自 source object `states` 且 `from_state != to_state`（§3.16）；其余 type 带此字段 → ERROR；`consumption`/`result` 是存在性变化，禁止带 state 字段 |
| `graph.opm.yaml.edges[]` | `control_modifier`、`state_spec`、`cardinality`、`path_label`、`logical_operator` | `control_modifier` ∈ {event, condition}（§3.14 修饰程序基础边）；`state_spec` 为状态限定（值须在 source object `states`）；`cardinality` 匹配基数语法（§11）；`path_label` 非空字符串（§13）；`logical_operator` ∈ {AND, XOR, OR} 且须有 `control_modifier`（§12）。非法值一律 ERROR |
| `graph.opm.yaml.opds[]` | `id`、`parent_id`、`members`、`context_type`、`context_of` | OPD 视图；`members` 引用节点 id；`context_type` ∈ {in-zooming, unfolding} 须配 `context_of`（节点或父 OPD id，§14） |
| `graph.opm.yaml.edges[]` | `source_role`、`target_role` | **仅**四类结构连接可用且必填（§10.3 角色方向机械校验）；合法角色对由 `STRUCTURAL_ROLES` 单一权威给定（part→whole / specific→general / object→feature / instance→class）；程序边带任一角色字段 → ERROR。见 Amendment 12-24c #43 |
| 配置 `.zj-knowledge-bundle.json` | `schema_version`、`topics` | 配置唯一权威字段；现行 `schema_version` = 4（由 1→3→4，见 Amendment 12-24c #43） |
| 根 `index.md` | `okf_version` | OKF 原生字段 |
| 可选 sqlite 缓存 | 全部 | **非契约、不登记**：纯派生，从目录树重建 |

共 **25 字段**，与 `opm-contract.md` 的 `persisted_fields` 与 `_core.PERSISTED_FIELDS` 逐项一致（现行见 `## Amendment (2026-12-24c)` §C）。

> 注：`graph.opm.yaml` **不含 `nodes[]`**——节点集合由条目 `.md` 扫描得出，边端点只是引用。这是「每事实只定义一次」的落点；出现 `nodes` 字段即 §1.4 元规则违规（未登记字段）。

## 2. Do What：定位与硬边界

### 2.1 一句话定义

**zj-knowledge-bundle 是一个平台无关的知识策展层：用 OPM 一份图数据（节点在 OKF 条目、边与视图在
单一图文件）统一表达资料的结构与行为，把原始资料编译到 Human 传入的外部本地 git 仓库的可版本化
目录树，提供校验与渲染；核心不依赖 sqlite，sqlite 仅作可选缓存；不含导出，不依赖客户端能力。**

### 2.2 分层图（zj 原始骨架，去掉我曾擅自加入的 export 箭头）

```
原始资料（网页 / 文档 / 表格）
        │
        ▼
[zj-knowledge-bundle]
   ├─ OPM + OKF
   ├─ 策展与校验：来源 / 信任 / 新鲜度 / 索引 / 链接图
   └─ 本地落盘：相对路径 / 隔离区
        │
        ▼
本地资料库：目录树（条目 .md + graph.opm.yaml + 配置）+ git 版本化
        │
        └── 可选 sqlite 缓存（不进 git，脏了重建）
```

> **图注**：git 版本化发生在 Human 传入的**外部本地仓库**，不是 ZAgentic 仓；sqlite 是可选缓存，
> 不入 git；没有 export 节点。目录树 + git 提供可迁移、可 diff、可追溯。

### 2.3 七个动作（exit code 契约）

**exit code 契约**（引用 §1.4 统一码表）：
- `0` = 成功（`audit` 无 ERROR、`rebuild_index` 输出 `rebuilt`/`skipped-no-change`）。
- `1` = 校验失败，仅 `audit` 使用，必须伴随 `ERROR:` 报告。
- `2` = 运行时异常（未捕获异常/输入不可读/配置不可解析），任何刀都可能，**不输出 `ERROR:`**。
  `curate`/`verify`/`ingest`/`check-input`/`orchestrate` 业务失败走 `2`（`orchestrate` 的 gate 阻塞是业务失败：修复提示、无 `ERROR:`），调用方据退出码区分「校验失败」与「程序崩溃」，不解析文本。
- `rebuild_index` 是**缓存重建**（不是校验）：正常路径只输出状态行 + exit 0；异常走 `2`。
  sqlite 脏了就重建，不把缓存抬成需要审计的对象。

| 动作 | 输入 | 输出 | 不做什么 |
|---|---|---|---|
| `orchestrate` | `--repo-root` + `--material-dir` + `--url` + 可选 `--slug` | 默认摄入链（subprocess 串六刀）：`check-input → [GATE image] → ingest --emit-raw → [GATE model] → curate → verify → audit → rebuild_index`；gate 阻塞 → exit 2 + 修复提示（裁决 #36） | 不抓取网页、不自动标注图片、不自动建模、不落编排状态、不输出 `ERROR:` |
| `ingest` | 通用工具已抓 clean md + assets 目录 + `--repo-root` + 可选 `--slug` | `sources/<slug>.fulltext.md`（一等 entry）+ `sources/<slug>/assets/` 注册；默认推导 bundle 内相对路径 | 不抓取网页、不判语义（哪些图有意义/正文是否截断）、不上传、不改 git 历史 |
| `check-input` | 待摄入材料目录 | 机械校验：失败 → exit 2 + stderr 逐条 `<path>: <problem> → <fix>`；语义项 → stdout 待确认清单 | 不自动修复、不输出 `ERROR:`、不裁决语义、不改材料 |
| `curate` | 已落盘 entry + `graph.opm.yaml` + `--repo-root`（不再直接吃网页/raw material） | 从结构重渲染派生 OPL/Mermaid 到条目正文 | 不上传、不导出、不改 git 历史、不建模 |
| `verify` | 条目 + 人或机器的确认事件 | `generated` / `verified` 事件，重算 trust tier | 不把 tier 写死成 frontmatter 字段或缓存列 |
| `audit` | `--repo-root`（仓库根是 bundle 边界） | 校验报告 + `checked > 0`；ERROR → 非零退出，是 ERROR 唯一 owner；assets 内断链 → ERROR、外链 → WARN | 不自动修复、不静默跳过、不检查缓存一致性 |
| `rebuild_index` | `--repo-root` | 从目录树重建 sqlite 缓存（若启用）+ 状态行 | 不覆盖目录树、不做语义修改、不输出 `ERROR:` |

### 2.4 反目标（写进 SKILL.md）

- 不含 export 刀，不接 WorkBuddy 资料库、不写任何客户端 adapter。
- 不把 ZAgentic 仓内 `tmp/` 当 SoT：它只作 scratch。
- 不做 OPM 可视化渲染器：只产出 Mermaid 图与 OPL 段落文本源，渲染交给外部工具。
- 不把 OPM 退化成标签字典：必须同时保留结构连接、过程连接、OPD 层级与 OPL 双模态。
- 不把 sqlite 抬成 SoT 或审计对象：它是缓存，脏了重建。
- 不把证据堆进成品正文：正文只给读者内容，来源与决策链留在 bundle 的证据区。
- 不把"未知类型/断链/缺索引/缺 OPM 声明"当 fatal。此处「缺 OPM 声明」专指**缺 `x-zj-opm` 扩展键**；
  `type` 仍是 OKF 自由字段，三选一不是强制。markdown 断链只 WARN（§1.4）。

### 2.5 OPM + OKF 的分层契约

OKF 负责**每个条目怎么表示**，OPM 负责**条目之间如何构成结构与行为**。权威/派生口径一律以 §1.4 为准。

| OPM 概念 | 承载位置 | 约束 |
|---|---|---|
| Object / Process | 条目 `.md` 的 `x-zj-opm`（`kind`/`id`/`opd_id`/`states`） | `type` 是 OKF 自由字段，**不强制三选一**；OPM 声明 = 存在 `x-zj-opm` 且 `kind` ∈ {object, process}。本 skill 的 consumer 必须忽略未知扩展键而不拒绝；不要求外部 OKF 工具理解 |
| State | 条目 `x-zj-opm.states` 内联列表 | 不独立成文件；状态变化只由 `effect` 边的 `from_state`/`to_state` 表达（§1.4 登记表）；存在性变化不占 state 字段 |
| 结构连接（聚合-分散 / 展示-表征 / 泛化-特化 / 类化-实例化） | **仅** `graph.opm.yaml` 的 `edges[]` | 边无所有者，不写进条目；表达不随时间变化的关系。裁决 #24 按 ISO 19450:2024 定为**四类**（原三类补 `classification-instantiation`；与 GB/T 39470-2020 / ISO/PAS 19450:2015 语义兼容，见 §6）；两端均为 object，方向按 OPL 语义序（part→whole/specific→general/object→feature/instance→class），audit 特判"两端 object"、不套 `EDGE_DIRECTION` kind 对；type 是枚举扩展非新字段，不进 `persisted_fields` 白名单 |
| Transforming 连接（consumption / result / effect） | **仅** `graph.opm.yaml` 的 `edges[]` | `consumption`/`result` 是**存在性变化**（对象消失/产生），不带 state 字段；`effect` 是状态变化，带 `from_state`/`to_state`。方向按 ISO 19450:2024（见 §1.4 登记表） |
| 使能 / 控制连接（agent / instrument / event / condition） | **仅** `graph.opm.yaml` 的 `edges[]` | 不改变对象状态，禁止带 state 字段；`event`/`condition` 方向为 object→process（§3.20 / §3.10），`exception` 是 process→process 控制连接 |
| OPD 层级（首刀完整实现） | **仅** `graph.opm.yaml` 的 `opds[]` + 正文 Mermaid 图 + `index.md` | 支持放大/下钻；父子环与断链由 audit 报 ERROR |
| OPL 文本 | 条目正文中按模板生成的段落 | **派生渲染物**（§1.4）；不得手写。与结构化定义分歧 → audit ERROR，以结构化定义为准重建 |
| 全文检索 | 可选 sqlite 缓存中的 FTS5 虚表 | 纯性能挂件；无缓存时由 consumer 现算，不属契约 |

术语借用边界：`x-zj-opm` 是**本 skill 的扩展键**，不写进 OKF 核心规范，也不要求其他 OKF 工具理解。

## 3. Trade-off：关键取舍

### 3.1 本地资料库 vs 客户端资料库（已决）

选外部本地 git 目录。理由：runtime closure 要求安装态自包含；目录树 + git 提供 diff/blame/PR，
承接 OKF「知识像代码一样维护」的主张；客户端资料库只能在客户端内使用，不在本 skill 范围。

代价：无开箱即用的云端语义检索；缓解手段是 OPD 图查询 + `index.md` 逐级展开 + 现算文本检索。

### 3.2 sqlite：从"索引层"降级为"可选缓存"（已决，附实测）

2026-12-12 基准（合成数据，anaconda3 python 3 / PyYAML 6.0.3；正文约 1 KB/条、约 1.2 边/节点，中位数）。
**注意**：「全文检索 scan」是 substring 包含判断，「FTS5」是 tokenized MATCH，二者语义不等价（中文尤甚）；
下表数字只作**量级参考**，不作为精确性能对比：

| 条目数 | YAML 全量解析（冷启动） | 全文检索 scan / FTS5 | 反向链接 scan / sqlite | 2 跳遍历 scan / sqlite |
|---|---|---|---|---|
| 100 | 30 ms | 0.020 / 0.005 ms | 0.001 / 0.001 ms | 0.003 / 0.001 ms |
| 1000 | **308 ms** | 0.20 / 0.03 ms | 0.011 / 0.001 ms | 0.024 / 0.001 ms |
| 5000 | **1.6 s** | 1.4 / 0.38 ms | 0.076 / 0.002 ms | 0.131 / 0.002 ms |

**2026-12-21 规模扩展基准**（Plan P0 红灯，技能 `scripts/` 下的 `bench_scale.py --n N`，anaconda3 python3 /
PyYAML 6.0.3，合成 bundle ~1 KB/条、~0.2 edge/node，每点 audit 0 ERROR）：

| 条目数 | `entries()` 冷解析 | `audit_bundle()` | `tree_digest()` | `rebuild_cache()` | 投影写入链* |
|---|---|---|---|---|---|
| 100 | 30 ms | 89 ms | 18 ms | 68 ms | 175 ms |
| 1000 | 323 ms | 1349 ms | 174 ms | 584 ms | 1.7 s |
| 5000 | 1.7 s | 5.6 s | 1.3 s | 3.2 s | 9.7 s |
| 10000 | 3.1 s | 9.2 s | 1.9 s | 4.7 s | **15.8 s** |
| 50000 | 16.3 s | 65.4 s | 11.1 s | 32.0 s | 91.9 s |

\* 投影写入链 = `entries()`×3 + `tree_digest()` + `rebuild_cache()`，保守模拟一次 orchestrated
ingest 的重复全扫（model gate + audit 3×entries + rebuild）。**10k 下 15.8 s > 5 s 目标，红灯成立**；
50k 呈超线性放大（audit 5× 数据 7× 时间）。100/1000/5000 的 `entries()` 与原基准量级吻合
（30/323/1743 ms vs 30/308/1600 ms），新基准可信。

**结论**：查询本身差距可忽略（5000 条时 2 跳 scan 仅 0.13 ms）；真正贵的是每次冷启动解析 YAML
（1000 条 308 ms，5000 条 1.6 s；10000 条 3.1 s，且写入链重复全扫放大到 15.8 s）。因此：
- 核心方案**无 sqlite**：目录树是唯一权威，查询可现算；
- sqlite 降级为**可选缓存**——不进 git、不审计、`tree_digest` 不匹配静默重建，无 tampered 状态机、
  无 blocked-reason、无语义等价校验。三轮审核围绕缓存建的复杂度全部撤回。
- 缓存的收益仅在"每次 CLI 冷启动"形态下才显著；若将来确认查询都在长驻进程内，可不启用缓存。

### 3.3 目录树、git 与配置的分工（已决）

- **bundle = 外部 git 仓库根**，不是单个 topic 子目录。topic 只是仓库根下的命名空间。
  仓库根含配置、根 `index.md`、单一 `graph.opm.yaml`、缓存；topic 子目录含条目与各自 `index.md`。
  仓库根由 Human 经 `--repo-root` 传入；缺失配置即 ERROR，不回落到 ZAgentic 仓内路径。
- **跨 topic 链接**：条目 id = **相对仓库根的路径去 `.md`**（如 `topic-a/entities/foo`）；边写在仓库根
  单一图文件，跨 topic 边天然无归属问题，不按 source 拆文件（§1.4）。
- **非 git 目录 → ERROR**：`audit` 检查 `git rev-parse`，不是 git 仓库就报错并要求 Human 初始化，
  禁止静默降级为"无版本化的资料库"。
- **配置** = 仓库根的 `.zj-knowledge-bundle.json`（受 git 跟踪、随库迁移），只含相对路径与 topic 清单，
  是 `schema_version` 唯一权威（§1.4）；**ZAgentic 的 tracked 文件内禁写外部绝对路径**。
- **okf_version** 从根 `index.md` 的 OKF 原生字段读（§1.4），不在配置里另造。
- **tree_digest** 只用于缓存新鲜度，覆盖受版本控制的文本文件，排除缓存文件、gitignored 产物与 `.git`。
  它不是"资料库版本号"成员。
- **推翻条件**：若人直接改缓存、不再写 markdown，它就变成事实数据源——但按 §1.4 缓存不被审计，
  这种情况视为误用；解法是事件日志或逐表文本作 SoT，另立切片。

### 3.4 采用 OKF 的哪些契约

| 契约 | 采用 | 理由 |
|---|---|---|
| 唯一必填 `type`，未知类型不得拒绝 | 是 | 最小互操作面，扩展性强 |
| `sources[].id` 作脚注 join key | 是 | 按数组位置归因会在 agent 重写后错指；稳定 id 才能机械校验 |
| `generated.at` / `verified[].at` 比较得 current events | 是 | 防止人确认后代理重写仍冒充已审 |
| trust tier 由 consumer 计算 | 是 | 写成字段或缓存列会随内容变化而腐化 |
| `stale_after` 唯一决定 freshness | 是 | 墙钟判定（裁决 #22）：`generated.at + stale_after < now` → not-fresh；不可解析值不得当新鲜；缺/空 → fresh |
| `status: draft/stable/deprecated` + `superseded_by` | 是 | 生命周期表达完整且成本低 |
| `index.md` / `log.md` 保留文件名且永不作条目 | 是 | 渐进披露，避免把目录当知识 |
| `x-<producer>-<name>` 扩展键 | 是 | `x-zj-opm` 依此命名，与 OKF 未来版本不撞名 |
| markdown 断链允许存在、只 WARN | 是 | 未写出的知识不是 malformed；§1.4 区分于边引用错误 |
| `Attested Computation` 需 `runtime` + `attester` | 暂缓 | 首刀不做数值可信链；但 audit 必须能识别"缺 attester 却声称已验证" |
| OSI+G 语义模型 / Knowledge Catalog aspect | 暂缓 | 属于平台侧契约；OPM 承担本设计的语义层，不得叠床架屋 |

### 3.5 本地落点约束（ADR 0010）

- bundle 根是**非项目产物**：必须由 Human 经 `--repo-root` 传入，禁止默认到 ZAgentic 仓内。
- ZAgentic 仓内 `tmp/` 只作 scratch，永不作为资料库 SoT；不把外部绝对路径写进任何 tracked 文件。
- 若本 skill 自身产生过程材料（草稿、执行夹具、一次性报告），落燃烧区 `docs/burn/zj-knowledge-bundle/<topic>/`：预设为空，收摊即烧——有价值部分按判据 fork 进决策承载层后 safe-delete；不落 `docs/plans/`（该区只存一型进行中计划，ADR 0018）。
- 外部仓库内只写**相对路径**；配置随外部仓库迁移。

### 3.6 信任分级的取舍

只认 `human:` scheme 为 `human-reviewed`；`team:` 只算 `machine-confirmed`（team 名不指向具体人）；
`process:` 与非标准 scheme 均为非人。tier 是 advisory signal，不是访问控制，也不落进缓存。

## 4. Who：角色与责任

| 角色 | 责任 | 拥有的信号 |
|---|---|---|
| Human | 传入外部 git 仓库根、初始化非 git 目录、确认事件、裁定 §7.1 裁决的推翻 | `human:<id>` → 可产生 `human-reviewed` |
| Agent（策展方） | 生成条目、归因来源、构建 OPM 节点/边/OPD 与派生渲染物、维护缓存 | `generated.by`，`process:` / `<producer>/<version>` |
| 机器校验 | 重算 tier、检测过期、检查条目/图文件完整性、OPD/OPL 一致性 | 仅 `audit` 出 `ERROR:` 报告 + 校验类非零退出（§1.4） |
| Consumer | 按 OPD 层级与 bundle 图导航，逐条引用来源 | 必须自己算 tier，不得信硬编码值或缓存列 |

## 5. How：实现轮廓

### 5.1 建议目录与落地同步

```
skills/productivity/zj-knowledge-bundle/     # bucket 与命名已定，见 §7.1
├── SKILL.md
├── bundle-contract.md（拟置于 references/）  # OKF 字段子集 + 本地差异
├── opm-contract.md（拟置于 references/）     # 节点/边/OPD/OPL/Mermaid 模板
├── scripts/
│   ├── curate.py
│   ├── verify.py
│   ├── audit.py
│   └── rebuild_index.py
└── tests/
    ├── test_bundle_contract.py
    ├── test_audit_contract.py
    └── test_opm_graph.py
```

落地为公共 skill 时需同步：bucket README 与顶层 README 的 name-linked 条目、`zj-guide` 技能名、
`docs/architecture` 的 productivity 计数**两处**（`ta-zagentic-overview.md` 的 `| productivity/ | N |`
与 `ta-skill-bucket-productivity.md` 的 `(N entries)`，13 → 14）、ontology 派生图重跑、
`ZJ-CONTEXT.md` 术语。设计页已在 `docs/README.md` 登记 authority-id。

### 5.2 磁盘形状（逻辑模型，非最终 DDL）

**bundle 根** = Human 经 `--repo-root` 传入的外部 git 仓库根。仓库根含配置 `.zj-knowledge-bundle.json`、
根 `index.md`、单一 `graph.opm.yaml`、可选缓存；topic 子目录含条目与各自 `index.md`。

**条目 `.md`**（节点唯一权威）：OKF frontmatter + `x-zj-opm`（`kind`/`id`/`opd_id`/`states`）+ 正文
（派生 OPL 段落与 Mermaid 图）+ sources/generated/verified/status。

**`graph.opm.yaml`**（边与视图唯一权威）：

```yaml
edges:
  # 节点集合不在此声明：扫描条目 .md 中含 x-zj-opm 的文件即得
  # consumption: object → process（存在性变化，无 state 字段）
  - type: consumption
    source: topic-a/entities/raw-material   # kind: object，执行开始时消失
    target: topic-a/processes/assemble      # kind: process
  # result: process → object（存在性变化，无 state 字段）
  - type: result
    source: topic-a/processes/assemble
    target: topic-a/entities/product        # kind: object，执行结束时产生
  # effect: object → process，双向状态语义由 from_state/to_state 承载
  - type: effect
    source: topic-a/entities/order          # kind: object，states: [draft, confirmed]
    target: topic-a/processes/confirm       # kind: process
    from_state: draft
    to_state: confirmed
  # agent: object/state → process（不改变状态，无 state 字段）
  - type: agent
    source: topic-a/entities/clerk
    target: topic-a/processes/confirm
opds:
  - id: topic-a/opds/root
    parent_id: null
    members: [topic-a/entities/foo]
```

**id 统一契约**：`x-zj-opm.id` **必须等于**条目文件相对**仓库根**的路径去 `.md`
（如 `topic-a/entities/foo`）；`graph.opm.yaml` 的 `edges[].source`/`target`/`opds[].members`
一律引用该 id。节点集合由扫描条目得出，不另设清单。这样「条目 ↔ 边端点 ↔ OPD 成员」可机械对账，
跨 topic 不需要第二套协议。

**派生渲染契约**：`opm-contract.md` 定义 OPL 句法模板（object/process/state 与结构/过程连接各一组）
与 OPD→Mermaid 映射；`curate` 从结构化定义生成两者，存条目正文。二者不手写、不作独立输入。
模板变更属于 schema 迁移：提升配置 `schema_version` 并重新生成全部派生文本。

**可选 sqlite 缓存**（非契约）：表 `thing` / `edge` / `opd` / `entry` / `fts_entry`，从目录树重建；
`tree_digest` 不匹配即静默重建。缓存缺失时 consumer 现算，行为等价。

### 5.3 Consumer 规则（必须机械验证）

- `--repo-root` 即 bundle 边界；解析相对路径与 `/` 根路径（根 = 仓库根）两种 in-bundle 形式；
  解析到仓库外的不得从本地系统读取。跨 topic 链接因 id 相对仓库根而天然在 bundle 内。
- 不把 `index.md` / `log.md` 当条目；不因未知 key、未知 `type`、缺 `index.md`、缺 `x-zj-opm` 拒绝 bundle。
  markdown 断链按 §1.4 只 WARN，不拒绝。
- **边引用的节点 id 不存在** → audit ERROR（结构化完整性，区别于 markdown 断链 WARN）。
- 空值、空串、空列表等同缺失；`tags` / `sources` / `verified` 的单标量按单元素列表处理，不按逗号切分。
- 过滤 current knowledge 时排除 `status: deprecated`；遇到 `superseded_by` 应跟随并给出替代条目；
  未知 `status` 值不按 `stable` 处理，显示原值并排除。
- trust tier **只从 current verification events 计算**（`generated` 缺失，或 `event.at >= generated.at`）；
  早于最后变更的验证事件保留为历史，不得计入 tier。
- 逐条归因必须用 `sources[].id` 作脚注 label，不得用数组位置。
- `stale_after` 按墙钟判定（裁决 #22）：`generated.at + stale_after < now` → not-fresh；不可解析值或有
  `stale_after` 却无 `generated.at` 不得当新鲜；缺/空值 → fresh。缺 `runtime` 或 `attester` 不得显示 attested。
- OPD / OPL / Mermaid / 条目 / 图文件是同一模型的表达；结构化定义（条目 + 图文件）是权威，
  OPL/Mermaid 是派生渲染物（§1.4）。手工编辑派生文本导致冲突 → audit ERROR，以结构化定义为准重建。
- 缓存可用性不影响正确性：有缓存走缓存，无缓存现算，结果必须一致。
- 回答必须带来源引用，引用指向 bundle 内条目 id 或外部 source id。
- 外部目录不是 git 仓库、配置缺失或 schema 非法 → audit ERROR，不静默降级。

### 5.4 验证策略（TDD + 防假绿）

先写红测，再实现到绿。最小红态集合（一条测试一个断言主题，失败可定位）：

**契约层**
1. 缺 `type` → `audit` ERROR 且非零退出。
2. `human:` 验证后代理重写正文（新 `generated.at` 晚于 `verified[].at`）→ tier 必须降级。
3. 坏 `stale_after` → 不得判为 fresh。
4. 标称已验证但缺 `attester` → 禁止显示 attested。
5. `x-zj-opm.kind` 不在 {object, process} → audit ERROR；完全不声明 OPM → 按普通 OKF 条目接受。
6. 边引用的节点 id 在条目中不存在 → audit ERROR（区别于 #10）。
7. `status: deprecated` 条目被排除；`superseded_by` 被跟随；未知 status 不当 stable。
8. 验证事件 `at` 早于 `generated.at` → 不计入 tier。
9. 逐条归因用数组位置而非 `sources[].id` → audit ERROR。
10. 按仓库根解析目标不存在的 markdown 链接 → WARN 且不拒绝 bundle（§1.4）。

**OPM 图 / 渲染层**
11. OPD 父子环 → audit ERROR。
12. OPD 断链（子指向不存在的父）→ audit ERROR。
13. 手工编辑 OPL 段落使其与结构化定义冲突 → audit ERROR，重建后 OPL 回模板生成结果。
14. OPL 句法不符合 `opm-contract.md` 模板 → audit ERROR。
15. Mermaid 图不符合 `opm-contract.md` 的 OPD→Mermaid 映射 → audit ERROR。
16. 跨 topic 边写入仓库根单一图文件 → 解析成功；若实现成按 source 拆文件 → 单测失败。

**缓存层（可选，极简）**
17. 缓存缺失或 `tree_digest` 不匹配 → `rebuild_index` 静默重建，输出 `rebuilt`，无 ERROR。
18. 有缓存与无缓存的查询结果一致（缓存只影响速度，不影响正确性）。

**边界与治理层**
19. 外部目录非 git → `audit` ERROR，要求 Human 初始化，不静默降级。
20. 配置 `.zj-knowledge-bundle.json` 缺失或 schema 非法 → audit ERROR，不回落到 ZAgentic 仓内路径。
21. `okf_version` 从根 `index.md` 的 OKF 原生字段读出，与配置无关。
22. `schema_version` 提升 → 派生 OPL/Mermaid 全量重新生成；缓存同步重建。
23. `canary`：注入一个 `human:` 事件后改变行为，若 tier 不变则说明是硬编码，测试必须失败。
24. **反导出 canary**：SKILL.md / scripts 中不得出现 export 刀或客户端 adapter 调用，出现即测试失败。
25. **字段登记 canary**：条目 `x-zj-opm` 或 `graph.opm.yaml` 出现 §1.4 清单外字段 → audit ERROR。
26. **白名单一致性**：`opm-contract.md` 的 `persisted_fields` 与 §1.4 清单不一致 → audit ERROR。
27. 边方向按 `type` 校验（见 §1.4 登记表）：`consumption` 须 object→process、`result` 须 process→object、`effect`/`agent`/`instrument` 须 object→process、`exception` 须 process→process → 方向不符 audit ERROR。
28. `from_state`/`to_state` 出现在非 `effect` 边 → audit ERROR；`effect` 边缺此字段 → audit ERROR；state 值不在 source object 的 `states` 列表中 → audit ERROR。
29. `consumption`/`result` 边带 `from_state`/`to_state` → audit ERROR（存在性变化不是状态变化，ISO 19450:2024）；`state_spec` 是状态限定而非状态变化，不放松本禁令（Amendment 2026-12-24b #40）。
30. `graph.opm.yaml` 出现 `nodes` 字段 → audit ERROR（未登记字段，裁决 #19）。
31. exit code 契约：`audit` 校验失败 → exit 1 + `ERROR:`；`curate`/`verify` 业务失败 → exit 2 且无
    `ERROR:`；`rebuild_index` 成功 → exit 0 + 状态行（裁决 #20）。

`checked == 0` 不得判 PASS；`ERROR:` 伴随 exit 0 视为假绿。除 `audit` 外任何刀输出 `ERROR:` 均视为契约违反。

## 6. 证据与出处

- 性能基准：2026-12-12 本机实测，合成数据（100/1000/5000 条目、约 1 KB 正文/条、约 1.2 边/节点），
  anaconda3 python 3 / PyYAML 6.0.3，中位数；详见 §3.2 表。局限：合成数据、正文长度固定、边分布均匀；
  真实资料库若有超长文档或密集子图，数字会变，但「解析远贵于查询」的量级差不变。
- OPM 标准：**ISO 19450:2024**（Edition 1，现行正式国际标准，取代 ISO/PAS 19450:2015）；
  国标 **GB/T 39470-2020 等同采用 ISO/PAS 19450:2015**，现行且与 2024 版语义兼容；概念由 Dov Dori 提出。
  **本 skill follow 的版本 = ISO 19450:2024**（2026-12-24 口径升级，见 `## Amendment (2026-12-24)`）。
  此前 Human 2026-12-16 裁决 #24 曾 follow GB/T 39470-2020 / ISO/PAS 19450:2015；两版在核心本体、
  四类结构连接、OPD/OPL 双模态与 ECA 控制语义上无实质差异，官方 Foreword 仅列 5 项编辑性/地位变更
  （PAS→International Standard、术语澄清与交叉引用、图表引导语、`may`/`can` 澄清、图表勘误），
  故 #24 结论与契约/实现均不变。
  一手规范以 ISO 官方标准文本与 Dov Dori 著作为准；版本差异核对依据 ISO 19450:2024 官方预览 Foreword。
- 二手中文综述（OPD/OPL 双模态、图查询）：`https://www.uml.org.cn/modeler/202611164.asp`、
  `https://www.edgepedia.org/zh/object-process-methodology`
- Open Knowledge Format v0.3 spec：`https://github.com/open-knowledge-format/open-knowledge-format`（SPEC.md §3–§11）
- 已废弃的旧仓（仅用于确认迁移）：`https://github.com/GoogleCloudPlatform/open-knowledge-format`
- Knowledge Catalog 工具集：`https://github.com/GoogleCloudPlatform/knowledge-catalog`
- WorkBuddy 资料库边界依据：`https://www.workbuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Library/Content-Management`（仅证明其为客户端内能力，不构成依赖）
- 本仓约束：`docs/designs/zj-skill-runtime-closure.md`、`docs/zj-adr/`（ADR 0010 本地持久化）

## 7. 裁决记录

### 7.1 已裁决项（#1–#36 历史关闭；#37 起见补充裁决表）

| # | 裁决 | 结论 | 依据 |
|---|---|---|---|
| 1 | 命名与 bucket | **`zj-knowledge-bundle`，`productivity/`** | 贴 OKF bundle 术语、避开与客户端「资料库」混淆；日常非代码工作流 |
| 2 | bundle 根 | **Human 传入的单个外部本地 git 仓库根；仓库根即 bundle 边界**，topic 为命名空间；非 git → ERROR | 跨 topic 链接图；非 git 报错防假绿；不写绝对路径进 ZAgentic |
| 3 | 跨 topic 链接 | 条目 id = **相对仓库根路径去 `.md`**；边按仓库根解析 | 跨 topic 链接天然在 bundle 内，不引入第二套协议 |
| 4 | WorkBuddy 资料库 | **不在本 skill 范围**：无 import、无 export、无 adapter | 只能在 WorkBuddy 内使用，与 runtime closure / 可迁移冲突 |
| 5 | export 功能 | **删除**：无 export 刀、无导出合同面 | zj 原始分层图无此节点；我曾擅自加入，已撤回 |
| 6 | 权威数据形状 | **节点在条目 `.md`、边与视图在仓库根单一 `graph.opm.yaml`**；每事实只定义一次 | 边无所有者；每 topic 拆文件会让跨 topic 边重新有归属 |
| 7 | 状态表示 | **内联**为 object 的 `states` 列表，不独立成文件 | ISO 19450:2024 中 state 是 object 属性而非独立 thing |
| 8 | OPL / Mermaid 定位 | **纯派生渲染物**，结构化定义唯一权威；手工编辑冲突 → audit ERROR | 权威与派生不能双定；冻结于 §1.4 |
| 9 | sqlite 角色 | **可选缓存**：不进 git、不审计、`tree_digest` 不匹配静默重建；无状态机/tampered/blocked-reason | 实测解析远贵于查询（§3.2），但缓存本身不必抬成审计对象 |
| 10 | okf_version 权威 | 从 bundle 根 `index.md` 的 OKF 原生字段读 | 复用 OKF 已有字段，不另造权威 |
| 11 | schema_version 权威 | 配置 `.zj-knowledge-bundle.json`（git tracked）唯一权威 | 配置可审计，缓存不可作权威 |
| 12 | 断链口径 | markdown 断链 → WARN 不拒绝；**边引用节点不存在** → ERROR | OKF 允许未写出的知识；结构化完整性必须严格 |
| 13 | ERROR 语义 | 仅 `audit` 拥有 `ERROR:` 与校验类非零退出；`rebuild_index` 只输出状态行 | 避免双 audit 行为与假绿 |
| 14 | 外部路径例外边界 | Human 运行时 `--repo-root` 传入，不写死、不进 tracked 文件 | 与 runtime closure 和 ADR 0010 的非项目产物问 Human 一致 |
| 15 | OPM 首刀粒度 | 完整 OPD 层级 + OPL 自动生成 + 结构化定义与派生文本的一致性校验，不做可视化渲染器 | 三元组不足以表达行为，避免退化为标签字典 |
| 16 | 检索形态 | 核心无 sqlite、现算查询；sqlite 仅可选缓存（FTS5） | §3.2 实测：查询绝对耗时可忽略，收益只在冷启动省解析 |
| 17 | 字段登记元规则 | 任何新增持久化字段必须先登记 §1.4，否则 audit ERROR；白名单与登记表须一致 | 阻断「事实双定义」复发，五轮审核的根本教训 |
| 18 | 边的方向与 state 归属 | `source`/`target` 按 ISO 19450:2024 方向存（consumption: object→process；result: process→object；effect/agent/instrument: object→process；exception: process→process）；`from_state`/`to_state` **仅** effect 边可用且取自 source object 的 `states`；consumption/result 是存在性变化、不带 state 字段 | ISO 19450:2024 原文——existence 与 state 正交，无 `non-existent` 状态；agent/instrument 不改变状态；2026-12-24 起为唯一 follow 版本（见 Amendment (2026-12-24)） |
| 19 | `nodes[]` 去留 | **删除**：`graph.opm.yaml` 无 `nodes` 字段；节点集合 = 扫描条目 `.md` 中含 `x-zj-opm` 的文件；出现 `nodes` 字段即未登记字段 ERROR | 「每事实只定义一次」——节点在条目定义、边端点只是引用，第三份清单纯冗余 |
| 20 | exit code 统一码表 | `0` 成功；`1` 校验失败（仅 `audit`，伴 `ERROR:`）；`2` 运行时异常（任何刀，不输出 `ERROR:`）；`curate`/`verify` 业务失败走 `2` | 调用方据码区分校验失败与程序崩溃，不解析文本 |
| 21 | verify 门槛归属 | `experiment.yaml` **不是**公共 `verify` 的门槛：verify 校验任意 OKF bundle；声明仅由 B-route `provider.load_provider_input`/e2e 强制（缺→`E_PROVIDER_INPUT`）。`_core.load_experiment` 死代码删除 | B-route 是执行期内部库表面、不作第 5 刀（PR #373）；S1 把门槛加进公共刀是语义漂移，退回边界 |
| 22 | freshness 墙钟化 | `stale_after` 是从 `generated.at` 起算的时长；`generated.at + stale_after < now` → not-fresh；不可解析或有 stale_after 却无 generated → not-fresh；缺/空 → fresh；单位 h/d/w/m（m=30d）。`now` 可注入、不加 `--now` CLI flag。freshness 与 trust tier 正交 | 原实现只验格式（2024 生成 + 30d 今天仍 fresh）= 假绿；OKF `stale_after` 语义是过期时长 |
| 23 | provenance manifest | 构建期生成 `references/provenance.json`（`provenance/v1`，每条 `file+decision+status+signed_by+signed_at+sha256`）随 skill 发布；`validate_traceability` 只读 manifest（snapshot_dir 接受但从不读），要求 status=resolved + signed_by 非空 + 64-hex sha256；raw snapshots 留 gitignored 区不发布；生成器 `scripts/gen_provenance.py` 是仓库侧 dev 工具 | V3「无凭空规则」在干净安装态必失败（证据不随发布）；build-time inline 模式（AGENTS.md 跨边界共享事实四层） |
| 24 | 派生渲染映射 + schema bump + 结构边四类 | opm-contract 映射表权威：object→`[]`/process→`()`、类型化边标签、state note、opd subgraph、OPL 主语方向（`<process> consumes <object>`）；每 entry 画局部邻域。结构连接按 ISO 19450:2024 四类（补 classification-instantiation），两端 object、方向按 OPL 语义序、audit 特判不套 EDGE_DIRECTION、type 枚举扩展不进白名单。`schema_version` 1→2 是外部配置标记、渲染器不按版本分派、缓存 meta 同步 | 原实现是 stub 且 audit 不校验映射（纸面契约）；推翻需先改 §1.4；用户 2026-12-16 明确 follow GB/T 39470-2020（= ISO/PAS 19450:2015）——**后经升级（2026-12-24）**：follow 版本统一为 ISO 19450:2024，与 2015/国标语义兼容，四类结构连接结论与契约/实现不变（见 Amendment (2026-12-24)）——**后经推翻与核实（2026-12-24b）**：本条的四类结构连接枚举/两端 object/方向特判已由裁决 #37 显式推翻；本条「schema_version 1→2」未在真实 bundle 落地，实物 config 与 cache meta 均为 1，按 #39 升 1→3（见 Amendment (2026-12-24b)） |
| 25 | 网文全文持久化 | 抓取全文升格为 bundle 一等持久化 entry：`sources/<slug>.fulltext.md`（正文含抓取时间/URL/sha256 元信息块），网页过期后仍可回看；**推翻** S1「抓取全文=临时材料非 SoT」旧口径。sha256/时间写正文、不进 frontmatter（不新增白名单字段）。图片/资产不是 entry（text tree 附属） | 需求"网页过期可回看"要求全文持久化随 git 走；沿用裁决 #17 白名单纪律——新事实写正文不造字段 |
| 26 | 图片资产与语义边界 | 有意义图片作二进制资产进 bundle 子目录（`sources/<slug>/assets/`），fulltext 用 markdown 图片语法（alt 文案 + 相对 assets 路径）引用；**哪些图有意义、alt 文案、正文是否截断是语义判断，留 Human/Agent，不机械化**；curl/抓取不进 skill | feedback §2.1 排除项（理解/切分/判断靠语义）；skill 保持 platform-neutral、无网络依赖 |
| 27 | 资产断链口径 | `audit` 对 **bundle 内 assets 引用缺失**升级为 ERROR（存档损坏）；外部 http(s)/`#` 断链仍 WARN（不可控外链）——两种断链语义分离；判据进 §1.4 口径行，不进 persisted_fields 白名单 | 区分"自己库里的资产丢了"与"别人改了外链"；不把不可控外链判成库损坏（沿用裁决 #12 精神） |
| 28 | check-input 失败语义 | 独立 `check-input` 预检：机械项（输入存在/字段齐/资产可达/URL 匹配/正文非空）失败 → **exit 2 + stderr 逐条 `<path>: <problem> → <fix>`**；语义项输出"待确认清单"不判失败；**不输出 `ERROR:`**（与 audit 的 exit 1 分离，裁决 #20） | 用户 Q8 追问"产出不符预期如何显式正确提醒"：失败需 exit code + 定位 + 可执行修复三者齐备；机械可脚本化、语义留人 |
| 29 | ingest→curate 入口收敛 | 新增第 5 刀 `ingest`：接收通用工具已抓 clean md + assets，默认推导 bundle 内相对路径落盘 fulltext entry + 注册资产；`curate` 输入由"raw material"改为"已落盘 entry + graph"（行为不变、仍只读落盘结构）；`--repo-root` 仍 Human 传入，默认推导仅限 bundle 内相对路径 | 修 feedback F-01（curate 输入认知成本）；rw #14 外部路径例外——默认推导不得碰 repo-root；入口收敛为 `ingest→curate` |
| 30 | 源层 source-raw（F-A1 修复） | 抓取产物作为**源**留存：`sources/<slug>.raw.md`，`type: source-raw`，**正规 entry**（合法 frontmatter，被 audit/verify/缓存覆盖）——不是被排除的非 entry；只做轻度清洗（去广告导航）、不做 OPM 切分；**不改 `entries()` 规则**（守"根下皆 entry"不变量，F-A1 因源有 frontmatter 而消失）；fulltext 制品通过共享 `sources[].id` + 正文元信息块 `raw_ref` 绑定源 | zj 裁决：bundle 制品是编译产物、原始物料是源——生产程序升级或物料更改都要从源重生产；`audit` 放行未知 type（契约 "unknown types are accepted"）故无需改规则；源职责"足以重建"、制品职责"对人/Agent 好用" |
| 31 | 从源重编译 + 过期检测 | `ingest --from-raw` 读 `sources/<slug>.raw.md` → 重出 fulltext entry + assets（源→制品可重复链）；`verify` 比对 raw sha256 与 fulltext 元信息块 sha256，不一致 → 输出"制品过期需重编"**advisory 提示**（非 ERROR、不落字段/缓存列）；`--from-raw` 仍归属 `ingest` 一个刀、不新增公开刀 | 兑现 zj 理由 2/3（升级/改料后重生产）：留源不用=死数据；过期检测机器可判但保守为 advisory（守 trust tier 不落字段纪律） |
| 32 | 图片清单 + Human 标注加工（F-A2） | 抓取侧产出 `images.json`（url / imgIndex / 上下文 / 缩略图），skill 只定义 schema 并校验（抓取在 skill 外、守 #26）；以**表格形式**呈现、Human 勾选 A 丢弃 / B 保留原图 / C 转 md 表格；标注是**过程性决策、不持久化**——产物固化进 source-raw（A 丢弃、B 保留为 assets、C 表格转写进正文），标注记录留材料目录（bundle 外）用完即弃 | zj：AI 语义标注 ROI 低、召准率有瓶颈，做不好不如不做（留白，不引入 suggested_label）；标注产物=加工后的源，不是 annotations.json（砍掉多余中间人）；源→原始物料低频可重标、原始物料→制品高频不接触标注（三段式拆解） |
| 33 | C 类表格图转录 | 表格图（载体无意义）由 AI 转录为 markdown 表格 + Human 核对后替换原图，不保留原图资产；表格转录属**结构化提取**非语义分类，ROI 与 A/B 判断不同——这是 AI 参与的唯一图片环节 | zj Q5=A：表格转录比"图是否有意义"客观、可核对；Human 仍是权威（核对门），守"语义判断留 Human"精神 |
| 34 | 本地 HTML 清单解析入 skill（F0 生产者缺口） | 抓取侧（WebFetch）静默丢图，`images.json` 实际无人产出。skill 内新增从**已落盘本地 HTML** 解析 images/v1 清单的确定性能力（`data-src`→有序 imgIndex/url/context/thumb），只读本地文件、不发网络请求、不依赖 sips；P1 prompt 硬契约要求抓取侧报告"原文 N 图 / 已含 M 图"，静默丢图视为失败。`images/v1` schema 不变（已含 thumb）；**解析本地 HTML ≠ 抓取**，不翻裁决 #26 的平台中立/无网络边界 | 2026-12-17 E2E 实证：WebFetch 54 图全丢（TC-A1-02），临时脚本逐 token 补出 54 条 manifest（A7）；来源 `plan.knowledge-bundle-ingest/v2.md` D-5。解析=本地文件操作守 #26；不新增字段守 #17 白名单 |
| 35 | 交互产物模板化（推翻 #32 的 Q4=A widget 优先） | 推翻 #32 落地表中的"widget 表格 + 口答兜底"路径：实跑 `TC-A8-02` 证伪 widget 勾选回读（DOM 状态代理不可见），改为**可编辑 HTML/text 模板 + 决策串/修正包导出**为唯一路径；标注页与转录复核页模板固化在 skill 内（`references/templates/`），非每次临时生成；未勾选阻塞不变、AI 不得预标注/`suggested_label`、Human gate 不设下降指标。模板是 agent 展示能力，非 skill 机器校验契约 | 推翻条件：实跑 `TC-A8-02`/`TC-A10-01` 证明 widget 勾选不可回传、可编辑 textarea + 导出串才闭环；#32 其余（Human-only、标注不持久化、产物固化进 source-raw）全部保留。来源：`plan.knowledge-bundle-ingest/v2.md` D-7 |
| 36 | 正式过程编排（第 7 刀 `orchestrate`） | 新增第 7 个公开刀 `orchestrate`：subprocess 串六刀成默认摄入链 `check-input → [GATE image] → ingest --emit-raw → [GATE model] → curate → verify → audit → rebuild_index`；两道 gate **硬阻塞但只做机械检查**（图片材料目录决策串覆盖全部 imgIndex；建模看 source 归属 `sources[].id == src-<slug>`），判断内容仍归 Human/Agent。**不推翻** #15/#26/#32/#35（不自动标注/不建模/不抓网页）；gate 阻塞 exit 2 + 修复提示、无 `ERROR:`（沿用 #20/#28 码表，不新增码）；不落编排状态、不新增 frontmatter 字段、不动白名单；`verified` 事件不参与 gate。过程编排 topic 的唯一权威见本文 §8.9 | zj 2026-12-20 经 `/zj-grilling` 三轮定案（Q1=B 改写现状文档为统一权威、Q2=A 新增第 7 公开刀、Q3=A gate 硬阻塞、Q7=A 现场检查不落状态、Q8=A 复用 exit 2、Q9=A subprocess seam、Q10=A 保留 supporting + 同一权威）；直接回应 feedback F-01"用户以为自动建库会落空"——现在有明确入口，但 gate 仍守 Human 语义边界 |

### 7.2 剩余开放问题

**无历史开放问题。** §7.1 的 #1–#36 历史裁决覆盖原 5 个开放问题、grilling 追问、五轮审核新增项，2026-12-16
契约收紧增补的 #21–#24（来源：`plan.zj-kb-contract-hardening`）、同日网文存档产品化增补的
#25–#29（来源：`plan.kb-webpage-ingest`），2026-12-17 F-A1 经 form-③ 派生增补的 #30–#31
（来源：finding 0 + `/zj-grilling` Q1–Q7'），同日 F-A2 派生增补的 #32–#33
（来源：finding 1 + `/zj-grilling` Q1–Q8 + `image-annotation-protocol.md`），2026-12-18
ingest E2E 复盘派生增补的 #34–#35（来源：`plan.knowledge-bundle-ingest/v2.md` D-5 / D-7），以及
2026-12-20 正式过程编排增补的 #36（来源：`/zj-grilling` Q1–Q10，权威落点本文 §8.9），全部关闭。
2026-12-24 全标准对齐经 `/zj-grilling` Q1–Q11 定案并显式推翻 #24，新增裁决 **#37–#42** 单列于 `## Amendment (2026-12-24b)` 的补充裁决表；同日两项执行期偏差收编新增 **#43–#44** 单列于 `## Amendment (2026-12-24c)`；#1–#36 历史内容不改写。
实现时若需推翻任一项，必须在 §7.1 增补新裁决并说明推翻条件，不得静默漂移。口径变更先改 §1.4。

## 8. 实现落地回灌（2026-12-12）

本节记录已实现产物相对本设计的**事实状态与偏差**，不改变 §1.4 口径表、也不新增裁决。裁决仍以 §7.1 为准；实现细节以 skill 内的 `SKILL.md` 与 `references/` 为准。

### 8.1 产物形状（2026-12-12 基线快照）
公共 skill `skills/productivity/zj-knowledge-bundle/` 当时已实现：`SKILL.md`、`references/bundle-contract.md`、`references/opm-contract.md`、`scripts/{_core,curate,verify,audit,rebuild_index}.py`（共享核心 `_core.py` 承载 §1.4 登记表和校验引擎）、`tests/{_fixture,test_bundle_contract,test_opm_graph,test_audit_contract}.py`。§5.1 的目录建议落地，多出的 `_core.py` 是当时四刀共用规则单一源，未违反任何裁决。**当前产物形状以 §8.8 为准**（本段仅记录 2026-12-12 历史基线，不再随后续增刀更新）。

### 8.2 验收实测
- §5.4 的 31 条红测先全 FAIL、实现后全绿（`unittest discover`，anaconda3 python）。
- exit 码表（裁决 #20）：实测 audit 校验失败 `1` + `ERROR:`；`curate`/`verify` 业务失败 `2` 无 `ERROR:`；`rebuild_index` 成功 `0` + `rebuilt`。
- `persisted_fields` 白名单 16 字段，与 §1.4 登记表逐字段一致（含 `parent_id`/`members`，无 `nodes`）。**（历史基线；现行 25 字段见 `## Amendment (2026-12-24c)` §C）**
- 端到端演练（真实外部 git 仓库）：curate→verify→audit(0)→rebuild(0)；手改派生文本后 audit exit 1；curate 还原后 audit 0；删缓存后 `verify` 结果一致。

### 8.3 执行期偏差（均为实现层修复，非设计翻转）
| 项 | 偏差 | 处置 |
| --- | --- | --- |
| 验收 #19 | 冻结 Plan 的 S2 三票编号合计 30，漏掉本设计 §5.4 第 19 条（非 git 目录 → audit ERROR） | 走 `.mod.jsonl`（`source_why_what=US-git-gate`）补到 S2.3，未原地改 Plan；#19 现已实现并测试 |
| 红测假绿 | 脚本未实现时 stdout 为空，`assertNotIn(x, stdout)` 误过——测试在实现前"绿"违反 §5.4 | fixture 加 CLI seam 存在性守卫，确保实现前全红 |
| #31 覆盖 | 测试名义覆盖 exit 码表但漏 `curate`/`verify` exit 2 | 补两条断言，record 进 `.diff.jsonl` |
| 缓存入库 | 设计裁决 #9 要求 sqlite 缓存「不进 git」，演练发现缓存作为 untracked 暴露 | `rebuild_index` 幂等追加缓存名到外部仓库根 `.gitignore`（只写相对路径，合 ADR 0010）；test_17 锁定 |
| V5 基线 | 验收页写 prose WARN ≤ 68，实况基线为 76（含冻结 plan 指向 skill 目录的结构性相对路径） | 不属缺陷；记 `.diff.jsonl` 待 ontology pass 裁决，未改冻结 Plan |

以上偏差（2026-12-12 批次）均落在**实现与验收执行层**，当时 §1.4 的口径与 §7.1 的 20 项裁决无一被推翻；2026-12-16 的契约收紧另见 §8.4（新增 #21–#24）。过程材料（spec / 冻结 Plan / mod / diff / finding 证据）按 ADR 0010 于 closeout 后清理，其持久语义已回灌至本节与 skill 契约文件。

### 8.4 契约收紧落地（2026-12-16，裁决 #21–#24）

本节是 `plan.zj-kb-contract-hardening` 的持久语义回灌——该 Plan 的冻结 md + mod/diff + dp 状态图
carrier 于 closeout 清理，**本节是其唯一长期落点**。四项裁决均已实现并通过 TDD 红-绿：

| 裁决 | 落地事实 | 验证锚点 |
|---|---|---|
| #21 verify 门槛归属 | `verify.py` 不再读 `experiment.yaml`；`_core.load_experiment` 删除；声明仅 `provider.load_provider_input`/e2e 强制；bundle-contract §Experiment 改述 | 缺 declaration → verify exit 0 / provider `E_PROVIDER_INPUT`；test_experiment_declaration 4 条 |
| #22 freshness 墙钟 | `_core.freshness(fm, now=None)` 按 `generated.at + stale_after < now` 判定；单位 h/d/w/m；缺/空 fresh、不可解析/无起点 not-fresh；now 可注入无 CLI flag | test_freshness 8 条；端到端旧日期 + 30d → not-fresh |
| #23 provenance manifest | `references/provenance.json`（provenance/v1，8 条，随 skill 发布）；`scripts/gen_provenance.py`（仓库根 dev 工具）byte-equal 生成；`validate_traceability` 只读 manifest、校验签名与 sha256，去 skipTest | test_harness_rules 10 条；干净安装态 strict through |
| #24 渲染映射+结构边+schema | `render_derived` 全映射（方/圆节点、边标签、state note、subgraph、OPL 主语方向）；四类结构边两端 object 特判；`schema_version` 1→2 外部标记、渲染不分派、cache meta 同步 | test_render_mapping 8 条 + StructuralLinks 2 条；端到端 curate→audit 0→手改 1→还原 0 |

验收基线（closeout 时实测）：**91 tests 全绿**；runtime-closure 0 ERROR/0 WARN；dangling refs 0 link；
端到端（真实外部 git bundle，schema 2）curate→verify→audit→rebuild_index 全 exit 0、checked:5、
手改派生 → audit 1 + ERROR → curate 还原 → audit 0。标准基线：**ISO 19450:2024**（closeout 时实测基线为 GB/T 39470-2020；2026-12-24 口径升级，语义兼容、结论不变）。

> **closeout 顺序铁律（V10）**：必须先完成本节回灌，才允许清理 `docs/plans/zj-to-plan/zj-kb-contract-hardening/`
> 的冻结 Plan + 两个 jsonl + dp carrier。顺序颠倒 = 语义随过程材料丢失。

### 8.5 网文全文存档落地（2026-12-16，裁决 #25–#29）

本节是 `plan.kb-webpage-ingest` 的持久语义回灌——该 Plan 由 `/zj-grilling` 的 9 问设计树收敛、
`/zj-to-plan` 冻结，dp 状态图 4 task / 18 ticket；closeout 清理后**本节为唯一长期落点**。
五项裁决均已实现并通过 TDD 红-绿：

| 裁决 | 落地事实 | 验证锚点 |
|---|---|---|
| #25 全文持久化 | `scripts/ingest.py` 落 `sources/<slug>.fulltext.md`（`type: source-fulltext`，一等 entry），URL/抓取时间/sha256 写正文元信息块（不动白名单） | test_ingest 5 条；默认路径/幂等/撞 slug |
| #26 图片资产+语义边界 | assets 复制到 `sources/<slug>/assets/`（非 entry，仅 `.md` 被扫）；哪些图有意义留 Human/Agent；skill 无网络 | ingest test_05；feedback §2.1 排除项 |
| #27 资产断链 ERROR | `_core.audit_bundle` 断链检查：`assets/` 内缺失 → ERROR，外链 http(s)/`#` 仍 WARN/skip | test_assets_audit 4 条 + 断链回归 24 条 |
| #28 check-input 失败语义 | `scripts/check_input.py`：机械失败 exit 2 + `<path>: <problem> -> <fix>`，无 `ERROR:`；语义项 stdout 待确认清单 exit 0 | test_check_input 5 条 |
| #29 入口收敛 | SKILL.md 动作表四→六（ingest/check-input 公开刀），curate 输入改"已落盘 entry + graph"；B-route 仍为内部库表面不作公开刀 | SKILL.md grep 6 actions + 无旧措辞 |

验收基线（本批次实测）：**105 tests 全绿**（原 91 + 新增 14）；runtime-closure 0 ERROR/0 WARN；
dangling refs 0 link。冻结 Plan 的 S2 红测示例用字面 markdown 图片语法，被 dangling-checker 误判为
断链 → 改文字描述，并按纪律写 `.mod.jsonl`（`source_why_what=D-image-asset`）记录，验收标准本身未变。
> **closeout 顺序铁律**：必须先完成本节回灌，才允许清理 `docs/plans/zj-to-plan/kb-webpage-ingest/`
> 的冻结 Plan + 两个 jsonl + dp carrier。

### 8.6 源层修复落地（2026-12-17，裁决 #30–#31，F-A1 经 form-③）

本节是 finding 0（F-A1）经 `/zj-grilling` Q1–Q7' 收敛、在当前 dp carrier 以 form-③
（`dispose_finding` → `task add --derived-from-finding 0`）派生新 task 的持久语义回灌。
两项裁决均已实现并通过 TDD 红-绿：

| 裁决 | 落地事实 | 验证锚点 |
|---|---|---|
| #30 源层 source-raw | `ingest --emit-raw` 落 `sources/<slug>.raw.md`（`type: source-raw` 正规 entry，轻度清洗、不切分）；fulltext 以共享 `sources[].id` + 正文 `raw_ref` 绑定源；**不改 `entries()` 规则**，`audit` 放行未知 type（F-A1 消失） | test_source_layer 4 条（raw 合法 / audit 0 ERROR / from-raw / raw_ref） |
| #31 重编译 + 过期检测 | `ingest --from-raw <id>` 从源重出 fulltext；`verify` 比 raw prose sha256 与制品记录值，不符输出 `STALE:` advisory（不落字段/缓存、非 ERROR） | test_05 + 双向探针（对齐无误报 / 改动必报） |

验收基线：**110 tests 全绿**（105 + 新增源层 5）；dangling refs 0 link。
执行期偏差（均记 `.diff.jsonl`）：冻结 Plan 与 e2e-findings 的字面图片语法两次被
dangling-checker 误判 → 改文字描述（验收标准未变）；红测 setup 曾把材料放 bundle 根内导致
假失败 → 修正为 bundle 外（决策 #30 材料外置，断言意图未变）；本机 sitecustomize 劫持
`os.mkdir` 使 `mkdir(exist_ok=True)` 抛 EEXIST → ingest 改用 `_mkdir()` 预检规避。
> closeout 顺序铁律：本节回灌完成后才允许清理 `docs/plans/zj-to-plan/kb-webpage-ingest/`。

### 8.7 图片标注切片落地（2026-12-17，裁决 #32–#33，F-A2 经 form-③）

本节是 finding 1（F-A2）经 `/zj-grilling` Q1–Q8 收敛、在当前 dp carrier 以 form-③
（`dispose_finding` → `task add --derived-from-finding 1`）派生新 task 的持久语义回灌。

| 裁决 | 落地事实 | 验证锚点 |
|---|---|---|
| #32 图片清单 + Human 标注 | `check-input` 机械校验 `images.json`（schema=images/v1、必需字段、imgIndex 唯一）；`references/image-annotation-workflow.md` 记录 agent 侧 A/B/C 勾选流程（**可编辑 HTML/text 模板 + 导出决策串**为唯一路径，见裁决 #35；原 widget 表格 + 口答兜底已被推翻）；**标注不持久化**——产物固化进 source-raw，临时决策随材料目录（bundle 外）丢弃 | test_images_manifest 5 条 + check_input 回归 5 条 |
| #33 C 类表格转录 | C 类表格图由 AI 转录 md 表格 + Human 核对后写进正文、不保留原图；是唯一 AI 参与的图片环节（结构化提取非语义分类） | workflow 文档 Human 核对门（非机械化，文档锚） |

关键裁决：不引入 AI 预标注 / `suggested_label`（zj：做不好不如不做，属"源如何加工成原始物料"
的更大独立问题）；砍掉 annotations.json 中间人（标注产物=加工后的源，非独立记录）；
三段式链路（源→原始物料低频可重标、原始物料→制品高频不接触标注）与 F-A1 的 `--from-raw` 咬合。
验收基线：**115 tests**（110 + 新增 images 5）；dangling refs 0 link。
> closeout 顺序铁律：本节回灌完成后才允许清理 `docs/plans/zj-to-plan/kb-webpage-ingest/`。

### 8.8 清单解析与模板化落地（2026-12-18，裁决 #34–#35）+ 当前产物基线（2026-12-20 核对）

本节补齐 §7.1 中 #34/#35 长期落点，并把 §8.1 的历史快照更新到当前代码事实。两项裁决均已实现：

| 裁决 | 落地事实 | 验证锚点 |
|---|---|---|
| #34 本地 HTML 清单解析 | `scripts/build_images_manifest.py` 读已落盘 HTML 的 `data-src`，产出有序 `images/v1` 清单（imgIndex/url/context/thumb）；只读本地、不发网络、不依赖 sips | test_images_manifest_builder 8 条；test_e2e_v2_chain 跨 CLI seam 3 条 |
| #35 交互产物模板化 | `references/templates/{annotation-template,review-template}.html` 固化标注页/转录复核页；决策串导出为唯一回传路径；`image-annotation-workflow.md` 已按 #35 改写（widget 路径退役） | 文档锚（模板是 agent 展示能力，非机器校验契约） |

**当前产物基线（2026-12-20 逐文件核对，替代 §8.1 的 2026-12-12 快照）**：

- 公开刀 7 个：`orchestrate`（#36）/ `check-input` / `ingest` / `curate` / `verify` / `audit` / `rebuild_index`（与 §2.3 七动作表、SKILL.md "seven actions" 一致）。
- `scripts/` 共 **13 个 `.py`**：`_core` + 7 公开刀 + 4 个 B-route 内部库（`provider`/`harness_rules`/`evaluate`/`e2e`，非公开刀，裁决 #21）+ `build_images_manifest`（#34 材料准备，非公开刀）。
- `references/` 3 个契约页（`bundle-contract`/`opm-contract`/`image-annotation-workflow`）+ `provenance.json` + `templates/` 2 个 HTML。
- `tests/` 共 **19 个 `test_*.py`、148 个测试方法**（2026-12-21 `cd tests && python -m unittest discover -s .` 全绿，anaconda3 python3；含 B-route、E2E chain 与 orchestrate 测试；§8.2–§8.7 各批次的测试数均为当时快照，不累加为当前总数）。
- 过程编排的唯一权威见本文 §8.9（本快照计数已含 #36 新增的刀与测试）。

### 8.9 正式过程编排（2026-12-20，裁决 #36）——本 topic 唯一权威

> 过程编排 topic 的所有设计陈述只在本节维护；其他文档（evaluation/the-life/SKILL）只保留一行引用。
> 本节由原 `process-orchestration.md` 归并而来（2026-12-20 审查后决定单页权威，避免两段文档重复陈述）。

**链与命名**：新增第 7 刀 `orchestrate --repo-root <root> --material-dir <dir> --url <url> [--slug <slug>]`，用 subprocess 串六刀成默认**摄入链**：
`check-input → [GATE image] → ingest --emit-raw → [GATE model] → curate → verify → audit → rebuild_index`。
"摄入链"区别于 B-route `e2e.py` 的"决策链"（`raw→decisions` envelope 的 generate/replay）——是两个不同概念。六个 action 仍平级可单独调用，`orchestrate` 是可选便利入口、不废除独立用法。

**两道强制 gate（硬阻塞，只做机械检查）**：Gate 只判"Human/Agent 有没有做"，判断内容仍归 Human——守住裁决 #15/#26/#32/#35。

| Gate | 机械判据 | 放行条件 |
|---|---|---|
| 图片标注 | `<material>/images.json`（存在且非空） | `<material>/image-decisions.txt` 含 A/B/C 决策串（格式 `A:2,9 B:4 C:5`），覆盖每个 `imgIndex` |
| OPM 建模 | bundle 内 | 存在带 `x-zj-opm` 的 entry，其 `sources[].id` == `src-<slug>`；slug 推导复用 `ingest.slug_from_url` 保证一致 |

- 无 `images.json` 或清单为空 → 图片 gate 自动跳过（纯文本文章，#28）。
- 决策串不进 bundle：随 material 目录（bundle 外）用完即弃（#32"标注不持久化"）。
- 不落编排状态：建模 gate 用 source 归属判定，不依赖持久化基线；不新增 frontmatter 字段、不动 16 字段白名单；`verified` 事件不参与（advisory tier 信号，#21/#31）。
- PyYAML 缺失时 fail loud（与 `_core` 一致），不静默降级使 gate 恒阻塞。

**决策应用（#32/#35 step 4，2026-12-21 补齐）**：gate 放行只证明决策串覆盖完整，**不等于决策已生效**——当日实战暴露「`B:1–12` 勾选后图片未进 bundle」的假绿。orchestrate 在 image gate 放行后、ingest 前机械应用 A/B/C：

| 决策 | 机械动作 | 落点 |
|---|---|---|
| A 丢弃 | 删除正文已有的该图引用，不复制图片 | 无 asset |
| B 保留 | 复制 `material/<thumb>` → `material/.orchestrate-assets/img-N.ext`，在正文原图位（images.json `context` 的 after 锚点，即图注前）插入 markdown 图片引用 `![图N]`，目标为 `<slug>/assets/img-N.ext` | `ingest --assets` 落到 `sources/<slug>/assets/` |
| C 转表格 | 要求 material 目录 `transcriptions/` 下的 `img-N.md`（agent 转录 + Human 审核的产物）并插入正文；原图不保留 | 表格进入 source，无 asset |

- 产物写 material 目录内的 `fulltext.annotated.md`（原始 `fulltext.md` 不改），ingest 消费 annotated 版；staging 每次重建，重入不累积引用。
- 判断内容仍归 Human/Agent：orchestrate 只搬运字节和已决定的文本，不判图、不自动转录（#26/#32/#33）。B 缺图片文件或 C 缺转录文件 → exit 2 + 修复提示，不静默丢图。锚点找不到 → 追加正文末尾并 stderr 警告。
- 决策串、转录、staging、annotated 全在 bundle 外 material 目录，随 material 丢弃；不进 bundle、不新增字段（#32「标注不持久化」）。

**失败与退出码**：gate 未满足或决策应用失败 → exit 2 + `<path>: <problem> -> <fix>` 修复提示、无 `ERROR:`（audit 独占，`#13/#20/#28`）；下游 action 退出码原样透传（audit 的 `1` 也透传）；exit code 表仍是冻结 #20 三值，不新增码。

**幂等**：每次调用重扫当前状态；已落地的 source/fulltext 由 `ingest` 幂等覆盖，gate 重判，已完成步骤不重复报错；编排状态不落盘。

**落地与验证**：`scripts/orchestrate.py` + `tests/test_orchestrate.py` 15 条（gate 阻塞/放行/幂等/slug 一致性/fail-loud/exit 码/离线不变量 + A/B/C 决策应用的 5 条），红-绿-重构落地；skill 全量 132→142→148 tests OK（2026-12-21 补 A/B/C 应用后）；ontology extract/validate 无阻断、dangling 0 link。SKILL.md 六→七动作、本文 §2.3/§7.1/§7.2 同步。

## Amendment (2026-12-23) — 三层目录分离、源/制品定义与 inprogress 隔离

本 Amendment 是 **bundle 三层 layout、源与制品定义及关系、四项决策 ID 与理由、inprogress 产物清理口径** 的唯一权威；后续会话直接以本节为准，不再重启 `/zj-grilling`。旧 §1.4、§2.3、§7.1 与 §8 中 `sources/<slug>.*`、`root/graph.opm.yaml` 与「根下皆 entry」的路径口径由本节整体替换，不做 legacy 兼容映射。

### A. 三层目录树与归属判据

```
<bundle-root>/
├── opm-finished-products/          # [制品] 可从源重编译，随重建变更
│   ├── graph.opm.yaml              # 38 条边 + 4 个 OPD（唯一图文件）
│   ├── <topic>/{entities,processes}/*.md   # 37 个 OPM 条目（x-zj-opm + derived 块）
│   └── <topic>/<slug>.fulltext.md  # Layout B：fulltext 落在对应 topic 目录
├── source-raw/                     # [源] 不可变上游事实，不随重建变更
│   ├── <slug>.raw.md               # type: source-raw
│   └── <slug>.assets/img-N.png     # 被 fulltext 直接引用的资产
├── inprogress/                     # [过程/临时] 物理位于 bundle 根内、gitignored
│   └── cache/.zj-kb-cache.sqlite3  # 过程缓存；不进 entry 扫描、不进 tree_digest
├── index.md / .gitignore / .zj-knowledge-bundle.json   # 留根配置，非 entry
```

归属判据（两个正交问题）：**会不会随重建变更**（否 → 源；是 → 制品/过程）与**是否被制品直接引用**（是且不可重建 → 源资产；否 → 过程产物）。因此 `inprogress/` 下 21 张零引用缩略图、缓存、material、images.json、annotations.json 均属过程区；`source-raw/` 下 35 张全被 fulltext 引用的资产属源。

### B. 源与制品的定义及关系

- **源** = 足以重建的不可变上游事实：`source-raw/{slug}.raw.md` + `source-raw/{slug}.assets/`。raw 保留 `> ` 引用行原位，不切分 OPM。
- **制品** = 对人/Agent 好用且可从源重编译：`opm-finished-products/` 下的 OPM 条目、`graph.opm.yaml`、4 个 `{topic}/{slug}.fulltext.md`。fulltext 把 `> ` 引用行提到顶部 meta 块。
- **绑定锚**：fulltext meta 块的 `> raw_ref: source-raw/{slug}.raw` 与规范化正文 `sha256`。`_core.normalize_prose()`（去 frontmatter + 剥离全部 `> ` 行 + 资产 URI 规范化 + 去首尾空行）是 `ingest` 写 sha256 与 `verify` 比对 sha256 的唯一口径；源与制品可比且无假 `STALE:`。
- **Layout B 图片相对路径**：fulltext 位于 `opm-finished-products/{topic}/`，到 `source-raw/{slug}.assets/` 为 `../../source-raw/{slug}.assets/img-N.png`；raw 位于 `source-raw/`，用 `{slug}.assets/img-N.png`。资产路径仅作正文相对路径改写，不新增持久化字段（守 16 字段白名单）。
- **路径单一权威**：`_core.GRAPH_PATH = "opm-finished-products/graph.opm.yaml"`，`_core.is_entry_path()` 是 5 处 `*.md` 扫描的唯一权威；全树扫描（`tree_digest` / `authority_digest` / `stat_signature`）统一排除 `inprogress/`。`_core.load_graph` 不再静默容忍新图缺失（缺失即空图须在 S9/S10 用 38 边/4 OPD 断言兜底）。

### C. 决策 ID、翻案登记与清理口径

| 决策 ID | 结论 | 理由 |
|---|---|---|
| `Q7′=B` | `graph.opm.yaml` 移入 `opm-finished-products/`，同步改 `_core.load_graph`、契约与测试；不考虑 legacy 数据，制品全量批量重生成 | 图属于制品而非根级特权文件；兼容映射会让双口径长期并存 |
| `Q8=B` | `inprogress/` 留在 `zagentic-kb/` 根内、gitignored，改扫描排除前缀 | 「整体目录的隐式事务性」收益 > 损益；过程文件与权威文件同处一仓便于整体同步与审视 |
| `Q9=A` | `ai-native/sources/ainmm-article.md` 独有元数据先并入 `source-raw/ainmm.raw.md`，再删卡 | 独有事实（标题/作者/发布时间/摄入方式/全文存档指针）不因迁移永久丢失 |
| `Q10=A` | `asset-uri` 仅正文相对路径改写，不新增持久化字段 | 守 16 字段白名单，避免为路径形态新增字段 |

**翻案登记（显式，非静默接受）**：§7.1 裁决 #30「不改 `entries()` 规则 / 根下皆 entry」被 `Q8=B` 翻案。新口径：`inprogress/` 物理位于 bundle 根内、gitignored，由 `_core.is_entry_path()` 从 entry 扫描排除（同时排除根 `index.md`/`log.md` 与点开头路径段）；纠正旧 layout 注释中「bundle 外」的措辞。Q7′/Q8/Q9/Q10 与 Layout B 均属 zj 2026-12-23 正式裁决。

**inprogress 产物清理口径（不作为 legacy 保留）**：`biz-req-agent` 无对应 topic、AINMM 双 source id（`src-ainmm` vs `src-ainmm-wechat`）、21 张零引用缩略图，均为早期未隔离/未及时清理的 inprogress 产物。逐项删除 `biz-req-agent` 全套 44 个文件（1 raw + 1 fulltext + 21 assets + 21 thumb）、删 `ai-native/sources/ainmm-article.md`（Q9=A 并入独有元数据后）、删 3 个 `.DS_Store`；重生成统一 `src-ainmm`。清理后权威区 + 过程缓存合计 85 文件（133 − 48）。

## Amendment (2026-12-24) — OPM 术语权威与 ISO 19450:2024 版本口径

**状态**：2026-12-24 zj 经 `/zj-grilling` Q1 / Q1′ / Q2 / Q2b / Q3 / Q4 / Q5 定案；本 Amendment 是 OPM 术语与标准版本的唯一现行口径，替换 §1.3 旧表述、§2.2 分层图对应行与 §6「follow GB/T 39470-2020 / ISO/PAS 19450:2015」的旧 follow 版本声明。本 Amendment 不新增裁决编号，§7.1「共 36 项，全部关闭」保持历史计数不变。

### A. 版本裁决

- **以 ISO 19450:2024 为唯一引用标准**（Q1=B / Q1′=B1），取代此前裁决 #24 中 follow 的 GB/T 39470-2020 / ISO/PAS 19450:2015；#24 的历史依据原文保留，另加「后经升级」注记。
- **两版语义兼容，零契约/实现改动**：ISO 19450:2024 官方 Foreword 明列 5 项主要变更——PAS → International Standard、澄清已定义术语并增加交叉引用、为图表增加引导语、澄清 `may`/`can` 用法、修正图表已识别错误——不含本体、连接类型或 OPD/OPL 语义变更。四类基本结构关系（aggregation-participation / exhibition-characterization / generalization-specialization / classification-instantiation）在 ISO/PAS 19450:2015 §10.3 已存在并由 2024 版继承，Annex A 的 OPL EBNF 与 ECA 控制语义亦一致；GB/T 39470-2020 现行有效且等同采用 2015 版。故 #24 四类结构连接、`EDGE_DIRECTION`/`STRUCTURAL_TYPES` 枚举与 audit 实现均不变。
- 二手站点所称「2024 新增 EBNF / 全面语义修订」与官方 Foreword 及 2015 版目录不符，不采信。

### B. 术语权威

- §1.3 直接删除 zj 的三元组口语表述及「对齐而非推翻」保留条款，不留历史注记；§2.2 分层图同一行同步删除（Q2=A / Q2b=A），全仓不再保留该三元组措辞。
- §1.3 以 ISO 19450:2024 定义为唯一术语权威：Thing = Object | Process；State 是 Object 属性而非并列实体；existence 与 state 正交；连接分过程/使能/控制/结构四类；OPD 与 OPL 语义等价双模态。§1.4 口径表与字段登记表的工程落点不变。

### C. 波及范围与登记

- design.md 全量版本引用自洽（Q3=B）：§1.2、§1.3、§1.4、§3、§5 禁令 29、§6、§7.1 #7/#18/#24、§8 验收基线统一收敛到 ISO 19450:2024；#18/#24 依据栏与 §8 基线处保留历史事实并注明升级。
- skill 侧注释与契约说明同步（Q3=C）：`SKILL.md`、`references/opm-contract.md`、`scripts/_core.py`、`tests/test_render_mapping.py`、`tests/test_opm_graph.py` 中的版本标注统一为 ISO 19450:2024，零行为代码改动、零语义漂移。

### D. 代码实现对齐 ISO 19450:2024（同日后续核验，TDD 红-绿）

以 ISO 19450:2024 官方预览 §3 术语定义与 §9/§10 目录为判据核验 `_core.py`，修正以下语义违背（不改 16 字段白名单、不改四类结构连接枚举）：

| 标准条款 | 缺陷 | 修正（代码 / 契约） |
|---|---|---|
| §3.20 event link、§3.10 condition link | `event`/`condition` 无任何方向校验 | `EDGE_DIRECTION` 补 `event`/`condition`: object→process，`audit_bundle` 强制校验 |
| §3.3 affectee、§3.16 effect、§3.69 object state | `process` 节点允许携带 `states`；process 有 states 违背「state 是 object 属性」 | `audit_bundle` 对 `kind == process` 且含 `states` 报 ERROR；`opm-contract.md` 同步 |
| §3.16 effect 是状态变化 | `effect` 允许 `from_state == to_state`（无状态变化） | `audit_bundle` 对相同起止态报 ERROR；`opm-contract.md` 同步 |
| §3.14 control modifier / §9.5、OPL 双模态 | `event`/`condition` 派生 OPL 输出非标准 `event: src -> tgt.` | `_opl_for_edge` 改 `<object> triggers <process>.` / `<process> occurs if <object> exists.`；`opm-contract.md` 补齐 event/condition/exception OPL 模板 |

**未纳入本切片、需单独裁决的标准差异（显式登记，不静默接受）**：① `exhibition-characterization` 实现枚举为 `characterization`（§1.3 已补映射注记）；② 四类结构连接强制两端 object 且方向按 OPL 语义序（ISO §10.1 允许结构连接两个 process，§10.3.5 图形方向 class→instance）；③ `event`/`condition` 以独立边承载而非 §3.14 的 control modifier 字段（受 16 字段白名单约束）；④ 未实现 invocation（§3.58 Note 2）、state-specified procedural links（§9.3/§9.4）、cardinality（§11）、逻辑运算符（§12）、路径标签（§13）、上下文管理（§14）；⑤ agent/instrument 的 OPL 措辞（`<object> triggers <process>.` / `<process> is performed with <instrument>.`）与 Dov Dori OPL 标准句（`Agent handles Processing.` / `Processing requires Instrument.`）不同——改此会触发真实 bundle 中 23 处派生块重建，单开切片。

## Amendment (2026-12-24b) — ISO 19450:2024 全标准语义对齐（推翻 #24 与契约重建）

**状态**：2026-12-24 zj 经 `/zj-grilling` Q1–Q11 全部 settled、Human「确认执行」冻结 `plan.iso-19450-full-conformance`，并经同日 Plan 审查 B 修订重新冻结。本 Amendment 是 OPM 契约、字段表与 §9–§14 能力的**唯一现行口径**：显式推翻裁决 #24 的冻结契约，并**替换** `## Amendment (2026-12-24)` 中「零契约/实现改动、本 Amendment 不新增裁决编号」的结论。§1.3/§1.4/§3/§5/§6/§7.1/§7.2/§8 中与之冲突的旧口径均由本 Amendment 整体替换；#1–#36 历史裁决正文不改写。

### A. Evidence 边界（不可简化）

本机仅有 ISO 19450:2024 官方预览样本（Foreword / Introduction / 目录 / §3 术语与定义），**不含 §8–§14 规范正文与 Annex A 的 OPL EBNF 全文**。故本 Amendment 与后续实现的验收判据为**公开等价来源**：Dov Dori 教材 OPL 句法 + 公开 OPM 规范整理（含 Wikipedia 汇总的 OPL 模板）+ ISO 19450:2024 官方 §3 术语与章节目录；**非 ISO 全文逐条核验**。任何交付文档、PR 正文与总结均须固定该措辞，不得简化为「全标准符合」。

### B. mod log（推翻与修正登记）

| 日期 | 动作 | 对象 | Why → What |
|---|---|---|---|
| 2026-12-24 | **推翻** | 裁决 #24（四类结构连接缩写枚举、两端 object、OPL 语义序、`schema_version` 1→2） | 以 ISO 19450:2024 语义子集之外的标准全模型为目标 → 改标准全名枚举、放开两端类型、按公开等价来源校验方向、按实物 1→3 |
| 2026-12-24 | **替换** | `## Amendment (2026-12-24)` 的「零契约/实现改动、不新增裁决编号」 | 用户 Q1=B/Q3=B 决定全标准覆盖与契约推翻 → 本 Amendment 承载新契约与 #37–#42 |
| 2026-12-24 | **修正** | §7.1 #24、§8.2、§8.4 中「`schema_version` 1→2」记载 | 真实 bundle config 与缓存 `meta` 双证实物为 `1`（1→2 未落地）→ 按实物 1→3，历史记载保留并加注记 |

### C. 补充裁决表（#37–#42，#1–#36 历史关闭不变）

| # | 裁决 | 结论 | 依据 |
|---|---|---|---|
| 37 | 推翻 #24 契约：结构连接全名与方向 | `STRUCTURAL_TYPES` 改 ISO 标准全名 `aggregation-participation` / `exhibition-characterization` / `generalization-specialization` / `classification-instantiation`；按公开等价来源记载的 §10.1 放开结构连接两端类型（可 object↔process），按 §10.3 语义校验方向；`audit_bundle` 移除 #24 的两端 object 特判 | Q3=B；Q5=B 公开等价来源，**非 ISO 全文逐条核验**；若与标准正文有出入记 `.diff.jsonl` |
| 38 | OPL 标准句全集与 `event`/`condition` 单一权威 | `agent`→`<agent> handles <process>.`、`instrument`→`<process> requires <instrument>.`；`event`/`condition` 按 §3.14 由边级 `control_modifier` 字段承载（`triggers` 仅出现在 event modifier 组合句，如 `<agent> triggers and handles <process>.`），从 `type` 枚举与 `EDGE_DIRECTION` 移除独立 `event`/`condition` 边；`OPL_LINE_RE` 扩入全部派生句式 | Q2=A；消除 `agent`/`event` 撞句；§3.14 control modifier 权威建模 |
| 39 | 字段白名单一次扩到位与 schema 1→3 | `PERSISTED_FIELDS` 按 §D 字段表一次扩到 23 字段；`schema_version` 按实物从 **1→3**，config 与缓存 meta 同步；渲染器仍不按版本分派（#24/R2 保留）；修正 §7.1 #24/§8 未落地的「1→2」记载 | Q9=A；真实 bundle config + cache meta 双证为 1 |
| 40 | §9 程序连接补全 | 新增 `invocation`（process→process）与 `exception`（process→process）；state-specified procedural links 由边级 `state_spec` 表达（条件限定，值取自 source object `states`）；`from_state`/`to_state` 仍**仅** effect 边可用、`consumption`/`result` 仍禁止带 state 字段（existence 与 state 正交） | Q1=B；§3.58 Note 2 / §9.5 / §8.1.3 / §9.3–§9.4 公开等价来源；守 #18 与 §3 术语锚 |
| 41 | §11–§14 能力落点 | 边级 `cardinality`、`path_label`、`logical_operator`（AND/XOR/OR，仅 `control_modifier` 存在时合法）；OPD 级 `context_type`（in-zooming/unfolding）与 `context_of`；在 `audit_bundle`、`render_derived`、`_MERMAID_LABEL` 与 6 处外部扫描调用点 + `_core.py` 内部 2 处一致实现 | Q1=B / Q8=A / Q9=A；§11–§14 公开等价来源 |
| 42 | 代理判据与验收纪律 | 全部 Verification 锚点固定「基于公开等价来源的 §3/§8–§14 对齐；非 ISO 全文逐条核验」；逐章红-绿测试清单与机械命令为验收口径；真实 bundle 走备份→`/tmp` 演练→就地应用，不自动 commit/push 外部仓库 | Q5=B / Q8=A / Q10=A |

### D. 现行字段表（§1.4 元规则登记，23 字段；清单外一律 ERROR）

| 持久化位置 | 字段 | 归属与约束 |
|---|---|---|
| 条目 `x-zj-opm` | `kind`、`id`、`opd_id`、`states` | 节点唯一权威；`kind` ∈ {object, process}；`states` 只允许 object，process 带 `states` → ERROR（§3.3/§3.69）；无独立节点清单 |
| `graph.opm.yaml` 顶层 | `edges`、`opds` | 图文件结构；**无 `nodes` 字段**（#19 保留） |
| `graph.opm.yaml.edges[]` | `type`、`source`、`target` | `type` ∈ 程序连接 {`consumption`, `result`, `effect`, `agent`, `instrument`, `invocation`, `exception`} ∪ 结构连接四类标准全名；独立 `event`/`condition` 及缩写 `characterization` → `unknown type` ERROR |
| `graph.opm.yaml.edges[]` | `from_state`、`to_state` | **仅** `effect` 边可用，值取自 source object `states` 且 `from_state != to_state`（§3.16）；其余 type 带此字段 → ERROR；`consumption`/`result` 是存在性变化，不带 state 字段 |
| `graph.opm.yaml.edges[]` | `control_modifier` | 可选，∈ {event, condition}；按 §3.14 修饰基础边，不独立成 `type`；与 `logical_operator` 组合表达控制修饰 |
| `graph.opm.yaml.edges[]` | `state_spec` | 可选，字符串；state-specified procedural links 的状态限定，值须在 source object `states` 内；不改变 `from_state`/`to_state` 的 effect-only 约束 |
| `graph.opm.yaml.edges[]` | `cardinality` | 可选，基数表达（`0..1` / `1` / `1..*` / `*`，或等价形态）；非法值 → ERROR |
| `graph.opm.yaml.edges[]` | `path_label` | 可选，执行路径标签字符串；非法组合 → ERROR |
| `graph.opm.yaml.edges[]` | `logical_operator` | 可选，∈ {AND, XOR, OR}；仅在 `control_modifier` 存在时合法（§12） |
| `graph.opm.yaml.opds[]` | `id`、`parent_id`、`members` | OPD 视图；`members` 引用节点 id |
| `graph.opm.yaml.opds[]` | `context_type`、`context_of` | 可选，§14 上下文管理：`context_type` ∈ {in-zooming, unfolding}，非空时 `context_of` 必填并引用节点 id 或父 OPD id |
| 配置 `.zj-knowledge-bundle.json` | `schema_version`、`topics` | 配置唯一权威；`schema_version` 3（实物 1→3） |
| 根 `index.md` | `okf_version` | OKF 原生字段 |
| 可选 sqlite 缓存 | 全部 | **非契约、不登记**：纯派生，从目录树重建 |

### E. 程序/结构连接方向与 OPL 标准句全集（公开等价来源）

程序连接方向（`EDGE_DIRECTION`）：`consumption`/`effect`/`agent`/`instrument` = object→process；`result` = process→object；`invocation`/`exception` = process→process。结构连接两端可为 object 或 process，方向按公开等价来源记载的 §10.3 语义校验。

OPL 模板（派生文本，手改 → audit ERROR，由 `OPL_LINE_RE` 保护；全集与 `opm-contract.md` 逐句一致）：`object`=`An object named <id> exists.`；`process`=`A process named <id> occurs.`；`state`=`<object id> is in state <state>.`；`consumption`=`<process> consumes <object>.`；`result`=`<process> yields <object>.`；`effect`=`<process> changes <object> from state <from_state> to state <to_state>.`；`agent`=`<agent> handles <process>.`；`instrument`=`<process> requires <instrument>.`；`invocation`=`<process1> invokes <process2>.`；`exception`=`<process1> is interrupted by <process2>.`；event modifier on agent=`<agent> triggers and handles <process>.`；event modifier on other procedural links=`<source> triggers <target> occurs.`；condition modifier=`<process> occurs if <object> exists.`；结构连接=`<part> is a part of <whole>.` / `<specific> is a <general>.` / `<object> is characterized by <feature>.` / `<instance> is an instance of <class>.`

### F. 波及范围

`opm-contract.md` 全量重写（字段白名单、方向/状态矩阵、OPD 字段、OPL 模板全集、结构连接标准全名与方向、代理判据声明）；`_core.py` 的 `PERSISTED_FIELDS`/`EDGE_DIRECTION`/`STRUCTURAL_TYPES`/`OPL_LINE_RE`/`_opl_for_edge`/`_MERMAID_LABEL`/`audit_bundle`/`render_derived`/`load_graph` 与 6 处外部扫描调用点（`index_store.py`/`parse_cache.py`/`provider.py`/`orchestrate.py`/`fastpath.py`/`reproducible.py`）+ `_core.py` 内部 2 处一致实现；`SKILL.md` 权威指针补本 Amendment；`ZJ-CONTEXT.md` 新增域词；外部 bundle 按 Q10=A 确定性迁移（真实 bundle 0 条结构边、0 条 `event`/`condition`/`effect` 边，实际变更为 config `schema_version` 1→3 + 缓存重建 + 30 个派生块重建）。

## Amendment (2026-12-24c) — 两项执行期偏差收编（§10.3 角色方向机械校验 + 快速渲染单一权威）

**状态**：2026-12-24 `plan.iso-19450-full-conformance` 执行后的 debrief 判定「需调整」项与 Scope 外同步项的收编；本节是 OPM 字段表、§10.3 方向校验与快速渲染路径的**唯一现行口径**，替换 `## Amendment (2026-12-24b)` §D（23 字段 / schema 3）、§E（结构连接方向仅以渲染语义序承载）与 §F（未列 `graph_adj.py`）。#1–#36 历史裁决与 #37–#42 补充裁决正文不改写。Evidence 仍为公开等价来源，**非 ISO 全文逐条核验**。

### A. mod log（替换与新增登记）

| 日期 | 动作 | 对象 | Why → What |
|---|---|---|---|
| 2026-12-24 | **替换** | Amendment (2026-12-24b) §D 23 字段表、schema 3 | debrief 判定 §10.3 角色方向无机械校验、不能从 `(kind, kind)` 判定 → 扩 `source_role`/`target_role` 至 25 字段、schema 3→4 |
| 2026-12-24 | **替换** | Amendment (2026-12-24b) §E「结构连接方向按 §10.3 语义校验」的空缺实现 | 「source→target 即 OPL 语义序」仅是渲染约定、audit 拦不住反向颠倒 → 显式角色字段 + 合法角色对 + 图级方向一致性机械校验 |
| 2026-12-24 | **收编** | `graph_adj.py` 在 12-24b Scope 之外 | `curate` 走 `render_derived_fast` 快速路径，存在与 `_core.render_derived` 双实现漂移风险 → 正式登记单一权威渲染契约 + 全字段 byte-equal 回归锁 |

### B. 补充裁决表（#43–#44，#37–#42 不变）

| # | 裁决 | 结论 | 依据 |
|---|---|---|---|
| 43 | §10.3 结构连接角色方向机械校验与 25 字段 / schema 4 | 四类结构连接必填 `source_role` / `target_role`，合法角色对由 `_core.STRUCTURAL_ROLES` 单一权威给定（`aggregation-participation`=part→whole、`generalization-specialization`=specific→general、`exhibition-characterization`=object→feature、`classification-instantiation`=instance→class）；角色对与 `type` 不符、缺角色、程序边带角色字段一律 ERROR；结构连接子图禁止同一无向节点对双向边与有向环；`PERSISTED_FIELDS` 23→25，`schema_version` 3→4，config 与缓存 meta 同步；渲染器仍不按版本分派 | debrief Drift「需调整」+ `.diff.jsonl` 第 1 条；§10.3 公开等价来源，**非 ISO 全文逐条核验** |
| 44 | 快速渲染路径单一权威契约 | `curate` 的 `graph_adj.render_derived_fast` / `render_all` 为正式登记的快速路径，不得自行拼装 OPL 句、Mermaid 边标签或 OPD 子图行；必须委托 `_core._build_derived_lines`（及其 `_opl_for_edge` / `_edge_mermaid_label` / `_opd_subgraph_line` 辅助函数）；`test_graph_adj` 对全部边类型、扩展字段与结构角色字段锁定 byte-equal，并机械检查 `graph_adj.py` 不内嵌格式化模板 | debrief `.diff.jsonl` 第 2 条；消除 `_core` 与 `graph_adj` 双实现漂移 |

### C. 现行字段表增量（§1.4 元规则登记，25 字段）

在 Amendment (2026-12-24b) §D 23 字段表基础上新增 2 字段，其余不变：

| 持久化位置 | 字段 | 归属与约束 |
|---|---|---|
| `graph.opm.yaml.edges[]` | `source_role`、`target_role` | **仅**四类结构连接可用且必填；值须等于 `STRUCTURAL_ROLES[type]`；程序边带任一字段 → ERROR |
| 配置 `.zj-knowledge-bundle.json` | `schema_version` | 现行值 **4**（1→3→4），缓存 `meta` 同步；渲染器不按版本分派 |

### D. §10.3 方向校验与诚实边界

- 机械可判：① 结构边角色字段完整性与合法角色对；② 程序边不得带角色字段；③ 同一无向节点对不得存在双向结构边；④ 结构连接子图为 DAG（无有向环）。
- 机器不可判（保留人审）：单条孤立边的现实语义颠倒（例如只写「Car is a part of Wheel」且两端均为 object、角色声明与类型一致）无法仅凭 `(kind, kind)` 与声明字段判定，须由领域事实表或 Human 审阅。因此本项不宣称「语义完全正确」，只宣称「方向契约显式化且内部一致性机械受控」。

### E. 波及范围

`design.md` §1.4 / §7.1 计数；`SKILL.md` 权威指针；`references/opm-contract.md`（角色字段、`persisted_fields` 25 字段、schema 4、单一权威渲染契约）；`scripts/_core.py`（`PERSISTED_FIELDS`/`EDGE_FIELDS`/`STRUCTURAL_ROLES`/`audit_bundle`/schema 校验）；`scripts/graph_adj.py`（docstring 与单一权威契约登记）；`tests/test_iso19450_full.py`、`tests/test_graph_adj.py`、`tests/test_audit_contract.py`、`tests/_fixture.py`；外部 bundle config `schema_version` 3→4 + 缓存重建（真实 bundle 0 条结构边，派生块内容 byte-equal 不变）。

## Amendment (2026-12-24d) — 两轴 code-review 修复（契约/实现/文档漂移收口）

**状态**：2026-12-24 `zj-code-review`（Standards + Spec 双轴）15 项 findings 的修复登记；不改变 12-24b/12-24c 的裁决、25 字段表或 schema 4。Evidence 仍为公开等价来源，**非 ISO 全文逐条核验**。

### A. mod log

| 日期 | 动作 | 对象 | Why → What |
|---|---|---|---|
| 2026-12-24 | **修正** | §1.4 `schema_version` 行「现行值 3」、§1.4 字段表尾「12-24c §D」、§8.2「现行 23 字段见 12-24b §D」 | 12-24c 已将现行值升 4、字段表 25 字段且位于 §C，三处旧口径与新口径冲突 → 统一为 4 / 25 字段 / §C |
| 2026-12-24 | **修正** | §E OPL 模板全集与 `opm-contract.md` | §E 的 `effect`/`generalization-specialization`/`exhibition-characterization` 句式与契约/实现不一致，且缺 state/object/process/非 agent event 模板 → 逐句对齐并补 event modifier on other procedural links |
| 2026-12-24 | **修正** | `_core.CARDINALITY_RE` | 契约枚举 `0..1, 1, 1..*, N, N..*, *` 与实现 `\d+` 漂移（拒 `N`/`N..*`、放行 `0..0`/`5..2`）→ 改精确枚举正则 |
| 2026-12-24 | **修正** | `_core.OPL_LINE_RE` | 派生句 `<object id> is in state <state>.` 未受保护，且宽泛 `\S+\s+(?:requires|is a)` 误报普通散文 → 以路径式节点 id 作主语、覆盖全部 OPL 模板句 |
| 2026-12-24 | **收敛** | `_core._format_extras`、测试 `STRUCTURAL_ROLES` 导入、局部缩略变量名 | 扩展字段格式化双份、角色表测试副本、`cm`/`lo`/`card`/`pl`/`s_adj` 可读性 → 抽单一权威、导入契约常量、重命名 |
| 2026-12-24 | **合规** | 冻结 Plan 4 处本机绝对路径 | ADR 0010「Never store absolute paths in git-tracked files」→ 改为 `<bundle-root>` / `<python>` 占位符，修正登记写 `.mod.jsonl` |

### B. 验证边界

红测 5 项先行（2 项 RED 命中缺陷，3 项回归锁）后转绿；skill 双测试面 243/243、root tests、closure-lint、ui gate、ontology、dangling、ADR、docs_governance 与真实 bundle `audit`/`verify`/`curate` 全绿；外部 bundle 派生块 byte-equal 不变。

