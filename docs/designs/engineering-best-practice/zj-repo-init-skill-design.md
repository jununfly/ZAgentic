---
doc-kind: design
authority: primary
authority-id: design.repo-init-skill
model-elements: [entity.design, entity.contract]
---

# zj-repo-init 设计文档（与实现对齐 · prompt-driven 配置模块）

> 本页梳理 `skills/engineering/zj-repo-init/` 的**实际设计**。断言锚到 `SKILL.md` 的四个阶段与
> 九个自带模板（3 tracker + triage-labels + domain + develop-guides 手册 + 3 topic）；它不是操作指南（调用步骤见 skill 自身 `SKILL.md`）。
> **全文最关键的一条区分**：skill 自带的是**模板**，运行时写入的是**目标仓库的协议文件**。
> 两者同名不同址——模板随 install 分发，协议落在目标仓库 `docs/agreements/agent-workflow/` 与
> `docs/agreements/develop-guides*`。

## 1. 定位：把"协作入口配置"做成一个深模块

按 `zj-codebase-design` 的术语，本 skill 的模块形状是：

| 角色 | 落点 | 说明 |
| --- | --- | --- |
| **Module** | `zj-repo-init` | 一次性配置器；无脚本、无状态、无锁 |
| **Interface（对 Human）** | 三个决策 | tracker 选择、triage label 映射、是否预置 develop-guides（逐次问、不设默认） |
| **Interface（对消费者）** | 三个必写 surfaces + 一个条件 surface | issue tracker、triage 词表、Agent entrypoint；develop-guides 是 Human 确认才写的第四面 |
| **Implementation** | 四阶段控制流 + 九个模板 | Discover → Ask & propose → Write after confirmation → Finish |
| **Seam** | 目标仓库的 `docs/agreements/agent-workflow/*.md` + 根规则文件的 `## Agent skills` block | 下游 skill 读这些文件，**不读 skill 本身** |
| **Adapter** | `issue-tracker-github.md` / `-gitlab.md` / `-local.md` | 三个 tracker 方言满足同一个 tracker seam |

**深度判据**：对外只有"三个问题 + 三份协议 + 条件性 baseline"，背后封装了 tracker CLI 方言、编号空间歧义、
PR 是否算请求面、role→label 映射、doc-map 硬前置等大量细节。下游只需说"按配置的 tracker 发布
ticket / 按配置的 label 打标"，不必知道 `gh`、`glab` 或 `.scratch/` 的差异。

**删除测试**：删掉本 skill，tracker 方言与 label 映射会以"每个 skill 各自硬编码 `gh issue create`"
的形式散落到 `zj-to-tickets` / `zj-to-spec` / `zj-triage` 三个调用方；配置知识从一处扩散到 N 处。

**两个 adapter 才有真 seam**：三种 tracker 模板并存，证明 seam 是实际存在的变异点，不是假想分层。

**不做的事**：不创建文档系统、不定义领域术语、不裁 ADR、不初始化 CI / license / 目录结构。
只配置协作 surfaces（三必写 + 一可选）——边界窄是有意的。

## 2. Interface：消费者看到的协议面

| Surface | 目标仓库文件 | 主要消费者 | 该接口的恒定部分 |
| --- | --- | --- | --- |
| Issue tracker | `docs/agreements/agent-workflow/issue-tracker.md` | `zj-to-tickets`（publish）、`zj-to-spec`（publish）、`zj-triage`（query/comment/label） | create/read/list/comment/label/close 六动词 + "publish/fetch 该怎么做"两问 + PR-as-surface flag |
| Triage labels | `docs/agreements/agent-workflow/triage-labels.md` | `zj-triage` | 五个 canonical role 名（`needs-triage` / `needs-info` / `ready-for-agent` / `ready-for-human` / `wontfix`）；**只有右列 label 字符串可变** |
| Documentation & agreements | `docs/agreements/agent-workflow/domain-docs.md` + 选定的 doc map | 所有读文档的 skill | 只读消费：先读 selected map，跟 root context 与已接受 ADR；不定义 layout |
| Develop guides（条件） | `docs/agreements/develop-guides.md` + `develop-guides/*.md` | Agent 本身、Human 开发者 | 手册 + 三 topic（Human / Agent / 协作）；三 part 固定，Role 集初版只「系统维护者」；**是循环 3 的改进对象，不是冻结基线** |
| Agent entrypoint | 根 `CLAUDE.md` 或 `AGENTS.md` 的 `## Agent skills` block | Agent 本身 | 三段必写指针 + 一段条件指针（develop-guides，Human 接受才写） |

