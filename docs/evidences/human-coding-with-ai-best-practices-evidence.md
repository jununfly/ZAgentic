---
doc-kind: reference
---

# Human coding with AI 最佳实践：证据综述（A1 共识文档的取证输入）

> **本页性质**：这是 A1 共识文档（`design.human-coding-with-ai-best-practices`，待写）的**证据输入页**——
> 记录"当前 Human coding with AI 方式开发维护代码项目的最佳实践是什么"这一问题上的公开学术与权威
> 工程证据。它**不是**设计文档、不提出规范、也不拥有 `authority-id`；每条结论都带来源与证据分级，
> 供 A1 写作时引用与复核。检索基准 2026-12-05；模型与工具迭代极快，结论只在测过的范围内成立。
> 本页刻意 **self-explain**：文件名、标题、每节标题都直接说明内容，不依赖对话上下文。

## 1. 为什么需要一份"工程约束"而不是让 Agent 自由发挥（第一性原理）

**生成成本骤降，验证/集成/审查成本没有同比下降**——这是整个最佳实践体系的根。

| 证据 | 设计 | 结果 |
| --- | --- | --- |
| Peng et al. 2023（GitHub 自研） | 95 人 / 单 JS HTTP server 任务 | 快 55.8%（合成任务，未在同行评审发表） |
| Cui et al. 2024（arXiv:2410.12944） | 3 个现场 RCT / 4,867 开发者 | 完成任务 +26.08%，经验越浅收益越大 |
| Google Paradis et al. 2024 | 96 工程师 / 多文件 C++ 任务 | +21%，但控制熟练度/任务熟悉度后**不显著** |
| METR 2025（arXiv:2507.09089） | 16 名资深 OSS 维护者 / 246 真实任务 RCT | 实际**慢 19%**，本人主观认为快 20% |
| He et al. 2025/26（arXiv:2511.04427，MSR '26） | 807 Cursor 采用仓 vs 1,380 对照，交错 DID | 首月代码行 3–5×、两月消散；静态警告 +30%、复杂度 +41% **不回落**；面板 GMM 显示质量债拖累长期速度 |
| Borg et al. 2026（《Echoes of AI》，EMSE 31:161 / arXiv:2507.00788） | 151 人（95% 职业开发者）两阶段盲审 | 任务时间中位数 −30.7%（习惯用户 −55.9%），但**后续他人手工演进的时间与质量无显著差异** |

**推论 A**：把"AI 生成代码"当"省下实现成本"是错的；省下的是写作成本，判断成本转移给 Human。
**推论 B**：任务级实验与仓库级长期结果不矛盾——测的是不同粒度，构成"任务级收益 → 仓库级质量债"的证据谱系。
**推论 C**：人不能靠体感判断 AI 是否在帮忙（METR 感知差距），需要客观指标（警告密度、复杂度、返工率）。

**机制证据**：Command Coding（ACM 3832783.3834536，88k 行 / 40+ 格式库 / 41 工作日单工程师案例）提出
**contextual quality contagion**——LLM 生成代码会匹配上下文已有的质量模式，早期质量决策复合累积。
这直接支撑"不能依赖 Agent 自由发挥"：早期不设约束，后续每个 Agent 输出都在放大早期质量。

## 2. 失败模式的类别是稳定的（不是模型能力问题）

- **规范模糊 → "打磨得很好的错误产品"**：SpecBench（arXiv:2606.20585）发现 Agent 要么过早结束
  需求澄清、过度自信于用户偏好，要么一遇歧义就追问；两者都导致 spec 偏差。
- **规格不明 → 功能正确 ≠ 安全**：DualGauge（arXiv:2511.20709，EMNLP 2026 Findings）307 个
  spec-only 任务，最强模型的功能+安全**联合成功率 <15%**；迭代脚手架在 spec-only 上不可靠
  （3 个 Agent 中 2 个未跑赢同等直接模型）。
- **vibe coding 的 QA 缺口**：Fawzy et al.（ICSE-SEIP '26，arXiv:2510.00328）灰文献综述 101 个
  实践者来源 / 518 条一手行为记录——动机是速度，体验是"即时成功与心流"，多数人认为产出
  "快但有缺陷"；**QA 被系统性跳过**（跳过测试 / 原样采纳 / 让 AI 自查 AI）。
