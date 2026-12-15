---
doc-kind: reference
authority: historical
---

# 算胜校准回路 · ratified 页（§9.1 形状）

> clean-room 借鉴 `zj-dp-driven` §9.1 的机制形状，运行时零耦合（ADR 0017 / 设计页 F-5 Amendment）。
> 本页随 skill 发布（git-tracked、durable），是跨 run 唯一存活的批准载体；逐 run 原始对账落
> gitignored 过程区 `tmp/skills-outputs/zj-strategic-discuss/calibration/<topic>/`，不进 git。

## 这是什么

算胜预判经执行期对账后，机器只计算并报告 **readiness**（样本是否达档）与 pooled 分布，
**永不写阈值、永不自行判定判据松紧**。`calibrated=true` 当且仅当 Human 签过对应指标的
Target 值——数据达档但 Target 未批准时仍为 `calibrated=false`。批准表为空是合法起点。

## 度量什么（机读契约见 scripts/calibration-config.json）

当前声明一个指标 `accuracy`（算胜预判准确率），B 档。档位条件属机制固定常量、测试钉死：

| 档 | 语义 | 成员 | 达档条件 |
|---|---|---|---|
| A | 建立区间：首份数据只描述 | （预留，配置可扩展） | ≥2 distinct fingerprint |
| B | 检验种子 | `accuracy` | ≥3 distinct 且 pooled annotated ≥10 |
| C | 确认不变量：违规是 bug | （预留） | ≥1 distinct 且零违规 |

## Ratified 状态（Human 批准表）

下面 JSON 块是 Human 签批的唯一落点；它必须与 `scripts/calibration.py` 里的
`CALIBRATION_KEY` / `CALIBRATION_RATIFIED` 常量**同一个 PR**更新，由 `ratified_drift()` 锁死
（不一致即测试红）。初始为空是合法状态。

```json
{
  "schema": "zjsd-calibration-ratified/v1",
  "key": null,
  "ratified": {},
  "decision_log": []
}
```

字段：`key` — 批准批次的标识，未签字前为 null；`ratified` — 指标键 → `{"threshold": <number|null>, "direction": "<gte|lte|eq|null>"}`；
`decision_log` — append-only，一条签字决策：`{"date": "YYYY-MM-DD", "metric": "...", "action": "adopt|revise|hold", "value": ..., "tier": "B", "evidence": "..."}`。

## 如何批准（owner runbook）

1. 消费方各自对账，逐 run 原始落 gitignored 过程区；匿名 export 经常驻 intake 汇集。
2. 跑 `okr calibrate rollup <exports...>` 读 pooled 与逐档 readiness。
3. 若 `accuracy` 达 B 档，由 Human 决定采纳 / 修订 / 暂缓 80% 种子值。
4. **同一 PR**：改本页 JSON 块 + `calibration.py` 两个常量 + 追加 decision_log；测试须绿（`ratified_drift` 为空）。
5. 发布的页只含聚合值，不贴 export、不贴 fingerprint、不贴 raw 数据。

## 诚实边界

`calibrated=true` 表示 **Human 签过这个值**，从不表示"数据达档"；达档与否由 rollup 算出，
Human 是否照办由 decision_log 记录。报告无法认证机器没观测过的数据质量。无网络、无凭据，
skill 不传输任何 export（§5.4）。
