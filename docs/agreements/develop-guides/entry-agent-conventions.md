---
doc-kind: agreement
authority: primary
authority-id: agreement.develop-guides.agent-conventions
model-elements: [entity.agreement]
---

# Agent conventions（Agent 工程约束）

> **落位**：`docs/agreements/develop-guides/entry-agent-conventions.md`。
> 本 topic 回答：Agent 在本仓库必须遵守的工程约束与 issue tracker 协议。
> **本 topic 吸收了原 `agent-workflow/` 三份协议的内容**（issue-tracker / triage-labels / domain-docs），
> 它们是先期学自 Matt Pocock 实践的产物，属过渡态——完整最佳实践成型后归于此。

## 1. 工程纪律（Agent 必须遵守）

以下规则来自共识文档的第一性原理，是本仓库对 Agent 的硬约束：

1. **先理解再修改**：动手前掌握现有代码结构、依赖关系与上下文；不在不了解的模块里改代码。
2. **最小变更**：在满足需求前提下修改范围越小越好；Non-goals 中声明的边界不可越。
3. **先写测试**：功能代码的交付以测试通过为结束标志；用 red-green 循环，不做水平切片。
4. **保持简洁**：代码易理解、易修改；复杂性是技术债的来源。
5. **判断不外置**：需求澄清、架构取舍、质量决策、签核由 Human 承担；Agent 不自行决定。
6. **裁决不沉默**：语义判断标注为语义判断，不得以确定性语气呈现；冲突与修正必须记录。
7. **完成声明绑定工具输出**：只有工具结果支持时才说"已完成 / 已修复 / 已测试"；未验证的部分须明确说明未验证及原因。
8. **完成以真实系统事实回读为准**：任务报告、HTTP 200、日志关键词与 mock 调用次数不是最终事实；按风险回读数据库、文件、对象、DOM 或协议结果。

### 1.1 触发式纪律（来自 superpowers）

工程纪律不写成泛泛原则，写成**触发条件 → 强制动作**：

| 触发时机 | 强制动作 |
| --- | --- |
| 动手写代码之前 | 先澄清意图与原因；小改动在对话中确认，项目级改动写设计文档 |
| **动手改任何文件之前**（含 docs） | **先切开发分支**（`git checkout -b <topic>`），不在 `main` 上直接改；确认起点与 `origin/main` 同步 |
| **实施前遇到既有契约** | **先 grep 既有契约中的相反决策**（含 references/、scripts/ 注释、测试固化决策）；发现冲突就停，用 grilling 澄清 scope 再动手——不静默推翻被测试固化的旧决策 |
| 设计批准后 | 建隔离分支/工作区，验证干净测试基线 |
| 计划确认后 | 拆成 self-verifying-step（自带测试周期、可被新 reviewer 独立把关），每项含验证步骤；路径粒度按载体寿命决定 |
| **写验收判据时** | **检查判据依赖的能力是否在同一或更早切片**——若判据依赖后续切片才交付的能力，先标注前置关系或调整判据归属，避免判据错配（P3"单篇存入<5s"依赖 P4 增量 audit 的教训） |
| 实现中 | RED-GREEN-REFACTOR：先写失败测试，再写最小实现 |
| 新增 guard 时 | 保留一条能让目标缺陷在正确原因上变红的代表负例；撤回修复后该用例必须失败 |
| 任务之间 | 对照计划审查；关键问题阻塞后续 |
| **任务完成后** | **推分支 → 开 PR**，让 required checks 在 PR 上跑；**禁止直推 `main`**（直推绕过门禁，见 §1.4） |
| 任务完成后 | 验证测试，给出合并/PR/保留/丢弃选项，清理工作区 |
| **单测全绿后、声明完成前** | **必须跑跨脚本 e2e + 真实数据一次**——合成 fixture 会遮住真实格式（如 JSON 单行 frontmatter 遮住 YAML datetime 序列化 bug），内部函数层测不到 CLI 参数接线；两者列为"完成"的必要条件而非可选加固 |
| **契约/枚举或派生渲染变更时** | **先枚举全部派生与快速路径消费方**（如权威渲染与 `curate` 的快速渲染入口）并锁定 byte-equal + 单一权威委托；只改一处会造成双实现漂移；Plan Scope 审查须把这些入口显式列入 |
| **以外部实物为迁移起点的 Plan 冻结前** | **前置「设计文档 schema_version vs config/缓存 meta 实物」机械比对**；不得沿用文档中未落地的历史值（如「1→2」漂移），以实物为准 |
| **扩展派生句模板或其保护正则时** | 同步扩展保护正则并补「手改该句 → audit ERROR」红测，同时验证普通散文不误报；正则精确枚举优先于宽泛形态匹配 |

这些是强制流程，不是建议。技能在相关时机自动触发，无需人工记起。

**「先分支、后 PR」纪律（2026-12-15 确立）**

