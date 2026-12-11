# dp_driven closeout (§5.2)

The two-stage teardown that turns a completed DP run into durable docs + a deleted carrier.
Design baseline: `zj-dp-driven-skill-design.md` §5.2, §5.3. Implementation:
`dp_driven_model.py:568` `closeout_export_summary`, `:649` `closeout_verify_governed`,
`:669` `closeout_delete_carrier`. CLI: `closeout summary / check / delete`.

## Why two stages (order is load-bearing)

The design forbids the naive "delete sqlite then govern" order, because governance reads the
process graph as evidence (cross-plan dependencies, finding multi-membership, materialization
links). It also forbids "delete without snapshot", because a plain collection of independent
md files loses the *relationships* that only lived in sqlite's `blocks` edges / membership rows.

So the fixed order is:

```
所有 task 到终态 (§5.1)
  → 步 1: 导出 process-summary.md（结构性关系快照，sqlite 仍可读）
  → 步 1.5（可选，#352）: 若有 open finding/ticket → closeout fork 搬进后继库
  → 步 2: Human 加载独立安装的 zj-docs-ontology，跑正式 pass 治理该目录那组 md（含快照）
          → 写 .governed.json marker（owner 见下）
  → 步 3: 删 sqlite（+ sidecar + 已消费的 receipt）
```

Between step 1 and step 3 the carrier is still present, so the ontology pass can cite the
process graph into the doc-map (§5.3: 依赖方向 `sqlite → 结构化 md → 长期文档`).

## Command sequence

```bash
# assume carrier at docs/plans/dp-driven/<topic>/dp_driven.sqlite, all tasks terminal
DP="python3 $SKILL_ROOT/scripts/dp_driven_cli.py"

$DP complete-check docs/plans/dp-driven/<topic>/dp_driven.sqlite
#  → {"is_complete": true, ...}  ; false → E_NOT_COMPLETE on the next steps

# 步 1 — snapshot (sqlite still there)
$DP closeout summary docs/plans/dp-driven/<topic>/dp_driven.sqlite \
     --out docs/plans/dp-driven/<topic>/process-summary.md
# 步 1b — metrics snapshot (§9 numbers join the same corpus; Phase-4c decision 5: separate file)
$DP metrics report docs/plans/dp-driven/<topic>/dp_driven.sqlite \
     --out docs/plans/dp-driven/<topic>/metrics.md

# 步 2 — external: zj-docs-ontology is a separately installed skill. Load it and resolve
#         $ONTOLOGY_SKILL_ROOT = directory of its SKILL.md; the validator is
#         <ontology_skill_root>/scripts/docs_governance.py (relative to THAT skill's
#         install root, NOT to this target repo — never `find` it here).
python3 "$ONTOLOGY_SKILL_ROOT/scripts/docs_governance.py" . --proposal --topic <topic> --emit-checklist  # formal pass
python3 "$ONTOLOGY_SKILL_ROOT/scripts/docs_governance.py" . --validate --topic <topic>                  # checklist cross-check
python3 "$ONTOLOGY_SKILL_ROOT/scripts/docs_governance.py" . --validate                                  # read-only report, non-signoff
# Human writes the marker after the formal pass (see marker contract below).

# 步 3 — teardown (guarded)
$DP closeout check   docs/plans/dp-driven/<topic>/dp_driven.sqlite      # verifies marker + carry gate
$DP closeout delete  docs/plans/dp-driven/<topic>/dp_driven.sqlite --force
```

## Open-item carry (#352 — fork-on-closeout)

`is_complete()` only checks plan terminality: an open finding or open ticket does NOT stop the
closeout sequence, so before #352 the carrier could be legally deleted while live state was still
on it — open items then survived only as prose rows in the summary/delivery pages (no status,
no derivation, no code path reading them). The fix makes the carrier hand its open layer to a
**successor carrier** instead of copying it into prose:

```
closeout fork --to <successor>   （唯一复制点，D6）
  ├ 只搬 open finding/ticket（guardrail 除外 — 它走 promote 出口，D4）
  ├ 指针端点未搬运 → 置 NULL + receipt.dropped 留痕（绝不留悬空 id，validate() 会拒）
  ├ blocks 边 / membership 同规则重映射或丢弃
  ├ claim / .events.jsonl / marker / receipt / 视图文件一律不跨代
  └ successor meta 写 carry_from + 反向 carry_id_map + carry_sealed=true，receipt 落 <stem>.successor.json
closeout delete --force          （carry gate 通过后）
  ├ 删 carrier + sidecars + marker + receipt
  └ 同一成功路径里把 successor 解封（carry_sealed=false，D7）
下一 run: init --from <successor>  → 打开 + 设 destination + 校验 provenance，不复制不解封
```

### The carry gate (gating, NOT advisory)

`closeout_verify_carry` runs in **both** `closeout check` and `closeout delete` (one shared
implementation — a gate present in only one entry point is a fake-green trap): open items exist
but no receipt / partial coverage / a ghost id in `carried_open` → `E_OPEN_ITEMS_UNCARRIED`;
a snapshot-outsider open id at delete time → `E_OPEN_ITEMS_ADDED_AFTER_FORK`. The comparison
baseline is the **fork-time snapshot** (`source_open_at_fork`), so items disposed after the fork
are fine (subset ⇒ pass) — only *new* open ids fail.

