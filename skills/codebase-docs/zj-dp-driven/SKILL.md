---
name: zj-dp-driven
description: >-
  Drive a complex task as one dynamic-programming run over a partially observable,
  two-layer state graph: plan = expand states, discover = turn findings into new
  states, execute = push tickets to a terminal state, all inside a single orchestration
  loop. Process state lives in a SQLite carrier that is deleted at closeout; only the
  scoped markdown it points at is durable and handed to zj-docs-ontology. Use when the
  user asks for 动态规划驱动 / dp-driven / 状态图编排 / 任务展开回灌 / finding memoization,
  or wants a large task solved incrementally where已做的事不被重复编排.
source: zagentic

---

# zj-dp-driven — 动态规划驱动开发

> **Design baseline**: source repo `docs/designs/zj-dp-driven-skill-design.md`
> (authority-id `design.dp-driven-skill`; not shipped with the install). This `SKILL.md`
> and `references/` are the runtime-self-contained view; the design page is reviewer context only.

## Status

Implemented: **carrier schema** (`scripts/dp_driven_carrier.py`), **five-entity model +
derived-state core** (`scripts/dp_driven_model.py`), **orchestration CLI** (`scripts/dp_driven_cli.py`),
**single-writer lock** (`scripts/dp_driven_lock.py`), **two-layer claim (§4.4) + settlement round
(§4.5) + two-stage closeout (§5.2)**, **greedy cohesion optimizer + scorer (§3.6 F3 / §4.2)**
(`scripts/dp_driven_optimize.py`), **§3.5 form-②③ derivation columns** (`finding/task.derived_from_finding`),
**§6 Mermaid visualization** (`scripts/dp_driven_viz.py`, read-only) + **§6 R7 interactive HTML card**
(`scripts/dp_driven_viz_html.py`), **§4.4 claim TTL / heartbeat lease**
(`claim/renew`, derived `expired`) — with the lease clock injected on **every** CLI path that
consults it (`claim/renew/claims list`, both `status` writers, `orchestrate --execute`, `viz`),
**§9 metrics collection** (`scripts/dp_driven_metrics.py`:
sidecar event log + `report` / `reflow-check` double-entry audit) and the **§9.1 calibration
rollup channel** (`metrics export --anonymous` → standing intake → `metrics rollup`: pooled
counts, distinct-fingerprint sample sizes, per-tier readiness — never writes thresholds).
**#352 open-item carry**: `closeout fork --to` copies the OPEN layer-2 state into a same-directory
sealed successor (the only copy point; `init --from` opens it without copying), a shared
`closeout_verify_carry` gate in both `closeout check` and `delete` refuses to delete with
uncarried open items (`E_OPEN_ITEMS_UNCARRIED` / `E_OPEN_ITEMS_ADDED_AFTER_FORK`, baseline =
fork-time snapshot), a centralized seal guard makes every mutating command fail with
`E_CARRY_SEALED` until the delete succeeds, and `complete-check` surfaces a non-gating derived
`open_items` advisory. The suite in `tests/` locks every invariant.

