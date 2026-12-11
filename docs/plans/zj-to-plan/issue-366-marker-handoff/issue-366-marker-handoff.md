# Issue #366 — dp-driven §5.2 步 2 marker owner 与跨 skill 交接修复

## Context / Background

来源：issue #366（github.com/jununfly/ZAgentic/issues/366，OPEN），同日实物复核结论已作为 issue comment 追加。已确认事实：

- `zj-dp-driven` §5.2 步 2 只点名 `zj-docs-ontology`，无安装态脚本路径与命令；`$SKILL_ROOT` 约定只覆盖自身脚本（`SKILL.md:149`）。
- 校验器 `docs_governance.py` 在 ontology skill 自己的 bundle（1975 行，`--help` exit 0）；在消费仓 CWD 按源码树路径运行 → `No such file or directory`。
- marker 门（`dp_driven_model.py:658-676`）只检查 `is_complete + 文件存在 + JSON 含 governed_at`；`audit_ref` 不 gate，corpus cross-check 仅 WARN。
- marker owner 契约矛盾：dp-driven `closeout.md:129` 说由 ontology workflow 产出；ontology 侧全目录只**消费** marker（`UNGOVERNED_CORPUS` 前置门），从不写；ontology 的 `governance-contract.md:97` 与 `docs_governance.py:1357` 又说是 dp-driven run 签的。三方互指，无人认领。
- 约束：AGENTS.md runtime closure（安装态不反推 `__file__`，跨 skill 委托合法）、#348 ② `audit_ref` optional/non-gating、§5.4 dp-driven 不读 `docs/`、ADR 0010 不写绝对路径入仓。

**已确认决策（canonical owner 句，Human 采纳）**：marker 由 Human 在执行 zj-docs-ontology 正式 pass 后写入；dp-driven 只消费；ontology 只以它作 `UNGOVERNED_CORPUS` 前置门，不产出。`docs_governance.py:1357` docstring 纳入 scope（仅注释，无行为变更）。

## Goals

1. 步 2 文本安装态可照抄执行：在消费仓 CWD 按文中命令能定位校验器并跑出报告（`--help` exit 0）。
2. 两侧 marker owner 声明与 canonical 句一致；`"signs its carrier directory off"` 等冲突表述零命中。
3. 三态 pass 说明与 `proposal-tool-contract.md:64-100` 一致：只读 `--validate` / `--validate --topic T` 交叉核对 / `--proposal --topic T --emit-checklist` 正式 pass。

## Non-goals

- 不改 `dp_driven_model.py` marker 门；`audit_ref` 保持 optional/non-gating；不把"真跑过 validator"做成 dp-driven 门禁（会破坏 §5.4 与 runtime closure）。
- 不修 `--preset` 绝对路径默认（独立切片，不混本 issue）。
- 不改 ontology 诊断代码/测试断言；不改任何门禁测试；不追改历史 closeout 记录。
- 不改 issue 正文（复核评论已追加）。

## Scope / Impacted Files

| 文件 | 改动 | 接口边界 |
|---|---|---|
| `skills/codebase-docs/zj-dp-driven/SKILL.md` | L149 附近加 `$ONTOLOGY_SKILL_ROOT` 解析约定；L199 步 2 改为三态命令 | 步 2 交接文本 |
| `skills/codebase-docs/zj-dp-driven/references/dp_driven-closeout.md` | L21/L44/L129 + marker 段（L105-132）对齐 owner 与命令 | marker schema 不变 |
| `skills/codebase-docs/zj-docs-ontology/SKILL.md` | L52-56 示例拆源码树/安装态；补 marker 出口声明 | Workflow/Completion 文本 |
| `skills/codebase-docs/zj-docs-ontology/references/governance-contract.md` | L96-107 对齐 canonical 句 | 信号契约不变 |
| `skills/codebase-docs/zj-docs-ontology/scripts/docs_governance.py` | L1357 docstring 一句（**，无行为变更**） | 无接口变更 |