### The sealed window (D7)

Between fork and a successful delete the successor is read-only: every mutating CLI command
against it exits `E_CARRY_SEALED` (one centralized guard in `main`, keyed on handler name —
per-command scattered checks are the known failure mode). Read-only commands work. `init --from`
does not unseal. The ONLY recovery for `E_OPEN_ITEMS_ADDED_AFTER_FORK` is a **re-fork**: allowed
exactly while the successor is still sealed AND descends from the same source (idempotent
overwrite of receipt + successor); after delete succeeds the old db is gone, so re-fork is
naturally impossible. Never hand-edit a receipt.

### Observability (advisory, non-gating — §3.6)

`complete-check` output carries a derived `open_items` field (`total` + `findings` / `tickets` /
`guardrails` id lists). `is_complete()` semantics are untouched (§5.1); the advisory deliberately
INCLUDES guardrails even though the carry gate excludes them — observability and gating are
different consumers, and a guardrail is live state whose exit is promote-to-decision-record.

### Version skew

Existing carriers without a receipt are fully compatible: the gate only engages when open items
exist. Runs closed before #352 are not retroactively repaired — their open items live only in the
governed md, accepted as known legacy.

## The governed marker (step-2 handoff, mechanical gate)

`closeout_verify_governed` requires a marker file — default path `<db-without-ext>.governed.json`
(override with `--marker`). This is how "the ontology pass finished" becomes a *failing* condition
in code instead of a prose hope (§5.2's order must be enforceable, not advisory).

```json
{
  "governed_at": "<ts>",
  "corpus": ["<path/to/md>", "..."],
  "audit_ref": "<optional ontology-report ref/hash>"
}
```

- Missing file → `E_CLOSEOUT_NOT_GOVERNED`.
- Invalid JSON / missing `governed_at` → `E_CLOSEOUT_MARKER_MALFORMED`.
- Not all tasks terminal → `E_NOT_COMPLETE` (checked first, independent of the marker).
- `audit_ref` is **optional and never gated**: its absence adds no error code and does not change
  exit codes. It is an *after-the-fact* provenance handle (§5.2 #348 ②) so a later reviewer does not
  have to trust the marker's mere existence — they can trace it back to the ontology report that
  produced it. The value is opaque to this skill (a report path, URL, or content hash — whatever the
  producing ontology pass chose to record); dp-driven only echoes it as an advisory signal and never
  re-derives or verifies it (that would couple the two skills' hashing, breaking §5.4 closure).

> **Owner (canonical)**: marker 由 Human 在执行 zj-docs-ontology 正式 pass 后写入；dp-driven 只消费；ontology 只以它作 UNGOVERNED_CORPUS 前置门，不产出。
>
> This skill only *requires its presence* before deleting. That keeps §5.3's authority direction intact:
> dp-driven never writes durable docs; ontology owns them. It also keeps runtime closure (AGENTS.md):
> the skill reads only a file in its own Human-specified carrier directory, not `docs/`.

## Corpus cross-check (advisory, non-gating)

`closeout_audit_corpus(marker_payload)` cross-checks the marker's self-declared `corpus` against
the `.md` files **actually present in the carrier directory** and returns a signal dict:
`{consistent, missing_on_disk, undeclared_md, corpus_absent?}`. Comparison is **basename**-based so
relative/absolute path forms match. It is surfaced by `closeout check` (field `corpus_check`) and as
a stderr `WARN:` by both `check` and `delete`.

- **It NEVER raises and NEVER blocks.** A mismatch does NOT add an error code and does NOT change
  exit codes — `closeout delete --force` still deletes (locked by
  `test_dp_driven_closeout.py::GovernedCorpusAudit`, incl. the non-raising cases). The gate stays
  exactly `is_complete + marker presence + governed_at`; this is purely an extra signal.
- **Boundary preserved**: dp-driven reads only its own carrier dir (§5.4), so this is a *local*
  consistency check — NOT the ontology-owned `UNGOVERNED_CORPUS` signal (which needs the target
  docs map and therefore lives in zj-docs-ontology, not here).

## Provenance handle (advisory, non-gating)

`closeout_audit_provenance(marker_payload)` reads only the marker's optional `audit_ref` and returns
`{declared, audit_ref, handle_present}` — it touches no file and never raises (locked by
`test_dp_driven_closeout.py::GovernedProvenanceAudit`). Surfaced by `closeout check` (field
`provenance`; stderr `NOTE:` when absent). **Non-gating**: `closeout delete --force` still deletes
without it. This is the mechanical answer to #348 ② — the existence gate stays
`is_complete + marker + governed_at`; `audit_ref` is a post-hoc audit handle, not a precondition.
`UNGOVERNED_CORPUS` (map coverage) and this handle (marker provenance) are distinct — the former is
owned by ontology, the latter is dp-driven reading only its own marker.

## Corpus terminal states (contract)

The md corpus handed off at step 2 has exactly three legitimate endings (#348 ①). Each maps to the
mechanical signal that confirms it was taken; none is a dp-driven gate (dp-driven never reads
`docs/`, §5.4), so enforcement lives on the ontology side + the local cross-check above:

1. **Promote to durable** — the page's content is meant to outlive the run. **Contract**: it MUST be
   registered in the consuming repo's docs map *before* it is kept. If a promoted page is left
   unresolvable from the map, ontology's `UNGOVERNED_CORPUS` fires per page; if it is kept but never
   written into the marker's `corpus`, dp-driven's local `undeclared_md` fires. This is the terminal
   state the guardrail-findings snapshot section (§ `closeout_export_summary` item 6) feeds.
2. **Extract value then delete** — value is folded into some durable page / ADR, then the corpus md
   is removed. The file is gone from the carrier dir, so both signals stay silent — correctly, since
   nothing is left unaccounted for.
3. **Delete outright** — pure process residue, removed with no carry-over. Also silent: the dir holds
   no unregistered md.

**The gap this closes**: a page that *looks* like state ① (md still on disk after closeout) but was
never registered in the map is "stranded" — claimed durable yet unclaimed by the map. That is exactly
`UNGOVERNED_CORPUS`'s condition (governed dir + md resolvable from no map link). So the three-state
contract is *how* the signal is read: the remedy for a firing signal is to complete ① (register),
reclassify to ②/③ (then delete), never to leave the page stranded or delete on the signal alone.

## What `closeout_delete` removes

Only the process artifacts, in the same directory as the carrier:

- `dp_driven.sqlite`, `dp_driven.sqlite-wal`, `dp_driven.sqlite-shm` (§5.4 ADR-0010:
  sqlite WAL sidecars are process residue)
- `dp_driven.sqlite.lock` (the `dp_driven_lock.py` sidecar)
- `dp_driven.events.jsonl` (the §9 observation log — CLI-layer removal in
  `cmd_closeout_delete`, reported as `sidecars_removed`; locked by
  `test_dp_driven_metrics.py::MetricsCloseout.test_closeout_delete_removes_event_log`)
- `<stem>.governed.json` (the step-2 marker). Also CLI-layer removal, same `sidecars_removed`
  list: once the carrier is gone the authority has moved into the governed `.md` corpus, so the
  marker is process residue by §1「执行完即删」rather than durable evidence. A **custom** `--marker`
  path is the one honored. Removal is reached only *after* the sequence gate passes, so a failed
  gate keeps the marker (locked by
  `test_dp_driven_wiring.py::CloseoutMarker`).

It **never** touches the `.md` corpus — those are the durable output (§5.3). Enforced by
`test_dp_driven_closeout.py:CloseoutDelete.test_md_corpus_survives_delete` and by the
metrics case above (the exported `metrics.md` must survive). If the sequence gate fails
(e.g. missing marker) **nothing** is deleted — including the event log
(`test_closeout_delete_blocked_without_marker`).

## What `closeout_export_summary` writes

A deterministic markdown snapshot (byte-identical on replay — `test_..._byte_equal`) containing
six sections, each a table:

1. **Tasks** — id / name / derived `task_view` status / completed_at (so the terminal projection
   survives the carrier's deletion).
2. **Cross-plan blocks (§3.6 F2 商图边)** — every `blocks` edge with the owning plan of each
   endpoint; this is exactly the structure that only lived in sqlite and would otherwise be lost.
3. **Finding multi-membership (§3.4)** — finding → its plan list, so a governance reader sees
   which findings were overlapping subproblems.
4. **Ticket materialization (§7 Q1 + §2 ref/parent)** — ticket → `ref` / `derived_from_finding` /
   `parent_id` / owning plan / status.
5. **Finding derivation (§3.5 形态②③)** — source finding → derived finding / derived task.
6. **Guardrail findings (§3.5 双型)** — `kind=guardrail` findings with their status + `md_path`,
   flagged **promote to durable decision record** (ADR / architecture page). A guardrail is content
   that outlives the run by definition, so the snapshot hands it to the governance pass rather than
   letting it vanish with the carrier (§5.3 "只有 md durable"); the governance reader treats these
   rows as promotion candidates, not process residue.

The §9 numbers are **not** inside this snapshot: `metrics report --out metrics.md` emits them
as a sibling file (Phase-4c decision 5), so the summary's §10 anchors stay put and each report
regenerates independently.

## Postconditions (acceptance)

After `closeout delete --force`:

- carrier, both sqlite sidecars, the lock sidecar and the event log are gone;
- the consumed marker and the `<stem>.successor.json` receipt are gone too (#352: the receipt
  points at a deleted db — keeping it would leave dangling provenance and process residue in the
  old directory, violating ADR 0010; the successor's `meta.carry_from` / `carry_id_map` carry the
  provenance instead);
- `process-summary.md`, `metrics.md` and the governed md corpus remain;
- a follow-up `open(db)` raises `FileNotFoundError` (the run is closed);
- if a successor exists, it is unsealed and writable (D7), ready for `init --from`.

This is the "过程即燃料" payoff (§1 差异化判据 2): the DP table is consumed and discarded; only
its referenced markdown persists.
