---
doc-kind: reference
authority: supporting
authority-id: lifecycle.webpage-to-bundle
model-elements: [entity.lifecycle]
status: living
created: 2026-12-12
---

# The Life of a Webpage：一个网页在知识库里的一生

> 以 2026-12-12 摄入 AINMM 微信长文为**真实实例**，记录一个网页从 URL 到可审计知识节点、
> 再到 git 提交的完整生命周期。目的：给"摄入"这半截（当前 skill 最粗糙的部分）一份可复用的
> 操作剧本，同时说清每一阶段的**权威数据形状**与**验证关卡**。
>
> 与 `design.md` 的关系：本文是**使用视角的流程叙述**，不改 §1.4 口径；与 `evaluation.md` 的关系：
> 本文的每阶段都有对应断言，结果记在那里。

## 0. 一句话路线图

```
URL  →  通用工具抓取全文+assets  →  [可选] build_images_manifest（本地 HTML → images/v1 清单）
     →  [GATE·Human] 图片 A/B/C 标注（裁决 #32/#35，未勾选阻塞）
     →  check-input 预检  →  ingest --emit-raw（source-raw 源 + fulltext 制品 + 资产）
     →  OPM 建模（object / process / edge / OPD，[GATE·Human/Agent] 语义判断，不机械化）
     →  entry .md（frontmatter + 正文，结构唯一权威）
     →  graph.opm.yaml（边与视图唯一权威）
     →  curate（派生 OPL/Mermaid）
     →  audit（结构完整性 + 字段白名单 + 派生一致性）
     →  verify（tier/freshness + raw 漂移 advisory）
     →  rebuild_index（可选缓存）
     →  git commit（版本化 checkpoint）
```

## 1. 阶段划分

| 阶段 | 名称 | 输入 | 输出 | 权威落点 |
|---|---|---|---|---|
| S0 | 定位 | URL | 目标 repo-root | Human 运行时 `--repo-root` |
| S1 | 抓取 | URL | 全文 + assets（通用工具产出 clean md） | 临时材料，非 SoT（抓取不进 skill，裁决 #26） |
| S1b | 清单 + 标注（可选/Human gate） | 本地 HTML | `images/v1` 清单 + A/B/C 决策 | `build_images_manifest.py` + 标注模板（#32/#34/#35，未勾选阻塞） |
| S1c | 预检 | 材料目录 | 机械校验 + 待确认清单 | `check-input`（stdout/stderr，非持久化） |
| S2 | 来源追踪 + 源/制品存档 | 全文 + 元数据 | `sources/*.md`（摘要）+ `sources/*.raw.md`（源，#30）+ `sources/*.fulltext.md`（制品，一等 entry，#25）+ `assets/` | entry .md |
| S3 | OPM 建模（Human/Agent gate） | 全文语义 | object/process 清单 + 边 + OPD | 人脑设计，尚未落盘；**不机械化**（#15/#26） |
| S4 | 落盘 | 建模结果 | entry .md ×N + graph.opm.yaml | **目录树（唯一 SoT）** |
| S5 | 派生 | 结构 | OPL 句子 + Mermaid 块 | entry 正文（派生，不可手改） |
| S6 | 审计 | 整库 | `checked: N` + ERROR/WARN | stdout（只读校验） |
| S6b | 校验事件 | 整库 | tier/freshness 重算 + `STALE:` advisory | stdout（advisory 不落字段，#31） |
| S7 | 缓存 | 整库 | sqlite cache（可选） | 非 SoT、不进 git |
| S8 | 版本化 | 变更集 | commit | git 历史 |

## 2. 逐阶段实例（AINMM 微信长文）

### S0 定位 · repo-root 从哪来

- 网页 URL：`https://mp.weixin.qq.com/s/VBbr0jqHSQQn1W-iwRuG8g`，带 `?version=...&platform=mac`（抓取时用完整 URL，入库时用干净 URL）。
- 目标库：Human 指定 `/Users/bilibili/Documents/SyncthingDrive/zagentic-kb/`，经 `--repo-root` 传入。
- 关键约束（design 裁决 #14）：路径**不写进** skill 的 tracked 文件，只活在运行时参数与工作区记忆里。

### S1 抓取 · 网页变成文本材料

- 抓取产物：标题、公众号（大淘宝技术）、作者（木直）、时间（2026-07-15）、章节大纲、关键数据、5 条参考资料。
- 抓取由**通用工具**完成（WebFetch/浏览器），skill 不内嵌网络能力（裁决 #26）；有意义图片同批抓取，取舍留 Human/Agent。
- 注意：网页是**易变源**——URL 带版本参数、内容可能更新。因此 S2 必须冻结"何时、什么版本"的元信息。

