---
doc-kind: agreement
authority: primary
authority-id: agreement.develop-guides
model-elements: [entity.agreement]
---

# Develop guides（手册）

> **落位**：`docs/agreements/develop-guides.md`。
> 配套 topic 在 `docs/agreements/develop-guides/`。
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

- **Git 必须走 `./scripts/zj-git` 或 `env -u NODE_OPTIONS git`**：WorkBuddy 沙箱 safe-delete shim 会执行 `rm -rf`，可损坏 `.git/`。
- **`gh` 不在默认 PATH**：一律用 `/opt/homebrew/bin/gh`；issue/PR 长正文写 `/tmp/*.md` 后 `--body-file` 引用，不走 shell 内联（zsh 会吃引号/反引号）。
- **跑 skill 测试用 anaconda3 python3**（`/Users/bilibili/anaconda3/bin/python3`）：系统/托管 Python 被 sitecustomize 劫持 `tempfile`/`os.mkdir`，且缺 PyYAML 会让部分测试静默 skip。
- **Bash 默认超时 120s**（退出码 137=超时，不是失败）；`python -m unittest discover -s .` 不递归进 `tests/`，全量要根目录与 `tests/` 各跑一次。
- **任何改动先切分支、结束走 PR，禁直推 `main`**：required checks（`closure-lint` / `ui-contract`）只拦 PR 合并、不拦直推——直推 main 必然 `Bypassed rule violations`，门禁形同虚设（2026-12-15 已发生一次）。见 `entry-agent-conventions.md` §1.1/§1.4。
- **Grep 工具静默跳过隐藏目录**：`.github/`、`.workbuddy/` 等搜不到且无提示——任何「零命中/不存在」的否定性结论必须换 `git ls-files` / Read 交叉验证后才能下。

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
