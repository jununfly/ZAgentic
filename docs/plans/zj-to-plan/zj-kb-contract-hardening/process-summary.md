# Process summary

- destination: zj-knowledge-bundle 契约收紧 #3-#6
- is_complete: True

## Tasks

| id | name | status | completed_at |
| --- | --- | --- | --- |
| 0 | 切片1 #5 门槛退回 B-route | 已完成 | 2026-12-16 15:03:25 |
| 1 | 切片2 #3 墙钟 freshness | 已完成 | 2026-12-16 15:08:22 |
| 2 | 切片3 #6 provenance manifest | 已完成 | 2026-12-16 18:57:55 |
| 3 | 切片4 #4 派生渲染 + 结构边 | 已完成 | 2026-12-16 19:02:43 |
| 4 | 切片5 design 治理收口(closeout前置) | 已完成 | 2026-12-16 19:11:45 |

## Cross-plan blocks (§3.6 F2 商图边)

| edge_id | from (kind#id @ plan) | to (kind#id @ plan) |
| --- | --- | --- |
| 0 | ticket#3 @ 0 | ticket#21 @ 4 |
| 1 | ticket#8 @ 1 | ticket#21 @ 4 |
| 2 | ticket#13 @ 2 | ticket#21 @ 4 |
| 3 | ticket#20 @ 3 | ticket#21 @ 4 |

## Finding multi-membership (§3.4)

| finding_id | plans | status |
| --- | --- | --- |
| 0 | - | 已完成 |

## Ticket materialization (§7 Q1 derived_from_finding + parent_id + §2 ref)

| ticket_id | ref | derived_from_finding | parent_id | task_id | status |
| --- | --- | --- | --- | --- | --- |
| 0 | S1.1 | - | - | 0 | 已完成 |
| 1 | S1.2 | - | - | 0 | 已完成 |
| 2 | S1.3 | - | - | 0 | 已完成 |
| 3 | S1.4 | - | - | 0 | 已完成 |
| 4 | S2.1 | - | - | 1 | 已完成 |
| 5 | S2.2 | - | - | 1 | 已完成 |
| 6 | S2.2b | - | - | 1 | 已完成 |
| 7 | S2.3 | - | - | 1 | 已完成 |
| 8 | S2.5 | - | - | 1 | 已完成 |
| 9 | S3.1 | - | - | 2 | 已完成 |
| 10 | S3.2 | - | - | 2 | 已完成 |
| 11 | S3.3 | - | - | 2 | 已完成 |
| 12 | S3.4 | - | - | 2 | 已完成 |
| 13 | S3.5 | - | - | 2 | 已完成 |
| 14 | S4.1 | - | - | 3 | 已完成 |
| 15 | S4.2 | - | - | 3 | 已完成 |
| 16 | S4.3 | - | - | 3 | 已完成 |
| 17 | S4.4 | - | - | 3 | 已完成 |
| 18 | S4.5 | - | - | 3 | 已完成 |
| 19 | S4.6 | - | - | 3 | 已完成 |
| 20 | S4.8 | - | - | 3 | 已完成 |
| 21 | S5.1 | - | - | 4 | 已完成 |
| 22 | S5.2 | - | - | 4 | 已完成 |
| 23 | S5.3 | - | - | 4 | 已完成 |
| 24 | S5.4 | - | - | 4 | 已完成 |
| 25 | S5.5 | - | - | 4 | 已完成 |

## Finding derivation (§3.5 形态② finding→finding / 形态③ finding→task)

| source_finding | target_kind | target_id |
| --- | --- | --- |

## Guardrail findings / 护栏型发现 (§3.5 — promote to durable decision record)

| finding_id | status | md_path |
| --- | --- | --- |
