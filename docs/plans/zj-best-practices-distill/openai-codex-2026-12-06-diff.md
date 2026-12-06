# 蒸馏 diff 提案：openai/codex → develop-guides

> 状态：**待 Human 复核批准**。批准前不修改 `skills/engineering/zj-repo-init/develop-guides*` 任何文件。
> 证据版本：`4a7cc49a2350e06aed1fcda8125a043bc18ed36b`（openai/codex main，2026-12-06）。
> 配套决策记录：`./openai-codex-2026-12-06-decision.md`（A 级，五闸门通过）。
> 所有条目均判为「学习样本价值」；不构成对 Codex 能力的 ingest 决策。

## 改动总览

| 目标文件 | 新增 | 修改 | 删除 |
| --- | --- | --- | --- |
| `skills/engineering/zj-repo-init/develop-guides.md` | 1 条关键事实 | 0 | 0 |
| `.../develop-guides/entry-agent-conventions.md` | 1 节 + 2 段 + 1 组字段 | 0 | 0 |
| `.../develop-guides/entry-human-agent-collaboration.md` | 1 段 + 1 条闸门 | 0 | 0 |
| `.../develop-guides/entry-human-roles.md` | 2 条 PlayBook | 0 | 0 |

不新增 topic 文件；不扩展 Role 集；不改 A1/A2 正文（回改建议单独列出、待批）。

---

## 1. `develop-guides.md`（常驻手册）

### 1.1 在「不可从代码推断的关键事实」新增 1 条

```markdown
- required check 的版本化清单与分支保护入口：<由 zj-repo-init 预置时填写路径>——ruleset 只 require 聚合 check，新增检查先挂进聚合器再启用。
```

依据：
- D1（强）——`.github/workflows/blocking-ci.yml` 注释：「The `required` job below is the version-controlled list that the main-branch ruleset should require」；同文件 `required` job 带 `if: ${{ always() }}` 防依赖失败时 skip 造成假绿。
- D5（强）——常驻手册只放指针与不可推断事实；Codex 无根 `AGENTS.md`，仓库把这类入口信息留在极小的指针页中。

## 2. `develop-guides/entry-agent-conventions.md`

### 2.1 在 §1.3 后新增 `### 1.4 CI 闸门与防假绿（来自 openai/codex）`

```markdown
### 1.4 CI 闸门与防假绿（来自 openai/codex）

| 触发时机 | 强制动作 |
| --- | --- |
| 配置合并闸门 | 把所有 blocking checks 收进一个版本化的聚合 job；聚合 job 用 `always()` 保证依赖失败时仍上报失败，分支保护只 require 这一个 check |
| 复用 workflow / 嵌套 job | 对 `needs.<job>.result` 显式断言 `success`，不把「job 被跳过」当成通过 |
| PR 触发 required checks | 跑在 GitHub 的 synthetic merge commit 上，覆盖已入目标分支的内容与冲突 |
| CI job 结束 | `git status --porcelain` 必须为空；生成物须落隔离目录，不留脏工作区 |
| 设计 CI 分层 | PR 只放快检（fmt / 小矩阵 lint / 单平台测试），重矩阵放合后；同一检查能用单一构建系统表达时，优先把 PR 版放进该系统 |

**理由**：GitHub 在依赖失败时默认 skip 下游 job；若 required check 被 skip，保护规则会显示成功——这是结构性假绿，须在闸门层消除。
```

依据：
- D1（强）——`.github/workflows/blocking-ci.yml`：`required` job 的 `always()`、聚合列表注释、`Bazel result` job 的 `test "$BAZEL_RESULT" = success`。
- D3（强）——`.github/workflows/README.md`：required checks 跑 synthetic merge commit；PR 快检/main 全量的分工与 rule of thumb。
- D4（强）——`.github/actions/check-clean-worktree/action.yml`：`git status --porcelain=v1 --untracked-files=normal --ignore-submodules=none` 非空即 `::error::` 并退出 1。与 ADR 0010「落盘隔离区」同向；不引入新存储约定。

### 2.2 在 §1.2 末尾追加「作用域下沉」段

```markdown
**上下文文件的作用域下沉**：不为整个仓库写一份大 `AGENTS.md`；只在不变量真正适用的最窄目录放小文件，每条只写不可从代码推断的事实（例：某模块「测试不得用 sleep/timeout 同步，等显式信号或可观察状态」；某模块「改 raw event 时 writer、reducer、fixture 同时改，禁止跨二进制兼容层」）。指针页只指向外部权威，不复述规范正文。
```

依据：D5（强）——固定版本树无根 `AGENTS.md`；`codex-rs/code-mode-host/AGENTS.md`（1 条测试同步规则）、`codex-rs/rollout-trace/AGENTS.md`（writer/reducer/schema 版本约束）、`codex-rs/tui/src/ui_tree/AGENTS.md`（serde 守卫），均为 3–10 行；`docs/agents_md.md` 仅 3 行指针。

### 2.3 在 §2 Issue tracker 协议追加字段组

```markdown
- **Bug 报告字段（即接收标准）**：复现步骤 / 期望与实际行为 / 版本与环境 / 日志与诊断信息（脱敏）/ 根因分析或修复思路（若已有）。缺字段的工单先退回补充，不进入 Agent 执行。
```