**seam 落在文件上，不落在运行时状态上**：skill 跑完即退出，配置留下来给下游。这解释了为什么
没有脚本、没有 sqlite、没有锁——一次性配置不需要运行时载体（对比 `zj-dp-driven` 的过程态 sqlite）。
消费者与 skill 之间**没有 import 关系**：`zj-to-tickets:13` 等只带一句显式指针
"should have been provided to you — run `/zj-repo-init` if not"（ADR 0001 锁定）。

## 3. Implementation：四阶段控制流

| 阶段 | 动作 | 停止 / 分支条件 |
| --- | --- | --- |
| 1. Discover | 读 remote、根 `AGENTS.md` / `CLAUDE.md`、既有 Agent-skills block、`.scratch/`、`docs/agreements/agent-workflow/`、`docs/agreements/develop-guides.md`、以及一个 doc-map 候选（显式 active pointer 或 `docs/README.md`） | **硬前置（仅前三 surface）**：没有 selected document map → 停这三面的提案，让 Human 先跑 `/zj-docs-ontology`。**develop-guides 豁免**：可在无 map 仓库预置，其文档入口节写"未选 map，先跑 /zj-docs-ontology" |
| 2. Ask and propose | 总结现状，**一次只问一个决策**：① tracker（GitHub remote→GitHub，GitLab remote→GitLab，其余→GitHub/local markdown/Human 描述）② triage label 映射（默认 canonical 字符串）③ 是否预置 develop-guides（**逐次问，不设默认**） | 写前必须展示 Agent-skills block 与各 agreement 的 draft |
| 3. Write after confirmation | 写入目标仓库：编辑既有 `CLAUDE.md`，否则既有 `AGENTS.md`；两者皆无 → 问 Human 建哪个。三份 agreement 由模板生成；Human 接受 baseline 时另写 develop-guides 手册 + 三 topic | 既有 `## Agent skills` block **原地更新**，不重复追加；`domain.md` 仅改 map 名；develop-guides 的 tracker/label 槽位由第 2 步决策填入，"不可推断事实"节留空占位给 Human |
| 4. Finish | 报告 tracker、triage 词表、Agent 规则文件、选定 map（或无 map）、是否预置 develop-guides | 检测到旧 `agent-workflow/` 文件时报告"历史残留，建议人工核对后删除"，**skill 不自行删**；agreement 后续可直接改；文档系统变更归 `/zj-docs-ontology` |

**Discover 的硬前置（有限豁免）**：前三 surface 没有 map 就停；develop-guides 可在无 map 仓库预置。
这条把"配置协作入口"与"建立文档系统"解耦——前者轻、可重复；后者重、归另一个 skill 拥有。
豁免不放宽本 skill 的边界：它仍不创建 map、不改 map 结构（`SKILL.md` §1）。

## 4. Adapter：三个 tracker 模板的共性与差异

三个模板回答**同一组问题**，这是 adapter 的契约形状：六动词约定、"when a skill says publish /
fetch the ticket"各一条明确答复、以及一个 PR-as-surface flag（local 版无 PR 概念，故无此 flag）。

| 维度 | GitHub | GitLab | Local Markdown |
| --- | --- | --- | --- |
| CLI | `gh` | `glab` | 无（文件读写） |
| 编号空间 | issue 与 PR **共用**——裸 `#42` 需先 resolve（`gh pr view 42` 再回退 issue） | issue 与 MR 分开编号，`#42` 无歧义 | 无数字编号，用 `.scratch/<slug>/issues/<NN>-<slug>.md` |
| 评论术语 | comment | **note**（`glab issue note`） | `## Comments` 段追加 |
| PR/MR as request surface | flag，默认 `no`，`/zj-triage` 读 | 同左 | 不适用 |
| 外部贡献者判据（flag=yes） | `authorAssociation ∈ {CONTRIBUTOR, FIRST_TIME_CONTRIBUTOR, NONE}` | 非 project member/owner | 不适用 |
| publish | 建 GitHub issue | 建 GitLab issue | 在 `.scratch/<slug>/` 下建文件（含 `PRD.md`） |
| fetch | `gh issue view <n> --comments` | `glab issue view <n> --comments` | 读 Human 给出的路径 |

