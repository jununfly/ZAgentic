# 执行期决策：develop-guides 模板源落位（finding #4 的一半）

## 决策 [2026-12-06，A3 执行期]

**模板源随 `zj-repo-init` skill 自带**，与既有 `issue-tracker-*.md` / `triage-labels.md` /
`domain.md` 模板同址：`skills/engineering/zj-repo-init/develop-guides.md` +
`skills/engineering/zj-repo-init/develop-guides/`（topic 文件目录）。

## 理由

1. 既有模式一致：zj-repo-init 自带模板 → 写入目标仓库 `docs/agreements/agent-workflow/*`。
   develop-guides 同理：自带模板 → 写入目标仓库 `docs/agreements/develop-guides.md` +
   `docs/agreements/develop-guides/*`。
2. runtime closure：skill 运行时只读自身目录，模板自带才能安装到任意设备（不依赖源仓 docs）。
3. 分发路径正确：develop-guides 的**预置入口是 zj-repo-init**（guardrail #0），模板必须在它手里；
   放 maintainer/ 树会让普通安装的用户无法预置 baseline。
4. 与维护者树的分工：新蒸馏 skill（维护者专用）负责**产出 diff**，Human 批准后 diff 合入本模板源；
   模板本身随 zj-repo-init 公共分发。二者不冲突。

## 未决（E1 另一半）

旧 `docs/agreements/agent-workflow/` 的迁移形态（吸收进 develop-guides 后，删旧路径 vs 留兼容层）
仍未裁决，归 E1 run-ticket，本 finding 不处理。
