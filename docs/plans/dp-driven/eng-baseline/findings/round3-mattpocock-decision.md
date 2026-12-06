# 筛选决策记录：mattpocock/skills（第三轮）

## 候选信息

- 仓库：https://github.com/mattpocock/skills
- 固定版本（G1）：`f72828b1963140a33111a18bb3c4c64ebac305bc`（2026-12-05）
- 评估日期：2026-12-06
- 读取方式：GitHub API（gh api），关键路径均在该 commit 下实测存在
- **特殊定位**：本仓是 ZAgentic 多个技能的**先期实践来源**（to-spec / to-tickets / triage /
  tdd / domain-modeling / codebase-design / diagnosing-bugs / improve-codebase-architecture 等）。
  本轮的核心价值是**核对先期吸收是否完整**，而非从零蒸馏。

## 维度判定

| 维度 | 判定 | 判定来源 | 输入来源 | 证据（文件/commit/章节） |
| --- | --- | --- | --- | --- |
| D1 判断成本治理 | 强 | x | x | `AGENTS.md` 定义 promotion 门槛（engineering/productivity 必须进 README + plugin.json；其余不得进），任何 skill 行为变更须同步 docs 四段页与 ask-matt router（"a router that lies"）；`.github/workflows/` 4 个（check / needs-info / release / triage-label） |
| D2 早期质量约束 | 强 | x | x | `AGENTS.md` 的 bucket 分层（promoted / 不 promoted）从结构上约束质量；`scripts/check-frontmatter.mjs` + `claude plugin validate . --strict`（AGENTS.md 明令 touching manifest 后必跑）；`.agents/adr/0001/0002` 记录关键决策；`CHANGELOG.md` + `.changeset/` |
| D3 客观度量 | 中 | x | x | `scripts/` 4 个校验脚本（check-frontmatter / link-skills / list-skills / sync-plugin-version）+ CI `check.yml`；docs "It's working if" 四段式提供可观察判据；但无数值基线（无覆盖率/性能阈值）——比 ECC 弱、比 superpowers 强 |
| D4 机械约束 | 强 | x | x（存在性由 y-pure 提供） | `scripts/check-frontmatter.mjs` / `link-skills.sh` / `list-skills.sh` / `sync-plugin-version.mjs` 实测存在；`AGENTS.md` "Run `claude plugin validate . --strict` after touching either manifest"——机械验证写入协作约定；`.github/workflows/check.yml` |
| D5 上下文纪律 | 强 | x | x（尺寸由 y-pure 提供） | `AGENTS.md` 自身是极简指针式手册，细节分到 `.agents/install-block.md` / `.agents/invocation.md` / `.agents/writing-docs.md` / `docs/agents/triage-labels.md`——渐进式暴露；"Every skill that dispatches a subagent says to start it with a fresh context window" + 理由（fork inherits parent context） |
| D6 Human-Role 明确 | 中 | x | x | `AGENTS.md` 明确 user-invoked（disable-model-invocation: true，reachable only by human）vs model-invoked 二类；21 个 engineering skills 中有 ask-matt router；但无明确的"Human 在开发中承担什么"的 PlayBook 段落——Role 语义隐含在 skill 分类里，需 x 提炼 |

## 致命缺陷

- 无。审查关口有（workflow + ADR + plugin validate）、版本已固定、六维度均有一手锚点、Human 角色虽弱但存在（user-invoked 分类）。

## 闸门结果

| 闸门 | 通过 | 依据 |
| --- | --- | --- |
| G1 版本固定 | ✅ | commit f72828b1… 已固定（2026-12-05） |
| G2 证据非空 | ✅ | 六维度均附 ≥1 一手路径，关键文件实测存在 |
| G3 致命缺陷为零 | ✅ 机械半 ✅ 语义半 | 机械：G1/G2 通过；语义：D1/D6 无致命缺陷 |
| G4 人确认候选 | ✅ | zj 2026-12-06 "123：三个都确认" |
| G5 分级达标 | ✅ | 分级 B（见下） |