- **新手受冲击最大**：Deshraje Urs（2025，DOI:10.5281/zenodo.16501130）72 人混合实验——
  速度 +19.7%，新手缺陷率 **+71%**（p<0.001）。
- **理解力退化**：Balepur et al.（arXiv:2607.26375）54 学生实验——Agent 提升初始完成度但损害代码
  理解；copy+paste 提示与自动接受编辑与更低理解相关，尽管自认理解更弱仍偏爱 Agent。

**共同指向**：人的角色必须从"实现者"上移为"编排者 + 验证者 + 责任主体"；且必须主动参与
（而非低努力提示 / 自动接受）才能维持理解与监督能力。

## 3. 权威工程框架：Harness engineering（Agent = Model + Harness）

**核心来源**：Birgitta Böckeler（Thoughtworks 杰出工程师）《Harness engineering for coding agent
users》，martinfowler.com，2026-04-02（工程经验总结，非对照实验，但框架被引用最广、最可操作）。

三个核心构件：

1. **Guides（前馈）vs Sensors（反馈）**：前者行动前引导（bootstrap 脚本、AGENTS.md、Skills、ADR）；
   后者行动后观察（linter、类型检查、结构测试、AI code review）。**只有反馈 → Agent 反复犯同样的错；
   只有前馈 → 编码了规则却永远不知道是否奏效。两者必须成对。**
2. **Computational（确定性，CPU）vs Inferential（语义，LLM 判定）**：能写成 linter / 结构测试 /
   hook 的规则，**绝不写在 prompt 里**——AGENTS.md 是"建议性"的，hooks 是"确定性"的。
   Anthropic 官方最佳实践明确："要阻止某动作，用 PreToolUse hook，不是 CLAUDE.md 文字"。
   把 linter 报错写成自修复指令 = "positive prompt injection"（Böckeler）。
3. **Steering loop**：同一问题发生第二次 → 改 harness（前馈或反馈），而不是改这一次的输出。
   "Keep quality left"：越便宜越快的检查越靠左（会话内、pre-commit），贵的放 CI 后（变异测试、
   更广评审），另有连续性漂移传感器（死代码、依赖扫描、SLO 退化）跑在变更生命周期之外。

**三类调控对象的成熟度**：可维护性 harness（最可行）> 架构适应度 harness（Fitness Functions）>
行为 harness（最不成熟；Böckeler 明确"把大量信心押在 AI 生成的测试上还不够好"）。
**Harnessability**：强类型语言天然有类型检查传感器；清晰模块边界才谈得上架构约束；
绿地项目应从第一天把 harnessability 设计进去，遗留系统最需要却最难建。

**工程实例（openai/codex，固定版本 `4a7cc49a2350e06aed1fcda8125a043bc18ed36b`）**：该仓把 blocking checks 收进单一版本化 `required` 聚合 job（配置见 blocking-ci.yml），聚合 job 用 `always()` 防止依赖失败时下游被 skip 而让 required check 显示成功；另有 `Bazel result` job 对 `needs.bazel.result` 显式断言 `success`，并声明 required checks 跑在 GitHub synthetic merge commit 上（workflows/README.md）。这是「Computational 传感器 + 防假绿」在 CI 层的实例，属一手仓库配置证据，不是效果实验；它证明机制存在，不证明效率提升。

## 4. 上下文文件：手写、极小、只写不可推断信息（最反直觉、证据最硬的一条）

**ETH Zurich + LogicStar.ai（Gloaguen et al. 2026，arXiv:2602.11988）**——首个严格实证研究，
构建 AGENTbench（138 个来自 12 个小众 Python 仓库的真实 GitHub issue）+ 复用 SWE-bench Lite（300 任务），
测 4 个 Agent（Claude Code / Codex GPT-5.2 / GPT-5.1 mini / Qwen Code）三种设置：

| 设置 | 任务成功率变化 | 推理成本变化 |
| --- | --- | --- |
| LLM 生成的上下文文件 | **−3%**（SWE-bench Lite −0.5%，AGENTbench −2%） | +20% 以上 |
| 人手写上下文文件 | +4%（AGENTbench） | +19% |
| 移除仓库全部其他文档、仅留上下文文件 | LLM 生成的反而 **+2.7%** | — |

