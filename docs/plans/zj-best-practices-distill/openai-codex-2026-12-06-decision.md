# 筛选决策记录：openai/codex

> 草案，待 Human 复核。判定仪器：`docs/designs/human-coding-with-ai-best-practices-screening-criteria.md`（A2）。
> 本记录判「学习样本价值」，不判「是否采纳其能力」；如需 ingest 另跑 `/zj-open-source-capability-fit`。

## 候选信息

- 仓库：https://github.com/openai/codex
- 固定版本：`4a7cc49a2350e06aed1fcda8125a043bc18ed36b`（main，2026-12-06T05:46:28Z）
- 评估日期：2026-12-06
- 生成环境：模型 Tencent Hunyuan Hy / harness WorkBuddy / 本会话显式加载 `zj-best-practices-distill`；未调用 capability-fit 判定逻辑（仅按边界声明参照）

## 维度判定

| 维度 | 判定（强/弱/无） | 判定来源 | 输入来源 | 证据（固定版本 `4a7cc49` 处的一手文件） |
| --- | --- | --- | --- | --- |
| D1 判断成本治理 | 强 | x | x | `.github/CODEOWNERS`（核心 crate 与签名流程归属固定团队）；`.github/workflows/blocking-ci.yml`：唯一 required 入口，注释明确 "the version-controlled list that the main-branch ruleset should require"；`docs/contributing.md` 要求复现步骤、期望/实际、环境、日志、RCA |
| D2 早期质量约束 | 强 | x | x（存在性由 y-pure 提供） | `.github/workflows/README.md`：PR 快检 / main 全量矩阵分工与 rule of thumb；`blocking-ci.yml` 同时触发 `pull_request` 与 `push: main`；`.github/scripts/verify_tui_core_boundary.py` 等结构检查随 CI 持续运行 |
| D3 客观度量 | 强（有局限，见改进策略） | x | x | `bazel/rules/e2e_benchmark.bzl`：Divan e2e benchmark 目标；`.github/workflows/README.md`：required checks 跑在 GitHub synthetic merge commit 上；`blocking-ci.yml` 的 `Bazel result` job 用 `test "$BAZEL_RESULT" = success` 断言依赖结果。局限：仓内未发布前后对比数据 |
| D4 机械约束 | 强 | x | x（存在性由 y-pure 提供） | `.github/scripts/verify_tui_core_boundary.py` 扫 Cargo.toml 依赖与 `*.rs` 导入，报错内嵌修复路径；`codex-rs/clippy.toml` 用 `disallowed-methods` + reason 阻断特定 API；`.github/actions/check-clean-worktree/action.yml` 拒绝 CI 留下的工作区脏状态；`cargo-deny` / `codespell` / `blob-size-policy` 均为 required |
| D5 上下文纪律 | 强 | x | x（尺寸由 y-pure 提供） | 固定版本树中**无根 `AGENTS.md`**（tree 精确过滤复核）；仅 5 个作用域内 `AGENTS.md`，如 `codex-rs/code-mode-host/AGENTS.md` 只有「测试不得用 timeout/sleep 同步」，`codex-rs/tui/src/ui_tree/AGENTS.md` 只写 serde 守卫规则；`docs/agents_md.md` 仅外部权威指针 |
| D6 Human-Role 明确 | 强 | x | x | `docs/contributing.md`：「We do not accept external code contributions or pull requests」且「Understanding the problem, identifying the right solution, and prioritizing the work are typically the hard parts; implementation is comparatively straightforward with the help of Codex itself」——显式 Human 保留问题定义/方案/优先级，实现交给 Codex；`.github/CODEOWNERS` 把代码决策留在核心团队 |

## 致命缺陷（项目级）

- 无。逐条对照 A2 §4.2：
  1. D1「无审查关口且无验收标准」——不命中（CODEOWNERS + required checks + issue 模板字段）。
  2. D6「无 Human 角色划分」——不命中（`docs/contributing.md` 明确分工）。
  3. 版本不可固定——不命中（SHA 已固定）。
  4. 证据不可核对——不命中（六维均为仓内可定位文件，未依赖转述）。

## 闸门结果

| 闸门 | 通过 | 依据 |
| --- | --- | --- |
| G1 版本固定 | 是 | main head SHA `4a7cc49a2350e06aed1fcda8125a043bc18ed36b`，带时间戳 |
| G2 证据非空 | 是 | 六个正向维度各附 ≥1 条仓内文件证据 |
| G3 致命缺陷为零 | 是 | 机械半：G1/G2 通过；语义半：D1 审查+验收存在、D6 角色划分存在 |
| G4 人确认候选 | 是 | Human 本轮显式指定 `https://github.com/openai/codex` 为唯一候选 |
| G5 分级达标 | 是 | 6/6 维度正向，D1/D4/D6 强证据，无致命缺陷 → A 级阈值 |

