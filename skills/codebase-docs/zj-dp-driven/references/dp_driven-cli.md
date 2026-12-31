# dp_driven CLI

Command surface for the `zj-dp-driven` carrier. Design baseline: `zj-dp-driven-skill-design.md` §4.
Source of truth: `scripts/dp_driven_cli.py`; every mutating subcommand runs inside
`scripts/dp_driven_lock.py` (single-writer, §4.4 [定稿]).

## Invocation

```bash
# $SKILL_ROOT = absolute path to this SKILL.md's directory (resolved by the loading agent).
# Carrier lives in a Human-specified dir, default `docs/burn/dp-driven/<topic>/` (ADR 0018, §5.4).
PYTHONPATH="$SKILL_ROOT/scripts" python3 "$SKILL_ROOT/scripts/dp_driven_cli.py" \
    <subcommand> <db-path> [flags]
```

## Subcommands

| `init DB --destination TEXT` | §4.0 step 1 | `dp_driven_model.py:103` `DpDriven.init` |
| `task add DB --name TEXT [--context-md P] [--memory-md P] [--derived-from-finding F]` | §4.0 step 2 / §3.5 form-③ | `:121` `add_task` |
| `task status DB <id> --set {未完成\|已完成\|已放弃} [--agent A] [--summary S] [--now EPOCH]` | §3.1 / §4.4 gate（`--now` 决定过期租约是否仍挡写） | `:144` `set_plan_status` |
| `task summary DB <id> --text TEXT` | §2 终态总结 | `:170` `plan_summary` |
| `task view DB <id>` | §3.3 派生投影 | `:389` `task_view` |
| `finding add DB [--md-path P] [--external-hold R] [--derived-from-finding F]` | §2 / §3.5 form-② | `:186` `add_finding` |
| `finding dispose DB <id> --to {已完成\|已放弃}` | §3.5 处置 | `:225` `dispose_finding` |
| `finding membership add DB <fid> --task <tid>` | §3.4 多归属 | `:208` `add_finding_membership` |
| `finding membership remove DB <fid> --task <tid>` | §3.4 | `:216` `remove_finding_membership` |
| `ticket add DB [--task T] [--ref R] [--kv JSON] [--md-path P] [--derived-from-finding F] [--parent T] [--external-hold R] [--idempotency-key K]` | §2 / §3.4 / §7 Q1；`#371④` `--idempotency-key`：同 `(finding,key)` 重放复用已建 ticket（不重复产子票），省略则保持 1→n | `dp_driven_model.py:264` `add_ticket` |
| `ticket assign DB <id> --task <tid\|NULL>` | §4.3 热插 (§4.4 lock-free) | `:267` `assign_ticket` |
| `ticket status DB <id> --set {…} [--agent A] [--now EPOCH]` | §4.4 ticket-claim gate（过期 ⇒ 视为无人持有） | `:275` `set_ticket_status` |
| `blocks add DB --from KIND:ID --to KIND:ID` | §3.2 blocks edge | `:291` `add_blocks` |
| `edge remove DB <edge-id>` | §3.2 | `:305` `remove_edge` |
| `hold DB KIND:ID [--reason TEXT]` | §3.2.1 | `:310` `set_external_hold` |
| `status DB KIND:ID` | §3.2 派生读取 | `:337` `node_view` |
| `pool DB` | §2 available pool | `:408` `pool` |
| `validate DB` | §3 invariants | `:695` `validate` |
| `complete-check DB` | §5.1 完成判据 | `:423` `is_complete` |
| `claim DB {plan\|ticket} <id> --agent A [--lease-seconds S \| --no-lease] [--covers] [--now EPOCH]` | §4.4 + §4.4 TTL；`--covers` = 容器 claim（#347①：ticket 层 live 租约沿 parent_id 覆盖无自身 claim 的子票，plan 层 no-op） | `:431` `claim` |
| `renew DB {plan\|ticket} <id> --agent A [--now EPOCH]` | §4.4 heartbeat 续租 | `:477` `renew` |
| `release DB {plan\|ticket} <id> [--agent A \| --force]` | §4.4 / §4.1 抢占；输出带判别码 `reason ∈ {released, no_claim, not_owner}`（`#347②`，**不改 `released` bool 语义**） | `:507` `release` · 只读判别 `:915` `claim_release_reason` |
| `claims list DB [--now EPOCH]` | §4.4 观测（含派生 `expired`） | `:533` `list_claims` |
| `settlement run DB [--name TEXT]` | §4.5（结算轮的**唯一**实现入口） | `:544` `settlement_run` |
| `suggest DB [--threshold F] [--max-size N] [--now EPOCH]` | §3.6 F3 / §4.2 (read-only)；`#371⑤` 热插目标须持 live Plan Claim（`--now` 判过期），`external_hold` 票仍可归入但理由标『外部等待』非『无阻塞』 | `dp_driven_optimize.py:suggest` |
| `orchestrate DB --agent A [--execute] [--name T] [--threshold F] [--max-size N] [--now EPOCH] [--lease-seconds N \| --no-lease]` | §4.2 routing；`--execute` 造的 plan-claim 带**真实租约**（§4.4，Phase-4d）；`settle` 步委派 `settlement_run` 并同样落 §9-5 `settlement` 事件（W5） | `dp_driven_optimize.py:suggest/execute` |
| `viz DB [--out PATH] [--format mermaid\|html] [--assets cdn\|inline] [--js-path P] [--now EPOCH]` | §6 R1–R6 + R7 (read-only)；`--now` 对**两种格式**同样生效（过期 ⇒ `plan_paused`，Phase-4d） | `dp_driven_viz.py:render` · `dp_driven_viz_html.py:render_html` |
| `metrics record DB --type {token,…} [--value N] [--agent A] [--kind K] [--ref-id I]` | §9-1 外部事实 / 修补 | `dp_driven_metrics.py:273` `append_event` |
| `metrics annotate DB plan <id> --verdict {kept\|split\|regrouped} [--agent A]` | §9-3 Human 判定 | `dp_driven_metrics.py:386` `verdicts` |
| `metrics report DB [--out PATH] [--no-audit]` | §9 汇总（read-only） | `dp_driven_metrics.py:396` `report` · `:486` `render_report_md` |
| `metrics reflow-check DB` | §9-4 双记账审计（不一致 → exit 2） | `dp_driven_metrics.py:327` `reflow_check` |
| `metrics export DB --anonymous --out PATH` | §9-6 脱敏聚合导出（唯一出口；无网络，人肉带出） | `dp_driven_metrics.py:544` `build_anonymous_export` |
| `metrics rollup EXPORT [EXPORT…] [--out PATH]` | §9.1 ④ owner 侧汇集：pooled 计数 + 三档 readiness，**从不写阈值**；坏输入 → `E_ROLLUP_INPUT` | `dp_driven_metrics.py:161` `build_rollup` |
| `closeout summary DB --out PATH` | §5.2 步 1 | `:568` `closeout_export_summary` |
| `closeout fork DB --to SUCCESSOR` | #352 步 2.5（可选）：把 open finding/ticket 搬进同目录后继库（唯一复制点），写 `<stem>.successor.json` receipt 并密封 successor；对已存在 successor 仅在 sealed+同血统时幂等覆盖（D3 恢复动作） | `closeout_fork` |
| `closeout check DB [--marker PATH] [--receipt PATH]` | §5.2 步 2 门 + #352 carry gate（open 项必须有 receipt 承接） | `:649` `closeout_verify_governed` · `closeout_verify_carry` |
| `closeout delete DB [--marker PATH] [--receipt PATH] --force` | §5.2 步 3：carry gate 通过后删 carrier + receipt，并把 successor 解封（D7） | `:669` `closeout_delete_carrier` |