行为分析：Agent **非常听话**（文件提到 `uv`，使用率约 1.6×），但"仓库概览/目录树"
**并不能让 Agent 更快找到相关文件**，只是多花 token、多探索。结论：**不必要的 requirement 使任务更难**。

**对 develop-guides 的直接约束**：手册必须手写、尺寸受限、只写"不可从代码推断"的信息
（工具用法、踩过的坑、部署约束），**不复述目录结构/架构概览**；细节按需在 topic 里展开。
这正是"渐进式暴露"第一性原理依据——把上下文当稀缺预算，而非容器。

**采用率背景**：Galster et al.（arXiv:2602.14690）分析 2,853 仓库——AGENTS.md 已成跨工具事实标准
（493 仓库仅用 AGENTS.md），但 Skills / subagents / hooks / MCP 采用率低，Skills 中 85.5% 无附加资源。
结论：当今开源界的 harness engineering 基本还只是 context engineering。

## 5. 代码库语义密度与上下文生命周期（证据分级较弱，标注）

- **语义密度**（arXiv:2604.07502，单作者预印本，部分结论仅理论论证）：日志格式对照实验——激进压缩
  使输入 token −17%，却让**总会话成本 +67%**（解释负担转移到推理阶段）。
  有实验支持的部分：加强命名、强化 commit message 信息量、保留日志诊断上下文。
  仅理论/实践者报告、**不宜当定论**：减少文件拆分、重估 SOLID 的 SRP/OCP、微包合并、纵向切片架构。
- **上下文生命周期**（Anthropic《Best practices for Claude Code》/《Using CLAUDE.md files》）：
  任务间 `/clear`；用 subagent 隔离"实现"与"审查"这类需要不同视角的阶段；早期任务遗留上下文会污染后续判断。
- **Agents 自我验证**：Claude Code SDK 文档强调"Agents that can check and improve their own output are
  fundamentally more reliable"——给 Agent 具体可检验的目标（测试、视觉稿、规则），而非抽象指令。

## 6. 可点开的来源索引（按证据强度）

**强（同行评审 RCT / 大规模纵向因果 / 严格灰文献综述）**
- Cui et al. 2024《The Effects of Generative AI on High Skilled Work》arXiv:2410.12944
- METR 2025《Measuring the Impact of Early-2025 AI on Experienced OSS Developer Productivity》https://metr.org/Early_2025_AI_Experienced_OS_Devs_Study.pdf （arXiv:2507.09089）
- He et al.《Speed at the Cost of Quality》arXiv:2511.04427
- Borg et al.《Echoes of AI》Empirical Software Engineering 31:161 / arXiv:2507.00788
- Fawzy et al.《Vibe Coding in Practice》ICSE-SEIP '26 / arXiv:2510.00328
- Deshraje Urs 2025《Human-AI Pair Programming》DOI:10.5281/zenodo.16501130

**中（预印本但有严格基准/对照）**
- Gloaguen et al.《Evaluating AGENTS.md》arXiv:2602.11988 / https://openreview.net/pdf/2a93dbeb647948825ffd908241c9174346c229d3.pdf
- DualGauge arXiv:2511.20709 · SpecBench arXiv:2606.20585 · Balepur et al. arXiv:2607.26375
- Galster et al.《Harness Engineering for Agentic AI Coding Tools》arXiv:2602.14690
- SWE-AGI arXiv:2602.09447 · SPECMINE arXiv:2608.25202

**工程框架（弱证据/经验总结，可操作性强）**
- Böckeler《Harness engineering for coding agent users》https://martinfowler.com/articles/harness-engineering.html
- Anthropic《Best practices for Claude Code》https://www.anthropic.com/engineering/claude-code-best-practices
- Anthropic《Common workflows》https://docs.anthropic.com/en/docs/claude-code/common-workflows
- Command Coding ACM 3832783.3834536 · 《Building agents with Claude Agent SDK》https://anthropic.com/engineering/building-agents-with-the-claude-agent-sdk
- Matt Pocock / `mattpocock/skills`（先期实践，非权威定论）：四条底层原则（先理解再改 / 最小变更 / 先写测试 / 保持简洁）对应《程序员修炼之道》/ DDD 统一语言 / Kent Beck XP / Ousterhout 深模块；TDD 收窄为 red→green + pre-agreed seam + tracer bullet，反模式 implementation-coupled / tautological / horizontal slicing。