**PR-as-surface flag 默认 `no`**：这是"不替目标仓库做判断"的具体落点。只有显式设为 `yes`，
`zj-triage` 才把外部 PR/MR 当作请求面纳入 triage；内部成员的 in-flight PR 仍不算 triage 工作。

**编号空间的差异是实质性的**：GitHub 的 `#42` 歧义必须在协议里写明 resolve 顺序，否则
`zj-triage` 会把 PR 当 issue 查。GitLab/local 无此问题——这正是"adapter 封装差异"的价值。

## 5. 不变式（invariants）

1. **五个 canonical role 名固定**；可变的是 label 字符串，不是 role 语义（`triage-labels.md`）。
2. **doc map 硬前置（有限豁免）**：前三 surface 无 selected map → 停在 propose 之前；**develop-guides 豁免此前置**，可在无 map 仓库预置；不隐式创建任何 docs 结构（`SKILL.md` §1）。
3. **不拥有文档系统**：不调用 `/zj-docs-ontology`；map / category / root context / ADR layout / migration 全归它（`SKILL.md` §1、§4）。
4. **写前确认**：先展示 draft，Human 确认后才写；一次只问一个决策（`SKILL.md` §2、§3）。
5. **只改既有规则文件**：`CLAUDE.md` → `AGENTS.md` → 都没有才问 Human；不默认创建根文件（`SKILL.md` §3）。
6. **`## Agent skills` block 原地更新**：已存在则改，不重复追加（`SKILL.md` §3）。
7. **`domain.md` 仅改 map 名**：其余文本随模板，不在本 skill 内扩写（`SKILL.md` §3）。
8. **bare `docs/...` 是目标仓库路径**：运行时读写目标仓库的 `docs/` 合法；`../`-escape 回源仓
   `ZAgentic/docs` 违反 `design.skill-runtime-closure`。本 skill 是那条设计页点名的正面例子。
9. **tracker 不硬编码**：由 remote 推断或 Human 指定；Human 可描述自带 tracker 并据此生成协议（`SKILL.md` §2）。
10. **协议可后续手工改**：agreement 是目标仓库的活文件，直接编辑即可；无需重跑本 skill（`SKILL.md` §4）。

## 6. 与相邻模块的关系

| 模块 | 关系 | 方向 |
| --- | --- | --- |
| `/zj-docs-ontology` | **硬前置 owner（对前三 surface）**：doc map 的发现/建立/迁移/修复全归它；develop-guides 豁免此前置 | 本 skill 等待它，不调用它 |
| `zj-to-tickets` / `zj-to-spec` / `zj-triage` | **hard dependency 消费者**（ADR 0001）：缺配置时输出是"错的"而非"模糊的"，故带显式 one-liner 指针 | 只读目标仓库协议 |
| `zj-diagnosing-bugs` / `zj-tdd` / `zj-improve-codebase-architecture` | **soft dependency**（ADR 0001）：只用模糊 prose 提 glossary/ADR，不带 setup 指针 | 与本 seam 无契约 |
| `/zj-domain-modeling` | 领域术语归它；`domain-docs.md` 只说"用 `ZJ-CONTEXT.md` 里定义的词"，不定义词 | 消费词汇，不拥有 |
| `design.skill-runtime-closure` | 规定 bare `docs/...`（目标仓）合法、`../docs/...`（源仓）违规；本 skill 是前者的范例 | 受其约束 |

## 7. 有意不实现 / 边界

- **不写脚本、不设校验器**：prompt-driven 是刻意选择。配置是一次性 Human 决策，没有可机械验证的
  运行时状态；把"检查 agreement 是否合法"做成门禁需要目标仓库的 schema，那会把源仓约定泄漏出去。
- **不生成文档系统**：见不变式 2/3；develop-guides 豁免 map 前置不等于拥有文档系统。
- **不删除目标仓库文件**：旧 `agent-workflow/` 文件只报告为历史残留、建议 Human 人工核对删除，skill 不自行删（E1 裁决，finding `agent-workflow-migration-verdict`）。
- **不静默预置 develop-guides**：逐次问、不设默认；Human 拒绝则不写第四 surface 与其 block。
- **不给 local markdown 加 PR-as-surface flag**：它没有 PR 概念，硬加只会产生永远为 `no` 的假开关。
- **不替 Human 决定 tracker**：remote 推断只是提案；推断失败或 remote 非 GitHub/GitLab 时必须问。
- **不创建根规则文件**：两者皆无时问 Human，因为选 `CLAUDE.md` 还是 `AGENTS.md` 是仓库的策略决定。
- **不修改 ADR / 文档地图**：`domain-docs.md` 只要求"遇到 ADR 冲突要显式标出"，不裁冲突。

