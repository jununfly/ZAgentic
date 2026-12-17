---
doc-kind: reference
authority: supporting
authority-id: feedback.knowledge-bundle-skill
model-elements: [entity.feedback]
status: living
created: 2026-12-12
---

# zj-knowledge-bundle 体验反馈（持续改进）

> **用途**：记录**真实使用者视角**的主观体验、摩擦点与改进建议，与 `evaluation.md` 的
> 客观功能断言互补。append-only：每次使用后追加一节，不覆盖历史反馈。
> 反馈不自动改变 design；能机械验证的事实进 evaluation，涉及裁决的走 design §7.1。

## 1. 反馈口径

- 来源优先级：真实使用产生的问题 > 直觉判断。每条反馈标注**证据**（哪个动作、哪一步、什么现象）。
- 严重度：P0 阻断使用 / P1 显著摩擦 / P2 体验优化 / P3 Nice-to-have。
- 分类：`DOC`（文档缺口）、`UX`（交互/心智负担）、`CAP`（能力缺口）、`AUTO`（本可由确定性脚本完成、却由 Agent 手工执行）、`DESIGN`（疑似设计问题，需裁决）。
- **`AUTO` 的判定线**：输入确定则输出确定、不含语义判断的步骤才算；需要理解文本/划分 object-process 的步骤不算，禁止为了"自动化率"把它硬塞进脚本。

## 2. 反馈台账

| # | 日期 | 严重度 | 分类 | 反馈 | 证据 | 状态 |
|---|---|---|---|---|---|---|
| F-01 | 2026-12-12 | P1 | DOC | SKILL.md 未说明"摄入需手工建 entry"；用户若以为 `curate` 会从原始材料自动建库会落空 | `curate.py` 只读已有 entry；UC-001 全程手工建模 | 已处理（裁决 #29）：SKILL.md curate 输入改为"已落盘 entry + graph"；新增 ingest/check-input 刀承接材料摄入 |
| F-02 | 2026-12-12 | P1 | DOC | effect 边的 `from_state/to_state` 约束、ISO 方向规则散落在 references，首次建模易踩坑 | UC-001 为避免校验错误主动回避 effect 边 | 开放 → 建议 SKILL.md 加反例 |
| F-03 | 2026-12-12 | P2 | CAP | 缺少从网页 URL 直接摄入的引导流程；本次靠手工 WebFetch + 切分 | 摄入微信长文全程手工 | 已处理（裁决 #25/#29）：ingest 刀注册通用工具已抓材料 + check-input 预检；抓取本身仍交通用工具（#26 语义边界） |
| F-04 | 2026-12-12 | P2 | UX | 空目录首次使用需手工 `git init`，audit 只报 ERROR 不给修复提示 | 设置目录时发现非 git 仓库，audit 报 "not a git repository" | 开放 → SKILL.md 前置步骤明示 |
| F-05 | 2026-12-12 | P2 | UX | `opd_id` 指向不存在的 OPD 不报错，语义悬挂靠人发现 | UC-001 建模时写错 `ai-native/opds/model`，手工改为 `root` | 开放 → 见 evaluation 改进项 #3（audit 增引用校验） |
| F-06 | 2026-12-12 | P3 | DOC | 用户需自行判断"哪些字段允许出现在 frontmatter"；白名单藏在 `_core.py`/reference | 摄入时先 grep 字段白名单才敢写 | 开放 → 建议把 OKF_TOP_FIELDS 摘要进 SKILL.md |
| F-07 | 2026-12-13 | P1 | AUTO | **bundle 初始化全手工**：git init + config/index/graph 三件套 + user 配置由 Agent 逐步拼出，无确定性脚本 | 设置目录时手工 `git init`、逐个写 3 个骨架文件、手工配 user.email/name | 开放 → 见 §2.1-A：新增 `init` 刀/脚手架脚本 |
| F-08 | 2026-12-13 | P1 | AUTO | **frontmatter 机械字段手填**：`generated.at/by`、`id`(=路径去 .md)、`opd_id`、`type` 等本可由脚本按路径/规则生成，却逐字手写，是 opd_id 写错(F-05)的根因 | UC-001 10 个 entry 的 frontmatter 全部手写；3 处 opd_id 需事后修正 | 开放 → 见 §2.1-B：entry 生成脚手架 |
| F-09 | 2026-12-13 | P2 | AUTO | **目录骨架手建**：`entities/ processes/ sources/` 由 Agent 手工 mkdir，命名约定未脚本化 | 摄入时手工创建 3 个 topic 子目录 | 开放 → 并入 §2.1-A init 刀 |
| F-10 | 2026-12-13 | P2 | AUTO | **事实核验靠人工命令**：commit hash 真伪、文件存在性、自引用残留靠 Agent 手敲 `git rev-parse`/`mdfind`/`grep`，无一键校验 | 文档整理时逐条手工核对 2 个 hash、设计文档自引用 | 开放 → 见 §2.1-D：可选 verify 脚本（非 skill 核心） |
| F-11 | 2026-12-13 | P2 | AUTO | **派生一致性只能事后发现**：按设计，手改/写错派生块要等 audit 报 ERROR 才暴露，无写入前提示 | 本次未触发（靠"不手写派生块"纪律规避），属工具缺口而非本次事故 | 开放 → 见 §2.1-C：写前 lint 提示 |

## 2.1 Agent-Manual → Deterministic Script 映射（本次体验补充）

> 本次体验中，相当一部分工作由 Agent 手工执行，但其输入确定、输出确定，**没有理由不由脚本完成**。
> 下表把它们逐项拆出，指明可脚本化的形态与归属；**划清边界**——需要语义判断的部分明确排除，
> 避免把"建模"这种价值所在也误当成可机械化的杂活砍掉。