`init` 额外支持 `--from SUCCESSOR`（#352）：打开 sealed 后继库、设 destination、校验 provenance（`carry_from` / 反向 `carry_id_map`）——**不复制、不解封**（D6：fork 是唯一复制点，全程只有两个库文件）。

## Exit codes

| Code | Meaning | Source |
|---|---|---|
| 0 | OK | `dp_driven_cli.py:main` |
| 1 | usage / argparse error | `main` maps argparse's native exit 2 → 1 (parse phase only) |
| 2 | `DpDrivenError` (business code on stderr) | `dp_driven_cli.py:main` maps `e.code` |
| 3 | carrier file not found | `FileNotFoundError` |
| 4 | single-writer lock timeout | `dp_driven_lock.py:LockTimeout` |

## Error codes (business)

Emitted on stderr as `<CODE>: <message>`. Codes originate from `dp_driven_model.py` (`DpDrivenError.code`) and `dp_driven_lock.py` (`LockTimeout`).

| Code | Trigger |
|---|---|
| `E_INVALID_NAME` / `E_INVALID_STATUS` / `E_INVALID_KIND` / `E_INVALID_EDGE_TYPE` | schema guard |
| `E_SELF_EDGE` | `blocks add` where from == to |
| `E_CYCLE` | blocks 图必须是 DAG：`blocks add` 闭合已有路径 / `validate` 存量环 / `settlement run` pool 内成环（#371①） |
| `E_NO_SUCH_TASK` / `E_NO_SUCH_PLAN` / `E_NO_SUCH_FINDING` / `E_NO_SUCH_TICKET` | ref resolution |
| `E_REF_MISSING` / `E_EDGE_ENDPOINT_MISSING` / `E_PLAN_NOT_1TO1` | `validate` |
| `E_CLAIM_HELD_BY_OTHER` | claim conflict / status-write gate (§4.4); NOT raised if the held claim is expired (§4.4 TTL) |
| `E_CLAIM_NOT_OWNER` | release / renew with wrong agent, no `--force` |
| `E_CLAIM_LEASE_INVALID` | `lease_seconds ≤ 0` on claim, or an invalid stored lease (§4.4 TTL) |
| `E_CLAIM_REF_MISSING` / `E_CLAIM_KIND` / `E_DUP_CLAIM` | claim row integrity (`validate`) |
| `E_POOL_EMPTY` | `settlement run` on empty pool (§4.5) |
| `E_FINDING_ALREADY_DISPOSED` | `finding dispose` 改写已处置的终态（冲突目标）被拒、保留首次结果；相同目标重试为幂等 no-op，不报此码（#371③，§3.5/§4.4 终态锁定） |
| `E_NOT_COMPLETE` | `closeout` before §5.1 satisfied |
| `E_CLOSEOUT_NOT_GOVERNED` | closeout without `.governed.json` marker (§5.2 步 2) |
| `E_CLOSEOUT_MARKER_MALFORMED` | marker present but invalid JSON / missing `governed_at` |
| `E_CLOSEOUT_CONFIRM_REQUIRED` | `closeout delete` without `--force` |
| `E_OPEN_ITEMS_UNCARRIED` | open 项存在但无有效 receipt / receipt 部分覆盖 / `carried_open` 含幽灵 id（#352 carry gate，check 与 delete 共用） |
| `E_OPEN_ITEMS_ADDED_AFTER_FORK` | delete 时旧库出现 fork 快照外的新 open id；恢复动作 = 确认 sealed 后重新 fork，不得手改 receipt |
| `E_CARRY_SEALED` | sealed 窗口内对后继库执行写命令（delete 成功前 successor 只读；只读命令不受限） |
| `E_CARRY_DIR_MISMATCH` | `closeout fork --to` 跨目录（D8：successor 强制与源库同目录，`md_path`/`ticket.ref` 原样保留） |
| `E_CARRY_SUCCEEDED_EXISTS` | `closeout fork` 目标已存在且不可覆盖（须 sealed 且同血统才幂等覆盖） |
| `E_CARRY_UNMET_DEP` | `closeout fork` 含「已放弃前驱 + open 被搬运依赖」的 blocks 边——丢弃会让依赖在后继库静默失阻塞，交接暂停、写任何状态前先拒（#371②，§5.2/#352） |
| `E_VIZ_ASSETS` | `viz --format html --assets inline` without a readable `--js-path` / env `DP_DRIVEN_MERMAID_JS` (§6 R7) |
| `E_METRICS_LOG` | unknown event type/kind, or a malformed line in the sidecar event log (§9) |
| `E_REFLOW_STALE` | `metrics reflow-check` found derived-view disagreement (§9-4 / §3.2) |
| `E_ROLLUP_INPUT` | `metrics rollup` got an input that is not a valid v1 anonymous export (§9.1 ④ closed schema) |
| `E_DB_MISSING` | carrier path does not exist |
| `E_LOCK_TIMEOUT` | single-writer acquire exceeded 10 s (§4.4) |

