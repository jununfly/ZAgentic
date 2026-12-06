# 裁决：删除 ZAgentic 词汇表中的 Work Item（2026-12-06）

## 裁决

zj：Work Item 是历史 OPN 协调面工作的遗留，从 ZAgentic 当前 context 删除。

## 删除边界（三类处理）

1. **删除定义**：`ZJ-CONTEXT.md` §Agent coordination 的 `**Work Item**` 条目整条移除。
2. **清理相邻引用**：
   - `Activation` 定义中 “it does not select a Work Item by name” → 改为不提该概念的表述；
   - `Agent profile` 的 `_Avoid_` 中 “Work Item assignment” → 移除。
3. **保留 ADR 史据**：`docs/zj-adr/0004` 的 `## Change authority & evidence (OPN)` 段里的
   “OPN Work Item `work-...`” 是**外部 OPN 系统的历史记录 ID**（跨仓引用，明确标注
   `docs-ref-allow`），不是 ZAgentic 概念定义——**原样保留**，不删、不改写。
   理由：ADR 纪律是"只修事实与失效指针，不推翻判决"；这段是该 ADR 的权威链证据。

## 与本次定名的关系

Work Item 不参与连字符定名。定名只覆盖三个概念：
- `self-verifying-step`（superpowers 执行单元）
- `tracker-ticket`（Issue tracker 里的具体记录）
- `run-ticket`（dp-driven run 内的原子行动节点）

`ZJ-CONTEXT.md` 的 `_Avoid_: ticket` 随 Work Item 条目一起删除——不产生"修它的 _Avoid_"这种中间态。
