# E1 裁决：旧 agent-workflow 迁移形态 [2026-12-06]

## 问题

develop-guides 吸收 `docs/agreements/agent-workflow/` 三协议内容后，存量仓库里的旧三份文件如何处理？

## 事实依据

下游 skill 代码（`zj-triage` / `zj-to-tickets` / `zj-to-spec`）**不直接引用** `agent-workflow` 路径
（grep 零命中）；消费者是 Agent 运行时，通过根规则文件的 `## Agent skills` block 指向协议。
zj-repo-init 重跑时会重写该 block。

## 裁决：a — 不迁移、不删除

- zj-repo-init 重跑时写新的 develop-guides 协议 + 更新 Agent block 指向新路径；
- 旧三份文件留在原地成为历史残留，**Human 自行决定是否删除**；
- zj-repo-init 可报告"检测到旧协议文件，建议人工核对后删除"，但**不自行删**。

## 理由

1. 兼容层（选项 c）没有实际消费者——下游 skill 不引用旧路径；
2. 主动删除（选项 b）违反 ADR 0010 与 personal-files 纪律：skill 不静默删用户文件；
3. 选项 a 把删除权留给 Human，与 zj-repo-init 一贯的"提案→确认→写"纪律一致。

## 连带

- 模板源落位已裁决（finding #9：随 zj-repo-init 自带）。E1 两半均完成。
- E2 接线时须在 zj-repo-init 的 Finish 阶段加入"旧文件检测 + 建议"的报告项。
