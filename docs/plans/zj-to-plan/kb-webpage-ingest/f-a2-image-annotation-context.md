# F-A2 图片标注切片 — task context（form-③ derived_from_finding=1）

来源：finding 1（`e2e-findings.md` F-A2）+ `image-annotation-protocol.md`，经 `/zj-grilling`
Q1–Q8 收敛（2026-12-17）。本文件是新 task 的 `context-md`，冻结验收锚；执行期偏差走
mod/diff 两日志，不原地改写。

## Know Why（zj 的原始裁决）

F-A2 根因实证：WebFetch 抓纯文本、零图片痕迹——"资产断链 ERROR"在真实网页无法触发。
zj 裁决把图片处理从"AI 自动判断"改为"**Human 标注驱动**"：

> 不是所有图片都有意义。图片语义分类适合在过程中由 Human 标注；AI 自动标注 ROI 低，
> 各家模型召准率优化有瓶颈。做一点做不好，不如不做。

这是裁决 #26（语义判断留 Human）的具体化，不推翻。

## 收敛裁决（Q1–Q8）

| Q | 决定 |
|---|---|
| Q1 | A 抓取侧产出 `images.json`（url / imgIndex / 上下文 / 缩略图）；**skill 只定义 schema 并校验**，抓取在 skill 外（守 #26 无网络） |
| Q2 | B **表格形式**呈现清单、Human **勾选**选项（非编辑 JSON，Human-friendly） |
| Q3 | **留白**：不做 AI 预标注——属"源如何加工成原始物料"的更大独立问题，做不好不如不做 |
| Q4 | A inline widget 呈现表格（缩略图 + 上下文 + A/B/C 单选列） |
| Q5 | A C 类表格图 = AI 转录 md 表格 + Human 核对（表格是结构化提取、非语义分类，ROI 不同） |
| Q6 | A form-③ 当前 carrier 派生（finding 1 → dispose → 新 task） |
| Q7 | C 试错 + A 兜底：先试 widget 勾选回传，不支持则 Human 按 imgIndex 口答紧凑格式、agent 解析 |
| Q8 | **标注不持久化**：产物固化进 source-raw，标注记录（临时文件）随材料目录留 bundle 外、用完即弃 |

## 三段式链路（Q8 的核心拆解，zj 拍板）

| 链路 | 频率 | 标注记录 |
|---|---|---|
| 源 → 原始物料 | 低频 | 标注在此发生；源变化就重新标注，消耗可接受 |
| 原始物料 → 制品（`--from-raw`，F-A1） | 一般操作 | 不接触标注——结果已在原始物料里 |
| 全链 | 两段拼接 | 满足需求，无需持久化标注 |

**标注的产物不是 annotations.json，而是"加工后的 source-raw"本身**（A 丢弃 / B 保留为资产 /
C 转 md 表格写进正文）。我此前推荐的 annotations.json 是多余的中间人，被 zj 砍掉。

## 三类标签与动作（来自 image-annotation-protocol.md）

- A 装饰图 → 丢弃，不进 bundle
- B 信息图 / 效果展示（呈现关系、所见即所得）→ 保留原图资产 + 正文相对引用
- C 表格图 → 转成 markdown 表格替换图片，不保留原图（AI 转录 + Human 核对）

## 影响面

- 新裁决 **#32**（images.json 清单契约 + Human 标注加工）/ **#33**（C 类表格转录 + Human 核对），
  从 §7.1 当前最大 #31 起。
- 契约：`bundle-contract.md` 定义 `images.json` schema（材料目录内、bundle 外）；声明标注是
  过程性决策、不进 bundle、不进白名单、不进缓存。
- Agent 交互流程（SKILL.md 或新 reference）：widget 表格 → Human 勾选（或口答兜底）→
  按 A/B/C 加工正文 → `ingest --emit-raw` 落 source-raw。
- `image-annotation-protocol.md` 升级为该切片的输入材料（Ac 校验动作）。
- 测试：images.json schema 校验（机械项，走 check-input 失败语义 #28）；标注产物固化进
  source-raw 的端到端（A/B/C 三类各一）；C 类转录的 Human 核对钩子（不可机械化，文档锚）。

## 边界（Non-goals）

- 不封装图片抓取进 skill（守 #26 无网络）；不持久化标注记录（Q8）。
- 不做 AI 预标注（Q3 留白）——`suggested_label` 字段也不引入。
- 不改 `entries()` 规则、不改 `persisted_fields` 白名单、不改 exit code 码表。
- 不把 widget 交互能力塞进 skill 契约（那是 agent-side 能力，写进流程指引即可）。
- 与 F-A1（finding 0）解耦：本切片只产出标注后的 source-raw，`--from-raw` 复用 F-A1 能力，不改它。
