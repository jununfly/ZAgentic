# C1 执行记录：迁移两 merge skill 到 maintainer/（2026-12-06）

## 已完成

- `env -u NODE_OPTIONS git mv skills/engineering/zj-merge-{skill-pair,skills-wave} maintainer/`
  —— git 识别为 rename（R 状态），无删除风险。普通安装路径（`scripts/link-skills.sh` 只装
  `skills/` 公共桶）行为不变。
- 公共索引清理：顶层 README 2 行、engineering README 2 行移除；zj-guide 的两处提及改为
  "maintainer-only, lives in `maintainer/`"。
- ZJ-CONTEXT 三处概念定义（Pair Decision / Skill-pair / Merge wave）保留词本身，
  首次出现处标注 `zj-merge-skill-pair (maintainer-only)`——概念依赖不因迁移失效。
- **计数同步**：`docs/architecture/ta-zagentic-overview.md` 的 engineering 桶 22 → 20。
  否则 `docs/ontology/validate.py` 的 `rule.bucket-inventory-consistent` 报错（实测）。

## 执行期发现（给后续维护者树迁移复用）

1. **必须同步的 8+1 处**：C3 裁决列了 8 处公共清单（六 bucket README / 顶层 README /
   zj-guide / zagentic-skills-list 等），本次实际命中 4 处（顶层 README / engineering README /
   zj-guide 两处）；外加**第 9 处：docs/architecture/ta-zagentic-overview.md 的桶计数**——
   C3 未列，validate.py 会抓。下次迁移先跑一次 validate 看基线。
2. **closure-lint 不扫 maintainer/**（finding #12）：迁移后内部相对路径失效不会被自动捕获。
   本次手工核对：两 merge skill 的路径引用都是"写入目标"描述（`skills/<bucket>/...`、
   `docs/plans/...`），不是"读取自身"相对路径，故迁移安全。
3. **git mv 用 shim 绕过**：`env -u NODE_OPTIONS git mv`，避免 safe-delete shim 破坏 .git。

## 校验

ontology validate 0 ERROR / dangling 0 / closure 0 ERROR / ontology tests 4/4。
