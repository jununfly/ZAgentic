# 维护者树的校验盲区（B1 观察）

## 事实 [2026-12-06，B1]

`scripts/check-skill-runtime-closure.py` 扫描根是 `skills/`，不扫新建的 `maintainer/` 树。
因此 `maintainer/zj-best-practices-distill/SKILL.md` 虽已落盘且 frontmatter 合法，
**不受 closure-lint 覆盖**。这是 C3 目录边界（维护者树不进公共安装/索引）的预期副作用。

## 影响

- 正面：维护者树不被公共门禁误判（它引用源仓 `docs/...`，若按公共 skill 规则扫会报 violation）。
- 风险：维护者 skill 的 runtime closure 问题不会被自动捕获，须人工核对。

## 处理

- B1 当前 SKILL.md 的 Source map 引用源仓 `docs/...` 是**有意**的——本 skill 仅在源仓内由维护者
  运行、不随普通安装分发，不构成 closure 违规（`design.skill-runtime-closure`）。
- C1/C2 建安装层时须确认：维护者安装方式不会把该 skill 复制进 `~/.codex/skills` 等公共根；
  若复制，则须补 closure 扫描覆盖或改为 self-contained 引用。
- 本 finding 归 C1/C2 复核；closeout 前须确认盲区已被有意接受或补上校验。