## 7. 证据冲突与边界（避免误读）

1. **55.8% vs −19%**：前者单合成任务 / 95 受试 / 未同行评审，后者真实仓库 / 资深维护者 RCT——
   不矛盾，测的是不同任务粒度。
2. **Cursor 纵向研究 vs Echoes of AI**：前者测项目级质量指标恶化，后者测他人手工演进体验无显著差异——
   代码级指标恶化不立刻等于他人维护困难，但长期速度仍受技术债拖累。
3. **上下文文件"有害" vs 厂商推荐**：ETH Zurich 测的是"自动生成 + 全量注入 + 单块 markdown"，
   不适用于动态按任务投递规则或 hook 强制执行；`zj-repo-init` 的"手写 + 渐进暴露"是另一对象。
4. **本页只取证、不裁决**：任何"该不该采用某实践"的判断留给
   A1 共识文档 → A2 筛选标准 → f(x,y) 判定 → Human 的链路；本页不参与任何一层裁决。

## 8. 蒸馏样本证据：zh-google-styleguide（2026-12-07）

> 本节归置 `zj-best-practices-distill` 一轮蒸馏的一手证据。发布物
> （`skills/engineering/zj-repo-init/develop-guides*` 模板）只写规则本身，**不携带来源与证据标注**
> ——标注属污染源。分级与 Human 复核留在过程区决策记录（按 ADR 0010，closeout 清理），
> 本节只提供可复核的一手锚点；本节不参与裁决（见 §7.4）。

- 仓库：https://github.com/zh-google-styleguide/zh-google-styleguide
- 固定版本：`c1f8ac9138bce1b829fdffcfa03e8df44584ef22`（2025-03-15，浅克隆 `git rev-parse HEAD`）
- 取证方式：`git clone --depth 1` + `git ls-files` 全量清单 + 仓内文件行级阅读；SHA 与过程记录机械比对一致。
- 判定链路产出：B（选择性蒸馏），Human 两次确认；判定规则见 A2，本节不复述。

### 8.1 D1 判断成本治理（强）

33 组「定义 / 优点 / 缺点 / 结论」结构集中在 **2 个文件**：

- `google-python-styleguide/python_language_rules.rst:4-37`（19 组；Lint 节：定义 pylint → 优点「发现疏忽」→ 缺点「不完美，需绕过/抑制/改进」→ 结论「必须用，且抑制注释可搜索、可重新评判」）。
- `google-cpp-styleguide/others.rst:7-33`（14 组；右值引用节：定义 → 优点 `:19-25` → 缺点 `:27-29` → 结论 `:31-33`）。

逐文件 Bash grep 复核：其余 60 个文件为 0；全仓 优点 / 缺点 / 结论 = 33 / 33 / 33。
`google-java-styleguide/introduction.rst:3-5,23-24`：只写硬性规则，避免无法明确执行的建议；示例不具规范性。

### 8.2 D2 早期质量约束（弱）

- `README.rst:18-24,42`：8 份中文指南是项目唯一内容，Sphinx 生成 HTML / CHM / PDF。
- `.readthedocs.yaml:17-35`：固定 OS 与 Python 版本、pdf/epub 输出、requirements 固定。
- `Makefile:121-130`：`linkcheck` / `doctest` 可手动执行。
- 限制：`.readthedocs.yaml:23` 的 `fail_on_warning` 被注释掉；无「同类问题第二次出现 → 改规范」的仓内证据。故只作弱证据。

### 8.3 D4 机械约束（弱）

- `git ls-files` 全清单无 `.github/`、`.husky/`、`.githooks/`、linter 配置与结构测试（单模式 Bash grep 交叉复核 NONE）。
- 工具倡导只在规范正文：`google-cpp-styleguide/magic.rst:66-77`（cpplint + NOLINT/NOLINTNEXTLINE）、`google-python-styleguide/python_language_rules.rst:20-37`（pylint disable + 可搜索抑制注释）、`google-typescript-styleguide/type_system.rst:402-416`（tslint 抑制 + 文档说明合理性）、`google-typescript-styleguide/consistency.rst:48-52`（能自动化则自动化）。
- 边界：被评审对象正文中的工具倡导 ≠ 本项目自身机械约束；故弱证据，不写成 hook / linter 已落地。

