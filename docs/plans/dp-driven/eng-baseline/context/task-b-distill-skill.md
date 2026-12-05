# Task B — 新蒸馏 skill（维护者专用）

## 目标
新建 skill：与 Human 对齐共识 → 对齐筛选标准 → 从 GitHub 筛选一批项目 → 蒸馏最佳实践与
PlayBook 保存到 Human 指定目录 → 提交 diff 文档供复核 → 执行合并。

## 已裁决约束
- C1：不调用级复用 `zj-open-source-capability-fit`，做模式级复用（确定性脚本 + 机械闸门 +
  决策记录 + 固定版本证据）+ 双向边界声明；SSOT 是共识文档，不是能力拟合模型。
- C2：Role 集双途径扩展；本 skill（蒸馏执行者）只能走「建议→批准」，无权直接改 Role 集。
- 唯一衔接：产出里提示「此项目如需 ingest 另跑 /zj-open-source-capability-fit」。
- 六步流程，每步 Human 确认关口；GitHub 候选清单由 Human 确认，不全网自动爬。

## 完成定义
SKILL.md + references 落地，经 Task D 实跑一次无流程死锁。
