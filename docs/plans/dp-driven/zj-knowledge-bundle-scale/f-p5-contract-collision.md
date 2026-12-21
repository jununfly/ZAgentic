# Finding: P5（AI 语义初稿）与既有图片契约正面冲突

## 观察（P5 执行前契约核对，2026-12-21）

Plan P5 来自 grilling Q7=A / Q8=C / Q9=B：图片语义进权威源、Human 可编辑；
AI 读图生成语义初稿 → Human 校对 → 落 frontmatter。

但 skill 内有**三处被测试/契约固化的相反决策**：
- 技能 `references/` 下的 `image-annotation-workflow.md:9-15`：「Why Human-only (do not reintroduce AI pre-labeling)」——zj 裁定 AI 图片语义标注 ROI 低、recall/precision 触顶，做一半比不做更糟；无 `suggested_label` 字段。
- 技能 `references/` 下的 `bundle-contract.md:325-326`：AI 从不预标注图片（#32/Q3）。
- 技能 `scripts/` 下的 `orchestrate.py:10`：no AI pre-labeling（决策 #15/#26/#32/#35）。
- `image-annotation-workflow.md:78-79` invariants：No AI semantic labeling；No frontmatter field（Q8）。

## 结论

P5 若按 Q9=B 实施，会直接推翻 zj 早先被多份契约固化的决策，并破坏现有测试契约。
这不是执行偏差，是**两个时点决策的正面冲突**，决定权在 zj。

## 性质与处置

- 不擅自选边、不实施 P5。
- 登记为 finding，回灌 grilling 让 zj 明确：是维持旧决策（Human-only，图片语义不进权威源/不进 frontmatter），
  还是以新决策覆盖旧决策（需同步修订三处契约 + 相关测试 + workflow，并注明 ADR 级决策变更）。
