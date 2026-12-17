# E2E 演练发现（ticket 17，2026-12-17）

来源：ticket 17 `S7d-human-e2e-webpage-ingest`，在隔离副本 `/tmp/zjkb-e2e-eCFE`
用真实 AINMM 全文（WebFetch 抓取结果）+ 一张占位图片资产跑完整链路：
`check-input → ingest → curate → audit → verify`。

链路结果：check-input exit 0（出待确认清单）、ingest exit 0（落 fulltext entry + assets）、
curate 0 entry（fulltext 无 `x-zj-opm`，符合设计）、材料外置后 audit exit 0、
verify 列出 fulltext 为 entry（tier unverified / freshness fresh）。

## F-A1（observation）：材料目录落在 bundle 内 → audit 误判为 entry

- **现象**：把 `material/fulltext.md` 放在 `--repo-root` 目录内时，`audit` 报
  `ERROR: material/fulltext: missing type`，exit 1。
- **根因**：`_core.entries()` 只排除 `index.md`/`log.md` 和隐藏目录；契约 `bundle-contract.md`
  未规定"源材料目录不得位于 bundle 内"。生产里通用工具产出常落在工程目录内，易触发。
- **影响**：能力缺陷——正当摄入流程会因材料落点而 audit 失败。
- **候选修法（未裁决）**：(a) 约定材料目录必须在 bundle 外并写进契约/SKILL.md；
  (b) `entries()` 排除约定材料目录（如 `material/`、`raw/`）；(c) check-input 提示迁移材料。
  需走 §7.1 新裁决，不在本 Plan 范围。

## F-A2（observation）：ingest 不改写正文图片路径 → 资产断链 ERROR 无法端到端触发

- **现象**：删掉 bundle 内 `sources/<slug>/assets/fig1.png` 后 `audit` 仍 exit 0——因为
  fulltext 正文（WebFetch 纯文本抓取）没有 markdown 图片引用，没有 markdown 图片引用语法可被校验。
- **根因**：(1) WebFetch 抓的是纯文本，图片本身与引用语法未被抓取；(2) 即便原文有图片引用，
  `ingest` 只复制 assets 到 `sources/<slug>/assets/`，**不重写正文里的原相对路径**，
  资产位置与引用路径可能对不上。
- **影响**：裁决 #26/#27 的"图片资产 + 断链 ERROR"在真实网页上无法闭环；单元测试能过
  是因为测试手工构造了对齐的图片引用（相对 assets 路径），端到端不成立。
- **候选修法（未裁决）**：需 Human 先裁决"图片抓取是否进 skill"（#26 说不进，那抓取侧需保证
  输出带对齐的相对引用，或 ingest 提供 `--rewrite-assets` 映射）。属新设计切片。
- **Human 裁决（2026-12-17）**：zj 明确图片语义分类由 Human 在过程中标注，AI 标注 ROI 低、
  召准率有瓶颈；给出三类处理动作（丢弃装饰图 / 保留信息图与效果展示 / 表格图转 markdown 表格）。
  详见同目录 `image-annotation-protocol.md`。该裁决把 F-A2 的解决方向从"自动判断"改为
  "Human 标注驱动 ingest"，属新设计切片，不在本 Plan 范围；finding 保持 open 待下一轮处置。

两条 finding 均为 observation（memoized），处置留下一轮 dp run；不在本 Plan 就地扩展。
