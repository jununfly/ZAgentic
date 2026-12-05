# A1 参考语料：Human coding with AI 最佳实践（2026-12-05 检索）

证据分级沿用 domain_search 结论：强 = 同行评审 RCT / 大规模纵向因果；中 = 预印本但有严格对照；
弱 = 工程经验总结 / 立场论文。全部只用于 A1 共识文档的取证，不直接复制结论。

## 强证据（同行评审 / 纵向因果）

- **Cui et al. 2024, arXiv:2410.12944**, 三个现场 RCT / 4,867 开发者：完成任务 +26.08%，
  经验越浅收益越大。→ 支撑「AI 降低生成成本、收益 depends on 任务粒度 × 熟练度」。
- **METR 2025, arXiv:2507.09089**, 16 名资深 OSS 维护者 / 246 真实任务 RCT：实际**慢 19%**，
  主观却认为快 20%。→ 「感知差距」：人不能靠体感判断 AI 是否在帮忙（A1 需写客观指标）。
- **He et al. 2025/26, arXiv:2511.04427**（MSR '26）, 807 采用 Cursor vs 1,380 对照，交错 DID：
  首月代码行 3–5×、两月消散；静态警告 +30%、复杂度 +41% **不回落**；QA 是瓶颈。
  → 「快速率 ≠ 可维护」，质量债累积窗口在头 1–2 月。
- **Borg et al. 2026, 《Echoes of AI》Empirical Software Engineering 31:161 / arXiv:2507.00788**,
  151 人盲审：任务时间中位数 −30.7%，但后续他人演进时间与质量**无显著差异**。
  → 代码级指标恶化不立刻等于他人维护困难，长期速度仍受技术债拖累。
- **Fawzy et al. ICSE-SEIP '26, arXiv:2510.00328**, vibe coding 灰文献 101 来源 / 518 记录：
  「速度—质量悖论」，QA 被系统性跳过（跳过测试 / 原样采纳 / 让 AI 自查 AI）。
- **Deshraje Urs 2025, DOI:10.5281/zenodo.16501130**, 72 人混合实验：速度 +19.7%，
  新手缺陷率 **+71%**（p<0.001）→ Role/经验相关，支撑 Human-Role-PlayBook 的必要性。

## 中证据（预印本 / 严格对照）

- **Gloaguen et al. ETH Zurich 2026, arXiv:2602.11988**, AGENTbench 138 真实 issue / 四 agent：
  LLM 生成 context 文件成功率 −3% / 成本 +20%；人写文件 +4% / 成本 +19%；
  「仓库概览/目录树不帮助定位相关文件」；无其他文档时 LLM 文件反而 +2.7%。
  → **develop-guides 手册必须手写、极小、只写不可推断信息**——直接约束 A3 的尺寸预算与内容判据。
- **DualGauge, arXiv:2511.20709（EMNLP 2026 Findings）**, 307 个 spec-only 任务：
  功能+安全联合成功率 <15%，迭代脚手架不可靠。→ 规格必须含安全与边界，不能只讲功能。
- **SpecBench, arXiv:2606.20585**：Agent 要么过早结束澄清、要么遇歧义就追问 → 人保留意图表达职责。
- **Galster et al. 2026, arXiv:2602.14690**, 2,853 仓库：AGENTS.md 成事实标准；
  Skills/hooks/subagents 采用率低，85.5% Skills 无附加资源 → 多数 harness 仍是 context engineering。
- **Balepur et al. 2026, arXiv:2607.26375**, 54 学生：agent 提效但损害代码理解；
  copy+paste / 自动接受编辑与低理解相关 → 支撑「保持主动参与」写入 Human role。

## 工程框架（弱证据但可操作性强）

- **Böckeler, 《Harness engineering for coding agent users》martinfowler.com 2026-04-02**：
  Agent = Model + Harness；2×2 = Guides/Sensors × Computational/Inferential；
  两条失败模式（只反馈→重复犯错；只前馈→不知规则是否奏效）；
  「同一问题出现两次 → 改 harness，不改这次输出」；
  「Keep quality left」；「positive prompt injection」= linter 报错自带修复指令。
  → **这是 develop-guides 三 part（Human / Agent / 协作）的骨架来源**。
- **Anthropic, 《Best practices for Claude Code》**：确定性 vs 非确定性指令；
  「要阻止某动作，用 PreToolUse hook，不是 CLAUDE.md 文字」；先探索/计划再写代码；
  agent 需要「可验证的 check」才能自我修正。
- **Command Coding, ACM 3832783.3834536**：单一资深工程师 41 天完成 88k 行 / 40+ 格式库，
  提出「contextual quality contagion」——LLM 输出匹配上下文已有质量模式，早期质量决策复合累积。
  → 直接支撑 zj 的原始命题「不能依赖 Agent 自由发挥，否则工程质量不可控」。
- **Matt Pocock / mattpocock/skills（先期实践来源）**：四条底层原则（先理解再改 / 最小变更 /
  先写测试 / 保持简洁）；skill 对应经典工程：grill-me←《程序员修炼之道》、
  grill-with-docs←DDD 统一语言、tdd+diagnose←Kent Beck XP、improve-codebase-architecture←Ousterhout 深模块。
  TDD 收窄为 red→green 单动作 + pre-agreed seam + tracer bullet；反模式 implementation-coupled /
  tautological / horizontal slicing。
- **wangjunjian.com 2026-10-26（Pocock 实践解读）**：四层带路结构（CLAUDE.md 只写不可推断、
  GLOSSARY.md、docs/adr/、docs/agents/）；「CLAUDE.md 指针为主，标准压在评审侧」——
  **与 zj 的 develop-guides 渐进式暴露（手册常驻 + topic 按需）同构，可直接引用对齐**。

## 与 ZAgentic 既有资产的连通性（不是外部语料，但需在 A1 里接上）

- `docs/designs/zj-skill-runtime-closure.md`：bare docs/... 目标仓合法 —— 对话语的「可移植」边界。
- `docs/designs/zj-docs-metrics-skill-design.md`：advisory 不可升格门禁 —— 对话语的「度量不裁定」。
- ADR 0001 / 0010 / 0011：hard-dependency 指针 / 本地落盘 / 质量契约拒绝机械 gate。
- AGENTS.md 已内嵌 deep module 词汇、runtime closure、DRY×closure 四层管线 —— 语料兼容，无需重写术语。

## A1 取证结论（供撰写时的判断）

1. zj 的命题有强证据支持：AI 把生成成本降到近零，验证/集成/审查成本没有同比下降（METR + He et al.）。
2. 但「最佳实践」不能写成口号：ETH Zurich 证明**错误的上下文文件会降成功率 +20% 成本**——
   这直接决定 develop-guides 手册必须极小、手写、只写不可推断信息（渐进式暴露的第一性原理依据）。
3. Human-Role-PlayBook 的必要性有实证：新手缺陷率 +71%（Urs 2025）、理解退化（Balepur 2026）、
   「人从实现者上移为编排者+验证者+责任主体」（arXiv:2604.10599）。
4. Matt Pocock 是先期实践来源而非权威定论（zj 已确认），在共识文档里应定位为「已被 ZAgentic 吸收并
   重组的先期工程纪律」，与 DDD / XP / 深模块理论的对应关系可引用，但不作为最终 authority。