## 8. 验证方式

本 skill 没有机械测试（见 §7）。验证走三条间接证据：

1. **下游显式指针**：`zj-to-tickets:13`、`zj-to-spec:11`、`zj-triage:46` 都带 `/zj-repo-init`
   指针；ADR 0001 把这条指针锁为 hard-dependency 判据。
   1b. **模板接线**：`SKILL.md` §2/§3 明确写出 develop-guides 第 3 决策与四份模板的写入路径；
   `scripts/check-skill-runtime-closure.py` 0 ERROR（模板 bare `docs/...` 为目标仓库路径，合法）。
2. **消费者行为可核对**：`zj-triage` 读 PR-as-surface flag 与 label 映射；`zj-to-tickets` §5 按
   配置的 tracker 改变 blocking edge 的表达形状——配置生效时行为有可见差异。
3. **runtime closure 扫描**：`scripts/check-skill-runtime-closure.py` 允许本 skill 的 bare `docs/...`
   写操作；若某天改成 `../../docs/...` 会被判违规。

> **这个验证形状本身是一个设计取舍**：没有自动化测试 ⇒ 依赖"下游契约 + 文档地图绑定 + 人读"。
> 对一次性配置是可接受的；若未来 agent 可无人值守地跑本 skill，需补差异化验证（例：生成后再读回
> 三份协议，断言 role 集与模板一致）——但那已超出当前定位。

## Source map

- [SKILL.md](../../../skills/engineering/zj-repo-init/SKILL.md) — 四阶段控制流、写入优先级、全部不变式的权威出处。
- [issue-tracker-github.md](../../../skills/engineering/zj-repo-init/issue-tracker-github.md) — GitHub adapter：gh 动词、共享编号空间、PR flag。
- [issue-tracker-gitlab.md](../../../skills/engineering/zj-repo-init/issue-tracker-gitlab.md) — GitLab adapter：glab/note、分离编号、MR flag。
- [issue-tracker-local.md](../../../skills/engineering/zj-repo-init/issue-tracker-local.md) — local adapter：`.scratch/` 布局、路径 fetch、无 PR 概念。
- [triage-labels.md](../../../skills/engineering/zj-repo-init/triage-labels.md) — 五个 canonical role → 实际 label 的映射模板。
- [domain.md](../../../skills/engineering/zj-repo-init/domain.md) — 文档入口协议模板（源文件名为 `domain.md`，写入目标仓库时为 `domain-docs.md`）。
- [develop-guides.md](../../../skills/engineering/zj-repo-init/develop-guides.md) — develop-guides 手册模板（常驻 Agent memory 的极简入口；条件性第四 surface）。
- [entry-human-roles.md](../../../skills/engineering/zj-repo-init/develop-guides/entry-human-roles.md) — Human part：Role 集（初版只系统维护者）+ PlayBook + 双途径扩展。
- [entry-agent-conventions.md](../../../skills/engineering/zj-repo-init/develop-guides/entry-agent-conventions.md) — Agent part：工程纪律 + 吸收 agent-workflow 三协议 + tracker/triage 槽位。
- [entry-human-agent-collaboration.md](../../../skills/engineering/zj-repo-init/develop-guides/entry-human-agent-collaboration.md) — 协作 part：分工 + 工作单元七段 + 阶段闸门 + 决策记录。
- [agents/openai.yaml](../../../skills/engineering/zj-repo-init/agents/openai.yaml) — 平台 interface 声明：`allow_implicit_invocation: false`，与 SKILL.md 的 `disable-model-invocation: true` 一致。

## Related authority

- [ADR 0001 — Explicit `/zj-repo-init` pointer only for hard dependencies](../../zj-adr/0001-explicit-setup-pointer-only-for-hard-dependencies.md) — hard/soft dependency 切分；本 skill 的消费者边界由它定义。
- [Skill runtime closure](../zj-skill-runtime-closure.md) — `design.skill-runtime-closure`：bare `docs/...`（目标仓）与 `../docs/...`（源仓）的分界；本 skill 是前者范例。
