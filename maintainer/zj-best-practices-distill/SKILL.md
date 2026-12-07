---
name: zj-best-practices-distill
description: >-
  维护 ZAgentic 的工程最佳实践体系：与 Human 对齐共识与筛选标准，从 Human 指定的 GitHub
  项目清单中蒸馏最佳实践与 Human-Role-PlayBook，产出 diff 供 Human 复核，批准后合并进
  develop-guides 模板。维护者专用 skill，不随普通安装分发。Use when the maintainer wants
  to distill engineering practices from external repos into ZAgentic's develop-guides baseline.
disable-model-invocation: true
source: zagentic

---

# Distill best practices into develop-guides

本 skill 是 ZAgentic **开发维护者专用**工具。它改进 ZAgentic 自身的模板体系，普通用户安装
`skills/` 时**不会**得到它（见 C3 维护者树裁决）。

## 运行前提（必须满足）

**从 ZAgentic 仓库根目录运行**（CWD = repo root）。本 skill 通过相对 CWD 的路径读取源仓文档
（A1 共识 / A2 筛选标准 / develop-guides 模板 / evidence 页）；这些路径**不会**从安装目录
（`~/.codex/skills` / `~/.workbuddy/skills` / `~/.claude/skills`）解析。

- 安装态下 skill 本体只带 `SKILL.md` + `references/`，**不带**源仓文档副本——避免第二真相源。
- 路径基准以 CWD 为首，符合 `design.skill-runtime-closure`；不从安装位置反推源仓。
- 若 CWD 不是 ZAgentic 仓库根，先 `cd` 到仓库根再调用；否则权威文档读取会失败。

## 它做什么

从 Human 指定的 GitHub 项目中提炼工程最佳实践与 Human-Role-PlayBook，经 Human 复核后
合并进 `skills/engineering/zj-repo-init/develop-guides*` 模板。模板随后通过 `/zj-repo-init`
预置到目标仓库（guardrail：baseline 预置唯一入口是 zj-repo-init，不得另起脚本）。

## 权威依据（不在本 skill 内重述）

本 skill 不复制方法论定义。以下三页是单一真相源：

1. **共识文档**：`docs/designs/engineering-best-practice/human-coding-with-ai-best-practices.md`
   —— 六条第一性原理、工作单元七段结构、度量方法；**是递归循环 2/3 的改进对象**。
2. **筛选标准**：`docs/designs/engineering-best-practice/human-coding-with-ai-best-practices-screening-criteria.md`
   —— 六维度、A/B/C/D 分级、f(x,y) 复合判定器、三递归循环、与 capability-fit 的边界声明。
3. **模板载体**：`skills/engineering/zj-repo-init/develop-guides.md` 与
   `develop-guides/entry-*.md` —— 蒸馏产物的合并目标。

> 这些路径指向 **ZAgentic 源仓**，仅本维护者 skill 在本仓运行时使用；本 skill 不随普通
> 安装分发，故不构成 runtime closure 违规（`design.skill-runtime-closure`）。

## 与 zj-open-source-capability-fit 的边界

- 本 skill 判"哪些项目值得作为**学习样本**"；capability-fit 判"是否采纳某个项目的**能力**"
  （ingest/merge 决策）。两者语义不同构，判定可同时存在、互不矛盾。
- 本 skill **不调用** capability-fit 的判定逻辑；只在其产出中提示"如需 ingest 另跑
  `/zj-open-source-capability-fit`"，不自动执行。
- 二者只在**模式**上复用：确定性闸门 + 决策记录 + 固定版本证据。

## 六步主流程

每一步都是 Human 关口——未确认不进入下一步。

### 1. 与 Human 对齐共识文档

读共识文档，向 Human 确认：本轮蒸馏是否沿用当前六条原理；若 Human 有新认知，先走
**循环 2**（改共识 → 改筛选标准 → 改进 f），再继续。共识文档是活文档，不是冻结前提。

### 2. 与 Human 对齐筛选标准

