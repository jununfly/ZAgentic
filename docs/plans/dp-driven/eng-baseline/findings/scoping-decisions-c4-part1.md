# C4 子决策 1 裁决 + baseline 概念纠偏

## 概念纠偏 [zj 2026-12-05 14:08]

"baseline"只是 zj 的口头说法，**不是要保留的名称语义**（不是"永远不能改的基线"）。它放进目标
repo 后由开发维护者**持续迭代改进**，是长存的、所有开发维护者都应 follow-up 的最佳实践。

## 结构纠偏：三 part

该文档体系是 **Human & Agent 双方**的：

1. **Human part** — Human 以什么 Role 参与开发维护、各 follow 什么 PlayBook（C2 裁决：
   初版只有「系统维护者」一个 Role）；
2. **Agent part** — Agent 的工程约束/规范；**包含现有 `agent-workflow/` 的部分**——那三份
   协议是「没有完整最佳实践前先学习自 Matt Pocock 的实践经验」，属先期过渡态；
3. **Human × Agent 协作 part** — 双方如何协作。

## 渐进式暴露形状 [zj 定]

目标 repo 中的落盘形状，满足渐进式暴露（Agent memory 预算友好）：

```
docs/agreements/<new-name>.md            # 完整参考手册：entry-topic 列表 + essential summary
                                         # 尺寸受限，适合常驻 Agent memory
docs/agreements/<new-name>/
  entry-topic1.md                        # entry topic 的主要内容
  topic1-xxx.md                          # 需要原子化细分时的拓展文件
```

## 命名

`engineering-baseline` 废弃。候选 `develop-guide`（zj 提及）等，待 zj 拍板。

## 待澄清（执行期决策）

Agent part 对 agent-workflow 的纳入形态：引用（不迁移，zj-repo-init 契约不变）vs 吸收
（迁移内容，重构 zj-repo-init）。见对话推荐：初版引用、吸收留维护者后续决策。
