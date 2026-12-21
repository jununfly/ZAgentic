---
doc-kind: plan
source: zagentic
---

# Plan: zj-knowledge-bundle 规模化（10⁴ 篇）与多模态权威源

> 状态：**Human 已确认，冻结**。本 Plan 由 `/zj-grilling` 三轮决策树收敛而成，是 P 锚点。  
> 执行期的任何判据修正写入 `.mod.jsonl`，执行偏差写入 `.diff.jsonl`，均不就地改写本文。  
> 收口跑 `/zj-debrief` 消费两份日志。本文**不含实施**——确认时 zj 明确"先不动手"。

## Context / Background

当前 `zj-knowledge-bundle` 在文档数 N 增大时有真实性能风险，且图片/多格式权威源链路存在事实空缺。

**性能事实基线**（只读调查，file:line）：

- 存储：一篇一 `.md`，OKF frontmatter 存 `type/status/tags/sources/generated/verified/stale_after` 与 `x-zj-opm`；边/OPD 唯一存 `graph.opm.yaml`；sqlite 仅缓存，无 `graph.json`/`index.json`（`bundle-contract.md:12-55,242-250`、`ingest.py:136-188`、`_core.py:30-49,102-121`）。
- 读取：`entries()` 全目录 `rglob` + 逐文件 read/YAML parse；`nodes()` 全载入后过滤；无查询 CLI/FTS（`_core.py:124-146`、`provider.py:71-95`、`design.md:182,198,328-329`）。
- 热点：orchestrate 每次 model gate 全扫，随后 curate/verify/audit/rebuild；audit 3 次 `entries()`；`render_derived` 每节点扫全图；rebuild 每次 DROP 全表重插 + `tree_digest` 全文件读字节（`orchestrate.py:99-125,287-289`、`curate.py:20-48`、`verify.py:59-67`、`_core.py:353-436,510-565`）。
- 基准只测到 100/1000/5000 条（解析 30ms/308ms/1.6s），无规模上限/阈值注记（`design.md:186-202,400-402,508-510`）。按 id 读单篇 O(1) 非瓶颈。
- 结论：每次 orchestrated ingest 至少 O(N)，逐篇累积 O(N²)；稠密 OPM 图 `render_derived` 近 O(N²)。

**图片/多格式事实基线**：

- 当前只实现 markdown 权威源；html/csv 未实现，仅愿景词（`SKILL.md:3`、`design.md:109`）。
- 图片 = 外置 `sources/<slug>/assets/` + markdown 引用，非 base64（`bundle-contract.md:244-250`、`orchestrate.py:195`、`ingest.py:161-174`）。
- Human 只标 A/B/C，无图注/alt/描述/分类字段；实现写死 `![图N]`，契约说 alt 留人判断，两者不一致（`image-annotation-workflow.md:9-15,25-45`、`orchestrate.py:195`、`design.md:449`）。
- 标注产出（决策/annotated）在 bundle 外 material 层，丢弃、不进 git（`image-annotation-workflow.md:64-70`、`orchestrate.py:11-14`）。
- 图片不进 `graph.opm.yaml`，无检索/OCR/按图注搜索（`opm-contract.md:8-24`、`bundle-contract.md:246-250`、`harness_rules.py:38-41`）。

**上游决策（稳定 ID，供 mod-log 引用）**：

- `D-path`：关心路径 = 写入链 + 查询/视图（非按 id 单读）。
- `D-scale`：10⁴+ 篇、月增 100、单篇存入 < 5s、查询 < 3s。
- `D-noconstraint`：不对技术架构做硬性限制，只求满足产品需求 + 解决问题。
- `D-authority`：权威源 = markdown/html/csv，Human 可直接编辑、直接可见；OPM 是编译制品，可重编译、可换 SysML 重生产。
- `D-granularity`（Q6）：markdown/html 一文件一实体，csv 一行一实体；权威源只存内容+标签+来源，不存 OPD 边。
- `D-image-semantics`（Q7=A）：图片语义进权威源、Human 可编辑。
- `D-image-role`（Q8=C）：图片进 OPM 图作实体 + 进语义索引。
- `D-image-draft`（Q9=B）：AI 读图生成语义初稿 → Human 校对确认 → 落权威源。

**关键推论**：索引/sqlite 属**制品层**（可从权威源重建），权威源保持纯文本即可——"纯文本 vs sqlite"是伪二选一。

### C4 视图（完整方案）

L1 系统上下文——谁在用、边界在哪：

