# 筛选决策记录：affaan-m/ECC（第二轮）

## 候选信息

- 仓库：https://github.com/affaan-m/ECC
- 固定版本（G1）：`4adeee6732a12d1540f49a4d50a38ce8c97f9a53`（2026-11-20，Merge PR #4052）
- 评估日期：2026-12-06
- 读取方式：GitHub API（gh api），关键路径均在该 commit 下**实测存在**

## 维度判定

| 维度 | 判定 | 判定来源 | 输入来源 | 证据（文件/commit/章节） |
| --- | --- | --- | --- | --- |
| D1 判断成本治理 | 强 | x | x | `.github/PULL_REQUEST_TEMPLATE.md` 强制三问（What/Why/Testing Done）+ Testing Done 复选框手动/自动/边界；`CODEOWNERS` 存在；README `plan → test → implement → review → verify → remember → improve` 含 plan 确认关口 |
| D2 早期质量约束 | 强 | x | x | `rules/common/testing.md`：80% 覆盖 + TDD MANDATORY 六步（RED→FAIL→GREEN→PASS→REFACTOR→coverage）；`rules/common/security.md` 存在；`docs/releases/` 8 个版本目录（1.8.0–2.2.2+） |
| D3 客观度量 | 强 | x | x | `rules/common/testing.md` 给出**数值阈值** 80% + 三类测试（unit/integration/E2E）；`docs/releases/` 8 个版本含 evidence（README 声明 per-release notes and evidence）；`/context-budget`、`ECC_SESSION_START_MAX_CHARS=4000`、`ECC_INSTINCT_CONFIDENCE_THRESHOLD=0.7` 等可调阈值——机制+数值都有 |
| D4 机械约束 | 强 | x | x（存在性由 y-pure 提供） | `hooks/hooks.json` 实测存在；`.cursor/hooks.json`、`.cursor/hooks/adapter.js`（README）；Cursor hooks 事件列表（beforeShellExecution/afterFileEdit/beforeSubmitPrompt 等）含阻止 git hook bypass、secret 检测、`.env` 读取保护；`rules/common/hooks.md` |
| D5 上下文纪律 | 强 | x | x（尺寸由 y-pure 提供） | `contexts/dev.md` 实测存在（+ review.md / research.md）；README "Optimize the context window. Persist everything else." + Skills/Agents/Rules/Hooks/Instincts 五类分类（何时加载/是否常驻）；`ECC_SESSION_START_CONTEXT=off`、`ECC_MAX_INJECTED_INSTINCTS=6` 等注入上限；`docs/design/ecc-memory-vault.md` 实测存在 |
| D6 Human-Role 明确 | 强 | x | x | README 明确 human-inspected memory 边界（"team scope only for human-inspected, version-controlled sharing"）；"human review promotes accepted knowledge into governed project documentation"；显式信任决策（Codex hooks require explicit trust decision）；安装前审查 release source；PR 模板 "Manual testing completed" 复选框 |

## 致命缺陷

- 无。审查关口有（PR 模板 + CODEOWNERS）、Human 角色明确（多处 human-inspected/human review）、版本已固定、六维度均有一手锚点。

## 闸门结果

| 闸门 | 通过 | 依据 |
| --- | --- | --- |
| G1 版本固定 | ✅ | commit 4adeee67… 已固定（2026-11-20） |
| G2 证据非空 | ✅ | 六维度均附 ≥1 一手路径，且关键文件实测存在 |
| G3 致命缺陷为零 | ✅ 机械半 ✅ 语义半 | 机械：G1/G2 通过；语义：D1/D6 无致命缺陷 |
| G4 人确认候选 | ✅ | zj 2026-12-06 "123：三个都确认" |
| G5 分级达标 | ✅ | 分级 A（见下） |

## 分级

- **分级：A（直接蒸馏）**。理由：六维度全有正向证据且全强；D1/D4/D6 三个强证据（≥2）；无致命缺陷；五闸门全过。
- 与 superpowers 的区别：ECC 的 D3 是**强**（有数值阈值 80% 与 release evidence），superpowers 的 D3 是弱（有测试机制无数值）——这正是两者互补之处。

## 蒸馏内容

### 最佳实践条目（Agent part）

1. **规则分层与按需加载**：README 五分法——Skills（按需）/ Agents（独立上下文）/ Rules（常驻，选择性安装）/ Hooks（harness 事件，模型上下文外）/ Instincts（相关时召回）。
   与 A1 原理 5（上下文是稀缺预算）、A3 的渐进式暴露同构；可补强 `entry-agent-conventions.md`。
2. **hook 在上下文外执行**：`hooks/hooks.json` + Cursor hooks 事件（beforeShellExecution/afterFileEdit/stop/sessionStart），
   约束写在 harness 而非 prompt；与 A1 原理 4 一致；可补强机械约束实例。
3. **80% 覆盖 + 三类测试**：`rules/common/testing.md` 给出 MANDATORY 六步与数值阈值；
   可补强 Verification 段的量化口径（A1 §3 已有一次通过率等，但缺覆盖率基线）。
4. **证据链定义**：README "A result is not just code. It's a trail of evidence: the plan, the failing test,
   the passing test, the review findings, and the final verification."
   ——与 A1 原理 3（不靠体感）和 A2 运行总结同构；可补强协作 part 的验收段。

### Human-Role-PlayBook 条目（系统维护者）

1. **信任边界显式化**：Codex hooks "require an explicit trust decision"；memory "team scope only for
   human-inspected, version-controlled sharing"——Human 是 trust boundary 的守门人。
2. **生成知识须经 Human 晋升**："human review promotes accepted knowledge into governed project documentation"
   ——对应 A1 原理 6（责任主体）与 A2 三循环中"改进须 Human 批准"。
3. **安装前审查**：README "Review the release source and registry integrity before running package code"
   ——可补强 PlayBook 签核段的"引入外部工具前先审查"。
4. **失败回滚判据**：README "3 次失败即回滚" 已有（A3 现有），ECC 提供 `doctor` / `repair` / `uninstall --dry-run`
   作为运维工具——建议作为可选工具提及，不进模板核心。

### Role 增删改建议

- **无**。ECC 的 72 agents 是能力分工，不是 Human Role；初版「系统维护者」足够。

### 对共识/筛选标准的回改建议（循环 3）

1. **A1 §3.1** 可补"覆盖率 80% 基线"作为参考阈值——**建议**，须 Human 批准。
2. **A2 §9.1** 可加"触发式纪律覆盖率"（写成触发条件的规则数 / 总规则数）——**建议**，须 Human 批准。

## 运行总结

- 判定项总数 6 / y 判定 4（G1/G2 算术、文件存在性、手册尺寸）/ x 判定 6 / x 兜底 4；
- 冲突项（x ≠ y）：无；
- Human 修正项：待复核后回填；
- y-dep 输入来源汇总：3/3 来自 x；
- 显式重算次数：0（关键路径全部实测存在，无怀疑）；
- 异常项：无；
- 本次消耗：约 8 次 API 调用 + 3 次 WebFetch（估算）。

## 改进策略（基于本次总结）

| 触发信号 | 改进提议 | 是否提交 Human 批准 |
| --- | --- | --- |
| 两轮均无冲突、无修正 | 无 f(x,y) 改动提议 | 否 |

## Human 复核

- 复核人：待 zj
- 复核结果：待定
- 修正理由：待定
