---
doc-kind: design
authority: supporting
authority-id: design.process-orchestration-kb
model-elements: [entity.design]
---

# zj-knowledge-bundle 过程编排（现状权威）

> **本文是"过程编排"这一 topic 的唯一内容权威**：所有关于 action 如何串联、谁负责编排、
> 哪些步骤是阻塞 gate 的陈述只在此文维护；其他文档只保留一行指向本文的引用。
>
> 本文只记**现状**，不定义未来编排契约、不立项。若要新增编排器或把 gate 串成强制默认链，
> 走 `design.md` §7.1 增补裁决后另开一轮（见 `feedback.md` F-01 的历史结论）。
>
> 权威范围限定为"过程编排"这一 topic；本文不是整个 skill 文档的权威（那是 `design.md`），
> 也不登记 doc-map（supporting 页、topic 内容权威，非 ontology 机械权威）。

## 1. 现状结论

- **六个公开 action 是平级 CLI 工具**：`check-input` / `ingest` / `curate` / `verify` / `audit` / `rebuild_index`（见 `design.md` §2.3、`SKILL.md` "six actions"）。
- **skill 内无 process orchestrator**：没有任何组件默认把六个 action 串成一条链，也没有"输入 URL 就自动跑完全链"的入口。
- **编排是消费者职责**：顺序、重试、失败分支由调用方（Human/Agent）负责；上面的"复用剧本"是消费者剧本，不是 skill 保证的行为。
- **两道 Human/Agent gate 是链上的阻塞点**，但 skill 不强制执行它们——它们是语义判断边界（裁决 #15/#26/#32/#35），不是实现缺陷：
  - **图片标注 gate**：`ingest` 不抓网页、不产 `images.json`；若材料带清单，A/B/C 勾选由 Human 完成、未勾选阻塞，详细契约见 `skills/productivity/zj-knowledge-bundle/references/image-annotation-workflow.md`。
  - **OPM 建模 gate**：`curate` 只重渲染已有 `x-zj-opm` 节点、不建模；网页摄入后默认只落 `source-fulltext`/`source-raw`，object/process/edge/OPD 的切分由 Human/Agent 完成，详细流程见 `the-life-of-a-webpage.md` S3。

## 2. 为什么这样（冻结依据）

| 结论 | 依据 |
|---|---|
| 不内建编排器 | 六个 action 各自独立、可组合；编排顺序是消费者决策，内建会把一种用法固化成 skill 行为 |
| 图片语义判断留 Human | 裁决 #26/#32/#35：AI 预标注 ROI 低、recall/precision 有瓶颈；无 `suggested_label`，未勾选阻塞 |
| OPM 建模留 Human/Agent | 裁决 #15：建模是 skill 价值核心，机械化会退化成标签字典；`curate` 明确不建模 |
| 材料抓取不进 skill | 裁决 #26：skill platform-neutral、无网络依赖；抓取交通用工具 |

## 3. 现状的证据位置

- 六个 action 定义与 exit code：`SKILL.md` "Do What — the six actions"；`design.md` §2.3。
- 图片 gate：`image-annotation-workflow.md`（裁决 #32/#35 的落地锚点，权威留在原文档）。
- 建模 gate：`the-life-of-a-webpage.md` S3（裁决 #15/#26 的落地叙述）。
- 历史结论与未落地反馈：`feedback.md` F-01（"用户以为 curate 会自动建库会落空"）。

## 4. 与其他文档的关系

- 本文**只**权威"过程编排"topic；`design.md` 仍是整个 skill 设计的权威（primary），`evaluation.md` 是功能评测台账，`feedback.md` 是体验反馈。
- 图片标注与 OPM 建模的**详细契约**分别留在 `image-annotation-workflow.md` 与 `the-life-of-a-webpage.md`，本文只说明它们在链中是阻塞点。
- 其他文档涉及过程编排时，只保留一行指向本文的引用，不再各自陈述。