- **定义**：任何改动——代码、docs、skill——都从 `main` 切出 topic 分支开始；开发验证在分支上完成，
  结束后推分支、开 PR 合并，不在 `main` 上直接 commit/push。
- **优点**：PR 是 required checks（`closure-lint` / `ui-contract`）真正生效的唯一入口；改动在合并前
  可被独立 review，失败不污染主干；`main` 保持随时可发布状态。
- **缺点**：多一次切分支/开 PR 的操作开销；单人仓库看似"绕路"。
- **结论**：采纳。**理由不是流程洁癖，而是机械事实**——本仓 main 保护配置为「required 只拦 PR
  合并、不拦直推」且 `enforce_admins=false`，直推 main 必然触发
  `Bypassed rule violations: N of N required status checks are expected`，门禁形同虚设。
  纪律只靠人记会漏（2026-12-15 已发生一次），因此固化为本条 + §1.4 的闸门说明。
  修复路径：`git checkout -b <topic>` → 开发验证 → `git push -u origin <topic>` → 开 PR。

### 1.2 上下文分层与机械约束（来自 ECC）

按"是否常驻上下文"对工程约定分层，不把所有规则塞进同一份文档：

| 类别 | 加载时机 | 承载内容 |
| --- | --- | --- |
| Skills | 任务需要时 | 可复用工作流 |
| Agents | 隔离上下文 | 独立视角的工作（规划/实现/审查） |
| Rules | 总是加载 | 项目级强制标准——因此选择性安装 |
| Hooks | harness 事件触发 | 约束在模型上下文外执行 |
| Instincts | 相关时召回 | 从真实会话习得的模式 |

原则："Optimize the context window. Persist everything else." 能写成 hook / linter /
结构测试的约束，不写进 prompt——与原理 4 一致。

**上下文文件的作用域下沉**：不为整个仓库写一份大 `AGENTS.md`；只在不变量真正适用的最窄目录放小文件，每条只写不可从代码推断的事实（例：某模块「测试不得用 sleep/timeout 同步，等显式信号或可观察状态」；某模块「改 raw event 时 writer、reducer、fixture 同时改，禁止跨二进制兼容层」）。指针页只指向外部权威，不复述规范正文。

**常驻指令有字符预算并由工具检查**：按文件层级设上限，超限时把专题移出常驻文件，不靠人自觉精简；单 H1、链接有效性与预算都交给一致性检查器。

**机械约束必须自带修复路径**：结构测试与 linter 报错不只写「禁止 X」，还要写「改走 Y」；禁用 API 的配置项附 reason 与例外条件。否则 Agent 只能猜替代方案，判断成本又回到人身上。

**权限闸门按默认态与分段判定**：跨作用域合并规则时拒绝优先于询问与允许；允许规则不构成闭合白名单，默认拒绝须显式配置。
复合命令逐段匹配，任一段未获授权即整体不通过。只读或计划闸门须覆盖 shell 重定向、外部工具与委派子代理等等效写入通道，
只拦编辑工具的闸门会被绕过。

**例外/抑制必须可搜索并可复评**：

- lint/规则抑制必须写行内理由注释（例：`# pylint: disable=invalid-name  # WSGI 接口名`），禁止无理由的全局抑制；理由缺失视为未处理告警。
- 抑制优先选可 `grep` 的符号化告警名，便于定期搜索、重新评判与回收例外。
- 能由工具自动执行的风格规则交给工具；审查员不为纯形式一致性发起争论（见 Human roles §2）。

**规则配置的作用域与生成物**：工具取最近配置且不合并时，同一规则须在每处显式复制并校验同步；
生成物标记为只读，改动指向生成源与固定版本锚点。

**预置产物带版本标记，升级保留本地定制**：安装或预置生成的文件首行写版本标记；升级时按模板差异合并，保留目标项目已有的定制内容，不整文件覆盖。

### 1.3 Skill 生命周期与可达性（来自 mattpocock/skills）

工程约定按生命周期分层，并按"谁能触发"分类：

| 生命周期 | 含义 | 是否进仓库索引 |
| --- | --- | --- |
| promoted | 日常使用，有维护承诺 | 是：按本仓 AGENTS.md 约定的发现/登记机制 |
| in-progress | beta，公开征求意见 | 否 |
| misc | 保留但少用，不推广 | 否 |
| deprecated | 不再使用 | 否 |

**变更同步义务**：改一个 skill 的行为，须同步它的文档页（What it does / When to reach for it /
Common questions / It's working if）与路由页。路由页若列出已不存在的 skill，就是"说谎的路由"，
比没有路由更糟。

**可达性分类**：user-invoked（仅 Human 可达，显式 disable-model-invocation）vs model-invoked
（模型与 Human 都可触发）。可达性是设计决定，不默认所有能力都给模型。