### S1b 预检 · check-input

- `check-input <material-dir>`：机械项（fulltext 存在/非空等）失败 → exit 2 + `<path>: <problem> -> <fix>`；语义项（图片意义/截断）→ stdout 待确认清单，不判失败。
- 失败不输出 `ERROR:`（那是 audit 专属），调用方据 exit code 区分。

### S2 来源追踪 + 全文存档 · 网页在库里的"出生证明"

- 落盘：`ai-native/sources/ainmm-article.md`，`type: source`，**无 `x-zj-opm`**（来源追踪不是 OPM 节点，不进图）。
- frontmatter 写入：`sources[].url`（干净 URL）、`generated.at/by`（摄入时间 + 工具签名）、`stale_after`（365d）、`tags`、`status`。
- 正文冻结：摘要、章节大纲、关键数据点（逐字保留数值：42% AI 代码、30→48 分、置信度阈值 90/60/30 等）。
- **全文升格（裁决 #25）**：`ingest` 另落 `sources/ainmm.fulltext.md`（`type: source-fulltext`，一等 entry；slug 取 `ainmm`，与来源追踪 entry `ai-native/sources/ainmm-article.md` 区分），正文元信息块记 URL/抓取时间/sha256；有意义图片作资产存 `sources/ainmm/assets/`，全文用相对路径引用。网页过期后全文可回看。
- **源层（裁决 #30/#31）**：`ingest --emit-raw` 同时落 `sources/ainmm.raw.md`（`type: source-raw`，轻度清洗的源），fulltext 制品以共享 `sources[].id` + 正文 `raw_ref` 绑定源；改料或生产者升级后 `ingest --from-raw` 从源重编，`verify` 对 raw 漂移发 `STALE:` advisory。
- 意义：网页可能消失，但**它来过这件事 + 它说了什么**都被永久追踪，且后续所有概念节点可通过 `sources[].id` 归责。

### S3 OPM 建模 · 网页的语义被拆成"物"与"过程"

建模决定（本次）：

- **object**（6 个，名词性概念/实体）：`ainmm`（模型本体）、`maturity-levels`（ML1–ML5）、
  `process-areas-and-dimensions`（PA1–PA5 / D1–D5）、`harness`、`evolution-kit`、`wanchan-case`。
- **process**（3 个，动词性活动）：`assessment`（AINA 评估）、`progression`（ML1→ML5 提升路径）、
  `self-evolution`（PA5 自进化）。
- **边**（9 条）：`agent` ×3、`instrument` ×3、`result` ×3。
- **OPD**（1 个）：`ai-native/opds/root`，9 members，parent_id=null。
- **刻意回避**：`effect` 边。原因：`from_state/to_state` 必须取自 source object 的 `states`，
  建模初期易踩坑；用 agent/instrument/result 已能表达模型语义。这是**保守建模策略**，非能力缺失。

### S4 落盘 · 结构成为唯一真相源

- 每个节点 → 一个 entry：frontmatter 含 `type`（OKF 必填）、`sources`、`generated`、`x-zj-opm`
  （`kind` / `id` / `opd_id` / `states`）。
- **铁律**：
  1. `x-zj-opm.id` == 相对 repo-root 路径去掉 `.md`（否则节点身份错）。
  2. `type` 等顶层字段必须在 OKF_TOP_FIELDS 白名单内（未登记字段 = audit ERROR）。
  3. `opd_id` 必须指向真实存在的 OPD（本次教训：曾写 `ai-native/opds/model` 但 graph 只有 `root`，人工修正）。
- 边与 OPD → **唯一** `graph.opm.yaml`，无 `nodes[]` 字段（节点集合由扫描 entry 得到，裁决 #19）。
- 正文只写人读内容；**禁止**手写 OPL 句式或 ```mermaid``` 块——那是派生物，手改 = audit ERROR。

### S5 派生 · curate 生成 OPL 与 Mermaid

- 命令：`curate.py --repo-root <dir>` → `curated: 9 entry(ies)`。
- 产物示例（`ainmm.md`）：
  ```
  <!-- zj-opm:derived:start -->
  An object named ai-native/entities/ainmm exists.

  ```mermaid
  flowchart TD
    O["ai-native/entities/ainmm"]
  ```
  <!-- zj-opm:derived:end -->
  ```
