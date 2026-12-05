# Task C — 维护者专用安装层

## 目标
让 ZAgentic 维护者专用 skill（新蒸馏 skill、`zj-merge-skill-pair`、`zj-merge-skills-wave`）
不随普通安装分发，同时提供维护者自己的安装方式。

## 已裁决约束
- 目录级独立层，仿 `personal/` 先例（如 `maintainer/`，与 `skills/`、`personal/` 平级）。
- 边界 = 目录级，不进公共索引（六 bucket README / 顶层 README / zj-guide / skills-list 等）。
- 普通安装（`scripts/link-skills.sh` 只装 `skills/`）行为不变；维护者安装入口额外装 maintainer 树。
- 机械校验（closure-lint、validate-zagentic-plugin.py 等）需核对新树纳入/排除策略。

## 完成定义
文档化安装方式 + 本机三副本验证：维护者专属装得上、普通安装装不到，两侧都有证据。