## 分级

- 分级：**A**（直接蒸馏）
- 理由：六维度均有仓库内一手证据；D1、D4、D6 三个关键维度均为强证据；致命缺陷为零；五闸门通过。D3 的局限（无公开前后对比数据）不影响 A 级阈值，但进入改进策略。

## 蒸馏内容（仅 A/B 级填写）

- 最佳实践条目（详见配套 diff 文档）：
  1. required 闸门聚合器与 `always()` 防假绿（`blocking-ci.yml`）；
  2. PR 快检 / 合后全量矩阵的 CI 分层（`.github/workflows/README.md`）；
  3. 结构测试 + linter reason 内嵌修复路径（`verify_tui_core_boundary.py`、`clippy.toml`）；
  4. CI 工作区洁净闸门（`check-clean-worktree/action.yml`）；
  5. 作用域内小型 `AGENTS.md`，只写不可推断不变量（5 个 scoped 文件）；
  6. issue 报告字段即验收标准（复现/期望实际/环境/日志/RCA）。
- Human-Role-PlayBook 条目：
  1. 维护者保留问题理解、方案选择、优先级排序；实现可交给 Agent（`docs/contributing.md`）；
  2. 社区/外部输入定位为证据与分析而非代码贡献；核心团队承担代码决策与签核。
- Role 增删改建议：**无**。Codex 的 team/community 分工只作为协作素材，初版 Role 集（`系统维护者`）不扩展。
- 对 A1/A2 的回改建议：3 条已于 2026-12-07 经 Human 批准并回改 A1 §2.4 + 证据页 §3、A2 §3 D3 + §4.1；见配套 diff 文档「循环 3 回改建议」。六条原理与六维集合未变。
- 不采纳的条目及理由：Codex 的「不接收外部 PR」是项目治理决定，不写入通用模板（ZAgentic 走分支+PR）；`docs/agents_md.md` 等纯外链 tombstone 页不照搬（本仓用 authority-id/doc-map 解析权威）。

## 运行总结（每次必填）

- 判定项总数 / y 判定数 / x 判定数 / x 兜底数：**11 / 3 / 8 / 8**
  - y：G1 版本（y-pure）、G2 证据非空（y-dep）、G5 分级算术（y-dep）；
  - x：D1–D6 六维 + §4.2 语义致命缺陷 2 条；x 兜底即这 8 项（y 无定义）。
- 冲突项（x ≠ y）：**无**。
- Human 修正项：**待 Human 复核**（本记录为草案，未发生修正）。
- 生成环境：Tencent Hunyuan Hy / WorkBuddy / 显式加载 `zj-best-practices-distill`。
- y-dep 输入来源汇总：**2/2**（G2 的「正向维度集合」与 G5 的「强/正向计数」均来自 x 判定）。
- 显式重算次数：**0**（无执行错误怀疑；对「无根 AGENTS.md」的否定结论用 tree 精确过滤二次核验）。
- 流程诊断取证：无判定反复；记录一项证据局限——D2 的「初始化即写入」未逐 commit 回溯，判定依据是「持续运行 + 规则文档」，属语义判断而非历史证明。
- 异常项：无。
- 本次消耗：token 未计量（工具未返回计数）；wall-clock 约 10 分钟。

## 改进策略（基于本次总结）

| 触发信号 | 改进提议 | Human 批复 |
| --- | --- | --- |
| D3 有 benchmark harness 但无公开前后对比数据，仍被判强 | 提议收紧 A2 §3 D3「强证据」定义：benchmark 脚本存在 ≠ 强证据，须附可复现数据或门禁数值；否则降为弱 | 已批准（2026-12-07） |
| `blocking-ci.yml` 用 `always()` + `test "$BAZEL_RESULT" = success` 显式防 required check 假绿，与 A1 原理 4 高度同构 | 循环 3：提议把该模式作为 A1 §2.4 的新实例写入共识页（不改六条原理） | 已批准（2026-12-07） |
| `docs/` 多页为外链 tombstone，仓内只剩指针 | 提议在 A2 记录「外链权威页」的证据有效期边界（指针页本身不构成一手证据） | 已批准（2026-12-07） |

## Human 复核

- 复核人：zj
- 复核结果：确认（A 级分级 / 五闸门 / 模板 diff / 3 条循环 3 回改建议均批准）
- 修正理由：Human 未修正分级与证据判定
- 修正回填：无需回填——运行总结「Human 修正项」保持为空

---

**完成标准自检**：是。第三方可凭固定 SHA 与文件路径复核每条维度证据；x 判定已标注为语义判断；每条改进提议都有触发信号。
