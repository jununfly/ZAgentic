# Develop guides（手册）

> **目标仓库落位**：`docs/agreements/develop-guides.md`（本文件是 zj-repo-init 自带模板）。
> 配套 topic 写入 `docs/agreements/develop-guides/`。
> 本手册是**常驻 Agent 内存**的唯一入口——尺寸受限，只列主题与必要摘要；细节在 topic 文件按需加载。

## 本手册回答什么

在本仓库开发维护代码时，Human 与 Agent 各自应遵循什么、如何协作。分三部分：

| 部分 | 入口 topic | 回答的问题 |
| --- | --- | --- |
| Human | [`entry-human-roles.md`](develop-guides/entry-human-roles.md) | Human 以什么 Role 参与，各 follow 什么 PlayBook |
| Agent | [`entry-agent-conventions.md`](develop-guides/entry-agent-conventions.md) | Agent 必须遵守的工程约束与 issue tracker 协议 |
| 协作 | [`entry-human-agent-collaboration.md`](develop-guides/entry-human-agent-collaboration.md) | Human 与 Agent 如何分工、交接、验收 |

## 不可从代码推断的关键事实

> 只写工具用法、坑、部署约束等**代码里看不出来**的事实。代码可推断的目录结构/架构不要写在这里。

- <示例：测试命令是 `npm run test:ci`，不是 `npm test`——后者不跑集成测试>
- <示例：部署必须带 `--region=cn`，否则边缘代理会吃掉鉴权头>
- required check 的版本化清单与分支保护入口：<由 zj-repo-init 预置时填写路径>——ruleset 只 require 聚合 check，新增检查先挂进聚合器再启用。

## 使用规则

1. 开始工作前读本手册；需要细节时按上表进入对应 topic。
2. 本手册与 topic 是**活文档**：开发维护者持续迭代，不是不可改的基线。
3. 改进须经 Human 批准；同类问题出现两次 → 改本手册/topic，而不是只改单次产出。
4. 新增或修订约定条目时按「定义 → 优点 → 缺点 → 结论」写；示例默认不具规范性。
   细节见协作 topic §4。
5. 约定文件随仓库初始化写入，并提供可手动执行的校验入口（如 linkcheck / doctest）；
   「文档能生成」不等于「约束已生效」。
6. 本文件按 zj-repo-init 的「是否预置 develop-guides」决策写入—— Human 逐次确认，不静默安装。

## 与递归循环的关系

本手册是蒸馏循环 3 的一环：蒸馏产出 → 改进本手册 → 改进共识文档 → 改进筛选标准 → 改进判定器。
改动须经 Human 批准。
