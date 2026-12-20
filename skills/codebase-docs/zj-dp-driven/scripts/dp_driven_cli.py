#!/usr/bin/env python3
"""zj-dp-driven CLI — orchestration command surface (§4).

Design baseline: docs/designs/zj-dp-driven-skill-design.md §4 (orchestration loop),
§4.4 (two-layer claim), §4.5 (settlement round), §5.2 (two-stage closeout).

Every mutating subcommand runs inside `dp_driven_lock.acquire(db)` (§4.4 single-writer).
Errors surface as `E_*` codes on stderr; the exit code table lives in
references/dp_driven-cli.md. Read commands (pool/status/validate/…) print JSON to stdout.

Path discipline (SKILL.md): `$SKILL_ROOT/scripts/dp_driven_cli.py` — never assume cwd.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

import dp_driven_lock
import dp_driven_metrics
import dp_driven_optimize
from dp_driven_model import (
    CLAIM_PLAN, CLAIM_TICKET, DEFAULT_CLAIM_LEASE_SECONDS, DpDriven, DpDrivenError,
    KIND_FINDING, KIND_TICKET, SETTLEMENT_AGENT, TERMINAL_STATUSES, is_carry_sealed,
)


# ── helpers ──────────────────────────────────────────────

def _parse_ref(ref: str) -> tuple[str, int]:
    if ":" not in ref:
        raise SystemExit(f"E_USAGE: 期望 kind:id，收到 {ref!r}")
    kind, raw = ref.split(":", 1)
    if kind not in (KIND_TICKET, KIND_FINDING):
        raise SystemExit(f"E_USAGE: kind ∈ {KIND_TICKET}|{KIND_FINDING}，收到 {kind!r}")
    return kind, int(raw)


def _open_model(db: str) -> DpDriven:
    return DpDriven.open(db)


# #352 D7: a forked successor is SEALED until the old run's closeout delete succeeds.
# Centralized — every mutating handler goes through `_require_unsealed` so no command
# can be forgotten (散写判断 is the known failure mode for this class of gate).
_MUTATING_COMMANDS = frozenset({
    "cmd_task_add", "cmd_task_status", "cmd_task_summary",
    "cmd_finding_add", "cmd_finding_dispose", "cmd_finding_membership_add",
    "cmd_finding_membership_remove",
    "cmd_ticket_add", "cmd_ticket_assign", "cmd_ticket_status",
    "cmd_blocks_add", "cmd_edge_remove", "cmd_external_hold",
    "cmd_claim", "cmd_release", "cmd_renew", "cmd_settlement_run",
})


def _is_sealed(meta: dict) -> bool:
    """Single sealed-state predicate lives in the model (`is_carry_sealed`); the CLI
    only re-exports it so every consumer reads the same rule (no drift)."""
    return is_carry_sealed(meta)


def _require_unsealed(db: str) -> None:
    """Fail any write against a carry-sealed successor with a stable business error."""
    if not os.path.exists(db):
        return
    m = DpDriven.open(db)
    if _is_sealed(m.data["meta"]):
        raise DpDrivenError("E_CARRY_SEALED",
                            "后继 carrier 在源库 closeout delete 成功前只读")


def self_dir_successor(source_db: str, receipt: dict) -> str:
    """The receipt stores a basename; the successor MUST be in the source's directory (D8)."""
    return os.path.join(os.path.dirname(os.path.abspath(source_db)),
                        receipt["successor"])


def _unseal(db: str) -> None:
    """#352: called after a successful closeout delete; flips the successor to writable."""
    if not os.path.exists(db):
        return
    with dp_driven_lock.acquire(db):
        m = DpDriven.open(db)
        if _is_sealed(m.data["meta"]):
            m.data["meta"]["carry_sealed"] = False
            m.save()


def _emit(obj) -> None:
    json.dump(obj, sys.stdout, ensure_ascii=False, indent=2, default=str)
    sys.stdout.write("\n")


def _apply_solo(args, *, pin_lease: bool = False, force_direct: bool = False) -> None:
    """A (#327 P2): `--solo` is PARAMETER SUGAR for a single-operator run — it only translates
    to existing defaults before any model call: pin the lease (== `--no-lease`, so no `renew`
    is ever needed) and/or write Human-direct (`agent=None`, bypassing the §4.4 claim gate).
    It adds NO carrier state, NO new DpDriven method, and does NOT touch §4.4's two-layer
    independence — so the #330 enum contract lock stays valid unchanged. Contradictory combos
    are rejected as usage errors (exit 1)."""
    if not getattr(args, "solo", False):
        return
    if force_direct:
        if getattr(args, "agent", None) is not None:
            raise SystemExit("E_USAGE_SOLO_AGENT: --solo 表示 Human direct 免门，不可同时指定 --agent")
        args.agent = None
    if pin_lease:
        if getattr(args, "lease_seconds", DEFAULT_CLAIM_LEASE_SECONDS) != DEFAULT_CLAIM_LEASE_SECONDS:
            raise SystemExit("E_USAGE_SOLO_LEASE: --solo 已钉死租约，勿再指定非默认 --lease-seconds")
        args.no_lease = True


