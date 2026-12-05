# C4 [zj 2026-12-05 20:00 裁决]：命名定稿 + agent-workflow 吸收

## 命名定稿

`develop-guides`（复数）——目标 repo 中的落盘形状据此改写：

```
docs/agreements/develop-guides.md          # 完整参考手册：entry-topic 列表 + essential summary
                                           # 尺寸受限、常驻 Agent memory
docs/agreements/develop-guides/
  <entry-topic>.md                         # 主要内容
  topicN-xxx.md                            # 原子细分（按需）
```

## agent-workflow：吸收（推翻 zjj 的“初版引用”推荐）

zj 明确选择**吸收**：develop-guides 的 Agent part 直接纳入 `agent-workflow/` 三份协议的
内容（issue-tracker / triage-labels / domain-docs，先期学自 Matt Pocock 的实践）。

**这是范围变更，显式追踪（不静默接受）：**

| 受影响的既有契约 | 原状 | 吸收后必须处理 |
|---|---|---|
| `zj-repo-init` 写入面 | 写 `docs/agreements/agent-workflow/*.md` 三份 | 改为写 `develop-guides` 手册 + Agent-part topics；四 surface 结构重新对齐 |
| `zj-triage` | `SKILL.md:46` / `A-ONLY.md:22` 指针到 setup；flag 与 label 映射读 tracker 协议 | 指针与读取路径指向新的 develop-guides 位置 |
| `zj-to-tickets` / `zj-to-spec` | `SKILL.md:13/:11` 显式指针到 `/zj-repo-init` | 指针本身不变（仍指向该 skill），但被指到的配置内容位置变了 |
| `design.repo-init-skill` 设计页 | §2 interface 表写三 surfaces + 三份协议 | 需改：四 surfaces + develop-guides 吸收结构（本 run A 交付物内） |
| 存量目标 repo（已装 agent-workflow/） | — | 迁移策略待定：迁移删除旧路径 / 保留兼容层？执行期决策点 |
| 公共桶计数 / doc-map / ontology | 当前 agreement 清单只 2 项，agent-workflow 不在公共树 | develop-guides 模板落在 ZAgentic 哪个目录（模板源 vs 目标仓产物）待定 |

**执行期决策点（不阻塞 scoping 收口）**：吸收的迁移形态（旧路径是否留兼容层）、以及
develop-guides 模板源在 ZAgentic 仓的落位（与 C3 维护者树 / `zj-repo-init` 自带模板的关系）。

## 未裁决

- 子决策 2：无 doc map 即停硬前置是否沿用（推荐沿用）。
- 子决策 3：baseline 预置逐次问不设默认（推荐）。