## Output contract

Read commands emit pretty-printed JSON on stdout (`ensure_ascii=false`, `indent=2`,
`default=str`). Write commands emit a small `{ "ok": true, ... }` confirmation object
including the new entity id when applicable. Deterministic ordering everywhere so a
byte-equal replay is a valid regression test.

## Event logging (§9, Phase-4c)

Five write commands also append one JSONL line each to the sidecar
`<db-stem>.events.jsonl` **inside the single-writer lock, after `m.save()`** — the CLI layer
is the only writer, so `dp_driven_model.py` stays a pure state machine:

`orchestrate --execute` · `settlement run` · `task status` (terminal only) · `ticket assign`
· `finding membership add|remove`.

An executed round whose steps include a `settle` writes **one additional** `settlement` line
(W5: §9-5's numerator must not depend on whether the settlement came from `settlement run` or
from the optimizer).

Dry runs write nothing: `suggest` and `orchestrate` without `--execute` leave the log
untouched, and so does a non-terminal `task status`. `metrics record` / `metrics annotate`
are the explicit input channels (§9-1 tokens are an external fact; §9-3 needs a Human
verdict).

The log is an observation channel, never a state source: no derivation reads it, asserted by
`test_dp_driven_metrics.py::test_events_inert_to_state`. Schema, metric arithmetic and the
double-entry audit live in `references/dp_driven-metrics.md`.