# ── subcommand handlers ─────────────────────────────────

def cmd_init(args):
    # #352 D6: `init --from <successor>` opens the EXISTING successor, sets the new
    # destination and verifies carry provenance — it never copies a file and never unseals.
    if getattr(args, "from_db", None):
        with dp_driven_lock.acquire(args.db):
            model = DpDriven.open(args.db)
            cm = model.data["meta"].get("carry_from")
            if not cm:
                raise DpDrivenError("E_CARRY_PROVENANCE",
                                    "--from 目标不是 carry 出来的后继 carrier")
            model.data["meta"]["destination"] = args.destination
            model.save()
        _emit({"ok": True, "db": model.db_path, "destination": args.destination,
               "from": args.from_db, "carry_sealed": model.data["meta"].get("carry_sealed")})
        return
    with dp_driven_lock.acquire(args.db):
        model = DpDriven.init(args.db, destination=args.destination)
    _emit({"ok": True, "db": model.db_path, "destination": args.destination})


def cmd_task_add(args):
    with dp_driven_lock.acquire(args.db):
        m = _open_model(args.db)
        tid = m.add_task(name=args.name, context_md=args.context_md, memory_md=args.memory_md,
                         derived_from_finding=args.derived_from_finding)
        m.save()
    _emit({"task_id": tid})


def cmd_task_status(args):
    _apply_solo(args, force_direct=True)       # A: --solo → agent=None 免门
    with dp_driven_lock.acquire(args.db):
        m = _open_model(args.db)
        m.set_plan_status(args.task_id, args.set, summary=args.summary, agent=args.agent, epoch=_epoch(args))
        m.save()
        if args.set in TERMINAL_STATUSES:      # §9 metric-3 evidence: plan reached terminal
            dp_driven_metrics.append_event(args.db, "plan_terminal", kind="plan",
                                           ref_id=args.task_id, agent=args.agent,
                                           payload={"status": args.set})
    _emit({"ok": True, "task_id": args.task_id, "status": args.set})


def cmd_task_summary(args):
    with dp_driven_lock.acquire(args.db):
        m = _open_model(args.db)
        m.plan_summary(args.task_id, args.text)
        m.save()
    _emit({"ok": True, "task_id": args.task_id})


def cmd_task_view(args):
    m = _open_model(args.db)
    _emit(m.task_view(args.task_id))


def cmd_finding_add(args):
    with dp_driven_lock.acquire(args.db):
        m = _open_model(args.db)
        fid = m.add_finding(md_path=args.md_path, external_hold=args.external_hold,
                            derived_from_finding=args.derived_from_finding, kind=args.kind)
        m.save()
    _emit({"finding_id": fid, "kind": args.kind})


def cmd_finding_dispose(args):
    with dp_driven_lock.acquire(args.db):
        m = _open_model(args.db)
        m.dispose_finding(args.finding_id, to=args.to, force=args.force)   # §4.4 lock-free
        m.save()
    _emit({"ok": True, "finding_id": args.finding_id, "status": args.to})


def cmd_finding_membership_add(args):
    with dp_driven_lock.acquire(args.db):
        m = _open_model(args.db)
        m.add_finding_membership(args.finding_id, args.task_id)   # §4.4 lock-free
        m.save()
        dp_driven_metrics.append_event(args.db, "membership", kind="finding",
                                       ref_id=args.finding_id,
                                       payload={"op": "add", "task_id": args.task_id})
    _emit({"ok": True})


def cmd_finding_membership_remove(args):
    with dp_driven_lock.acquire(args.db):
        m = _open_model(args.db)
        m.remove_finding_membership(args.finding_id, args.task_id)
        m.save()
        dp_driven_metrics.append_event(args.db, "membership", kind="finding",
                                       ref_id=args.finding_id,
                                       payload={"op": "remove", "task_id": args.task_id})
    _emit({"ok": True})


def cmd_ticket_add(args):
    with dp_driven_lock.acquire(args.db):
        m = _open_model(args.db)
        kv = json.loads(args.kv) if args.kv else None
        tkid = m.add_ticket(
            ref=args.ref, kv=kv, md_path=args.md_path,
            derived_from_finding=args.derived_from_finding,
            parent_id=args.parent, task_id=args.task,
            external_hold=args.external_hold,
            idempotency_key=args.idempotency_key,
        )
        m.save()
    _emit({"ticket_id": tkid})


def cmd_ticket_assign(args):
    tid = None if args.task in (None, "NULL", "null") else int(args.task)
    with dp_driven_lock.acquire(args.db):
        m = _open_model(args.db)
        m.assign_ticket(args.ticket_id, tid)   # §4.3 hotplug / §4.4 lock-free
        m.save()
        dp_driven_metrics.append_event(args.db, "reassign", kind="ticket",
                                       ref_id=args.ticket_id, payload={"task_id": tid})
    _emit({"ok": True, "ticket_id": args.ticket_id, "task_id": tid})


