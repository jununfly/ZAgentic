# C2 安装证据：维护者树三副本验证（2026-12-06）

## 完成定义（Task C context）

> 文档化安装方式 + 本机三副本验证：维护者专属装得上、普通安装装不到，两侧都有证据。

## 安装入口

- 新脚本 `scripts/link-maintainer-skills.sh`（copy/rsync snapshot，幂等，不删命名目录外的东西）。
- 与 `scripts/link-skills.sh` **物理分离**——后者只装 `skills/` + `personal/`，从不碰 `maintainer/`；
  普通安装路径字节不变（C3 硬约束）。
- 文档：`README.md` §Maintainer-only skills + `maintainer/README.md`。

## 证据 1：维护者专属装得上

命令：`bash scripts/link-maintainer-skills.sh --platform codex,workbuddy,claude`

| 平台 | 目录 | 安装技能 |
| --- | --- | --- |
| codex | `~/.codex/skills` | zj-merge-skill-pair / zj-merge-skills-wave / zj-best-practices-distill |
| workbuddy | `~/.workbuddy/skills` | 同左 |
| claude | `~/.claude/skills` | 同左 |

逐文件 sha256 比对（脚本：Python hashlib，排除 `__pycache__`/`*.pyc`）：
**24 source files × 3 copies，全部与 repo `maintainer/` 树一致，0 mismatch**。

## 证据 2：普通安装装不到

命令：`bash scripts/link-skills.sh --dry-run --platform codex | grep -E 'zj-best-practices-distill|zj-merge'`

结果：**零命中**（三个维护者技能均不在普通安装清单里）。
原因：`link-skills.sh` 的 find 根是 `$REPO/skills` 与 `$REPO/personal`，不含 `$REPO/maintainer`。

## 迁移前残留的处理说明

迁移前两 merge skill 位于 `skills/engineering/`，三副本中已有旧版快照。维护者脚本以
rsync 覆盖刷新这些目录（同名同址），不删除其他副本技能——符合"非侵入式"与"幂等"。
`zj-best-practices-distill` 是本次新装（迁移前不在任何副本）。

## 校验

closure lint 0 ERROR（只扫 `skills/`，maintainer/ 按 C3 在范围外，见 finding #12）；
dangling refs 0 ERROR；安装脚本 `--dry-run` 双向验证通过。