### 8.4 D6 Human-Role 明确（强）

- `google-typescript-styleguide/consistency.rst:11`：场景化问题由当事人自决，默认回答「不管了」。
- 同文件 `:27`：语义等价写法只选一种，避免代码审查中的无意义争辩。
- 同文件 `:48-52`：审查员着力提高代码质量而非强制推行规则；能自动化则自动化；无关紧要问题直接无视。
- `google-typescript-styleguide/type_system.rst:33,40`：类型记号由代码审查员决定；作者可自由决定是否标注返回类型，审查员仅对复杂类型要求澄清，项目内部可另行规定。
- 边界：这些是**被翻译的 Google 规范正文**里的作者 / 审查员 / 工具角色，不是本仓维护流程的角色约定；Human 复核时明确接受此文档级证据口径。

### 8.5 未采纳维度

- D3 客观度量：全仓 `grep -R -n -E '基准测试|效率提升|覆盖率|统计指标|量化指标|性能基线'` 零命中（单模式 Bash grep 交叉复核）；无 benchmark、无前后对比数据。
- D5 上下文纪律：`git ls-files` 无 AGENTS.md / CLAUDE.md；无分层手册与晋升门槛；非 Agent 消费型仓库，天然不适用。

## 9. 蒸馏样本证据：xai-org/grok-build（2026-12-07）

> 本节归置 `zj-best-practices-distill` 一轮蒸馏的一手证据。发布物只写规则本身，不携带来源与
> 证据标注；分级与 Human 复核留在过程区决策记录（按 ADR 0010 临时、closeout 清理），
> 本节只提供可复核的一手锚点，不参与裁决（见 §7.4）。

- 仓库：https://github.com/xai-org/grok-build
- 固定版本：`2bdd1d6a6369de0e8c68132ea4539e9abd9e14a8`（2026-09-29T16:57:09Z，"Synced from monorepo"）
- 上游锚点：`SOURCE_REV:1` = `559751fdcec02d413e4c57c8832ab275e4f44980`（上游 monorepo commit，非本仓 commit）
- 取证方式：`git clone --depth 1` + `git ls-files` 全清单 + 逐文件行级阅读；`rev-parse HEAD` 与 `show -s --format=%H` 双命令复核一致。
- 判定链路产出：A（直接蒸馏），Human 确认；其中 D3 判弱并裁定只记录、不入库。

### 9.1 D1 判断成本治理（强）

- `crates/codegen/xai-grok-pager/docs/user-guide/19-plan-mode.md:14-16,65-95`：计划审批关口、逐行评论与"请求修改"回路；plan.md 含 Context、关键路径与 verification 段。
- `crates/codegen/xai-grok-agent/templates/prompt.md:4-9,18`：破坏性与共享系统动作须确认；授权只在其声明范围内有效；完成声明须有工具输出支撑。

### 9.2 D2 早期质量约束（强）

- `README.md:108-111` 与 `Cargo.toml:1`：根 Cargo.toml 是生成物，改动指向 per-crate Cargo.toml。
- `Cargo.toml:468-485`：lint 注释记录"旧分支通过自己的 CI，合并后破 main CI"→ 调整 lint 规则并标注与 lint 配置同步。
- `clippy.toml:3-4,9-54`：最近配置不合并，需显式复制；bans 每条带 reason（TLS 策略、Windows canonicalize、子进程作用域、home 路径统一）。

### 9.3 D3 客观度量（弱）

- `crates/codegen/xai-grok-pager-pty-harness/benches/pty_bench.rs:19-25,65-75`：给出本地单场景、写基线、CI 比基线三组命令。
- `.../src/results.rs:86`：`DEFAULT_REGRESSION_THRESHOLD = 0.15`（p99 增长 >15% 失败）；`.../benches/pty_baselines/README.md:21-30`：改性能基线须更新并在 PR 附输出。
- 边界：`git ls-files` 交叉复核该目录只有 README，无 `<platform>.json` 基线值，也无门禁输出数值。按 §3 D3 强证据门槛只能判弱；不进发布物。

### 9.4 D4 机械约束（强）