## Implementation Steps

- [ ] 1. 在两处 SKILL.md 写入同一个 owner 句（逐字一致），并确认 `closeout.md:129` 旧句被替换。验证：`grep -rn "produced by the zj-docs-ontology workflow not by this skill\|signs its carrier directory off" skills/codebase-docs/zj-{dp-driven,docs-ontology}` → 零命中（历史注记除外）。
- [ ] 2. 改 `zj-dp-driven/SKILL.md` 步 2：加 `$ONTOLOGY_SKILL_ROOT` = 加载 zj-docs-ontology 时解析其 SKILL.md 所在目录；禁止在目标仓 find；给三条命令（正式 pass / 交叉核对 / 只读）。验证：在 `/tmp` 下 `python3 "$ONTOLOGY_SKILL_ROOT/scripts/docs_governance.py" --help` exit 0；步 2 段含 `--emit-checklist`。
- [ ] 3. 改 `dp_driven-closeout.md` L21/L44/L129 + marker 段：owner 句 + 安装态路径 + 三态说明；marker JSON schema 与错误码保持原样。验证：回读 L105-132 无 schema/门禁改动。
- [ ] 4. 改 ontology `SKILL.md`：L52-56 示例拆"源码树开发态 / 安装态 `<ontology_skill_root>`"；补"dp-driven 交接的 marker 由 Human 在正式 pass 后写，本 skill 只读不写"。验证：`--help` 输出与文中命令一致；无绝对路径入仓。
- [ ] 5. 改 `governance-contract.md:97` 与 `docs_governance.py:1357` docstring 对齐。验证：`git diff` 中 `.py` 仅一行注释，无代码行变更。
- [ ] 6. 跑门禁（本机用 anaconda3 python3）：`cd docs/ontology && python3 extract.py > graph.json && python3 validate.py`；`python3 -m unittest discover -s docs/ontology/tests`；`python3 -m unittest discover -s skills/codebase-docs/zj-dp-driven/tests`；ontology tests 同法；`python3 scripts/check-skill-runtime-closure.py`；`python3 scripts/check-docs-dangling-refs.py`。验证：全绿；`graph.json` 为 gitignored 派生不入仓；无 `SKILL_UNRESOLVED_REF`。
- [ ] 7. 三副本同步（仅在执行确认后）：按 `git show main:<path>` 字节 sha256 比对，`rsync -a --exclude '__pycache__' --exclude '*.pyc'` 到 `~/.codex/skills`、`~/.workbuddy/skills`、`~/.claude/skills`，逐文件 sha256 校验。验证：三副本一致；禁止 `link-skills.sh`；不并行。

## Risks & Edge Cases

- 在 skill 文本写全路径 `skills/codebase-docs/zj-docs-ontology/scripts/...` 会触发 closure-lint `SKILL_UNRESOLVED_REF`（ERROR）；用 skill 内相对路径 + "installed skill root" 上下文。
- docs 改动联动 ontology 门禁：改文档前先跑 `docs/ontology/tests/`；step 6 必须含 extract→validate。
- 三副本同步禁止并行（harness 固定临时路径互踩）；同步前确认无符号链接。
- 测试锁定 gate 语义（marker 存在 + governed_at、audit_ref 不 gate）；措辞变更不得顺带改断言。
- 历史事件（消费仓失实 closeout 记录）不可复核，不在本 Plan 修复。

## Verification / Test Plan

机械：Steps 1/4/5 的 grep 与 `git diff --stat`；Step 6 全套门禁 + 两套 skill unittest；Step 7 副本 sha256 一致。
人工：Reviewer 在消费仓按步 2 照抄命令，能定位校验器、区分三态、确认 owner 句无歧义。
C 阶段锚点：上述每条命令的退出码/输出即证据；执行偏差记入 `.diff.jsonl`，Plan 修订记入 `.mod.jsonl`（当前均为空）。
