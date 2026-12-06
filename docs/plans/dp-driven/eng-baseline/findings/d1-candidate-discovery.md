# D1 候选发现：GitHub 本周热门 20 → 3 个蒸馏候选（2026-12-05/06）

## 口径说明

数据来源：GitHub 官方周榜 `github.com/trending?since=weekly`（读取 12/05–12/06），辅以
git-homed.org 周榜（12/04 10:57 UTC）与 githubtrending.today（12/04 13:15 UTC）补齐前 20。
**口径不一**：各榜单"本周涨星"读取时刻不同、部分项目仅在某榜出现；按涨星数合并近似排序。
star 不是 A2 筛选维度——此清单只用于"候选发现"，分级须走 f(x,y)。

## 20 个候选（按本周涨星近似排序）

| # | 项目 | 本周涨星 | 与最佳实践蒸馏的相关性（初判） |
|---|---|---|---|
| 1 | stablyai/orca | ~14.2k | 低：bot 舰队运行器，非工程实践 |
| 2 | elementalsouls/Claude-BugHunter | ~10.2k | 中：85 skills / 681 漏洞报告模式，调试实践可蒸馏 |
| 3 | obra/superpowers | ~6.2k | **高**：完整软件开发方法论 + 技能库 + 审查关口 |
| 4 | mattpocock/skills | ~5.3k | **高**：Real Engineers skills，ZAgentic 先期实践来源 |
| 5 | affaan-m/ECC | ~4.9k | **高**：agent harness 工程系统，hook/rules/memory 全栈 |
| 6 | cathrynlavery/diagram-design | ~4.9k | 低：图示设计资产，非工程流程 |
| 7 | zhouxiaoka/autoclip | ~4.7k | 低：视频剪辑工具 |
| 8 | mvanhorn/last30days-skill | ~4.5k | 低：社交搜索 skill，非工程实践 |
| 9 | jingyaogong/minimind | ~3.8k | 低：LLM 训练教程 |
| 10 | mjmirza/app-store-compliance | ~3.3k | 中：128 拒绝模式 + 预提交 guard + skill，合规实践可蒸馏 |
| 11 | VoltAgent/awesome-design-md | ~3.3k | 低：DESIGN.md 集合，UI 设计资产 |
| 12 | anthropics/skills | ~3.2k | 中：官方 Agent Skills 仓库，规范性强 |
| 13 | google-labs-code/stitch-skills | ~3.0k | 低：Stitch MCP 专用技能库 |
| 14 | n8n-io/nod | ~2.7k | 低：个人 agent，非工程实践 |
| 15 | kajisho5/ffmpeg-skill | ~2.7k | 低：视频编辑 skill |
| 16 | alibaba/open-code-review | ~1.7k | 中：确定性流程 + LLM Agent 代码评审 |
| 17 | cursor/plugins | ~1.7k | 中：插件规范，非实践 |
| 18 | GoogleChrome/modern-web-guidance-src | ~1.4k | 中：喂给 coding agent 的 Web 最佳实践 |
| 19 | thesysdev/openui | ~1.4k | 低：生成式 UI 标准 |
| 20 | deepseek-ai/deepseek-harness | ~5.9k(日榜) | 中：harness 架构，与 A1 原理 4 相关 |

## 初筛推荐：3 个候选（覆盖不同实践面向，互补而非重复）

### 候选 1 · obra/superpowers

**为什么选**：完整软件开发方法论（brainstorming → worktree → writing-plans → subagent 开发 →
TDD → code-review → 收尾），七个强制 skill 构成强前馈；"systematic over ad-hoc"、"evidence over
claims" 与 A1 原理直接同构。Hooks（SessionStart 注入）提供机械约束证据。

**证据落点**（README 可定位）：`The Basic Workflow` 七步、`Skills Library` 分类、`Philosophy`
四条、`Contributing` 的 PR 模板与 eval harness（`skills/writing-skills/SKILL.md`）。

**预期蒸馏**：协作 part 的工作流骨架、Agent part 的强制 skill 纪律、验收关口模式。

### 候选 2 · mattpocock/skills

**为什么选**：ZAgentic 的 develop-guides 已吸收其先期实践（TDD tracer bullet / pre-agreed seam、
codebase-design 深模块、诊断红绿闭环、code-review 双轴）。蒸馏它等于**验证先期吸收是否完整**，
并补齐当时未纳入的条目（domain-modeling 主动词汇、research 高可信一手源、pr 形状）。
README 列出的 skill 清单可直接对照 A3 三 topic 的缺口。

**证据落点**：README 的 8 个 skill 描述（prototype / diagnosing-bugs / research / tdd /
domain-modeling / codebase-design / code-review / pr）。

**预期蒸馏**：Human-Role-PlayBook 的 Role 行为细化、Agent part 的评审双轴、PR 形状规范。

### 候选 3 · affaan-m/ECC

**为什么选**：六维度证据最全（README 给出可定位文件）：
- D1 判断成本：plan 确认关口、RED 证据先行；
- D2 早期质量：TDD workflow、`rules/common/testing.md` 80% 覆盖；
- D3 客观度量：coverage / context-budget / metrics 目录 / release evidence；
- D4 机械约束：`hooks/hooks.json`、`scripts/hooks/*.js`、Cursor hooks；
- D5 上下文纪律：`contexts/`、`rules/` 分层、"Optimize the context window"；
- D6 Human-Role：72 agents 角色表、human-inspected memory 边界、fresh-context reviewer。

**证据落点**：README 的 `Annotated component catalog`、`Key Concepts`、`Platform Support`、
`Memory Vault in depth`、`Key Concepts → Hooks`（含 console.log hook 实例）。

**预期蒸馏**：Agent part 的 hook/rules/contexts 分层模型、协作 part 的证据链定义
（"结果 = plan + failing test + passing test + review findings + verification"）、度量口径。

## 三个候选的互补性

| 维度 | superpowers | mattpocock/skills | ECC |
| --- | --- | --- | --- |
| 方法论骨架 | 强 | 中 | 中 |
| Role/PlayBook | 中 | 强 | 中 |
| 机械约束 | 中（hook 注入） | 弱 | 强 |
| 上下文纪律 | 弱 | 中 | 强 |
| 证据链/度量 | 中 | 中 | 强 |

覆盖完整、彼此不重复。三者都能固定到具体 commit（G1 可过）。

## 边界

- 本清单是**候选发现**，不是 f(x,y) 判定；真实分级须在每轮流程步骤 3 按 A2 §6 七步执行。
- 若 Human 想换候选，从 20 清单中另点即可；不自动扩展搜索范围。