## 分级

- **分级：B（选择性蒸馏）**。理由：五维度强/中、无致命缺陷、五闸门全过；但 D6 仅中（无明确 PlayBook 段落）、D3 中（无数值基线），达不到 A 级"六维度均有正向证据且 D1/D4/D6 至少两个强"中的 D6 强要求。
- B 的处理：**只蒸馏有正向证据的维度，跳过弱维度**。本轮的 D6 蒸馏须从 skill 分类中提炼 Role 语义，不能声称仓库有现成 PlayBook。

## 蒸馏内容（先期吸收对照）

### 已吸收（核对通过，不重复蒸馏）

ZAgentic 已有的对应技能：to-spec / to-tickets / triage / tdd / domain-modeling /
codebase-design / diagnosing-bugs / improve-codebase-architecture / prototype / code-review /
pr / research / retro / grill-with-docs。这些是先期从本仓吸收的产物，本轮确认其来源一致。

### 缺口（值得蒸馏的新条目）

1. **Skill 生命周期纪律**（Agent part）：bucket 分层（promoted / in-progress / misc / deprecated）
   + promotion 门槛（README + plugin.json 双登记）+ 非 promoted 不得出现在 manifest。
   可补强 `entry-agent-conventions.md` 的上下文纪律段——与 A3 的"尺寸受限、按需加载"同构，
   但更具体（有机械登记要求）。
2. **行为变更的同步义务**（协作 part）：skill 行为变更须同步 docs 四段页
   （What it does / When to reach for it / Common questions / It's working if）+ 路由页 ask-matt。
   "a router that lies" 是失同步的代价——可补强 A3 协作 part 的"约束维护"段。
3. **fresh context 子 agent 的理由**（Agent part）：不是泛泛要求"用 subagent"，而是说明
   "fork inherits parent context，那正是 subagent 要逃离的东西"——原理级理由，可补强
   A3 §5 上下文管理。
4. **user-invoked vs model-invoked 区分**（Agent part）：`disable-model-invocation: true` +
   `policy.allow_implicit_invocation: false` 是"仅 Human 可达"的机械表达——与 develop-guides
   的 Human part / Agent part 分层呼应，可补强工具可达性判据。
5. **风格纪律作为质量约束**（Agent part）："No em-dashes anywhere in this repo's prose"——
   一个可机械检查的全局风格不变量。是否引入 ZAgentic 须 Human 裁决（本仓当前未强制）。

### Human-Role-PlayBook 条目

- D6 仅中，不强行蒸馏现成 PlayBook。可提炼一条：**Human 是 skill 可达性的决策者**
  （哪些 skill 仅 Human 可达、哪些 model 可达），与初版 Role「系统维护者」的"签核"段同构。
- Role 增删改建议：**无**。

### 对共识/筛选标准的回改建议（循环 3）

1. **A1 §2.4** 可补"skill 生命周期分层"作为上下文纪律的实例——**建议**，须 Human 批准。
2. **A2 §3 D5** 可补"promotion 门槛"作为上下文纪律的正向证据判据——**建议**，须 Human 批准。

> 与 superpowers（3 条）、ECC（2 条）合计，三轮累计 **7 条**回改建议待裁决。

## 运行总结

- 判定项总数 6 / y 判定 4（G1/G2 算术、文件存在性、尺寸）/ x 判定 6 / x 兜底 4；
- 冲突项（x ≠ y）：无；
- Human 修正项：待复核后回填；
- y-dep 输入来源汇总：3/3 来自 x；
- 显式重算次数：0；
- 异常项：无；
- 本次消耗：约 5 次 API 调用 + 2 次 WebFetch（估算）。

## 改进策略（基于本次总结）

| 触发信号 | 改进提议 | 是否提交 Human 批准 |
| --- | --- | --- |
| 三轮均无冲突、无修正 | 无 f(x,y) 改动提议 | 否 |

## Human 复核

- 复核人：待 zj
- 复核结果：待定
- 修正理由：待定