def cmd_ticket_status(args):
    _apply_solo(args, force_direct=True)       # A: --solo → agent=None 免门
    with dp_driven_lock.acquire(args.db):
        m = _open_model(args.db)
        m.set_ticket_status(args.ticket_id, args.set, agent=args.agent, epoch=_epoch(args))
        m.save()
        if args.set in TERMINAL_STATUSES:      # §9 B-6: ticket 维度分母（镜像 plan_terminal）
            dp_driven_metrics.append_event(args.db, "ticket_terminal", kind="ticket",
                                           ref_id=args.ticket_id, agent=args.agent,
                                           payload={"status": args.set})
    _emit({"ok": True, "ticket_id": args.ticket_id, "status": args.set})


def cmd_blocks_add(args):
    fk, fi = _parse_ref(args.from_ref)
    tk, ti = _parse_ref(args.to_ref)
    with dp_driven_lock.acquire(args.db):
        m = _open_model(args.db)
        eid = m.add_blocks(fk, fi, tk, ti)
        m.save()
    _emit({"edge_id": eid})


def cmd_edge_remove(args):
    with dp_driven_lock.acquire(args.db):
        m = _open_model(args.db)
        m.remove_edge(args.edge_id)
        m.save()
    _emit({"ok": True})


def cmd_external_hold(args):
    kind, nid = _parse_ref(args.ref)
    with dp_driven_lock.acquire(args.db):
        m = _open_model(args.db)
        m.set_external_hold(kind, nid, reason=args.reason or None)
        m.save()
    _emit({"ok": True, "kind": kind, "id": nid, "hold": args.reason or None})


def cmd_status(args):
    kind, nid = _parse_ref(args.ref)
    m = _open_model(args.db)
    _emit(m.node_view(kind, nid))


def cmd_pool(args):
    m = _open_model(args.db)
    _emit(m.pool())


def cmd_validate(args):
    m = _open_model(args.db)
    errs = m.validate()
    _emit({"ok": not errs, "errors": errs})


def cmd_complete_check(args):
    m = _open_model(args.db)
    _emit({"is_complete": m.is_complete(),
           "plans": {p["task_id"]: p["status"] for p in m.data["plans"].values()},
           # #352 §3.6: derived advisory, non-gating — visibility only, §5.1 untouched.
           "open_items": m.open_items_advisory()})


# ── claims (§4.4) ────────────────────────────────────────

def _epoch(args):
    """§4.4 lease clock: use --now EPOCH when given (tests/replay), else wall clock.
    Lease/expiry evaluation never reads the wall clock inside the *model* — only the CLI
    supplies the clock (§4.4 / determinism). The model's own `_now()` writes timestamp TEXT
    (created_at/completed_at/claimed_at) and is never consulted for a decision."""
    return args.now if getattr(args, "now", None) is not None else int(time.time())


def cmd_claim(args):
    _apply_solo(args, pin_lease=True)          # A: --solo → 钉死租约（免 renew），--agent 仍必填
    lease = None if args.no_lease else args.lease_seconds
    covers = getattr(args, "covers", False)    # #347①: container claim（仅 ticket 层生效）
    with dp_driven_lock.acquire(args.db):
        m = _open_model(args.db)
        acquired = m.claim(args.kind, args.ref_id, agent=args.agent,
                           lease_seconds=lease, epoch=_epoch(args), covers=covers)
        m.save()
        dp_driven_metrics.append_event(args.db, "claim", kind=args.kind, ref_id=args.ref_id,
                                       agent=args.agent,
                                       payload={"newly_acquired": acquired, "lease_seconds": lease,
                                                "covers": covers})
    _emit({"ok": True, "kind": args.kind, "ref_id": args.ref_id,
           "agent": args.agent, "newly_acquired": acquired, "lease_seconds": lease,
           "covers": covers})


def cmd_release(args):
    with dp_driven_lock.acquire(args.db):
        m = _open_model(args.db)
        # #347 ② · 显式判别码，不改布尔语义：reason ∈ {released, no_claim, not_owner}。
        # not_owner 仍走 release() 的 E_CLAIM_NOT_OWNER 抛出（退出码行为不变），故下方
        # release() 成功返回时 reason 只会是 released / no_claim。
        reason = m.claim_release_reason(args.kind, args.ref_id, agent=args.agent, force=args.force)
        released = m.release(args.kind, args.ref_id, agent=args.agent, force=args.force)
        m.save()
        dp_driven_metrics.append_event(args.db, "release", kind=args.kind, ref_id=args.ref_id,
                                       agent=args.agent, payload={"released": released, "reason": reason})
    _emit({"ok": True, "released": released, "reason": reason})


def cmd_renew(args):
    if getattr(args, "solo", False):
        sys.stderr.write("NOTE: --solo 已钉死租约，renew 为 no-op，可省\n")
    with dp_driven_lock.acquire(args.db):
        m = _open_model(args.db)
        renewed = m.renew(args.kind, args.ref_id, agent=args.agent, epoch=_epoch(args))
        m.save()
    _emit({"ok": renewed, "renewed": renewed, "epoch": _epoch(args)})