```mermaid
C4Context
    title Level 1 - 系统上下文：zj-knowledge-bundle 规模化与多模态权威源
    Person(human, "Human 编辑者", "直接编辑 markdown/html/csv；校对 AI 图片语义初稿")
    Person(agent, "AI Agent", "消费 OPM 图 + 语义索引做推理")
    System(bundle, "zj-knowledge-bundle", "策展 + 编译：权威源 → OPM 制品")
    System_Ext(source, "外部资料源", "Web 文章 / HTML / CSV 文件")
    System_Ext(target, "建模目标", "OPM（当前）/ SysML（可替换）")

    Rel(source, bundle, "被摄入为权威源")
    Rel(human, bundle, "编辑权威源 / 校对 AI 初稿")
    Rel(bundle, target, "编译产出 / 换后端重生产")
    Rel(agent, bundle, "查询图 + 语义索引")
```

L2 容器——权威源 / 制品 / 编译管线的分层（本方案的核心结构）：

```mermaid
C4Container
    title Level 2 - 容器：权威源层与制品层分离，编译管线居中
    Person(human, "Human 编辑者")
    Person(agent, "AI Agent")
    System_Ext(source, "外部资料源")

    Container(auth, "权威源层", "markdown / html / csv + 外置图片资产", "Human 可编辑、git 版本化；不存 OPD 边")
    Container(scratch, "scratch 层", "临时文件", "AI 图片语义初稿；不进 git")
    Container(pipeline, "编译管线", "Python scripts", "ingest / curate / verify / audit / rebuild / orchestrate")
    ContainerDb(derived, "制品层", "sqlite + OPM 图", "content-index / FTS5 / 邻接表 / OPM 图 / 派生渲染")
    Container(gate, "门禁与基准", "unittest + CI", "规模基准 / byte-equal canary / 双向验")

    Rel(source, pipeline, "摄入")
    Rel(human, auth, "直接编辑")
    Rel(pipeline, scratch, "写 AI 初稿")
    Rel(human, scratch, "校对确认")
    Rel(human, auth, "落语义字段")
    Rel(auth, pipeline, "输入")
    Rel(pipeline, derived, "编译生成")
    Rel(agent, derived, "查询")
    Rel(gate, derived, "校验 byte-equal")
```

L3 组件——编译管线内部，标出 P0–P7 的落点：

```mermaid
C4Component
    title Level 3 - 组件：编译管线内部与 P0-P7 落点
    Container(auth, "权威源层", "markdown/html/csv")
    Container(pipeline, "编译管线", "Python scripts")
    ContainerDb(derived, "制品层", "sqlite + OPM graph")
    Container(gate, "门禁与基准", "unittest + CI")
    Person(human, "Human 编辑者")

    Component(ingest, "多格式摄入", "Python", "html 正文+图片提取 / csv 一行一实体 (P6)")
    Component(sem, "图片语义抽取", "Python", "AI 初稿 → Human 校对 → 落权威源 (P5)")
    Component(idx, "content-index builder", "Python", "path/type/tags/status/content_hash + FTS5 (P1)")
    Component(adj, "邻接表 builder", "Python", "图解析一次成邻接表 (P2)")
    Component(render, "render_derived 局部化", "Python", "只算受影响节点 (P2)")
    Component(delta, "变更集传递", "Python", "ingest 下游跳过全目录扫描 (P4)")
    Component(rebuild, "增量 rebuild", "Python", "upsert + tree_digest 增量 (P3)")
    Component(canary, "byte-equal canary", "Python", "全量重建 vs 增量等价 (P7)")
    Component(bench, "规模基准", "Python", "10k/50k 实测 (P0)")

    Rel(auth, ingest, "读取权威源")
    Rel(ingest, sem, "图片二进制")
    Rel(sem, human, "校对")
    Rel(sem, auth, "语义字段")
    Rel(auth, idx, "内容")
    Rel(auth, adj, "OPD 边编译生成")
    Rel(idx, derived, "索引")
    Rel(adj, render, "邻接")
    Rel(render, derived, "派生渲染")
    Rel(delta, rebuild, "变更集")
    Rel(rebuild, derived, "增量更新")
    Rel(canary, derived, "等价校验")
    Rel(gate, canary, "执行")
    Rel(gate, bench, "执行")
```

## Goals