- `clippy.toml:40-54`：11 条 disallowed-methods，由 cargo clippy 强制；TODO 与 allow-invalid 注明例外条件。
- 84 个 crate 的 `lib.rs` 含 `#![deny(clippy::indexing_slicing)]`（机械计数）。
- `crates/codegen/xai-grok-hooks/examples/README.md:32`：系统提示已劝阻的递归 grep 仍做硬阻断——"prompt is advisory — this hook makes it a hard, deterministic block"。
- `crates/codegen/xai-grok-sandbox/tests/fixtures/violations/README.md`：真实 Seatbelt 捕获 + negative cases 驱动结构测试。

### 9.5 D5 上下文纪律（强）

- `crates/codegen/xai-grok-agent/templates/prompt.md:23-42`：注入的是有界的生成索引，禁止直读索引；写入只允许 `topics/` 与 `observations/_inbox/` 下的 Markdown；历史笔记是记录而非规则。
- `crates/codegen/xai-grok-pager/docs/user-guide/13-memory.md:239-245,405,428`：`/dream` 晋升门槛 `min_hours=24`、`min_sessions=5`，`soft_threshold_tokens=4000`；旧工作区记忆附 staleness note。

### 9.6 D6 Human-Role 明确（强）

- `crates/codegen/xai-grok-agent/templates/prompt.md:4-8`：授权范围、引用文本不是指令、不得代发。
- `crates/codegen/xai-grok-pager/docs/user-guide/22-permissions-and-safety.md:33-40,104-115,123-136,199,330-332`：权限模式、管理员用 `requirements.toml` 锁定 always-approve、deny > ask > allow、复合命令分段匹配。

### 9.7 未采纳维度

- D3 客观度量：见 §9.3，门禁脚本与阈值存在但无基线数值，按 Human 裁定只记录、不蒸馏。
- 公共镜像的边界：`git ls-files` 无 `.github/`、CODEOWNERS、AGENTS.md / CLAUDE.md（双链复核 0 命中）；证据取产品自身机制与仓内配置，不外推为公共仓的 PR 流程。

## 10. 蒸馏样本证据：xerrors/Yuxi（2026-12-08）

> 本节归置 `zj-best-practices-distill` 一轮蒸馏的一手证据。发布物只写规则本身，不携带来源与
> 证据标注；分级与 Human 复核留在过程区决策记录（按 ADR 0010 临时、closeout 清理），
> 本节只提供可复核的一手锚点，不参与裁决（见 §7.4）。

- 仓库：https://github.com/xerrors/Yuxi
- 固定版本：`eaee97be12026a6f59eb00b6792862b3bcc83b1f`（2026-12-05T21:54:20+08:00，"chore(abridge): 升级默认接入至 0.5.5 (#1239)"）
- 取证方式：`git clone --depth 1` + `find` 全清单 + 逐文件行级阅读；`rev-parse HEAD` 与 `log -1 --format=%H` 双命令复核一致。
- 判定链路产出：A（直接蒸馏），Human 确认；D3 判弱并裁定只记录、不入库。

### 10.1 D1 判断成本治理（强）

- `docs/develop-guides/contributing.md:101-113`：独立审阅的触发边界（权限、隔离、凭据、持久数据、迁移、事务、队列恢复、外部副作用、公开兼容、模型可执行操作、削弱合并与测试保障）与五项审阅问题。
- `docs/develop-guides/decisions/README.md:5-13,31-45`：四态生命周期、Owner、统一字段与「旧能力不存在 / 重新引入条件」。
- `.github/PULL_REQUEST_TEMPLATE.md:18-23`：验证与风险段要求写明实际检查、重要未验证范围、高风险反例与回滚步骤。

### 10.2 D2 早期质量约束（强）

- `docs/develop-guides/engineering-trust.md:3-45`：把实现视为待证伪候选；主张在语义 Owner 处闭合；证据等级六层；每个 guard 一条能恢复目标缺陷的代表负例。
- `.github/workflows/ci.yml:69-75`：`required` job 用 `if: always()` 汇总全部 needs 再检查。
- `docs/develop-guides/testing-guidelines.md:109-123`：按改动面选择提交前检查与扩大验证的条件；`:28,61-75` 给出覆盖取舍与「覆盖率不作为增长目标」。