## Known remaining gaps (not defects, deferred per design)

- **§3.6 F3 optimizer + scorer** — landed (Phase-3a) as `dp_driven_optimize.suggest`
  (seed-and-grow greedy). No learned/adaptive weights; defaults are reference values for
  Human confirmation (§4.2); calibration awaits §9 real-run data.
- **§4.4 claim TTL / heartbeat** — landed (Phase-4a): heartbeat lease + derived `expired`,
  `renew`, `--no-lease`, `--now` epoch injection (§8 strategy now fixed as heartbeat).
- **§6 visualization** — landed (Phase-3c) as `viz` (stdlib Mermaid); **R7 interactive
  HTML card landed (Phase-4b)** as `viz --format html` (embeds the same Mermaid text + a
  node-IR JSON; `--assets cdn|inline --js-path`, `--now EPOCH` for claim expiry display).
  CLI reads (`task view` / `status` / `claims list`) remain the terminal equivalent.
  Still open: pan/zoom chrome (design does not require it).
- **§9 metrics** — measurement methods landed (Phase-4c): sidecar `events.jsonl` +
  `metrics record/annotate/report/reflow-check`; plus the §9.1 calibration rollup channel:
  `metrics export --anonymous` (consumer side) and `metrics rollup` (owner-side pooled
  aggregation + tier readiness, never writes thresholds). Still open: **ratified values** —
  `calibrated` stays false until the Human ratifies targets via `dp_driven-calibration.md`
  (see that page for tier conditions and the decision log).
- **Windows file lock** — supported: POSIX `fcntl.flock`, Windows `kernel32.LockFileEx`
  (exclusive, fail-immediate, poll-until-timeout) behind one `os.name` branch; the same
  `<carrier>.lock` file and the same `LockTimeout` → exit 4 semantics on both platforms.