依据：D1（强）——`docs/contributing.md` 的 "Reporting bugs" 节逐项列出上述字段；D6（强）——同页把问题理解与优先级排序留在人侧。

### 2.4 在 §1.2 追加 linter/结构测试的「修复指令」要求

```markdown
**机械约束必须自带修复路径**：结构测试与 linter 报错不只写「禁止 X」，还要写「改走 Y」；禁用 API 的配置项附 reason 与例外条件。否则 Agent 只能猜替代方案，判断成本又回到人身上。
```

依据：D4（强）——`.github/scripts/verify_tui_core_boundary.py` 输出「Use the app-server protocol/client boundary instead; temporary embedded startup gaps belong behind codex_app_server_client::legacy_core」；`codex-rs/clippy.toml` 的 `disallowed-methods` 每项带 `reason`（含例外说明与升级依赖时复查提示）。

## 3. `develop-guides/entry-human-agent-collaboration.md`

### 3.1 在 §1 分工表后追加一段

```markdown
**判断与实现的分工边界**（来自 openai/codex）：问题理解、方案选择、优先级排序由 Human 保留；实现可由 Agent 承担——实现相对便宜，判断才稀缺。外部输入（issue、日志、根因分析）先由 Human 判断价值与优先级，再决定是否进入实现；「有人提了需求」不等于「应该写代码」。
```

依据：D6（强）——`docs/contributing.md`：「Understanding the problem, identifying the right solution, and prioritizing the work are typically the hard parts; implementation is comparatively straightforward with the help of Codex itself」；同页明确社区贡献形式为 issue/分析/反馈而非外部 PR。

### 3.2 在 §3 阶段闸门追加一条

```markdown
- **合并前**：核对 required check 聚合 job 的结果为 `success`（而非仅「已运行/被跳过」）；闸门清单变更与分支保护配置同步更新。
```

依据：D1（强）——`blocking-ci.yml` 的 `required` job 与 `Bazel result` 断言；`.github/workflows/README.md` 要求「Once public Bazel CI passes, require the `Bazel result` check in the main branch ruleset」。

## 4. `develop-guides/entry-human-roles.md`

### 4.1 在「系统维护者 PlayBook / 2. 验证与监督」追加 2 条

```markdown
- 保留问题定义、方案选择与优先级排序权；外部输入先证据化（复现、日志、RCA），由 Human 判断是否值得实现——降低的是生成成本，不是判断成本（来自 openai/codex `docs/contributing.md`）。
- 签核时核对 required check 聚合结果为 `success`，并确认分支保护只依赖这一个版本化聚合入口（来自 openai/codex 的 CI 聚合配置 `blocking-ci.yml`）。
```

依据：D6（强）+ D1（强），证据同上。

### 4.2 Role 集

**不改动**。Codex 的「核心团队 / 社区」是团队治理分工，初版 Role 集仍只有「系统维护者」；如未来需要社区角色，另走「蒸馏建议 → 批准」或维护者主动改路径，不由本次蒸馏直接扩展。

---

## 循环 3 回改建议（Human 已于 2026-12-07 批准并回改）

1. **A1** §2.4 增加一条实例：required 聚合 check + `always()` + 结果断言，作为「原理 4：可机械执行的约束优于文字」的 CI 层实例；六条原理本身不变。**已回改** `docs/designs/human-coding-with-ai-best-practices.md`；证据实例同步进 `docs/evidences/human-coding-with-ai-best-practices-evidence.md` §3（固定版本 `4a7cc49`）。
2. **A2** §3 D3 收紧强证据定义：benchmark 脚本存在 ≠ 强证据，须附可复现数据或门禁输出数值（命令 + 结果），否则判弱。**已回改** `docs/designs/human-coding-with-ai-best-practices-screening-criteria.md` §3 D3 + §4.1。
3. **A2** 新增证据有效期说明：外链 tombstone 页只作指针，不构成一手证据；须落仓内可定位文件、可复现数据或完整引文 + 出处并标注取证日期。**已回改** A2 §4.1。

三条回改均同步更新 `docs/README.md` doc-map 描述；六条原理与六维集合未变。

## 不采纳的条目及理由

- 「不接收外部代码 PR」：Codex 的团队治理决定，与 ZAgentic 的分支+PR 流程冲突，不写入通用模板。
- `docs/execpolicy.md` / `docs/sandbox.md` 的纯外链 tombstone 形态：本仓用 authority-id + doc-map 解析权威，照搬会造成不可解析指针；只采纳「指针页不复述规范」的上下文纪律。
- Divan benchmark 的具体 Bazel 规则：工具栈绑定，不进通用模板；只采纳「性能验证需可复现基准」的原则（已由 A2 改进提议 2 覆盖）。

## Human 批复

- 批复结果：**已批准并合并**（模板合并 2026-12-06；A1/A2 回改 2026-12-07）。
- 合并后核对：三页（A1/A2/模板）+ 证据页 + doc-map 描述已同步；closure-lint / dangling-refs / ontology validate + tests 全绿。