### 10.3 D3 客观度量（弱）

- `docs/intro/evaluation.md:14-24,60`：定义 `recall@K` / `f1@K` / `answer_correctness` / `overall_score`，并要求同数据集、同配置比较；明确没有通用及格线。
- `docs/develop-guides/decisions/archived/0.7.3/14-frontend-ux/2026-09-08-performance-and-bundle-optimization.md:33`：构建观测基线 4595→944 KB、1226→653 KB、1992→112 KB、1463→1258 KB。
- 边界：数值存在但标注为「非固定 oracle」，且没有命令与结果配对、不是 PR 阻塞门禁。按 §3 D3 强证据门槛判弱；Human 裁定只记录、不蒸馏。

### 10.4 D4 机械约束（强）

- `scripts/ci/gate.py:60-95`：只接受必需 job `success`；`skipped` 仅对明确未选择的检查允许；失败、取消、缺失、意外跳过一律拒绝。
- `scripts/ci/verify_engineering_contracts.py:68-72,780-801`：分层 AGENTS 字符预算 5000 / 2400 / 1000 / 3200，检查单 H1、链接有效与超限；`trust.yml` 同时运行其负向控制 unittest。
- `backend/pyproject.toml`、`frontend/eslint.config.js`、`.github/workflows/` 14 个 workflow（含 codeql、dependency-audit、system-tests 等）。

### 10.5 D5 上下文纪律（强）

- 分层文件行数：根 `AGENTS.md` 56 行、`backend/AGENTS.md` 41 行、`docs/AGENTS.md` 9 行；根文件 `AGENTS.md:5-11` 规定按任务范围加载，子树规则只补充、不回抄。
- `docs/AGENTS.md` 末段：工程契约检查限制各层 AGENTS 字符数，超限先移走专题说明；确需调整预算须同步更新决策与检查器。
- `docs/develop-guides/decisions/README.md:49-51`：决策记忆只保留非平凡 why，不复制推理流水账到多处。

### 10.6 D6 Human-Role 明确（强）

- 根 `AGENTS.md:32-40`：完成报告、HTTP 200、日志关键词、mock 调用次数均不是最终事实；实际执行命令、结果与未执行原因写入 PR，未验证不能写成通过。
- `docs/develop-guides/contributing.md:143`：Agent 创建 PR 前先展示拟提交标题与完整正文，得到明确确认；确认不跳过测试、敏感信息检查或 CI。
- 同文件 `:190`：AI 辅助贡献和人工贡献使用相同 Review、测试和 PR 要求，贡献者对最终代码、文档、安全性和验证结果负责。

### 10.7 未采纳维度

- D3 客观度量：见 §10.3。指标定义与归档数值只记录；无可复现命令与门禁输出，按 Human 裁定不进发布物。

## 11. 蒸馏样本证据：Mark7766/ai-working-ok（2026-12-08）

> 本节归置 `zj-best-practices-distill` 一轮蒸馏的一手证据。发布物只写规则本身，不携带来源与
> 证据标注；分级与 Human 复核留在过程区决策记录（按 ADR 0010 临时、closeout 清理），
> 本节只提供可复核的一手锚点，不参与裁决（见 §7.4）。

- 仓库：https://github.com/Mark7766/ai-working-ok
- 固定版本：`28d42d558f27faa20ac0dbc418f8ae0eaedcf8cb`（2026-07-26T00:44:39+08:00，"chore(memory): Act 阶段 — 记录 TASK-003 首次发版 v1.0.0"）
- 取证方式：`git clone --depth 1` + `find` 全清单 + 逐文件行级阅读；`rev-parse HEAD` 与 `show -s --format=%H` 双命令复核一致。
- 判定链路产出：B（选择性蒸馏），Human 确认；只蒸 D1/D2，其余维度只记录。

### 11.1 D1 判断成本治理（强）

- `AGENTS.md:15-34`：Plan 阶段强制读 8 个规范/记忆文件，Act 阶段强制回写 task-history、按需更新 decisions-log 与 project-memory，事实过时的常驻文件同步更新。
- `.github/agent/work-standards.md:13-29`：任务启动写目标、产出、标准、时间；收尾执行 Act 并在输出中包含「记忆更新」小节。
- `.codex/skills/ai-working-ok/verification.md:9-26`：通用验收清单（目标达成、质量检查、PDCA Act），另有 7 类场景专属清单。
- `.github/agent/memory/decisions-log.md:9-38`：ADR 模板含日期、状态、决策者、背景、方案对比、决策、理由、影响。

