# Scoping 裁决记录：C3

## C3 [已裁决 2026-12-05]：维护者 skill 安装边界

**目录级独立层，仿 `personal/` 先例。**

- 新建维护者专用树（命名待定，如 `maintainer/`，与 `skills/`、`personal/` 平级），承载：
  新蒸馏 skill、`zj-merge-skill-pair`、`zj-merge-skills-wave` 及后续维护者专用技能。
- 边界机制复用 `personal/` 已验证模式：不进公共索引（六 bucket README / 顶层 README /
  zj-guide / zagentic-skills-list 等 8 处清单不含它）、不参与公共桶计数校验。
- 安装方式分两条：
  - **普通用户**：现有 `scripts/link-skills.sh` 只装 `skills/` 公共桶——行为不变；
  - **维护者**：新增（或扩展）安装入口，额外安装维护者树 + `personal/`。
- 后续注意：涉及目录树的机械校验（closure-lint、validate-zagentic-plugin.py 等）需要核对
  新树是否纳入/排除，属于执行期任务，不是 scoping 范围。