读筛选标准，确认六维度、分级阈值、f(x,y) 冲突裁决规则仍适用。若步骤 1 改了共识，
本步必须同步改筛选标准（A2 §2 的反向约束）。

### 3. 从 GitHub 筛选候选项目

- **候选清单由 Human 提供**——不自动全网搜索（scoping Q3 排除项）。
- 按 A2 §6 七步流程执行：固定版本 → 采集证据 → 运行 f(x,y) → 产出运行总结与改进策略 →
  Human 复核 → 产出决策记录。
- 只 A/B 级且通过五道闸门的项目进入蒸馏；C/D 仅记录。
- 每次运行 f(x,y) 必须产出运行总结与改进提议；改进是**提议**，经 Human 批准才回写。

### 4. 蒸馏最佳实践与 Human-Role-PlayBook

对每个入选项目：

- 按六维度提炼**最佳实践条目**，附固定版本与一手证据（文件/commit/章节）；
- 提炼 **Human-Role-PlayBook 条目**，注明对应 Role（初版只有「系统维护者」）；
- **Role 集不可直接改**：若发现需要增删改 Role，只在 diff 中提建议，走"蒸馏建议 → 批准"
  路径（role 扩展双途径之一）；维护者主动改是另一条路，不由本 skill 执行。

### 5. 提交 diff 文档供 Human 复核

**不直接改模板**。产出 diff 文档，列出：

- 对每个目标模板文件的增删改（手册 + 三 topic）；
- 每条改动的依据（证据 + 对应维度）；
- Role 增删改建议（若有），单独列出、标注需批准；
- 对共识文档/筛选标准的回改建议（循环 3 回路），单独列出；
- 运行总结与改进提议（来自步骤 3）。

### 6. 执行合并（Human 批准后）

- Human 批准 diff 后，才将改动合并进 `skills/engineering/zj-repo-init/develop-guides*`；
- 若 diff 含共识/筛选标准回改，一并合并，保持三页一致；
- 合并后核对：三页（A1/A2/模板）与 doc-map 索引描述无陈旧串。

## 不变式

1. **六步顺序不可跳**：共识 → 筛选标准 → 筛选 → 蒸馏 → diff → 合并；每步 Human 确认。
2. **不自动发现候选**：清单由 Human 给。
3. **不直接改 Role 集**：只提建议。
4. **不直接改模板**：先出 diff，批准后合并。
5. **不删用户文件**：与 zj-repo-init 一致，删除是 Human 显式动作。
6. **不调用 capability-fit 判定逻辑**：只提示，不自动执行。
7. **不静默接受单次判定**：f(x,y) 的语义判断带不确定性；怀疑执行错误须显式重算（A2 §5.3）。

## 有意不做

- 不做维护者安装本身（C1/C2 的 maintainer/ 树与安装入口）。
- 不做首轮实跑的项目选择（D1 run-ticket，Human 决定）。
- 不生成代码，只产出文档类 diff。
- 不把 subjective 判断写成确定性语气（A1 原理 3）。

## References（本 skill 自带）

- `references/criteria-application.md` — A2 判定标准到六步流程的应用映射 + 与 capability-fit
  的模式复用边界；操作前先读。
- `references/decision-record-template.md` — 每个候选项目的决策记录模板（含运行总结/改进策略）。
- `references/capability-fit-boundary.md` — 与 capability-fit 边界的详版对照与混用检测清单。

## Source map

- 共识：`docs/designs/engineering-best-practice/human-coding-with-ai-best-practices.md`
- 筛选标准：`docs/designs/engineering-best-practice/human-coding-with-ai-best-practices-screening-criteria.md`
- 模板：`skills/engineering/zj-repo-init/develop-guides.md` 与 `develop-guides/`
- 交叉判定：`skills/research/zj-open-source-capability-fit/SKILL.md`（仅边界声明）
- 证据页：`docs/evidences/human-coding-with-ai-best-practices-evidence.md`

## Related authority

- guardrail finding #0：baseline 预置唯一入口是 zj-repo-init。
- ADR 0001（hard/soft dependency 切分）、ADR 0010（本地落盘）。
