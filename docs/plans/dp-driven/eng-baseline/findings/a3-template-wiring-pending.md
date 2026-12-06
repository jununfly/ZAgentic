# A3 完成后的待接线项（防遗忘）

## 已完成 [A3，2026-12-06]

develop-guides 模板四份已落盘于 `skills/engineering/zj-repo-init/`：
- `develop-guides.md`（手册，常驻 Agent memory，尺寸受限，三 part 入口表）
- `develop-guides/entry-human-roles.md`（Role 集初版只系统维护者；双途径扩展；PlayBook）
- `develop-guides/entry-agent-conventions.md`（工程纪律 + 吸收 agent-workflow 三协议 + tracker/triage 形状）
- `develop-guides/entry-human-agent-collaboration.md`（分工 + 工作单元七段 + 阶段闸门 + 决策记录）

三份 topic 均声明"是循环 3 的改进对象"。closure lint 0 ERROR/0 WARN，dangling 0。

## 待接线（归 E2 run-ticket，勿遗漏）

**模板已存在但 `zj-repo-init/SKILL.md` 尚未写入它**。E2 必须完成：

1. §2 决策从 2 个变 3 个（新增"是否预置 develop-guides"，逐次问、不设默认）；
2. §3 写入面从三协议扩为"三协议 + 条件性第四 surface"；
3. 新增手册/三 topic 的写入规则（从自带模板 → 目标仓 `docs/agreements/develop-guides*`）；
4. 豁免"无 doc map 即停"硬前置对 develop-guides 的约束（子决策 2，finding #5）；
5. `design.repo-init-skill` 设计页同步更新（§2/§3/§5 不变式 #2/§7）。

**注意**：A3 不越界改 SKILL.md——E2 还要同时处理"吸收 agent-workflow""豁免 map 前置"等一整套
改动，现在改一半会制造新的不一致。本 finding 是接线凭证，不是延期借口。

## 待裁决（归 E1 run-ticket）

旧 `docs/agreements/agent-workflow/` 的迁移形态：吸收进 develop-guides 后，**删旧路径 vs 留兼容层**。
E1 仍未裁决。模板源落位已裁决（finding #9：随 zj-repo-init 自带）。
