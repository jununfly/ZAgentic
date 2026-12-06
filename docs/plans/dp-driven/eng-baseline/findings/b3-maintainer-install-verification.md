# B3 验证：维护者专用安装能否真正工作（2026-12-06）

## 问题（B3 与 C2 的区别）

C2 验证了"装得上 / 普通装不到"。B3 补验证"装上后能用"——安装态 skill 是否真能读到它
依赖的权威文档。这一步抓出了一个真实缺口。

## 发现：安装态路径解析缺口（Q24）

实测：安装目录（`~/.workbuddy/skills/zj-best-practices-distill/` 等）下**只有**
`SKILL.md` + `references/`，不含源仓的 A1/A2/模板文档。SKILL.md 里的
`docs/designs/...`、`skills/engineering/...` 路径若从安装目录解析，**全部失败**。

原 SKILL.md **未声明** CWD 前提——这是 finding #12（maintainer 树脱离 closure-lint）
预警盲区的实际后果。

## 裁决 a（Q24）：显式声明运行前提，不改引用方式

理由：① 本 skill 只在 ZAgentic 仓库内有意义，CWD=repo root 是自然前提；
② 自带源仓文档副本会产生第二真相源（违反 A2 SSOT 纪律）；
③ 从安装位置反推源仓正是 `design.skill-runtime-closure` 禁止的 `__file__` 推导思路；
④ 该设计页明确"以 CWD 为首要基准"——声明它即把隐含前提显式化。

**已在 SKILL.md 顶部新增 `## 运行前提（必须满足）` 段**：
从 ZAgentic repo root 运行；路径以 CWD 为基准；不从安装目录解析、不反推源仓；
CWD 不对时先 cd。

## 验证结果

1. 三副本刷新：codex / workbuddy / claude 各 3 技能 rsync 完成；
2. CWD=repo root 下，SKILL.md 引用的 5 条源仓路径全部可解析（A1 / A2 / evidence /
   develop-guides / capability-fit SKILL）；
3. 三副本 SKILL.md 均含"运行前提"声明（grep 计数各 1）；
4. 普通安装 dry-run 对三维护者技能零命中（C2 已验证，本轮未变）。

## 结论

B3 通过。维护者安装层"装得上 + 装不到 + 用得了"三面证据齐全（C2 finding #22 + 本 finding）。
维护者树脱离 closure-lint 的盲区由显式 CWD 前提 + 人工核对兜住——这是该树的既定边界，
不是待修缺陷。
