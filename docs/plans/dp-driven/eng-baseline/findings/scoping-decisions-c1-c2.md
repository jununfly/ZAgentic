# Scoping 裁决记录：C1 / C2

## C1 [已收敛 2026-12-05]：与 zj-open-source-capability-fit 的关系

**不调用级复用，做模式级复用 + 双向边界声明。**

- 判定问题正交：capability-fit 判「要不要采纳项目的能力」（ingest 决策）；新 skill 筛选
  「哪些项目值得作为蒸馏样本」（学习对象选择）。采纳 ≠ 学习（能力对口但质量差 → 可采纳
  但非好样本；质量极高但与需求无关 → 好样本但 capability-fit 刾 D）。
- 复用三项：工程模式（确定性脚本 + 机械闸门 + 决策记录 + 固定版本证据纪律）；上游证据链
  （采集归 zj-research / zj-code-research）；决策记录模板。
- 分开三项：判定逻辑（A/B/C/D 一行不进新 skill）；SSOT（筛选标准从最佳实践共识文档派生，
  不引用《开源能力拟合决策模型》）；安装面（capability-fit 公共，新 skill 维护者专用）。
- 唯一衔接：产出里提示「此项目如需 ingest 另跑 /zj-open-source-capability-fit」，不自动执行。

## C2 [已裁决 2026-12-05，13:20 zj 修正为双途径]：PlayBook Role 集

- zj 只定初始 Role：**系统维护者（System Maintainer）**——repo 为个人开发维护时足够。
- Role 集是**可增长结构**：模板骨架支持多 Role，初版只填一个。
- **Role 集扩展的合法途径恰两条**：
  1. **维护者主动增删改**：作为 ZAgentic 开发维护者可直接编辑模板 Role 集（维护者特权路径，
     不依赖蒸馏流程）；
  2. **随迭代「蒸馏建议 → 批准」**：蒸馏流程对样本 Role 实践归纳后提交增删改 Role 的建议，
     Human 复核批准后进模板。
- **约束传递**：新 skill（蒸馏执行者身份）无权直接改模板 Role 集，只能走建议路径出 diff 文档；
  「维护者直接改」是维护者会话里的显式 Human 动作，不由 skill 自动执行。
- 团队 repo 场景（多 Role）属进化方向而非初版范围，本 run 不做多人协作预设。