def cmd_claims_list(args):
    m = _open_model(args.db)
    _emit(m.list_claims(epoch=_epoch(args)))


# ── settlement (§4.5) ────────────────────────────────────

def cmd_settlement_run(args):
    with dp_driven_lock.acquire(args.db):
        m = _open_model(args.db)
        tid, items = m.settlement_run(name=args.name)
        m.save()
        dp_driven_metrics.append_event(args.db, "settlement", kind="plan", ref_id=tid,
                                       payload={"items": len(items)})   # §9 metric-5 evidence
    _emit({"ok": True, "task_id": tid, "items": items})


# ── closeout (§5.2) ──────────────────────────────────────

def cmd_closeout_summary(args):
    m = _open_model(args.db)
    out = m.closeout_export_summary(args.out)
    _emit({"ok": True, "written": out})


def cmd_closeout_fork(args):
    with dp_driven_lock.acquire(args.db):
        m = _open_model(args.db)
        receipt = m.closeout_fork(args.to)
    _emit({"ok": True, "receipt": receipt})


def cmd_closeout_check(args):
    m = _open_model(args.db)
    payload = m.closeout_verify_governed(marker_path=args.marker)
    carry = m.closeout_verify_carry(receipt_path=getattr(args, "receipt", None))
    audit = m.closeout_audit_corpus(payload)
    if not audit["consistent"] and not audit.get("corpus_absent"):
        sys.stderr.write(
            f"WARN: governed corpus 与目录 .md 不一致: "
            f"missing={audit['missing_on_disk']} undeclared={audit['undeclared_md']}"
            f"（advisory，非阻断）\n")
    prov = m.closeout_audit_provenance(payload)
    if not prov["handle_present"]:
        sys.stderr.write(
            "NOTE: marker 未记录 ontology 报告 audit_ref（advisory，非阻断；事后复核仅能信存在性）\n")
    _emit({"ok": True, "marker": payload, "corpus_check": audit, "provenance": prov,
           "carry": carry})


def cmd_closeout_delete(args):
    with dp_driven_lock.acquire(args.db):
        m = _open_model(args.db)
        # Advisory corpus cross-check BEFORE the marker is consumed by the delete step.
        # verify_governed here is the same gate closeout_delete_carrier runs first anyway,
        # so reordering surfaces no new failure; the audit itself never blocks (non-gating).
        payload = m.closeout_verify_governed(marker_path=args.marker)
        audit = m.closeout_audit_corpus(payload)
        if not audit["consistent"] and not audit.get("corpus_absent"):
            sys.stderr.write(
                f"WARN: governed corpus 与目录 .md 不一致: "
                f"missing={audit['missing_on_disk']} undeclared={audit['undeclared_md']}"
                f"（advisory，不阻断删除）\n")
        carry = m.closeout_verify_carry(getattr(args, "receipt", None))
        deleted = m.closeout_delete_carrier(force=args.force, marker_path=args.marker,
                                            receipt_path=getattr(args, "receipt", None))
        # #352: the successor is unsealed ONLY after the source carrier is really gone.
        if carry is not None:
            _unseal(str(self_dir_successor(args.db, carry)))
        # The §9 sidecar log is process-zone fuel too: it dies with the carrier, only after
        # the sequence gate passed (numbers already exported into the md corpus in step 1).
        events = dp_driven_metrics.default_events_path(args.db)
        removed = []
        if os.path.exists(events):
            os.remove(events)
            removed.append(events)
        # The step-2 marker is process-zone bookkeeping too: once governance finished and the
        # carrier is gone, its authority has moved into the durable md corpus (§1 执行完即删).
        # Reached only after the sequence gate passed, so a failed gate keeps everything intact.
        marker = args.marker or m._default_marker_path()
        if os.path.exists(marker):
            os.remove(marker)
            removed.append(marker)
    _emit({"ok": True, "deleted": deleted, "sidecars_removed": removed})


# ── orchestration (§4.2 optimizer) ────────────────────────

def _step_to_dict(st) -> dict:
    return {
        "action": st.action, "task_id": st.task_id,
        "items": [[k, i] for (k, i) in st.items],
        "score": (st.score.total if st.score else None),
        "factors": (st.score.factors if st.score else None),
        "rationale": st.rationale,
    }


def cmd_suggest(args):
    m = _open_model(args.db)
    steps = dp_driven_optimize.suggest(m, threshold=args.threshold, max_size=args.max_size,
                                       epoch=_epoch(args))
    _emit({"steps": [_step_to_dict(s) for s in steps]})