Deferred: **ratified values only** — the calibration *mechanism* is landed end-to-end
(design §9.1, #341). What stays open is the Human act: ratifying Target values into
`references/dp_driven-calibration.md` (evidence page, ships with the install: tier
conditions, pooled statistics, decision log) **and** the `CALIBRATION_KEY` /
`CALIBRATION_RATIFIED` build-time copy in `dp_driven_metrics.py` — the two move in the same
PR, locked together by `ratified_drift`. Until then every metric stays `calibrated: false`
and the tier conditions are unmet (sample = distinct fingerprints; a missing token datum is
an allowed state, never a zero). `calibrated: true` means "a Human ratified this", never
"the field data met the tier". The claim-lease default (300s) is **outside** §9 calibration by
design — an engineering parameter, not a ratifiable target: tune per-destination via
`--lease-seconds`; the repo default is revisited only if intake exports show a systematic
claim/release/reassign churn pattern (decision log in `dp_driven-calibration.md`; design §8).

## The model in one breath (§1–§2)

Five entities. A **task** is a layer-1 state node (粗粒度); each task has a 1:1 **task-plan**
that owns a region of the single global **layer-2 `ticket/finding` state graph**. A **finding**
is an atomic observation (memoized, may belong to many plans); a **ticket** is an atomic action
(single-owner; global-unique, its completion radiates over `blocks` edges). Process state is the
SQLite carrier; its referenced `.md` files are the durable corpus.

## Non-downgradable invariants (§3 — the 一致性根)

These are enforced by code and by failing tests; do not weaken them to make a caller happy:

1. **Single source of status (§3.1).** ticket / finding store their own status; task_plan stores
   the task↔plan lifecycle; **task status is always derived, never stored.**
2. **`被阻塞` is always derived, never a stored column (§3.2).** Only `blocks` edges block
   (parent-child does not). When nothing blocks a node, `blocked` / `blocked_reason` are **absent**,
   not `False` — a stored `false` would be a driftable copy. Writing `被阻塞` into any status
   raises `E_INVALID_STATUS`.
3. **Off-graph blockers stay orthogonal (§3.2.1).** Use a node or an `external_hold` field;
   `shown_blocked = derived_blocked ∨ (external_hold ≠ null ∧ status = 未完成)`. Never fold an
   external wait into `status`; a residual hold on a terminal node is historical, never projected as blocked.
4. **Ownership (§3.4).** ticket is single-owner (`task_id` column; `NULL` = in pool); finding is
   multi-owner (`finding_membership` table). A "shared ticket" is really a shared **finding**.
5. **Finding memo (§3.5).** `已完成` = 已处置: `dispose_finding` marks the node AND removes it
    from every plan it belongs to, so it is never re-processed. Disposition may materialize downstream
    tickets (form-① `ticket.derived_from_finding`), new findings (form-② `finding.derived_from_finding`),
    or new tasks (form-③ `task.derived_from_finding`) — all single-parent provenance columns (§7 Q1).
    **Two kinds (§3.5 双型):** the memo rule above is the lifecycle of an *observation* finding
    (`kind=observation`, default). A *guardrail* finding (`kind=guardrail`) is a standing boundary
    fact with the opposite lifecycle — never in `pool` (so settlement never absorbs it), retired only
    by an explicit `dispose_finding(..., force=True)` (`E_GUARDRAIL_NOT_DISPOSABLE` otherwise), never
    a `blocks` prereq (`validate` → `E_GUARDRAIL_NOT_PREREQ`), badged in §6, and promoted to a durable
    decision record at closeout (§5.3).
6. **Two-layer quotient (§3.6 F2).** Outer task/plan `blocked` is the projection of inner
   cross-region `blocks` edges — the inner layer is the sole truth; nothing stores outer `blocked`.
7. **Two-layer claim + lease (§4.4).** plan-claim guards re-optimization (`set_plan_status`); ticket-claim
   guards duplicate execution (`set_ticket_status`). `dispose_finding`, `assign_ticket` (hot-plug),
   and `add_blocks` are **lock-free** by design. Single-writer atomicity = `dp_driven_lock.acquire`
   around every CLI write. **TTL is heartbeat/lease**: `claim` stores `last_seen_at`(epoch) +
   `lease_seconds`; `expired` is **derived at read** (`_is_expired`), never a stored field (§3.1/§3.2
   anti-drift); **lease/expiry evaluation never reads the wall clock** — callers inject `epoch`.
   (Scope note: the model does call `_now()` to write `created_at`/`completed_at`/`claimed_at`
   *text*, but no decision ever derives from it.) The CLI owns the clock and wires it into every
   lease-aware path: `claim`, `renew`, `claims list`, both `status` writers, `orchestrate
   --execute` and `viz` — so an expired claim is inert on the real write path, not only in the
    library. `renew` is the heartbeat; `--no-lease` pins a claim (never expires). **Container claim**
    (#347①, opt-in `--covers`): a live `ticket` claim flagged `covers` reserves its `parent_id`
    descendants for the holder, so a fan-out owner avoids per-fragment claim/renew — `container_owner(ticket_id, epoch)`
    derives coverage **at read time** (no stored coverage field, same §3.1/§3.2 anti-drift as `expired`);
    a child with its own live claim is never preempted, and an expired container releases coverage. This
    couples ticket→ticket **inside** the ticket layer only (a plan claim's `covers` is a no-op), so §4.4
    两层 claim 独立 holds. `release` reports an explicit `reason ∈ {released, no_claim, not_owner}`
    (#347②, read-only `claim_release_reason`) while its `bool` return + `E_CLAIM_NOT_OWNER` stay unchanged.
8. **Settlement round (§4.5).** A special plan absorbs the whole pool, `SETTLEMENT_AGENT` sentinel
   bypasses its plan-claim gate so any agent may claim tickets inside it. One implementation only:
   `settlement_run` — the `settlement run` command and the optimizer's `settle` step are two entry
   points into it, so `Step.items` is a preview and the live pool decides (§4.5 实现唯一性).
 9. **Two-stage closeout (§5.2).** Export snapshot → require `.governed.json` marker → delete sqlite
    + WAL/SHM/lock sidecars only, never the `.md` corpus. Order is code-enforced (`E_NOT_COMPLETE`,
    `E_CLOSEOUT_NOT_GOVERNED`, `E_CLOSEOUT_CONFIRM_REQUIRED`). The marker's `corpus` is cross-checked
    against the carrier-dir `.md` set as an **advisory, non-gating signal** (`closeout_audit_corpus`) —
    it never raises nor blocks delete, and is distinct from the ontology-owned `UNGOVERNED_CORPUS`.
    The corpus has three legitimate terminal states (durable-promote / extract-then-delete /
    delete-outright), a contract detail in `references/dp_driven-closeout.md`; the marker's optional
    `audit_ref` is surfaced as a non-gating provenance handle (`closeout_audit_provenance`) so a
    later reviewer has a trail beyond mere marker existence (#348). **Open-item carry (#352):**
    open findings/tickets never vanish with the carrier — `closeout fork` hands them to a sealed
    same-directory successor (guardrails excluded, they exit via promote), the shared
    `closeout_verify_carry` gate runs in BOTH `check` and `delete` (baseline = fork-time snapshot;
    uncarried open items ⇒ `E_OPEN_ITEMS_UNCARRIED`, snapshot-outsider ⇒ `E_OPEN_ITEMS_ADDED_AFTER_FORK`,
    sole recovery = re-fork, never hand-editing a receipt), the successor is read-only
    (`E_CARRY_SEALED` via one centralized guard) until delete succeeds and unseals it, and
    `complete-check` carries a non-gating `open_items` advisory (guardrails counted there —
    observability and gating are different consumers).
 10. **Suggestion / view ≠ state (§3.6 F3 / §4.2 / §6).** The optimizer's `suggest()` and the §6
     renderer are pure reads over the graph — greedy cohesion seed-and-grow (never exhaustive) and
     deterministic Mermaid text; both **never mutate or persist** the model. A plan-subset or a view is
     recomputed each call; storing it would be a second source of truth (§3.1). The R7 HTML/IR snapshot
     likewise never writes back — freshness = re-run `viz`. Locked by
      `test_dp_driven_optimize.py::test_suggest_is_pure_readonly`, `test_dp_driven_viz.py::
      test_render_is_pure_readonly`, and `test_dp_driven_viz_html.py::test_render_html_is_pure_readonly`.
 11. **Observation log ≠ state (§3.1 / §9).** The §9 metrics channel is an append-only sidecar
     (`<db-stem>.events.jsonl`) written by the **CLI layer only** — the model stays a pure state
     machine. No derivation (`node_view` / `task_view` / `pool` / `is_complete` / `render` /
     `suggest`) may read it: an observation history must never become a second source of truth,
     and its absence must never change the graph. Locked by `test_dp_driven_metrics.py::
     test_events_inert_to_state`; dry runs log nothing (`test_dry_run_writes_no_event`).


## Quick start (CLI)

```bash
# $SKILL_ROOT = absolute path to this SKILL.md's directory (resolved by the loading agent).
# Carrier + scoped md land in a Human-specified dir, default docs/burn/dp-driven/<topic>/
# (ADR 0018 burn zone). NEVER default to ~ / repo root / cwd (§5.4).
DP="python3 $SKILL_ROOT/scripts/dp_driven_cli.py"
DB=docs/burn/dp-driven/login/dp_driven.sqlite

$DP init  "$DB" --destination "上线登录 v2"
$DP task  add "$DB" --name "后端登录流水线" --context-md docs/burn/dp-driven/login/context.md
$DP ticket add "$DB" --task 0 --ref gh#10
$DP ticket add "$DB" --task 0
$DP blocks add "$DB" --from ticket:0 --to ticket:1     # b 被阻塞 until a 已完成
$DP status "$DB" ticket:1                              # derived_blocked: true

$DP claim   "$DB" plan 0 --agent alice                 # §4.4 (grants a 300s lease by default)
$DP renew   "$DB" plan 0 --agent alice                 # §4.4 TTL heartbeat (extends last_seen_at)
$DP ticket  status "$DB" 0 --set 已完成 --agent alice   # gate reads the lease clock
$DP ticket  status "$DB" 0 --set 已完成 --agent bob --now 1700000000   # expired lease ⇒ bob may write
$DP status  "$DB" ticket:1                             # blocked gone, nothing stored changed
$DP complete-check "$DB"

$DP suggest     "$DB"                       # §4.2 read-only: propose cohesive subset / hotplug / settle
$DP orchestrate "$DB" --agent alice         # same preview
$DP orchestrate "$DB" --agent alice --execute   # apply it; the new plan's claim carries a real lease (§4.4)

$DP viz "$DB"                                # §6 read-only Mermaid to stdout
$DP viz "$DB" --out docs/burn/dp-driven/login/dp_driven.mmd   # process-zone .mmd (not durable, not git)
$DP viz "$DB" --format html --out docs/burn/dp-driven/login/dp_driven.html   # §6 R7 click→card viewer

$DP metrics record "$DB" --type token --value 1234 --agent alice   # §9-1 external fact input
$DP metrics annotate "$DB" plan 1 --verdict kept                    # §9-3 Human verdict on an optimizer plan
$DP metrics report "$DB"                       # §9 read-only: 5 metrics, calibrated:false until ratified
$DP metrics reflow-check "$DB"                 # §9-4 double-entry audit; violations → exit 2
$DP metrics export "$DB" --anonymous           # §9-6 leak-safe aggregate to ship to the owner
$DP metrics rollup export1.json export2.json   # §9.1 ④ owner-side: pooled counts + tier readiness
```

`orchestrate --execute` / `settlement run` / `task status`(terminal) / `ticket status`(terminal) /
`claim` / `release` / `ticket assign` / `finding membership add|remove` append one line each to
`$DB.events.jsonl` (process zone, §9); previews log nothing. See [metrics reference](references/dp_driven-metrics.md).

`ticket:1` shows `derived_blocked: true` until `ticket:0` reaches `已完成`; then the next read
clears it with no stored field touched (see [data model](references/dp_driven-data-model.md)).

### Closeout (§5.2)

> **Owner (canonical)**: marker 由 Human 在执行 zj-docs-ontology 正式 pass 后写入；dp-driven 只消费；ontology 只以它作 UNGOVERNED_CORPUS 前置门，不产出。
> The marker is written by the Human after the zj-docs-ontology formal pass; dp-driven only consumes it; ontology only reads it as the UNGOVERNED_CORPUS precondition and never produces it.

```bash
$DP closeout summary "$DB" --out docs/burn/dp-driven/login/process-summary.md  # 步 1
$DP metrics report    "$DB" --out docs/burn/dp-driven/login/metrics.md         # 步 1b (§9 numbers into the corpus)
# 步 1.5 (#352, optional): open finding/ticket still on the carrier → hand them to a successor
$DP closeout fork "$DB" --to docs/burn/dp-driven/login/next.sqlite             # 唯一复制点; receipt + sealed successor
# 步 2: zj-docs-ontology 是独立安装的 skill — 加载它时解析其 SKILL.md 所在目录为
# $ONTOLOGY_SKILL_ROOT；校验脚本是 <ontology_skill_root>/scripts/docs_governance.py，
# 相对该 skill 安装根，不在被治理目标仓里。禁止在目标仓 find 该脚本。
# 正式 pass（Human 确认后）→ 写 proposal.json + checklist.json；Human 随后写 marker：
python3 "$ONTOLOGY_SKILL_ROOT/scripts/docs_governance.py" <target_repo> --proposal --topic <topic> --emit-checklist
python3 "$ONTOLOGY_SKILL_ROOT/scripts/docs_governance.py" <target_repo> --validate --topic <topic>   # 交叉核对 checklist（非签核）
python3 "$ONTOLOGY_SKILL_ROOT/scripts/docs_governance.py" <target_repo> --validate                   # 只读报告；EXEC_CHECKLIST_NOT_DECLARED, exit 0, 非签核
# 三步都不产出 marker；marker 由 Human 在正式 pass 后手写（见 closeout contract）。
$DP closeout check  "$DB"                                                       # marker + carry gate
$DP closeout delete "$DB" --force                                               # 步 3 (also removes the event log, the consumed marker and the receipt; unseals the successor)
# 下一 run 接续 open 项（不复制、不解封）:
$DP init "$NEXT" --destination "接续" --from docs/burn/dp-driven/login/next.sqlite
```

See [closeout contract](references/dp_driven-closeout.md) for the marker schema and ordering gates.
Full command + exit-code table in [CLI reference](references/dp_driven-cli.md).
**Don't know which command sequence your scenario needs?** Read the
[workflows panorama](references/dp_driven-workflows.md) first — scenario → command order →
invariant self-check; it points to the CLI reference for exact syntax instead of restating it.

### Single-operator run (独席 · `--solo`)

§4.4's claim/lease is concurrency control for **multi-agent** preemption; in a single-agent +
Human-direct session it is pure ceremony. `--solo` is **parameter sugar only** — it translates to
existing defaults before any model call (no carrier state, no change to §4.4's two-layer
independence):

```bash
$DP claim   "$DB" plan 0 --agent alice --solo     # pin the lease (§8 --no-lease) → never needs renew
$DP ticket  status "$DB" 0 --set 已完成 --solo     # Human-direct write (agent=None) → bypasses the claim gate
```
- `--solo` on `claim`: pins the lease (so no `renew` ever needed); `--agent` still required (keeps ownership provenance).
- `--solo` on `task/ticket status`: forces `agent=None`, i.e. the existing §3.5 Human-direct bypass — no claim per ticket.
- **Guards**: `--solo` + `--agent`, or `--solo` + a non-default `--lease-seconds`, are contradictory → usage error (exit 1).
- Leanest of all: just don't claim tickets and write status without `--agent`. `--solo` only bundles that intent into one switch.

> Distinct from **单写者 / single-writer lock** (`dp_driven_lock.acquire`, the §4.4 atomicity guarantee) —
> this is a *usage mode*, not that lock. See `tests/test_dp_driven_cli.py::SoloMode` for the executable spec.

### Library API (optional deep use)

The CLI wraps the same `DpDriven` methods (`add_task` / `add_ticket` / `dispose_finding` /
`claim` / `settlement_run` / `closeout_*` / ...); drive them directly for bulk or programmatic
work. Every mutating call still assumes single-writer — hold `dp_driven_lock.acquire(db)` around
a load→mutate→save cycle. See `tests/test_dp_driven_model.py` for each invariant's executable spec.

## Placement & closure discipline

- **§5.3**: the `.sqlite` carrier is process fuel — no long-lived doc may reference it; it is
  deleted at closeout, together with its process-zone siblings (`.lock`, `.events.jsonl`, and the
  regenerable `.mmd` / `.html` views). Only the same-directory `.md` corpus is durable (handled by
  zj-docs-ontology). §3.5 guardrail findings are standing durable content, so `closeout summary`
  lists them as **promote-to-decision-record** candidates rather than letting them vanish with the carrier.
- **§5.4**: the carrier directory is Human-specified; the skill writes only inside it, at current
  user privilege — no network, no credentials, never outside the directory. Target-repo behaviour
  (ADR 0018 D-018-8): the default directory under `docs/burn/dp-driven/<topic>/` is created
  automatically when missing (its closeout disposition is what removes it); if the target repo
  has no `docs/` tree at
  all, fall back to `tmp/skills-outputs/` and say so in the output (ADR 0018 D-018-8).
- **Runtime closure**: this skill reads no file outside its own directory; `scripts/` touches only
  the carrier path it is given.
- **Investigation scope (agent-side, §5.4 companion)**: the *task scope* is the directory the
  Human specifies (default: the current repo). The **agent's own exploratory reads**
  (find / grep / read) are bound by it too — not just `scripts/`.
  - **Empty-in-scope is an answer, not a trigger.** If the expected artifact is not found within
    the scope, report "not found in scope" and stop — never auto-widen to parent or sibling
    directories.
  - **Widening is an explicit, Human-owned act.** Investigating another repo/directory requires
    an explicit grant (additional directory) or an explicit user trigger phrase — never inferred
    from an empty result.
  - **Read radius ⊇ write radius.** Being granted to *look* elsewhere never grants *mutating*
    another project (dispose / release / closeout / edit) — each mutation outside the scope is a
    separate, explicit authorization.
- **Scope line (output protocol)**: every answer to a dp-driven task opens with a single scope
  declaration line — `Scope: <dir> | grants: none` — where `<dir>` is the Human-specified task
  scope and `grants` lists any explicitly authorized extra directories (keep `none` otherwise).
  Widening requires editing this line *before* investigating outside the scope; the line doubles
  as the audit trace that the answer never drew on material beyond its declared radius.
