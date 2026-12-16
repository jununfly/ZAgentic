# Metrics report (§9)

- destination: zj-knowledge-bundle 契约收紧 #3-#6
- is_complete: True
- findings: total 1 | guardrail(常驻) 0 | pending-observation 1
- events: 36 行 @ docs/plans/zj-to-plan/zj-kb-contract-hardening/dp_driven.events.jsonl
- calibration: **uncalibrated** — 阈值未批准：等待经常驻 intake issue（#340）汇集的现场 export 达 §9.1 档位条件——汇集用 `metrics rollup`，已批准值随 `references/dp_driven-calibration.md` 分发

| Metric | Value | Unit | Seed target | Calibrated |
| --- | --- | --- | --- | --- |
| token_per_effort | - | tokens/session | —（§9 未决） | false |
| orchestration_rounds | 0 | count | —（§9 未决） | false |
| cohesion_hit_rate | - | % | ≥80.0 | false |
| reflow_correctness | 100.0 | % | =100.0 | false |
| settlement_trigger_rate | - | % | ≤10.0 | false |

## Cohesion evidence (§3.6 F3 / §4.2)

- optimizer-applied plans: —
- annotated: {'annotated': 0, 'kept': 0, 'split': 0, 'regrouped': 0}
- unannotated (excluded from denominator): —

## Reflow audit (§3.2 double-entry)

- items checked: 27
- correct: True