### A. bundle 初始化 → `init` 刀（P1，对应 F-07/F-09）

- 手工做的：探测目录是否 git → `git init` → 配 user.email/name → 写 `.zj-knowledge-bundle.json`
  （schema_version=1, topics=[]）→ 写 `index.md`（okf_version）→ 写空 `graph.opm.yaml`（edges/opds）。
- 确定性判定：**完全确定**。这些产物对所有 bundle 一致，只有 topic 名等少数参数需传入。
- 建议形态：新增第五个刀 `init --repo-root <dir> [--topics ...] [--okf-version ...]`，
  幂等创建骨架 + 自动 `git init` + 写 user 配置；`audit` 遇到非 git 目录时提示"run init first"。
- 设计影响：涉及 design §2.3 四动作表与裁决 #14，须先走 §7.1 增补裁决，不能静默加刀。

### B. entry 生成脚手架 → `scaffold-entry`（P1，对应 F-08/F-05）

- 手工做的：每个 entry 逐字写 `type/status/tags/sources/generated.at/generated.by/stale_after/x-zj-opm`；
  其中 `x-zj-opm.id` 必须等于相对路径去 `.md`、`generated.by` 是固定签名、`id/opd_id/kind` 是已知输入。
- 确定性判定：**字段值本身确定**（由路径 + 输入参数推导），只有正文内容需要语义。
- 建议形态：命令 `scaffold-entry --id <path> --kind object|process --opd <id> [--status ...]`，
  按白名单生成合规 frontmatter 骨架（id 由 --id 推导，at 取当前时间，by 取固定签名），
  Agent 只填正文与语义字段。这能从源头消除 opd_id 写错、字段未登记两类 ERROR。
- 设计影响：纯工具层，不改口径；白名单从 `_core.py` 单一源读取，避免模板与登记表漂移。

### C. 写前 lint 提示（P2，对应 F-11）

- 手工做的：靠"记住不手写 Mermaid/OPL、派生块交 curate"的纪律规避 audit ERROR。
- 确定性判定：判据确定（正文出现 OPL 句式 / ```mermaid` / `@@` 即违规）。
- 建议形态：`audit` 增加 `--prewrite` 轻量模式，或 scaffold 生成时就写入占位派生块标记，
  让违规在写入时而非 audit 时暴露。可复用 `_core.OPL_LINE_RE` 等现成判据，无需新规则。

### D. 事实核验辅助（P2，对应 F-10；非 skill 核心）

- 手工做的：`git rev-parse --short <hash>` 核 hash 真伪、`mdfind`/`grep` 查文件存在与自引用残留。
- 确定性判定：完全确定，但属通用文档工序，非 bundle 特有。
- 建议形态：可选脚本 `check-refs`，扫描文档内 `hash`/路径引用并核验；优先级低于 A/B，
  且不必放进本 skill，可归仓库通用 tooling。

### 明确排除（不可脚本化，保留给语义判断）

- **网页正文的理解与切分**：哪些是实体/过程、怎么切节点、边怎么连——`WebFetch` 只能取文本，建模靠语义。
- **object/process 划分与 OPD 层级设计**：OPM 建模是 skill 的价值核心，机械化会退化成标签字典（design 裁决 #15）。
- **trust/freshness 的业务判断**：`verify` 事件谁确认、是否过期，是人的责任，脚本只重算不裁决。
- 结论：改进方向不是"把摄入全自动化"，而是**把确定性的壳（init / frontmatter / lint / 核验）交给脚本，
  把语义的核（建模 / 判断）留给人或 Agent**。这与 design §1.1 的可迁移、可追责不冲突，反而强化。

## 3. 本次使用复盘（UC-001：摄入 AINMM 长文）

### 3.1 做对了的

- **契约先读**：动手前读了 bundle-contract / opm-contract 与 `_core.py` 白名单，避免未登记字段 ERROR。
- **派生与结构分离**：OPL/Mermaid 一律交 `curate` 生成，正文不手写，audit 零 ERROR。
- **边类型保守**：只用 agent/instrument/result，避开 effect 状态校验，一次通过。
- **验证证据链**：curate 9 / audit checked 20 / rebuild 均 exit 0，有据可查。

### 3.2 摩擦点（对应上表）

1. **认知落差**：SKILL.md 表格把 `curate` 输入写成"raw material + topic"，但实现只重生成已有 entry，
   易被理解成"给原始材料就自动建库"。这是本次最大的认知成本（F-01）。
2. **建模心智负担**：object/process 划分、OPD members、opd_id 一致性全靠人；没有模板或向导（F-02/F-05）。
3. **首次启动**：空目录非 git → 手工 init + 骨架（F-04）。

### 3.3 用户一句话总结

> 契约严谨、验证清楚、适合 agent 消费；但"摄入"这半截比"维护"这半截粗糙——
> 从材料到第一版可 audit 的库，靠的是人读契约手工建模，而不是 skill 引导。
> 改进方向不是削弱派生/校验的严格性（那是价值所在），而是补一个**摄入侧模板/向导**。

## 4. 反馈处理原则

- 每条反馈要么"接受并落到 SKILL.md/references"，要么"拒绝并写明理由"，不长期悬置。
- 涉及 design 裁决变化的反馈（如新增 ingest 刀）→ 先走 design §7.1 增补裁决，再改实现。
- 纯体验类（文案、示例、前置步骤）→ 直接改 SKILL.md，无需惊动 design。