def cmd_orchestrate(args):
    if not args.execute:
        # dry-run preview: read-only, no lock, no write.
        m = _open_model(args.db)
        steps = dp_driven_optimize.suggest(m, threshold=args.threshold, max_size=args.max_size,
                                           epoch=_epoch(args))
        _emit({"executed": False, "steps": [_step_to_dict(s) for s in steps]})
        return
    with dp_driven_lock.acquire(args.db):
        m = _open_model(args.db)
        steps = dp_driven_optimize.suggest(m, threshold=args.threshold, max_size=args.max_size,
                                           epoch=_epoch(args))
        applied = dp_driven_optimize.execute(m, steps, agent=args.agent, name=args.name,
                                             epoch=_epoch(args),
                                             lease_seconds=None if args.no_lease else args.lease_seconds)
        m.save()
        # §9 metric-2/-3 evidence: one round per executed orchestration, carrying which
        # plans the optimizer created/extended (the dry-run branch above logs nothing).
        dp_driven_metrics.append_event(args.db, "orchestrate", agent=args.agent,
                                       payload=applied)
        # W5: a settlement round that arrives through the optimizer is the SAME fact the
        # `settlement run` command logs — §9-5's numerator must not depend on entry point.
        for a in applied:
            if a["action"] == "settle":
                dp_driven_metrics.append_event(args.db, "settlement", kind="plan",
                                               ref_id=a["task_id"],
                                               payload={"items": len(a["items"])})
    _emit({"executed": True, "applied": applied})


# ── visualization (§6) ───────────────────────────────────

def cmd_viz(args):
    m = _open_model(args.db)                      # read-only, no lock (§6 render)
    now = args.now if getattr(args, "now", None) is not None else int(time.time())
    fmt = getattr(args, "format", "mermaid") or "mermaid"
    if fmt == "html":                             # §6 R7 interactive viewer (Phase-4b)
        import dp_driven_viz_html
        assets = getattr(args, "assets", "cdn") or "cdn"
        js_text = None
        if assets == "inline":
            path = args.js_path or os.environ.get("DP_DRIVEN_MERMAID_JS")
            if not path:
                raise DpDrivenError(
                    "E_VIZ_ASSETS", "assets=inline 需 --js-path 或 env DP_DRIVEN_MERMAID_JS")
            js_text = dp_driven_viz_html.read_mermaid_js(path)  # absent → exit 3
        text = dp_driven_viz_html.render_html(m, now=now, assets=assets, mermaid_js=js_text)
        if args.out:
            with open(args.out, "w", encoding="utf-8") as fh:
                fh.write(text)
            _emit({"ok": True, "written": args.out, "format": "html", "assets": assets})
        else:
            sys.stdout.write(text)
        return
    import dp_driven_viz
    if args.out:
        path = dp_driven_viz.render_to_file(m, args.out, epoch=now)
        _emit({"ok": True, "written": path, "format": "mermaid"})
    else:
        sys.stdout.write(dp_driven_viz.render(m, epoch=now))  # stdout = the Human's live view


# ── metrics (§9) ─────────────────────────────────────────

def cmd_metrics_record(args):
    # §9-1 token consumption is an EXTERNAL fact (the CLI can't see the agent's tokens),
    # so `record` is the input channel. Other event types are appended automatically by
    # their write commands; recording them manually is allowed for replay/repair.
    with dp_driven_lock.acquire(args.db):
        _open_model(args.db)
        ev = dp_driven_metrics.append_event(args.db, args.type, agent=args.agent,
                                            value=args.value, ref_id=args.ref_id,
                                            kind=args.kind if args.kind else None)
    _emit({"ok": True, "event": ev})


def cmd_metrics_annotate(args):
    # §9-3 cohesion hit rate: Human's verdict on an optimizer-proposed plan (decision 3).
    with dp_driven_lock.acquire(args.db):
        m = _open_model(args.db)
        m.task_view(args.ref_id)               # plan must exist → E_NO_SUCH_TASK
        ev = dp_driven_metrics.append_event(args.db, "verdict", kind=args.kind,
                                            ref_id=args.ref_id, agent=args.agent,
                                            payload={"verdict": args.verdict})
    _emit({"ok": True, "event": ev})


def cmd_metrics_report(args):
    m = _open_model(args.db)                   # read-only, no lock
    events = dp_driven_metrics.read_events(args.db)
    rep = dp_driven_metrics.report(m, events, audit=not args.no_audit)
    if args.out:                               # §5.2 corpus fuel, process zone (§5.4)
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(dp_driven_metrics.render_report_md(m, rep))
        rep["written"] = args.out
    _emit(rep)


def cmd_metrics_reflow(args):
    m = _open_model(args.db)                   # read-only audit (§3.2 double-entry)
    out = dp_driven_metrics.reflow_check(m)
    _emit(out)                                 # the report prints even when it fails
    if out["violations"]:
        raise DpDrivenError("E_REFLOW_STALE", f"{len(out['violations'])} 处派生不一致（§3.2）")


def cmd_metrics_export(args):
    # §9-6 calibration reflow: leak-safe aggregate. Read-only (no lock, like cmd_metrics_report).
    # §5.4 no-network — we only emit to stdout / --out; shipping to the skill owner is out-of-band.
    m = _open_model(args.db)
    rep = dp_driven_metrics.report(m, dp_driven_metrics.read_events(args.db))
    anon = dp_driven_metrics.build_anonymous_export(rep)
    text = json.dumps(anon, ensure_ascii=False, sort_keys=True)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        _emit({"ok": True, "written": args.out, "anonymous": True})
    else:
        sys.stdout.write(text + "\n")