1. **G1 规模基准**：把 `design.md` 的基准从 100/1k/5k 扩到 10k/50k 并**实测**，产出可复现命令与结果。
2. **G2 查询性能**：`entries()` 查询路径 O(N) → O(log N)，10k 篇下查询 P95 < 3s。
3. **G3 图派生性能**：`render_derived` 打破 O(N²)，10k 节点稠密图增量渲染 < 3s。
4. **G4 写入性能**：单篇存入 10k 篇下 < 5s；逐篇添加 N 篇的总耗时从 O(N²) 降到 O(N)。
5. **G5 图片权威源**：图片语义（图注/描述/分类）落权威源、Human 可编辑；AI 初稿 scratch 态不进 git。
6. **G6 图片制品化**：图片作为 OPM 实体进图 + 语义索引可按图注/描述检索。
7. **G7 可重生产**：制品层可从权威源 byte-equal 全量重建（换 SysML 前提）。
8. **G8 多格式权威源**：markdown/html/csv 三种格式可摄入并编译（html/csv 为从零实现）。

## Non-goals

- **不做以图搜图 / 向量检索**：检索限语义文本 FTS。zj 未提，不擅自扩范围。
- **不改权威源为二进制/数据库**：权威源保持 markdown/html/csv + 外置 assets，git 版本化。
- **不把 OPD 边写回权威源**：`x-zj-opm` 边由编译阶段生成，权威源不存 OPM 特有语义。
- **不在本次实施**：本文是冻结的 P 锚点，确认时 zj 明确"先不动手"。实施由 `/zj-to-tickets` 切片后另起。
- **不动 golden 与既有门禁**：`research/evaluation/{controlled-quality-v1,code-research-quality-v1}`、`research/multi-device-agent-context` 不可删；不降低任何既有断言目标。
- **不把 AI 初稿当权威**：scratch 临时态必须经 Human 校对才落权威源。

## Scope / Impacted Files

实施期可能创建/修改（路径按仓库根相对，采用能力名而非硬编码常量以抗漂移）：

- `skills/productivity/zj-knowledge-bundle/scripts/`：新增 content-index/邻接表构建、增量 rebuild、图片语义抽取、多格式解析脚本；修改 `orchestrate.py`、`ingest.py`、`curate.py`、`verify.py`、`build_images_manifest.py`、`_core.py` 的入口与缓存层。
- `skills/productivity/zj-knowledge-bundle/references/`：更新 `bundle-contract.md`（权威源格式边界、图片语义字段）、`image-annotation-workflow.md`（A/B/C → 语义字段 + Human 校对）、`opm-contract.md`（图片实体类型）。
- `skills/productivity/zj-knowledge-bundle/tests/`：新增规模基准、增量正确性、图片语义、多格式解析用例。
- `docs/designs/zj-knowledge-bundle/design.md`：基准表追加 10k/50k 实测行（受 plan-coupling 约束，只能从本 plan 内引用设计文档，反过来不可）。
- **编译后端可替换接口**（对应 C4-L1 `建模目标` 外部系统 + G7）：编译阶段与目标建模语言解耦的边界——权威源经同一编译入口可产出 OPM 或 SysML。接口形态（配置化 target / 适配器）在 P7 确定并冻结；换后端不得改动权威源内容。
- 权威源层数据（Human 可编辑、不可由权威源重建）：`sources/<slug>/assets/` 下的图片二进制（外置，随 bundle 进 git）。
- 制品层数据（可从权威源重建、不进权威源契约）：sqlite 缓存（content-index / FTS5 / 邻接表 / tree_digest）、编译生成的 OPM 图与派生渲染。

## Implementation Steps