**fresh context 子 agent**：派 subagent 时明确用新上下文窗口——某些 harness 默认 fork 父对话，
而继承父上下文正是 subagent 要逃离的东西。

### 1.4 CI 闸门与防假绿（来自 openai/codex）

| 触发时机 | 强制动作 |
| --- | --- |
| 配置合并闸门 | 把所有 blocking checks 收进一个版本化的聚合 job；聚合 job 用 `always()` 保证依赖失败时仍上报失败，分支保护只 require 这一个 check |
| 复用 workflow / 嵌套 job | 对 `needs.<job>.result` 显式断言 `success`，不把「job 被跳过」当成通过 |
| PR 触发 required checks | 跑在 GitHub 的 synthetic merge commit 上，覆盖已入目标分支的内容与冲突 |
| CI job 结束 | `git status --porcelain` 必须为空；生成物须落隔离目录，不留脏工作区 |
| 设计 CI 分层 | PR 只放快检（fmt / 小矩阵 lint / 单平台测试），重矩阵放合后；同一检查能用单一构建系统表达时，优先把 PR 版放进该系统 |

**理由**：GitHub 在依赖失败时默认 skip 下游 job；若 required check 被 skip，保护规则会显示成功——这是结构性假绿，须在闸门层消除。

**required check 的生效边界**：分支保护里标记为 required 的 check 只在 **PR 合并**时拦截，不拦对
受保护分支的**直推**（除非另开 branch restriction / `enforce_admins`）。因此「测试全绿后直推 main」
看似严谨，实则让 required checks 完全没有机会运行——remote 会回一句
`Bypassed rule violations: N of N required status checks are expected`。修复路径唯一：走分支 + PR，
让 checks 跑在 PR 上；不要在直推后补开 PR 假装经过门禁（此时改动已在 main，PR 无意义）。

**机械 verifier 必须声明能力边界**：写明它能证明什么、不能证明什么（例如 oracle 是否独立、远端是否设为 required、语义取舍是否正确）。边界内的结论交给工具，边界外仍由 Reviewer 依真实系统证据裁决；审计投影由仓库事实重生成，不入库、不手工编辑、不反向定义事实。

**文档示例禁用字面 markdown 链接/图片语法**：技术文档里举例说明 markdown 链接或图片写法时，用文字描述（「感叹号 + 方括号 alt 文案 + 圆括号相对路径」的图片形式，或「方括号文本 + 圆括号目标」的链接形式）而非字面语法符号——`check-docs-dangling-refs` 会把字面示例当真实链接解析，报 dangling link ERROR（2026-12-17 网页存档任务中在 plan 与 findings 文档连续触发 3 次，连本规则首稿也踩了一次）。这是「工具把示例误判为事实引用」型假红，属本节防假绿纪律在文档写作侧的对应物：示例要能被读，不能被解析器误执行。

## 2. Issue tracker 协议

> 本仓库使用的 tracker 类型与具体命令，由 zj-repo-init 在预置时写入。下方是形状，具体值按目标仓库协议填。

- **Tracker 类型**：GitHub（repo `jununfly/ZAgentic`，gh CLI）
- **创建工单**：`gh issue create --title "..." --body-file /tmp/x.md`（长正文写临时文件，不走 shell 内联）
- **读取工单**：`gh issue view <n> --comments`
- **发布 spec/tickets**：按依赖顺序发布；阻塞边用 tracker 的原生关系表达，或写入工单文本。
- **PR/MR 是否算请求面**：否（单人仓库，无外部贡献者面）
- **Bug 报告字段（即接收标准）**：复现步骤 / 期望与实际行为 / 版本与环境 / 日志与诊断信息（脱敏）/ 根因分析或修复思路（若已有）。缺字段的工单先退回补充，不进入 Agent 执行。

## 3. Triage 角色与标签

五个 canonical role 名固定，标签字符串按目标仓库实际配置：

| Role 名 | 本仓库标签 | 含义 |
| --- | --- | --- |
| `needs-triage` | `needs-triage` | 维护者需评估 |
| `needs-info` | `needs-info` | 等待报告人补充信息 |
| `ready-for-agent` | `ready-for-agent` | 规格完整，可由 Agent 接手 |
| `ready-for-human` | `ready-for-human` | 需 Human 实现 |
| `wontfix` | `wontfix` | 不处理 |

Agent 提到 role 时说 role 名；打标签时用右列的实际字符串。

## 4. 文档入口

- 开始前读本手册（`docs/agreements/develop-guides.md`）；需要细节时进 topic。
- 文档地图：`docs/README.md`
- 遇到 ADR 冲突**显式标出**，不静默覆盖。

## 迭代声明

本 topic 是**循环 3 的改进对象**。蒸馏归纳的工程实践经 Human 批准后回写；改动须同步检查
是否影响共识文档（A1）与筛选标准（A2）。