### 11.2 D2 早期质量约束（强）

- `AGENTS.md:97-103`：模板优先、占位符由安装流程替换、已安装文件首行版本标记、语义版本与 Upgrade 保留项目定制。
- `.github/workflows/ci.yml:22-70`：shell 语法与可执行位、版本标记存在、根目录无占位符泄漏、临时项目安装后运行 verify.sh。
- `.github/workflows/memory-check.yml`：核心文件变更但记忆未更新时发 PR 评论提醒。

### 11.3 D3 客观度量（弱）

- `.github/agent/work-standards.md:94-105`：来源 A/B/C/D 分级，核心结论至少 A/B 级，C/D 标注待验证，关键数据给具体数值。
- `.codex/skills/ai-working-ok/verification.md:78`：数据分析额外验证要求数据来源和处理步骤可复现。
- 边界：全仓 benchmark / baseline / p95 / 通过率 / 效率提升等量化关键词零命中（跨 md/yml/sh 交叉复核）；仅有 16KB 包体积、30 条记录上限等规模数，无实测结果与门禁输出。

### 11.4 D4 机械约束（弱）

- `.github/workflows/ci.yml:35,56,68` 共三处 `exit 1`：可执行位、版本标记、占位符泄漏；其余步骤为安装完整性验证。
- `.github/workflows/memory-check.yml` 只创建 PR 评论，明确写明可忽略提醒，不阻断合并。
- 根 `AGENTS.md` 的 Plan/Act 强制步骤、七场景工作流与验收清单均为文字约定，无 hook / linter / 结构测试强制执行。

### 11.5 D5 上下文纪律（弱，含反例）

- 正向部分：三层记忆按寿命分工（`AGENTS.md:105-116`），`task-history.md:5` 限制最近 30 条、超出归档。
- 反例：`AGENTS.md:15-23` 要求每次任务读完 8 个文件；根 `AGENTS.md` 139 行、SKILL.md 421 行、workflows 257 行、work-standards 241 行等合计约 2609 行，且无按需加载或晋升门槛。此形态与 A1 原理 5 相悖，明确不蒸馏。

### 11.6 D6 Human-Role 明确（弱）

- `.github/agent/system-prompt.md:101-120` 的「角色切换」是 Agent 侧模式（研究员 / 分析师 / 撰稿人 / 方案设计师），不是 Human 角色划分。
- `.github/agent/workflows.md:16,58,87` 存在「与用户确认假设 / 目标 / 大纲」关口；`.github/agent/memory/decisions-log.md:16-18` 有决策者字段。
- 边界：未见 Human 审查 / 否决 / 亲自动手的 PlayBook，也无保持 Human 理解力的机制，故只判弱。

### 11.7 未采纳维度

- D3 来源分级与 SMART：属分析规范，无实测数值支撑，不进模板。
- D4 CI 形态检查：模板已有更强的 CI 聚合与防假绿条款，低价值重复。
- D5 强制加载大上下文：与 A1 原理 5 直接冲突，作为反例记录。
- D6 Agent 角色切换：非 Human Role，不进 PlayBook；Role 集不动。

## Source map

- 原始检索语料（含全部链接与摘要）随本次 dp-driven run 存于过程区（按 ADR 0010 临时、closeout 时不持久化），
  不在此处引用具体路径；证据摘要已完整并入本页 §1–§7。
- 消费方：A1 共识文档 `design.human-coding-with-ai-best-practices`（已落盘）与其派生的 A2 筛选标准
  `design.human-coding-with-ai-screening-criteria`（已落盘）；本页是两者的取证输入。

## Related authority

- [Harness engineering（Böckeler）](https://martinfowler.com/articles/harness-engineering.html) — Guides/Sensors × Computational/Inferential 框架的原始出处。
- [Skill runtime closure](../designs/zj-skill-runtime-closure.md) — 目标仓库 bare `docs/...` 与源仓 `../docs/...` 的分界；develop-guides 写入面受此约束。