- [ ] **P0 规模基准红灯**：新建 10k/50k 合成 bundle 基准脚本（实施期落在技能 `scripts/` 下，命名 `bench_scale.py`），实测 `entries()` 与一次 orchestrated ingest 的耗时并落 `design.md:186-202` 对应表。验证：从技能根目录跑 `python3 bench_scale.py --n 10000` 输出可复现数字；当前实现 10k 下 ingest > 5s（缺陷态红），否则基准无效。
- [ ] **P1 制品层索引 + 查询 CLI**：sqlite 建 content-index（path/type/tags/status/content_hash + FTS5），查询走索引；CSV 行级展开在此实现。验证：`python3 -m unittest discover -s skills/productivity/zj-knowledge-bundle/tests -p 'test_index*.py'` 全绿；10k 查询 P95 < 3s；索引可从权威源全量重建。
- [ ] **P2 邻接表 + render_derived 局部化**：图解析一次成邻接表 O(N)，render 只算受影响节点；图片实体入图。验证：`test_derived*.py` 全绿；10k 稠密图增量渲染 < 3s；`render_derived` 不再每节点扫全图（代码断言）。
- [ ] **P3 存/取快筛 + 增量 rebuild/audit**：mtime+size 全目录 `stat` 筛变更，rebuild 改 upsert、`tree_digest` 增量、audit 复用索引不重复扫。验证：`test_incremental*.py` 全绿；无变更时 audit 不触发 `entries()`（计数断言）；单篇存入 10k 下 < 5s。
- [ ] **P4 变更集传递（真增量）**：ingest 时把已知变更集传下游，跳过全目录扫描，逐篇添加总耗时 O(N)。验证：100/500/1000 篇累计耗时近线性外推；`test_delta*.py` 全绿。
- [ ] **P5 图片语义权威源**：annotation workflow 产出搬进 bundle（进 git），字段 A/B/C 扩到图注/描述/分类；AI 初稿写 scratch、Human 校对后落 frontmatter。验证：`test_image_semantics*.py` 全绿；scratch 初稿不进 git（`git status` 断言）；**未校对初稿不落权威源、校对确认后才落（正向 + 负向双向断言，对应 C4-L2 scratch→Human→auth 链路）**；Human 确认字段可在权威源编辑。
- [ ] **P6 html/csv 权威源实现**：新增 html（正文 + 内嵌/外置图片提取）与 csv（一行一实体）解析，并入编译管线。验证：`test_multiformat*.py` 全绿；三种格式各产出预期实体数。
- [ ] **P7 byte-equal 重建守卫 + 可重生产 canary**：全量重建 vs 增量/权威源 byte-equal；换 SysML 模拟（编译目标替换）验证权威源无 OPD 边。验证：`test_reproducible*.py` 全绿；注入 OPD 边到权威源时 canary 报 `PAGE_KIND_INVALID` 类错误（缺陷态红）。

## Risks & Edge Cases

- **增量正确性（最大风险）**：P3/P4 缓存失效出错会静默污染制品，单测难发现。靠 byte-equal canary（P7）+ 双向验兜底，禁止只靠单测判 PASS。
- **`graph.opm.yaml` 降级为纯制品**：当前 Human 直接编辑它的工作流（含 SRE 实践）会受影响，是 `D-granularity` 严格执行的代价，影响面最大，需单独告知 Human。
- **P6 是独立工作量**：html/csv 权威源当前完全不存在，不是"改一下支持"；建议 P0–P4 性能主线完成后单独立项，避免与性能切片耦合。
- **校验假绿**：`checked==0` 不得判 PASS；`ERROR:` + exit 0 是已知假绿源；新门禁必须双向验（缺陷态红、修复后绿）。
- **CSV 一行一实体的边界**：空行/表头/多行单元格的实体计数口径需在 P1 明确并冻结到 contract。
- **图片锚点吸附**：历史坑（图5/9 降级）属材料层，不在本 Plan 内重做应用器，保持现状。

## Verification / Test Plan

- 单测（用 anaconda3 python3）：`python3 -m unittest discover -s skills/productivity/zj-knowledge-bundle/tests`，以及 `cd skills/productivity/zj-knowledge-bundle && python3 -m unittest discover -s tests`，两边都跑（根 `discover -s .` 不进 `tests/`）。
- 门禁：`bash scripts/run_ui_skills_gate.sh`（若涉及 UI 契约）；`python3 docs/ontology/validate.py`（ERROR 必须为 0）；`python3 scripts/check-docs-dangling-refs.py`（plan-coupling 单向，本 plan 内引用外部路径合法）；`python3 scripts/check-skill-runtime-closure.py`。
- 规模实测（G1–G4）：`bench_scale.py --n 10000` 与 P0 基线对比，产出前后数字表；10k 下存入 < 5s、查询 P95 < 3s、稠密图渲染 < 3s。
- 可重生产（G7）：删光制品层 → 从权威源全量重建 → byte-equal；换 SysML 模拟后权威源无 `x-zj-opm` 边。
- 图片/多格式（G5–G8）：`test_image_semantics*.py`、`test_multiformat*.py` 全绿 + Human 校对交互实走一次（AI 初稿 → 确认 → 落权威源）。
- 双向验纪律：每个新判据都要有缺陷态红证据 + 修复态绿证据；`checked==0` 不算 PASS。
- 收口：`/zj-debrief` 先消费 `.mod.jsonl` 再消费 `.diff.jsonl`，写两段复盘后删除两份日志。