- 语义：结构化定义（frontmatter + graph）是权威，派生块是它的**渲染**。改结构后重跑 curate 即可同步；
  手改派生块会被 audit 判为冲突 ERROR。

### S6 审计 · 六道关

`audit.py` 对整库做只读校验：

1. 目标必须是 git 仓库（非 git → ERROR）。
2. config 字段登记（`.zj-knowledge-bundle.json` 仅 `schema_version`/`topics`）。
3. graph 字段登记（仅 `edges`/`opds`，无 `nodes`）。
4. entry 字段白名单 + OPM kind 合法 + 派生块一致性。
5. 边：类型合法、方向符合 ISO 19450、effect 状态值来自 source states、引用节点存在。
6. OPD：parent 不悬空、无环、members 引用存在。

- 本次结果：`checked: 20`（10 entry + 9 edge + 1 opd），0 ERROR，0 WARN。
- 空库阶段结果：`checked: 0` + WARN（预期，尚无 entry）。

### S7 缓存 · sqlite 只是性能挂件

- `rebuild_index.py --repo-root <dir>` → `rebuilt`。
- 缓存写 `tree_digest` + `schema_version` 到 meta；缓存文件名自动追加进 `.gitignore`。
- **不是 SoT、不进 git、不审计**——删了重建即可，verify 结果不变（裁决 #9/#16）。

### S8 版本化 · 网页的一生进入历史

- 分两个 checkpoint（feat/chore 分离）：
  - `6249677` chore：骨架（config / index.md / .gitignore）
  - `4b7750e` feat：摄入（11 files，631 insertions，含 10 entry + graph）
- 不 push，等 Human 显式触发。
- 从此，这个网页的内容以**可追责、可迁移、可审计**的形态存在——即便原文 URL 失效，知识仍在。

## 3. 阶段依赖与不可跳跃性

- S2→S3→S4 必须顺序：先冻结来源，再建模，再落盘；跳过来源追踪会让节点失去归责链。
- S4→S5→S6 不可颠倒：先有结构，才有派生，才有审计；audit 在 curate 之前跑会因派生不一致报错。
- S7 可跳过（可选缓存）；S8 可延后（未 commit 不影响库可用性）。

## 4. 这一生暴露的问题（指向改进）

- **S1→S4 全靠人**：从网页文本到 object/process/edge 的切分没有模板或向导，是本流程最大摩擦（见 feedback F-01/F-03）。
- **S3 的坑集中**：effect 边的状态约束、ISO 方向、opd_id 一致性——三处都靠人记忆规避（F-02/F-05）。
- **S0 的启动成本**：空目录需手工 git init + 骨架（F-04）。
- 改进不等于削弱 S5/S6 的严格性——那正是 skill 价值所在；方向是给 S1–S4 补**摄入侧脚手架**。

## 5. 复用剧本（下次摄入一个新的网页）

1. 确定 repo-root（Human 给绝对路径，运行时 `--repo-root` 传入）。
2. 用通用工具抓取 clean md + assets；若手上有本地 HTML，先 `build_images_manifest.py` 出 `images/v1` 清单（#34）。
3. **[GATE·Human]** 清单含图时按 `image-annotation-workflow.md` 逐张 A/B/C 勾选（#32/#35，未勾选阻塞）；无图则跳过。`check-input <material-dir>` 预检。
4. `ingest --url --fulltext --assets --emit-raw` 落 `sources/<slug>.raw.md`（源）+ `sources/<slug>.fulltext.md`（制品）+ 资产；写/更新来源追踪 entry（无 x-zj-opm）。
5. **[GATE·Human/Agent]** 列 object（名词）/ process（动词）/ edge / OPD；边优先 agent/instrument/result，effect 慎用。**此步是语义判断，不机械化**（#15/#26/#32/#35）——`ingest`/`curate` 不会自动建模。
6. 写 entry .md（核对字段白名单、id==路径、opd_id 指向真实 OPD）+ 唯一 graph.opm.yaml。
7. `curate` → `audit`（期望 checked>0、0 ERROR）→ `verify`（重算 tier/freshness，留意 `STALE:`）→ `rebuild_index`。
8. 追加一条 use-case 到 `evaluation.md` §3，一条反馈到 `feedback.md` §2（若有）。
9. git commit（feat/chore 分离），不 push。

> 注：过程编排的唯一权威见 `process-orchestration.md`；若要让 gate 成为强制默认链，需走 design §7.1 增补裁决。

