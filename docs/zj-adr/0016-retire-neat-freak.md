---
doc-kind: adr
authority: historical
status: accepted
supersedes: 0015 (whole decision — debrief+neat-freak merge)
model-elements: [entity.adr]
---
> 状态：**accepted（zj 已于 2026-12-09 签字）**。本页记录 2026-12-09 T9 方向重估的最终
> 裁决：删除 `zj-neat-freak`，保留 `zj-debrief` 与 `zj-docs-ontology`。过程材料在
> dp-driven 过程区的 draft 页；本页是长期权威。

# 删除 zj-neat-freak：整理意图由 ontology 承接，不保留六面收尾技能

## Context

2026-12-09 的 T9 方向重估推翻了同一天早些时候签字的 ADR 0015（debrief 并入 neat-freak）。
重估由一条证据修正触发：先前用「memory log 7 天命中」论证 neat-freak 有真实消费者，
逐条核对后发现 7 处全是名字提及 / 登记编排 / 技能维护，**0 次六面审计调用**；
相反，zj 显式触发 `zj-docs-ontology` 做整理/治理/清理有 3 次实物
（09-29 discussions 归档、10-22「过程/临时/roadmap 文档拆解沉淀后删除」、
11-10「全面治理：非长期文档拆解沉淀后删除」）。

据此，`zj-neat-freak` 的处境是：**能力设计完整、真实消费者为零**。它 eval 里的
11 个场景（同步文档/记忆、记忆冲突、冷启动补文档、跨项目同步、workspace 整理、
PR merge 后清场、vibe 项目清理等）全是设计意图，在可查证据里从未由 zj 发起；
而同类意图在 zj 的实际工作流里全部落到 ontology + 手动 git 操作。

ADR 0015 的前提（debrief 并入 neat-freak 有价值）随之失效：如果连 neat-freak 本身
都没有消费者，把 debrief 并进去只是把 debrief 一起拖入无消费者的容器。本案不保留
0015 的合并方向，也不回到 C1 的正交裁决（那会留下一个零消费者技能），而是删除。

## Decision

1. **删除 `zj-neat-freak` 技能**：仓库目录 `skills/codebase-docs/zj-neat-freak/`（96 tracked
   文件，含 11 eval 场景、audit 脚本、4 references）整体退役；三处装机副本
   （codex / workbuddy / claude）同步删除。
2. **不吸收、不迁移其能力**：六面完成合同中的「运行态 / 记忆 / 工作区」三面不做迁移。
   理由：实物显示 zj 从不发起这类审计，能力存在但零消费者；把无人用的能力搬进 ontology
   只会扩大其边界、违背它「not an automatic closeout handler / 只管 docs」的自我定义。
   debrief 也不承接——它已在 T12 单独重设（见下）。
3. **整理+清理意图的唯一入口 = `zj-docs-ontology`**：与 zj 的既成工作流一致（3 次实物）。
   capability spec 中触发词、zj-guide 路由、ontology 的 `governance-contract.md` 中对
   neat-freak 的 compose 提及一律移除；架构页关于「过程材料由 neat-freak 清场」的表述
   改为「由 ontology L2 提案、Human 确认后执行」。
4. **ADR 0015 整体 supersede**：0015 的 frontmatter 加 `superseded-by: 0016` 注记，
   顶部状态段说明其 Decision 全部作废，但保留历史权威（不删页、不改写正文）。
   C1 与 §Process-material Lifecycle 的正交裁决**不因此恢复**——它们描述的是
   「两者都存在时」的关系，本案删掉其中一方后该关系不再有适用对象。
5. **debrief 独立保留，进入 T12 重设**：删除 neat-freak 与 debrief 的设计问题无关。
   T12（draft 已登记）继续处理 debrief 的「事后性假设错误」，其落位与合并方向
   由 T12 的讨论切片决定，不受本 ADR 约束。

## Consequences

- 删除后 codebase-docs 桶从 7 skill 降为 6：按仓库约定同步 8 处
  （`validate-zagentic-plugin.py` PUBLIC_BUCKETS、`list-skills.sh` categories、
  `zagentic-skills-list`、顶层 README、`skills/codebase-docs/README.md`、
  `AGENTS.md`、`zj-guide`、`ZJ-CONTEXT.md`），以及 docs/architecture 桶计数两处
  （`ta-zagentic-overview.md` 的 `| codebase-docs/ | N |` 与
  `ta-skill-bucket-codebase-docs.md` 的 entries 计数）。
- 活跃引用面 12 文件需清理（见实测）：README.md、docs/README.md、
  ta-skill-bucket-codebase-docs.md、ta-zagentic-pipelines.md、
  metrics 技能的设计页、docs/ontology/model.json、capability spec、
  scripts/zagentic-skills-list、桶 README、ontology SKILL.md 与 governance-contract.md、
  zj-guide SKILL.md。ADR 0003/0011 的历史正文只加注（不改写史据）。
- 能力损失是**显式的**：运行态/记忆/工作区对账不再有专门技能。这被接受为
  「零消费者能力的正确处置」，不是「顺手遗漏」；若日后 zj 出现真实需求，
  按新需求重新设计，而不是复活一个为旧假设写的技能。
- 路由混淆（F9）的根因消失：整理意图只剩 ontology 一个入口。

## Sign-off

- zj 签字：**zj**（日期：**2026-12-09**，显式指令「签 ADR 0016」）
- 签字后动作（尚未执行，待单独切片）：按 Decision 1/3/5 执行删除与引用面清理；
  按 Consequences 同步桶计数与三副本；门禁全绿后独立 commit。