def cmd_metrics_rollup(args):
    # §9.1 ④: owner-side aggregation over consumer exports. Read-only over external files
    # (no carrier, no lock, no clock — same discipline as cmd_metrics_report/export).
    # Never writes thresholds: the output is pooled observations + tier readiness only;
    # ratification is the Human's §9.1 ⑤ decision.
    exports = []
    for path in args.exports:
        try:
            with open(path, encoding="utf-8") as fh:
                exports.append(json.load(fh))
        except json.JSONDecodeError as e:
            raise DpDrivenError("E_ROLLUP_INPUT", f"{path} 不是合法 JSON（{e}）")
    out = dp_driven_metrics.build_rollup(exports)
    text = json.dumps(out, ensure_ascii=False, sort_keys=True)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        _emit({"ok": True, "written": args.out, "distinct_fingerprints": out["input"]["distinct_fingerprints"]})
    else:
        sys.stdout.write(text + "\n")


# ── parser wiring ────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="dp_driven_cli", description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)

    def add_db(sp): sp.add_argument("db", help="carrier sqlite path")

    sp = sub.add_parser("init", help="§4.0 open carrier with destination")
    add_db(sp); sp.add_argument("--destination", required=True)
    sp.add_argument("--from", dest="from_db", help="#352 open an existing carry successor")
    sp.set_defaults(fn=cmd_init)

    sp = sub.add_parser("task")
    tsub = sp.add_subparsers(dest="sub", required=True)
    a = tsub.add_parser("add"); add_db(a); a.add_argument("--name", required=True)
    a.add_argument("--context-md"); a.add_argument("--memory-md")
    a.add_argument("--derived-from-finding", type=int); a.set_defaults(fn=cmd_task_add)
    s = tsub.add_parser("status"); add_db(s); s.add_argument("task_id", type=int)
    s.add_argument("--set", required=True); s.add_argument("--summary"); s.add_argument("--agent")
    s.add_argument("--now", type=int, help="epoch seconds (default: wall clock)")   # §4.4 lease clock
    s.add_argument("--solo", action="store_true",
                   help="A #327: 单执行者——等价 agent=None 免 claim 门（与 --agent 矛盾则 exit 1）")
    s.set_defaults(fn=cmd_task_status)
    sm = tsub.add_parser("summary"); add_db(sm); sm.add_argument("task_id", type=int)
    sm.add_argument("--text", required=True); sm.set_defaults(fn=cmd_task_summary)
    v = tsub.add_parser("view"); add_db(v); v.add_argument("task_id", type=int)
    v.set_defaults(fn=cmd_task_view)

    sp = sub.add_parser("finding")
    fsub = sp.add_subparsers(dest="sub", required=True)
    a = fsub.add_parser("add"); add_db(a); a.add_argument("--md-path"); a.add_argument("--external-hold")
    a.add_argument("--derived-from-finding", type=int)
    a.add_argument("--kind", choices=DpDriven.FINDING_KINDS, default=DpDriven.FINDING_OBSERVATION,
                   help="§3.5 双型: observation(默认,memo) | guardrail(护栏,常驻)")
    a.set_defaults(fn=cmd_finding_add)
    d = fsub.add_parser("dispose"); add_db(d); d.add_argument("finding_id", type=int)
    d.add_argument("--to", required=True)
    d.add_argument("--force", action="store_true",
                   help="§3.5 护栏型退役显式门（无 force 则 E_GUARDRAIL_NOT_DISPOSABLE）")
    d.set_defaults(fn=cmd_finding_dispose)
    ms = fsub.add_parser("membership")
    msub = ms.add_subparsers(dest="msub", required=True)
    ma = msub.add_parser("add"); add_db(ma); ma.add_argument("finding_id", type=int)
    ma.add_argument("--task", type=int, required=True, dest="task_id")
    ma.set_defaults(fn=cmd_finding_membership_add)
    mr = msub.add_parser("remove"); add_db(mr); mr.add_argument("finding_id", type=int)
    mr.add_argument("--task", type=int, required=True, dest="task_id")
    mr.set_defaults(fn=cmd_finding_membership_remove)

    sp = sub.add_parser("ticket")
    ksub = sp.add_subparsers(dest="sub", required=True)
    a = ksub.add_parser("add"); add_db(a); a.add_argument("--task", type=int)
    a.add_argument("--ref"); a.add_argument("--kv"); a.add_argument("--md-path")
    a.add_argument("--derived-from-finding", type=int); a.add_argument("--parent", type=int)
    a.add_argument("--external-hold")
    a.add_argument("--idempotency-key", dest="idempotency_key",
                   help="#371④ 幂等：同 (finding,key) 重放复用已建 ticket，不再新建")
    a.set_defaults(fn=cmd_ticket_add)
    asg = ksub.add_parser("assign"); add_db(asg); asg.add_argument("ticket_id", type=int)
    asg.add_argument("--task", help="task id or NULL to release (§4.1)")
    asg.set_defaults(fn=cmd_ticket_assign)
    st = ksub.add_parser("status"); add_db(st); st.add_argument("ticket_id", type=int)
    st.add_argument("--set", required=True); st.add_argument("--agent")
    st.add_argument("--now", type=int, help="epoch seconds (default: wall clock)")   # §4.4 lease clock
    st.add_argument("--solo", action="store_true",
                    help="A #327: 单执行者——等价 agent=None 免 claim 门（与 --agent 矛盾则 exit 1）")
    st.set_defaults(fn=cmd_ticket_status)

    sp = sub.add_parser("blocks"); bsub = sp.add_subparsers(dest="sub", required=True)
    ba = bsub.add_parser("add"); add_db(ba); ba.add_argument("--from", dest="from_ref", required=True)
    ba.add_argument("--to", dest="to_ref", required=True); ba.set_defaults(fn=cmd_blocks_add)

    sp = sub.add_parser("edge"); esub = sp.add_subparsers(dest="sub", required=True)
    er = esub.add_parser("remove"); add_db(er); er.add_argument("edge_id", type=int)
    er.set_defaults(fn=cmd_edge_remove)

    sp = sub.add_parser("hold"); add_db(sp); sp.add_argument("ref"); sp.add_argument("--reason")
    sp.set_defaults(fn=cmd_external_hold)

    sp = sub.add_parser("status"); add_db(sp); sp.add_argument("ref"); sp.set_defaults(fn=cmd_status)
    sp = sub.add_parser("pool"); add_db(sp); sp.set_defaults(fn=cmd_pool)
    sp = sub.add_parser("validate"); add_db(sp); sp.set_defaults(fn=cmd_validate)
    sp = sub.add_parser("complete-check"); add_db(sp); sp.set_defaults(fn=cmd_complete_check)

    sp = sub.add_parser("claim"); add_db(sp); sp.add_argument("kind", choices=(CLAIM_PLAN, CLAIM_TICKET))
    sp.add_argument("ref_id", type=int); sp.add_argument("--agent", required=True)
    sp.add_argument("--lease-seconds", type=int, default=DEFAULT_CLAIM_LEASE_SECONDS)
    sp.add_argument("--no-lease", action="store_true")
    sp.add_argument("--covers", action="store_true",
                    help="#347①: 容器 claim——此 ticket 的 live 租约沿 parent_id 覆盖无自身 claim 的子票（免逐片 claim/renew；plan 层 no-op）")
    sp.add_argument("--now", type=int, help="epoch seconds (default: wall clock)")
    sp.add_argument("--solo", action="store_true",
                    help="A #327: 单执行者——钉死租约（免 renew），--agent 仍必填；与显式 --lease-seconds 矛盾则 exit 1")
    sp.set_defaults(fn=cmd_claim)
    sp = sub.add_parser("renew"); add_db(sp); sp.add_argument("kind", choices=(CLAIM_PLAN, CLAIM_TICKET))
    sp.add_argument("ref_id", type=int); sp.add_argument("--agent", required=True)
    sp.add_argument("--now", type=int, help="epoch seconds (default: wall clock)")
    sp.add_argument("--solo", action="store_true",
                    help="A #327: solo 下 renew 为 no-op（仅提示，可省）")
    sp.set_defaults(fn=cmd_renew)
    sp = sub.add_parser("release"); add_db(sp); sp.add_argument("kind", choices=(CLAIM_PLAN, CLAIM_TICKET))
    sp.add_argument("ref_id", type=int); sp.add_argument("--agent"); sp.add_argument("--force", action="store_true")
    sp.set_defaults(fn=cmd_release)
    sp = sub.add_parser("claims"); csub = sp.add_subparsers(dest="sub", required=True)
    cl = csub.add_parser("list"); add_db(cl); cl.add_argument("--now", type=int)
    cl.set_defaults(fn=cmd_claims_list)

    sp = sub.add_parser("settlement"); ssub = sp.add_subparsers(dest="sub", required=True)
    sr = ssub.add_parser("run"); add_db(sr); sr.add_argument("--name"); sr.set_defaults(fn=cmd_settlement_run)

    sp = sub.add_parser("suggest"); add_db(sp)
    sp.add_argument("--threshold", type=float, default=dp_driven_optimize.COHESION_THRESHOLD_DEFAULT)
    sp.add_argument("--max-size", type=int, default=dp_driven_optimize.MAX_PLAN_SIZE_DEFAULT)
    sp.add_argument("--now", type=int, help="epoch seconds (default: wall clock)")   # §4.4 lease clock
    sp.set_defaults(fn=cmd_suggest)
    sp = sub.add_parser("orchestrate"); add_db(sp)
    sp.add_argument("--agent"); sp.add_argument("--name"); sp.add_argument("--execute", action="store_true")
    sp.add_argument("--threshold", type=float, default=dp_driven_optimize.COHESION_THRESHOLD_DEFAULT)
    sp.add_argument("--max-size", type=int, default=dp_driven_optimize.MAX_PLAN_SIZE_DEFAULT)
    sp.add_argument("--now", type=int, help="epoch seconds (default: wall clock)")   # §4.4 lease clock
    sp.add_argument("--lease-seconds", type=int, default=DEFAULT_CLAIM_LEASE_SECONDS)
    sp.add_argument("--no-lease", action="store_true")
    sp.set_defaults(fn=cmd_orchestrate)

    sp = sub.add_parser("viz"); add_db(sp)        # §6 read-only render
    sp.add_argument("--out"); sp.add_argument("--format", default="mermaid",
                    choices=("mermaid", "html"))  # html = §6 R7 interactive viewer
    sp.add_argument("--assets", default="cdn", choices=("cdn", "inline"))  # html 模式
    sp.add_argument("--js-path",
                    help="inline 模式的 mermaid ESM 文件路径（须为 esbuild --bundle "
                         "产出的自包含单文件，多 chunk ESM 会被拒收）")
    sp.add_argument("--now", type=int, help="epoch 秒（判 claim 过期，默认当前时间）")
    sp.set_defaults(fn=cmd_viz)

    sp = sub.add_parser("metrics"); msub = sp.add_subparsers(dest="sub", required=True)
    a = msub.add_parser("record"); add_db(a)   # §9-1 外部事实（token）+ 重放/修补
    a.add_argument("--type", required=True, choices=dp_driven_metrics.EVENT_TYPES)
    a.add_argument("--value", type=float); a.add_argument("--agent")
    a.add_argument("--kind", choices=("plan", "ticket", "finding")); a.add_argument("--ref-id", type=int)
    a.set_defaults(fn=cmd_metrics_record)
    a = msub.add_parser("annotate"); add_db(a)  # §9-3 Human 判定
    a.add_argument("kind", choices=("plan",)); a.add_argument("ref_id", type=int)
    a.add_argument("--verdict", required=True, choices=dp_driven_metrics.VERDICTS)
    a.add_argument("--agent")
    a.set_defaults(fn=cmd_metrics_annotate)
    a = msub.add_parser("report"); add_db(a)    # §9 汇总，只读
    a.add_argument("--out"); a.add_argument("--no-audit", action="store_true")
    a.set_defaults(fn=cmd_metrics_report)
    a = msub.add_parser("reflow-check"); add_db(a)  # §9-4 双记账审计；不一致 exit 2
    a.set_defaults(fn=cmd_metrics_reflow)
    a = msub.add_parser("export"); add_db(a)       # §9-6 脱敏聚合导出（无网络，人肉带出）
    a.add_argument("--anonymous", required=True, action="store_true",
                   help="唯一支持的导出形态：剥 destination/路径、id 列表降为计数（杜绝泄漏口子）")
    a.add_argument("--out", help="写文件；省略则 stdout JSON")
    a.set_defaults(fn=cmd_metrics_export)
    a = msub.add_parser("rollup"); a.add_argument("exports", nargs="+", metavar="EXPORT")   # §9.1 ④
    a.add_argument("--out", help="写文件；省略则 stdout JSON")
    a.set_defaults(fn=cmd_metrics_rollup)

    sp = sub.add_parser("closeout"); cosub = sp.add_subparsers(dest="sub", required=True)
    cs = cosub.add_parser("summary"); add_db(cs); cs.add_argument("--out", required=True)
    cs.set_defaults(fn=cmd_closeout_summary)
    cf = cosub.add_parser("fork"); add_db(cf); cf.add_argument("--to", required=True)
    cf.set_defaults(fn=cmd_closeout_fork)
    cc = cosub.add_parser("check"); add_db(cc); cc.add_argument("--marker")
    cc.add_argument("--receipt", help="#352 carry receipt path (default <db-stem>.successor.json)")
    cc.set_defaults(fn=cmd_closeout_check)
    cd = cosub.add_parser("delete"); add_db(cd); cd.add_argument("--marker"); cd.add_argument("--force", action="store_true")
    cd.add_argument("--receipt", help="#352 carry receipt path")
    cd.set_defaults(fn=cmd_closeout_delete)

    return p


def main(argv=None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as e:
        # argparse signals usage errors with exit code 2; the documented contract here is
        # 1 = usage, 2 = business (DpDrivenError). Map only the parse phase.
        return 1 if e.code in (2, None) else e.code
    try:
        # #352 D7 — centralized seal guard for every mutating command (one place, no drift).
        if args.fn.__name__ in _MUTATING_COMMANDS or (
                args.fn is cmd_orchestrate and getattr(args, "execute", False)):
            _require_unsealed(args.db)
        args.fn(args)
        return 0
    except FileNotFoundError as e:
        sys.stderr.write(f"E_DB_MISSING: {e}\n")
        return 3
    except dp_driven_lock.LockTimeout as e:
        sys.stderr.write(f"E_LOCK_TIMEOUT: {e}\n")
        return 4
    except DpDrivenError as e:
        sys.stderr.write(f"{e.code}: {e.message}\n")
        return 2
    except SystemExit as e:
        # argparse already printed; propagate usage errors as code 1.
        if isinstance(e.code, int):
            return e.code
        sys.stderr.write(f"E_USAGE: {e.code}\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
