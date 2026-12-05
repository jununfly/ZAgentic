# BASELINE-ENTRY guardrail：baseline 预置唯一入口是 zj-repo-init

zj 明确指定（2026-12-05）：「repo 预置软件工程 baseline（最佳实践模板 + Human-Role-PlayBook）」的
执行入口是 **zj-repo-init**——扩展其写入面，不得另起独立的安装/预置脚本。

对设计的影响：

1. `zj-repo-init` 从三 surfaces 扩为四 surfaces（+ engineering baseline：最佳实践 + Human-Role-PlayBook）。
2. `docs/designs/zj-repo-init-skill-design.md`（`design.repo-init-skill`）需同步更新：
   §2 interface 表加第四行、§5 不变式、§7 边界（本条突破"只配置三个协作 surfaces"的旧表述）。
3. 引出的待裁决点 C4：baseline 落在目标仓库什么路径、是否受"无 doc map 即停"硬前置约束、
   预置是否默认开（见 scoping 回复）。

消亡条件：仅当 zj 显式改判入口（例如改由新蒸馏 skill 直接预置）时 force-retire。
