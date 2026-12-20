"""zj-dp-driven model — five entities + the derived-state core.

Design baseline: docs/designs/zj-dp-driven-skill-design.md §2–§3, §7.

This is the Phase-1 foundation: the entity model plus the **state-derivation rules**
everything else (orchestration, viz, closeout) depends on. It owns the two
invariants the design calls the "一致性根":

  §3.1  single source of status, three tiers:
          ticket / finding  → store their own lifecycle status (the only hand-written base)
          task_plan         → STORES lifecycle status (explicit three-state)
          task              → DERIVED from its 1:1 task_plan, never stored
  §3.2  被阻塞 (blocked) is ALWAYS derived, NEVER a stored column — same rule on both layers.
        blocked comes only from `blocks` edges (parent-child never blocks).

Per §3.2 / §3.2.1, a node's blocked fields are **absent** (not `False`) when nothing
blocks it, and `external_hold` is an ORTHOGONAL bypass — shown_blocked = (derived ∨ hold)
only while the node is 未完成; a terminal node is never projected as blocked (§3.2.1 refined).

Scope: Phase 1 has NO locking (design §8 渐进策略 = single user + single agent first);
finding *disposition* here records the §3.5 step-3 摘除+标态, while downstream分派
(producing tickets / new findings / new tasks) is orchestration = later phase.
"""

from __future__ import annotations

import json
import os

import dp_driven_carrier as carrier

# ── status word table (§2). Display has four states; storage keeps three. ──
# 被阻塞 is display-only: it is computed on read (§3.2) and has no stored column.
S_OPEN = "未完成"
S_BLOCKED = "被阻塞"        # derived / display only — never written to a status column
S_DONE = "已完成"
S_ABANDONED = "已放弃"

STORED_STATUSES = (S_OPEN, S_DONE, S_ABANDONED)  # the only values a status column may hold
TERMINAL_STATUSES = (S_DONE, S_ABANDONED)        # §5.1 完成判据 counts these as 终态

KIND_TASK = "task"
KIND_TICKET = "ticket"
KIND_FINDING = "finding"

# §4.4 two-layer claim kinds (opaque identifiers on the `claim` table).
CLAIM_PLAN = "plan"
CLAIM_TICKET = "ticket"

# §4.4 claim lease/TTL (Phase-4a). Expiry is DERIVED at read time from (last_seen_at +
# lease_seconds) vs a caller-supplied `epoch` — never a stored `expired` flag (§3.1/§3.2
# anti-drift rule). `NO_LEASE` (lease_seconds=None) ⇒ never expires (§8 opt-in `--no-lease`).
# DEFAULT is a starting value, not calibrated (mirrors the optimizer's "参考值不追求严谨").
DEFAULT_CLAIM_LEASE_SECONDS = 300
NO_LEASE = None

# §4.5 sentinel agent: a plan claimed by __settlement__ is the settlement round —
# its plan-level claim gate is bypassed so any agent may claim tickets inside it.
SETTLEMENT_AGENT = "__settlement__"

EDGE_BLOCKS = "blocks"     # the only edge type that blocks (§3.2); parent-child is a column
EDGE_TYPES = (EDGE_BLOCKS,)


def is_carry_sealed(meta: dict) -> bool:
    """#352 D7 — the ONE sealed-state predicate (CLI seal guard and fork's overwrite
    check both consume this; two implementations would drift). meta values round-trip
    through SQLite TEXT: True→'true', False→'false'. A bare truthy check would treat
    'false' as sealed forever (fake-green trap)."""
    return str(meta.get("carry_sealed", "false")).lower() == "true"



class DpDrivenError(ValueError):
    """Model-level failure carrying a stable `E_*` code (CLI maps codes to exit)."""

    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


def _now() -> str:
    from datetime import datetime
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _next_id(existing) -> int:
    ids = [int(k) for k in existing] if existing else []
    return (max(ids) + 1) if ids else 0


class DpDriven:
    """In-memory DP state graph + derived-state reads. Persisted via `dp_driven_carrier`."""

    def __init__(self, db_path: str, data: dict | None = None):
        self.db_path = db_path
        self.data = data if data is not None else carrier.empty_data()

    # ── lifecycle ─────────────────────────────────────────

    @classmethod
    def init(cls, db_path: str, destination: str, now: str | None = None) -> "DpDriven":
        """§4.0 bootstrap step 1–2: record destination. task0 + scoped-context creation
        is a Human/agent action layered on top; init only opens the carrier."""
        obj = cls(db_path, carrier.empty_data())
        obj.data["meta"] = {
            "destination": destination,
            "version": "1",
            "created_at": now or _now(),
        }
        obj.save()
        return obj

    @classmethod
    def open(cls, db_path: str) -> "DpDriven":
        return cls(db_path, carrier.load(db_path))

    def load(self) -> dict:
        self.data = carrier.load(self.db_path)
        return self.data

    def save(self) -> str:
        self.data["meta"].setdefault("created_at", _now())
        self.data["meta"]["updated"] = _now()
        return carrier.save(self.db_path, self.data)

    # ── task / task_plan (§2, §3.1) ───────────────────────

    def add_task(self, name: str, context_md: str | None = None,
                 memory_md: str | None = None, now: str | None = None,
                 derived_from_finding: int | None = None) -> int:
        """Create a layer-1 task AND its 1:1 task_plan. task carries no status (§3.1);
        the plan is the single lifecycle source, starting 未完成. `derived_from_finding`
        records §3.5 form-③ origin — a new task a finding's disposition opened up."""
        if not name or not name.strip():
            raise DpDrivenError("E_INVALID_NAME", "task name 必须是非空、self-explain 的一句话")
        if derived_from_finding is not None:
            self._require_finding(derived_from_finding)
        tid = _next_id(self.data["tasks"])
        ts = now or _now()
        self.data["tasks"][str(tid)] = {
            "id": tid, "name": name.strip(), "context_md": context_md,
            "memory_md": memory_md, "derived_from_finding": derived_from_finding,
            "created_at": ts,
        }
        self.data["plans"][str(tid)] = {
            "task_id": tid, "status": S_OPEN, "summary": None,
            "created_at": ts, "completed_at": None,
        }
        return tid

    def set_plan_status(self, task_id: int, status: str,
                        summary: str | None = None, now: str | None = None,
                        agent: str | None = None, epoch: int | None = None) -> None:
        """Write the task↔plan lifecycle at its ONLY source: the task_plan (§3.1).
        Rejects 被阻塞 — blocked is derived, never stored (§3.2).
        §4.4 claim gate: if `agent` is provided, that agent must hold (or nobody holds)
        the plan-level claim. `agent=None` = Human direct action, no gate."""
        if status == S_BLOCKED:
            raise DpDrivenError("E_INVALID_STATUS",
                                "被阻塞 是派生态，不能写入 status（§3.2 单一状态源）")
        if status not in STORED_STATUSES:
            raise DpDrivenError("E_INVALID_STATUS",
                                f"status 必须 ∈ {list(STORED_STATUSES)}")
        plan = self.data["plans"].get(str(task_id))
        if plan is None:
            raise DpDrivenError("E_NO_SUCH_PLAN", f"task {task_id} 没有 1:1 task_plan")
        if agent is not None:
            self._require_claim_free_or_mine(CLAIM_PLAN, task_id, agent, epoch)
        plan["status"] = status
        if summary is not None:
            plan["summary"] = summary
        if status in TERMINAL_STATUSES:
            plan["completed_at"] = now or _now()
        elif status == S_OPEN:
            plan["completed_at"] = None  # reopen clears the terminal timestamp

    def plan_summary(self, task_id: int, text: str) -> None:
        """§2 task-plan '到终态时的简洁总结'."""
        plan = self.data["plans"].get(str(task_id))
        if plan is None:
            raise DpDrivenError("E_NO_SUCH_PLAN", f"task {task_id} 没有 1:1 task_plan")
        plan["summary"] = text

    # ── finding (§2, §3.4, §3.5) ──────────────────────────

    # §3.5 发现分两型：observation 走 memo 路径（处置一次→摘除→不重跑）；guardrail 是贯穿全
    # run 的常驻护栏，生命周期相反（不入 pool、不被 settlement 吸收、仅显式 force 退役、
    # 不得作 blocks 前驱）。常量置于 finding 段头，使上方 add_task/dispose 等锚点不被推移。
    FINDING_OBSERVATION = "observation"
    FINDING_GUARDRAIL = "guardrail"
    FINDING_KINDS = (FINDING_OBSERVATION, FINDING_GUARDRAIL)

    def add_finding(self, md_path: str | None = None, external_hold: str | None = None,
                    now: str | None = None,
                    derived_from_finding: int | None = None,
                    kind: str = FINDING_OBSERVATION) -> int:
        """Create a finding. `derived_from_finding` records §3.5 form-② origin — a new
        finding split out of a parent finding's disposition (NULL = a root observation).
        `kind` (§3.5 双型) = observation (default, memoized subproblem) | guardrail
        (standing boundary fact, opposite lifecycle)."""
        if derived_from_finding is not None:
            self._require_finding(derived_from_finding)   # source must already exist
        if kind not in self.FINDING_KINDS:
            raise DpDrivenError("E_INVALID_FINDING_KIND",
                                f"finding kind 必须 ∈ {list(self.FINDING_KINDS)}，收到 {kind!r}")
        fid = _next_id(self.data["findings"])
        self.data["findings"][str(fid)] = {
            "id": fid, "status": S_OPEN, "md_path": md_path,
            "external_hold": external_hold, "derived_from_finding": derived_from_finding,
            "kind": kind,
            "created_at": now or _now(), "completed_at": None,
        }
        return fid

    def add_finding_membership(self, finding_id: int, task_id: int) -> None:
        """§3.4 finding 多归属: a finding may hang on many plans (overlapping subproblem)."""
        self._require_finding(finding_id)
        self._require_task(task_id)
        pair = {"finding_id": finding_id, "task_id": task_id}
        if pair not in self.data["memberships"]:
            self.data["memberships"].append(pair)

    def remove_finding_membership(self, finding_id: int, task_id: int) -> None:
        self.data["memberships"] = [
            m for m in self.data["memberships"]
            if not (m["finding_id"] == finding_id and m["task_id"] == task_id)
        ]

    def find_memberships(self, finding_id: int) -> list[int]:
        return [m["task_id"] for m in self.data["memberships"] if m["finding_id"] == finding_id]

    def dispose_finding(self, finding_id: int, to: str = S_DONE, now: str | None = None,
                        *, force: bool = False) -> None:
        """§3.5 memo step 3: 处置一次 = 标态 + **从所有归属它的 plan 中摘除**，之后只读复用。
        Downstream分派 (tickets / new findings / new tasks / scoped 细节) is orchestration
        (later phase) — this method only finalizes the node and clears its memberships so
        the finding is never re-processed. 已放弃 也走同一路径（形态⑤）。
        §3.5 双型：对 guardrail 型**默认拒绝**（护栏常驻不自动摘除），须显式 `force=True` 才退役。"""
        f = self._require_finding(finding_id)
        if f.get("kind") == self.FINDING_GUARDRAIL and not force:
            raise DpDrivenError("E_GUARDRAIL_NOT_DISPOSABLE",
                                "护栏型 finding 仅可显式 force 退役（§3.5 双型，常驻不自动摘除）")
        if to == S_BLOCKED:
            raise DpDrivenError("E_INVALID_STATUS", "finding 处置目标态不能是 被阻塞（派生态）")
        if to not in TERMINAL_STATUSES:
            raise DpDrivenError("E_INVALID_STATUS", f"finding 处置目标态必须 ∈ {list(TERMINAL_STATUSES)}")
        # §3.5/§4.4 (issue #371 ③): 首次处置即定钉。已终态时——相同目标 = 幂等 no-op（保留首次
        # completed_at，绝不刷新）；冲突目标 = 拒绝并回报首次结果（防终态翻转致下游 blocks 派生跳动）。
        if f["status"] in TERMINAL_STATUSES:
            if f["status"] == to:
                return
            raise DpDrivenError(
                "E_FINDING_ALREADY_DISPOSED",
                f"finding {finding_id} 已处置为 {f['status']!r}@{f.get('completed_at')!r}；"
                f"冲突目标 {to!r} 被拒，保留首次结果")
        f["status"] = to
        f["completed_at"] = now or _now()
        self.data["memberships"] = [m for m in self.data["memberships"] if m["finding_id"] != finding_id]

    # ── ticket (§2, §3.4, §7 Q1) ──────────────────────────

    def add_ticket(self, ref: str | None = None, kv: dict | None = None,
                   md_path: str | None = None, derived_from_finding: int | None = None,
                   parent_id: int | None = None, task_id: int | None = None,
                   external_hold: str | None = None, now: str | None = None,
                   idempotency_key: str | None = None) -> int:
        """Create a ticket. `task_id=None` ⇒ unassigned ⇒ in pool (§2 pool view).
        `derived_from_finding` is the §7 Q1 物化 edge (1→n from a finding's disposition).
        #371④ `idempotency_key` (opt-in): recovering after an interrupt and replaying the
        same expected product must NOT mint a second ticket — a second add with the same
        (derived_from_finding, idempotency_key) returns the existing id with no write.
        `None` ⇒ unchanged, so the legitimate 1→n derivation is preserved (omit or vary the
        key per distinct product)."""
        if derived_from_finding is not None:
            self._require_finding(derived_from_finding)
        if idempotency_key is not None:
            for row in self.data["tickets"].values():
                if row.get("idempotency_key") == idempotency_key \
                        and row.get("derived_from_finding") == derived_from_finding:
                    return row["id"]
        if parent_id is not None:
            self._require_ticket(parent_id)
        if task_id is not None:
            self._require_task(task_id)
        tkid = _next_id(self.data["tickets"])
        self.data["tickets"][str(tkid)] = {
            "id": tkid, "status": S_OPEN, "task_id": task_id,
            "derived_from_finding": derived_from_finding, "parent_id": parent_id,
            "ref": ref, "kv": kv, "md_path": md_path, "idempotency_key": idempotency_key,
            "external_hold": external_hold, "created_at": now or _now(), "completed_at": None,
        }
        return tkid

    def assign_ticket(self, ticket_id: int, task_id: int | None) -> None:
        """§3.4 ticket 单归属: set the single owning plan. `None` releases back to pool
        (used by priority preemption §4.1 — release the claim, no fifth status)."""
        t = self._require_ticket(ticket_id)
        if task_id is not None:
            self._require_task(task_id)
        t["task_id"] = task_id

    def set_ticket_status(self, ticket_id: int, status: str, now: str | None = None,
                          agent: str | None = None, epoch: int | None = None) -> None:
        """§4.4 ticket-level claim gate: if `agent` is provided and someone else holds
        this ticket's claim, the write is rejected. `agent=None` = Human direct."""
        t = self._require_ticket(ticket_id)
        if status == S_BLOCKED:
            raise DpDrivenError("E_INVALID_STATUS", "被阻塞 是派生态，不能写入 ticket.status")
        if status not in STORED_STATUSES:
            raise DpDrivenError("E_INVALID_STATUS", f"status 必须 ∈ {list(STORED_STATUSES)}")
        if agent is not None:
            self._require_claim_free_or_mine(CLAIM_TICKET, ticket_id, agent, epoch)
        t["status"] = status
        t["completed_at"] = (now or _now()) if status in TERMINAL_STATUSES else None

    # ── edges (§3.2) ──────────────────────────────────────

    def add_blocks(self, from_kind: str, from_id: int, to_kind: str, to_id: int) -> int:
        """blocks edge: `from` (prereq) must reach 已完成 before `to` (dependent) unblocks.
        Only blocks edges block; they may span tickets and findings (layer-2 graph)."""
        for kind, nid in ((from_kind, from_id), (to_kind, to_id)):
            self._require_layer2_node(kind, nid)
        if from_kind == to_kind and from_id == to_id:
            raise DpDrivenError("E_SELF_EDGE", "blocks 边不能自环")
        # §3.2/§4.5 (issue #371 ①): 新边若闭合已有路径则成环 → 写前拒绝，不落半条边
        path = self._blocks_path((to_kind, to_id), (from_kind, from_id))
        if path is not None:
            cyc = [(from_kind, from_id)] + path
            raise DpDrivenError("E_CYCLE", f"blocks 边会成环: {_fmt_cycle(cyc)}")
        eid = _next_id({str(e["id"]) for e in self.data["edges"]})
        self.data["edges"].append({
            "id": eid, "type": EDGE_BLOCKS,
            "from_kind": from_kind, "from_id": from_id, "to_kind": to_kind, "to_id": to_id,
        })
        return eid

    def remove_edge(self, edge_id: int) -> None:
        self.data["edges"] = [e for e in self.data["edges"] if e["id"] != edge_id]

    # ── external hold (§3.2.1) ────────────────────────────

    def set_external_hold(self, kind: str, node_id: int, reason: str | None) -> None:
        """§3.2.1 次选: an off-graph blocker. Orthogonal to derived blocked — sets a
        `external_hold` note, NEVER status=被阻塞. reason=None clears the hold."""
        node = self._require_layer2_node(kind, node_id)
        node["external_hold"] = reason

    # ── derived-state reads (the core) ────────────────────

    def _resolve(self, kind: str, node_id: int) -> dict:
        if kind == KIND_TICKET:
            return self._require_ticket(node_id)
        if kind == KIND_FINDING:
            return self._require_finding(node_id)
        raise DpDrivenError("E_INVALID_KIND", f"未知 layer-2 节点类型: {kind}")

    def _holding_edges(self, kind: str, node_id: int) -> list[int]:
        """blocks edges pointing AT this node whose prereq is not yet 已完成 (§3.2)."""
        out = []
        for e in self.data["edges"]:
            if e["type"] != EDGE_BLOCKS:
                continue
            if e["to_kind"] == kind and e["to_id"] == node_id:
                prereq = self._resolve(e["from_kind"], e["from_id"])
                if prereq["status"] != S_DONE:
                    out.append(e["id"])
        return out

    def node_view(self, kind: str, node_id: int) -> dict:
        """Item view + derived blocked. §3.2: when nothing blocks, `blocked`/`blocked_reason`
        are ABSENT — not False. `shown_blocked` folds the orthogonal external_hold, but only
        while the item is 未完成 (§3.2.1 refined): a residual hold on a terminal item is a
        historical fact, not a live wait, so a done node is never projected as shown_blocked."""
        node = dict(self._resolve(kind, node_id))
        hold = node.get("external_hold")
        if node["status"] == S_OPEN:
            reasons = self._holding_edges(kind, node_id)
            node["derived_blocked"] = bool(reasons)
            if reasons:
                node["blocked"] = True
                node["blocked_reason"] = reasons
        else:
            node["derived_blocked"] = False  # a terminal item is never "blocked"
        node["shown_blocked"] = node["derived_blocked"] or (hold is not None and node["status"] == S_OPEN)
        return node

    def plan_is_blocked(self, task_id: int) -> bool:
        """§3.6 F2 商图: plan blocked ⇔ ∃ cross-plan blocks edge whose prereq is unfinished
        and whose dependent (still open) lives in THIS plan. Blocked's唯一真相源 is inner edges."""
        self._require_task(task_id)
        plan = self.data["plans"][str(task_id)]
        if plan["status"] in TERMINAL_STATUSES:
            return False
        inner = self._plan_inner_nodes(task_id)
        for e in self.data["edges"]:
            if e["type"] != EDGE_BLOCKS:
                continue
            dep = (e["to_kind"], e["to_id"])
            pre = (e["from_kind"], e["from_id"])
            if dep in inner and pre not in inner:  # cross-plan edge INTO this plan
                prereq = self._resolve(e["from_kind"], e["from_id"])
                if prereq["status"] != S_DONE and self._resolve(*dep)["status"] == S_OPEN:
                    return True
        return False

    def plan_shown_blocked(self, task_id: int) -> bool:
        """§3.2.1 (refined): derived 商图 blocked OR any in-plan *unfinished* item carries
        external_hold. A terminal plan is never shown blocked (mirrors plan_is_blocked's
        short-circuit), and a residual hold on a DONE member is inert — same status gate as
        node_view, so the projection stays consistent across both layers."""
        if self.data["plans"][str(task_id)]["status"] in TERMINAL_STATUSES:
            return False
        if self.plan_is_blocked(task_id):
            return True
        for kind, nid in self._plan_inner_nodes(task_id):
            node = self._resolve(kind, nid)
            if node.get("external_hold") is not None and node["status"] == S_OPEN:
                return True
        return False

    def task_view(self, task_id: int) -> dict:
        """§3.3 task status is a projection of the 1:1 plan — never read from a task column."""
        self._require_task(task_id)
        plan = self.data["plans"][str(task_id)]
        if plan["status"] == S_DONE:
            status = S_DONE
        elif plan["status"] == S_ABANDONED:
            status = S_ABANDONED
        elif self.plan_is_blocked(task_id):
            status = S_BLOCKED
        else:
            status = S_OPEN
        t = dict(self.data["tasks"][str(task_id)])
        t["plan_status"] = plan["status"]         # the stored source
        t["status"] = status                       # the derived projection
        t["completed_at"] = plan.get("completed_at")
        t["shown_blocked"] = self.plan_shown_blocked(task_id)
        return t

    def pool(self) -> list[dict]:
        """§2 available pool (derived view): open + not claimed by any plan.
        tickets: task_id IS NULL; findings: no membership rows."""
        out = []
        for t in self.data["tickets"].values():
            if t["status"] == S_OPEN and t["task_id"] is None:
                out.append({"kind": KIND_TICKET, "id": t["id"]})
        membered = {m["finding_id"] for m in self.data["memberships"]}
        for f in self.data["findings"].values():
            # §3.5 双型：guardrail 是常驻护栏、非待收纳工作项 → 不入 pool（settlement 因此也不吸收）
            if f["status"] == S_OPEN and f["id"] not in membered and f.get("kind") != self.FINDING_GUARDRAIL:
                out.append({"kind": KIND_FINDING, "id": f["id"]})
        out.sort(key=lambda x: (x["kind"], x["id"]))
        return out

    def is_complete(self) -> bool:
        """§5.1 完成判据: every task at 终态 (已完成/已放弃)."""
        if not self.data["plans"]:
            return False
        return all(p["status"] in TERMINAL_STATUSES for p in self.data["plans"].values())

    # ── claims (§4.4 two-layer) ───────────────────────────

    def claim(self, kind: str, ref_id: int, agent: str, now: str | None = None,
              lease_seconds: int | None = DEFAULT_CLAIM_LEASE_SECONDS,
              epoch: int | None = None, covers: bool = False) -> bool:
        """Acquire a plan-level or ticket-level claim (§4.4).
        Returns True if newly acquired, False if the same agent already holds it.
        Raises E_CLAIM_HELD_BY_OTHER if a different agent HOLDS an *unexpired* claim;
        an EXPIRED claim is inert → any agent may take it over (§4.4 超时释放, §8 TTL).
        `epoch` (int seconds) is the caller-supplied clock for lease/expiry; `None` ⇒
        lease is recorded but not evaluated (preserves explicit-release-only semantics
        for callers that don't drive a clock — §4.4 expiry consults no clock inside the model).
        `lease_seconds=NO_LEASE(None)` ⇒ never expires (§8 opt-in). `covers=True` ⇒ 容器 claim：live ticket claim 沿 parent_id 覆盖无自身 claim 的子票（#347①；plan 侧 no-op）。
        E_INVALID_KIND / E_NO_SUCH_TASK / E_NO_SUCH_TICKET / E_CLAIM_LEASE_INVALID as before.
        """
        if lease_seconds is not None and lease_seconds <= 0:
            raise DpDrivenError("E_CLAIM_LEASE_INVALID", "lease_seconds 必须为正整数或 None")
        if kind == CLAIM_PLAN:
            self._require_task(ref_id)
        elif kind == CLAIM_TICKET:
            self._require_ticket(ref_id)
        else:
            raise DpDrivenError("E_INVALID_KIND", f"claim kind 必须是 {CLAIM_PLAN} | {CLAIM_TICKET}")
        existing = self._find_claim(kind, ref_id)
        if existing is None:
            self._new_claim(kind, ref_id, agent, now, lease_seconds, epoch, covers)
            return True
        if existing["agent"] == agent:
            # same holder refreshing: keep claimed_at, advance the lease clock; covers is sticky
            existing["lease_seconds"] = lease_seconds; existing["covers"] = covers or existing.get("covers", False)
            if epoch is not None:
                existing["last_seen_at"] = epoch
            return False
        if self._is_expired(existing, epoch):
            # expired ⇒ treat as free ⇒ take over by replacing the row
            self.data["claims"] = [c for c in self.data["claims"] if c is not existing]
            self._new_claim(kind, ref_id, agent, now, lease_seconds, epoch, covers)
            return True
        raise DpDrivenError("E_CLAIM_HELD_BY_OTHER",
                            f"{kind}#{ref_id} 已被 agent {existing['agent']!r} claim（未过期）")

    def _new_claim(self, kind, ref_id, agent, now, lease_seconds, epoch, covers) -> None:
        self.data["claims"].append({
            "kind": kind, "ref_id": ref_id, "agent": agent,
            "claimed_at": now or _now(),
            "last_seen_at": epoch, "lease_seconds": lease_seconds, "covers": bool(covers),
        })

    def renew(self, kind: str, ref_id: int, agent: str, epoch: int | None = None,
              lease_seconds: int | None = None) -> bool:
        """§4.4 heartbeat/lease: the holder pushes `last_seen_at` forward, extending the
        lease so an actively-thinking agent is not mistaken for dead. Returns False if no
        live claim exists (expired ⇒ None ⇒ caller should re-claim, not renew). A non-holder
        renewing a live claim → E_CLAIM_NOT_OWNER."""
        existing = self._find_claim(kind, ref_id)
        if existing is None or self._is_expired(existing, epoch):
            return False
        if existing["agent"] != agent:
            raise DpDrivenError("E_CLAIM_NOT_OWNER",
                                f"{kind}#{ref_id} 由 {existing['agent']!r} 持有，{agent!r} 无权 renew")
        existing["last_seen_at"] = epoch
        if lease_seconds is not None:
            if lease_seconds <= 0:
                raise DpDrivenError("E_CLAIM_LEASE_INVALID", "lease_seconds 必须为正整数或 None")
            existing["lease_seconds"] = lease_seconds
        return True

    def _is_expired(self, claim_row: dict, epoch: int | None) -> bool:
        """Pure derivation: expired ⇔ lease set ∧ last_seen set ∧ (epoch - last_seen) > lease.
        With epoch=None it is NOT evaluated: expiry itself consults no clock (the model's `_now()` writes timestamp TEXT only, never a decision)."""
        if epoch is None:
            return False
        lease = claim_row.get("lease_seconds")
        seen = claim_row.get("last_seen_at")
        if lease is None or seen is None:      # NO_LEASE / unrecorded clock ⇒ never expires
            return False
        return (epoch - seen) > lease

    def release(self, kind: str, ref_id: int, agent: str | None = None,
                force: bool = False) -> bool:
        """Release a claim. `force=True` (Human 特权) 或 `agent=None` 无条件释放；
        否则必须由持有人释放。缺 claim 视为 no-op (False)。§4.1 优先级抢占 = 持有人
        显式 release 而不新增第五态。"""
        if force or agent is None:
            before = len(self.data["claims"])
            self.data["claims"] = [c for c in self.data["claims"]
                                   if not (c["kind"] == kind and c["ref_id"] == ref_id)]
            return len(self.data["claims"]) != before
        existing = self._find_claim(kind, ref_id)
        if existing is None:
            return False
        if existing["agent"] != agent:
            raise DpDrivenError("E_CLAIM_NOT_OWNER",
                                f"{kind}#{ref_id} 由 {existing['agent']!r} 持有，{agent!r} 无权 release")
        self.data["claims"] = [c for c in self.data["claims"] if c is not existing]
        return True

    def claim_owner(self, kind: str, ref_id: int, epoch: int | None = None) -> str | None:
        """Holder agent, or None if there is no live (unexpired) claim (§4.4 超时释放)."""
        c = self._find_claim(kind, ref_id)
        if c is None or self._is_expired(c, epoch):
            return None
        return c["agent"]

    def list_claims(self, epoch: int | None = None) -> list[dict]:
        """Each row carries a DERIVED `expired` flag (computed at read, never stored — §3.1)."""
        out = []
        for c in sorted(self.data["claims"], key=lambda c: (c["kind"], c["ref_id"])):
            view = dict(c)
            view["expired"] = self._is_expired(c, epoch)
            out.append(view)
        return out

    # ── settlement round (§4.5) ───────────────────────────

    def settlement_run(self, name: str | None = None, now: str | None = None) -> tuple[int, list[dict]]:
        """§4.5 结算轮: 建一个特殊 task-plan 收纳 pool 中所有未解决 items，
        次序退化为主线顺序（blocks 拓扑优先，其余按 id 递增）。Plan-level claim 退化——
        用 SETTLEMENT_AGENT 哨兵，set_plan_status 对该哨兵 bypass。
        返回 (task_id, items)。空 pool → E_POOL_EMPTY。"""
        items = self.pool()
        if not items:
            raise DpDrivenError("E_POOL_EMPTY", "pool 为空，无需结算轮")
        # §4.5 (issue #371 ① 防线 3a): pool 内部 blocks 成环 → 拒绝建 Plan，
        # 绝不把拓扑排序剩余节点按编号追加当可执行顺序
        cycle = self._blocks_cycle({(it["kind"], it["id"]) for it in items})
        if cycle is not None:
            raise DpDrivenError("E_CYCLE",
                                f"结算轮 pool 内含依赖环，拒绝建 Plan: {_fmt_cycle(cycle)}")
        ordered = self._topo_order_pool(items)
        tid = self.add_task(name or f"结算轮", now=now)
        self.data["claims"].append({
            "kind": CLAIM_PLAN, "ref_id": tid, "agent": SETTLEMENT_AGENT,
            "claimed_at": now or _now(),
            "last_seen_at": None, "lease_seconds": None,   # sentinel never expires (§4.5)
        })
        for it in ordered:
            if it["kind"] == KIND_TICKET:
                self.assign_ticket(it["id"], tid)
            else:
                self.add_finding_membership(it["id"], tid)
        return tid, ordered

    # ── two-stage closeout (§5.2) ─────────────────────────

    def closeout_export_summary(self, out_path: str) -> str:
        """§5.2 步 1: 把过程图的关键结构性关系（跨 plan 依赖 / finding 多归属映射 /
        物化链路）导出为 markdown 落进同目录，供治理者查阅。
        Deterministic ordering → 相同输入两次输出字节相等。"""
        lines: list[str] = []
        dest = self.data["meta"].get("destination", "")
        lines.append("# Process summary")
        lines.append("")
        lines.append(f"- destination: {dest}")
        lines.append(f"- is_complete: {self.is_complete()}")
        lines.append("")
        lines.append("## Tasks")
        lines.append("")
        lines.append("| id | name | status | completed_at |")
        lines.append("| --- | --- | --- | --- |")
        for t in sorted(self.data["tasks"].values(), key=lambda x: x["id"]):
            tv = self.task_view(t["id"])
            lines.append(f"| {t['id']} | {t['name']} | {tv['status']} | {tv.get('completed_at') or ''} |")
        lines.append("")
        lines.append("## Cross-plan blocks (§3.6 F2 商图边)")
        lines.append("")
        lines.append("| edge_id | from (kind#id @ plan) | to (kind#id @ plan) |")
        lines.append("| --- | --- | --- |")
        for e in sorted(self.data["edges"], key=lambda x: x["id"]):
            if e["type"] != EDGE_BLOCKS:
                continue
            fplan = self._item_plan(e["from_kind"], e["from_id"])
            tplan = self._item_plan(e["to_kind"], e["to_id"])
            lines.append(
                f"| {e['id']} | {e['from_kind']}#{e['from_id']} @ {fplan if fplan is not None else '-'} | "
                f"{e['to_kind']}#{e['to_id']} @ {tplan if tplan is not None else '-'} |"
            )
        lines.append("")
        lines.append("## Finding multi-membership (§3.4)")
        lines.append("")
        lines.append("| finding_id | plans | status |")
        lines.append("| --- | --- | --- |")
        for f in sorted(self.data["findings"].values(), key=lambda x: x["id"]):
            plans = sorted(self.find_memberships(f["id"]))
            lines.append(f"| {f['id']} | {','.join(str(p) for p in plans) or '-'} | {f['status']} |")
        lines.append("")
        lines.append("## Ticket materialization (§7 Q1 derived_from_finding + parent_id + §2 ref)")
        lines.append("")
        lines.append("| ticket_id | ref | derived_from_finding | parent_id | task_id | status |")
        lines.append("| --- | --- | --- | --- | --- | --- |")
        for t in sorted(self.data["tickets"].values(), key=lambda x: x["id"]):
            lines.append(
                f"| {t['id']} | {t.get('ref') or '-'} | "
                f"{t.get('derived_from_finding') if t.get('derived_from_finding') is not None else '-'} | "
                f"{t.get('parent_id') if t.get('parent_id') is not None else '-'} | "
                f"{t['task_id'] if t['task_id'] is not None else '-'} | {t['status']} |"
            )
        lines.append("")
        lines.append("## Finding derivation (§3.5 形态② finding→finding / 形态③ finding→task)")
        lines.append("")
        lines.append("| source_finding | target_kind | target_id |")
        lines.append("| --- | --- | --- |")
        derived_rows = []
        for f in sorted(self.data["findings"].values(), key=lambda x: x["id"]):
            if f.get("derived_from_finding") is not None:
                derived_rows.append((f["derived_from_finding"], KIND_FINDING, f["id"]))
        for t in sorted(self.data["tasks"].values(), key=lambda x: x["id"]):
            if t.get("derived_from_finding") is not None:
                derived_rows.append((t["derived_from_finding"], KIND_TASK, t["id"]))
        for src, kind, tid in sorted(derived_rows, key=lambda r: (r[0], r[1], r[2])):
            lines.append(f"| {src} | {kind} | {tid} |")
        lines.append("")
        # §3.5 双型：护栏型内容是天然持久的决策，须随 closeout 提升为 durable 记录（ADR/架构页），
        # 而非随 carrier 删除——这一节把"carrier 内常驻、收口时毕业"落成可被治理者消费的清单。
        lines.append("## Guardrail findings / 护栏型发现 (§3.5 — promote to durable decision record)")
        lines.append("")
        lines.append("| finding_id | status | md_path |")
        lines.append("| --- | --- | --- |")
        for f in sorted(self.data["findings"].values(), key=lambda x: x["id"]):
            if f.get("kind") == self.FINDING_GUARDRAIL:
                lines.append(f"| {f['id']} | {f['status']} | {f.get('md_path') or '-'} |")
        lines.append("")
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines))
        return out_path

    def closeout_verify_governed(self, marker_path: str | None = None) -> dict:
        """§5.2 步 2 门：治理完成 = 存在 .governed.json marker（由 zj-docs-ontology
        侧写入）。校验 is_complete() + marker 存在 + schema 合理。返回 marker payload；
        任一失败抛 DpDrivenError。"""
        if not self.is_complete():
            raise DpDrivenError("E_NOT_COMPLETE", "closeout 前所有 task 必须到终态（§5.1）")
        path = marker_path or self._default_marker_path()
        if not os.path.exists(path):
            raise DpDrivenError("E_CLOSEOUT_NOT_GOVERNED",
                                f"未找到治理 marker: {path}（zj-docs-ontology 完成时应写入）")
        with open(path, encoding="utf-8") as fh:
            try:
                payload = json.loads(fh.read())
            except json.JSONDecodeError as e:
                raise DpDrivenError("E_CLOSEOUT_MARKER_MALFORMED", f"{path}: {e}")
        if not isinstance(payload, dict) or "governed_at" not in payload:
            raise DpDrivenError("E_CLOSEOUT_MARKER_MALFORMED",
                                f"{path} 缺 governed_at 字段")
        return payload

    def closeout_delete_carrier(self, force: bool = False,
                                marker_path: str | None = None,
                                receipt_path: str | None = None) -> str:
        """§5.2 步 3: 顺序门 (a) is_complete + governed marker（先跑 verify），
        (b) 显式 force。删除 sqlite 与 sidecar (.lock/.sqlite-wal/.sqlite-shm)。
        返回被删的 carrier 路径。"""
        self.closeout_verify_governed(marker_path)
        # #352 fork-on-closeout: an open item must have a live successor before deletion.
        # No open items ⇒ no receipt required (backward compatible with existing runs).
        payload = self.closeout_verify_carry(receipt_path)
        if not force:
            raise DpDrivenError("E_CLOSEOUT_CONFIRM_REQUIRED",
                                "删除 sqlite 是终结动作，需显式 force=True")
        db = self.db_path
        for suffix in ("", "-wal", "-shm", ".lock"):
            p = db + suffix
            if os.path.exists(p):
                os.remove(p)
        # The consumed receipt is process bookkeeping (ADR 0010): provenance already lives
        # in the successor's meta.carry_from / meta.carry_id_map, written at fork time.
        receipt = receipt_path or self._default_receipt_path()
        if os.path.exists(receipt):
            os.remove(receipt)
        return db

    def closeout_open_ids(self) -> dict:
        """#352: derive the open-item set that needs a successor (open finding incl.
        guardrail + open ticket). Pure read; no stored 'open count' (§3.1 anti-drift)."""
        return {
            # D4: guardrail is a standing boundary fact that exits via promote-to-decision-record,
            # never via fork — excluding it here prevents a permanent E_OPEN_ITEMS_UNCARRIED.
            "findings": sorted(int(f["id"]) for f in self.data["findings"].values()
                               if f["status"] == S_OPEN
                               and f.get("kind") != self.FINDING_GUARDRAIL),
            "tickets": sorted(int(t["id"]) for t in self.data["tickets"].values()
                              if t["status"] == S_OPEN),
        }

    def open_items_advisory(self) -> dict:
        """#352 §3.6: derived advisory for `complete-check` — live state stays visible
        without changing the §5.1 completion predicate. Pure read (§3.1 anti-drift).
        Deliberately INCLUDES guardrail findings (unlike `closeout_open_ids`, the carry
        gate): observability and gating are different consumers — a guardrail is live
        state even though its exit is promote-to-decision-record, not fork."""
        adv = {
            "findings": sorted(int(f["id"]) for f in self.data["findings"].values()
                               if f["status"] == S_OPEN
                               and f.get("kind") != self.FINDING_GUARDRAIL),
            "tickets": sorted(int(t["id"]) for t in self.data["tickets"].values()
                              if t["status"] == S_OPEN),
            "guardrails": sorted(int(f["id"]) for f in self.data["findings"].values()
                                 if f["status"] == S_OPEN
                                 and f.get("kind") == self.FINDING_GUARDRAIL),
        }
        return {"total": sum(len(v) for v in adv.values()), **adv}

    def closeout_fork(self, successor_path: str, now: str | None = None) -> dict:
        """#352 step 2: copy the OPEN layer-2 state into a same-directory successor carrier.

        Only open findings (observation AND guardrail) and open tickets are carried;
        terminal nodes, tasks/plans, claims and all sidecars stay with the old run.
        Every internal pointer whose target is NOT carried becomes NULL and is recorded in
        `dropped.refs` — never a dangling stored id (validate() would reject it).
        Returns the receipt payload; the JSON file is written next to the source carrier.
        """
        if not self.is_complete():
            raise DpDrivenError("E_NOT_COMPLETE", "closeout 前所有 task 必须到终态（§5.1）")
        if os.path.dirname(os.path.abspath(successor_path)) != os.path.dirname(os.path.abspath(self.db_path)):
            raise DpDrivenError("E_CARRY_DIR_MISMATCH", "successor 必须与源库同目录（D8）")
        # §3.2/§5.2/#352 (issue #371 ②): 已放弃前驱 + open 被搬运依赖，丢弃该边会让依赖在后继库
        # 凭空失阻塞（A 永不满足却被抹成无阻塞）→ 暂停交接，写任何状态前先拒。
        unmet = self._carry_unmet_deps()
        if unmet:
            raise DpDrivenError(
                "E_CARRY_UNMET_DEP",
                f"fork 会丢弃未满足的已放弃前置边，交接暂停（先处置依赖/前驱再续）: "
                f"{[{'edge': u['edge_id'], 'prereq': u['prereq'], 'dependent': u['dependent']} for u in unmet]}")
        if os.path.exists(successor_path):
            # D3 recovery path: a re-fork must idempotently overwrite the receipt and the
            # successor's carried state — but ONLY while the successor is still sealed
            # (no writes slipped in) AND descends from this very source (lineage check
            # prevents clobbering an unrelated carrier). Unsealed ⇒ delete already
            # succeeded; overwriting then would resurrect deleted history.
            try:
                prior = DpDriven.open(successor_path)
                prior_meta = prior.data["meta"]
                prior_sealed = is_carry_sealed(prior_meta)
                prior_lineage = prior_meta.get("carry_from") == os.path.basename(self.db_path)
            except Exception as exc:                      # unreadable/corrupt ⇒ not overwritable
                raise DpDrivenError("E_CARRY_SUCCEEDED_EXISTS",
                                    f"successor 已存在且不可读: {exc}") from exc
            if not (prior_sealed and prior_lineage):
                raise DpDrivenError("E_CARRY_SUCCEEDED_EXISTS",
                                    f"successor 已存在且不可覆盖（须 sealed 且同血统）: {successor_path}")
            for suffix in ("", "-wal", "-shm"):           # clean rebuild, no stale rows
                p = successor_path + suffix
                if os.path.exists(p):
                    os.remove(p)

        open_ids = self.closeout_open_ids()
        carried_f = sorted(open_ids["findings"])
        carried_t = sorted(open_ids["tickets"])
        fmap = {src: dst for dst, src in enumerate(carried_f)}
        tmap = {src: dst for dst, src in enumerate(carried_t)}
        guardrails = sorted(int(f["id"]) for f in self.data["findings"].values()
                            if f.get("kind") == self.FINDING_GUARDRAIL)
        dropped: dict[str, list] = {"edges": [], "memberships": [], "refs": []}

        succ = carrier.empty_data()
        succ["meta"] = {
            "destination": "",
            "version": self.data["meta"].get("version", "1"),
            "created_at": now or _now(),
            "carry_from": os.path.basename(self.db_path),
            "carry_id_map": {
                "finding": {str(dst): src for src, dst in fmap.items()},
                "ticket": {str(dst): src for src, dst in tmap.items()},
            },
            "carry_sealed": True,
        }
        for src in carried_f:
            row = dict(self.data["findings"][str(src)])
            row["id"] = fmap[src]
            for field in ("derived_from_finding",):
                old = row.get(field)
                row[field] = fmap[old] if old in fmap else None
                if old is not None and old not in fmap:
                    dropped["refs"].append({"kind": KIND_FINDING, "id": fmap[src],
                                            "field": field, "was": old})
            succ["findings"][str(fmap[src])] = row
        for src in carried_t:
            row = dict(self.data["tickets"][str(src)])
            row["id"] = tmap[src]
            for field, mapping in (("task_id", {}), ("derived_from_finding", fmap),
                                   ("parent_id", tmap)):
                old = row.get(field)
                if old is None:
                    continue
                if field == "task_id":
                    row[field] = None              # tasks never cross generations
                    dropped["refs"].append({"kind": KIND_TICKET, "id": tmap[src],
                                            "field": field, "was": old})
                elif old in mapping:
                    row[field] = mapping[old]
                else:
                    row[field] = None
                    dropped["refs"].append({"kind": KIND_TICKET, "id": tmap[src],
                                            "field": field, "was": old})
            succ["tickets"][str(tmap[src])] = row
        for e in sorted(self.data["edges"], key=lambda x: x["id"]):
            if e["type"] != EDGE_BLOCKS:
                continue
            src = (e["from_kind"], e["from_id"])
            dst = (e["to_kind"], e["to_id"])
            pair = (self._carried_id(src, fmap, tmap), self._carried_id(dst, fmap, tmap))
            if pair[0] is None or pair[1] is None:
                dropped["edges"].append({"id": e["id"], "from": src, "to": dst})
                continue
            succ["edges"].append({
                "id": len(succ["edges"]), "type": EDGE_BLOCKS,
                "from_kind": src[0], "from_id": pair[0],
                "to_kind": dst[0], "to_id": pair[1],
            })
        for m in self.data["memberships"]:
            if m["finding_id"] not in fmap:       # guardrail / terminal finding not carried
                dropped["memberships"].append(dict(m))

        succ_model = DpDriven(successor_path, succ)
        succ_model.save()
        receipt = {
            "forked_at": now or _now(),
            "source": os.path.basename(self.db_path),
            "successor": os.path.basename(successor_path),
            "id_map": {
                "finding": {str(src): dst for src, dst in fmap.items()},
                "ticket": {str(src): dst for src, dst in tmap.items()},
            },
            "source_open_at_fork": open_ids,
            "carried_open": {
                "findings": [fmap[s] for s in carried_f],
                "tickets": [tmap[s] for s in carried_t],
            },
            "promoted_guardrails": guardrails,
            "dropped": dropped,
        }
        receipt_path = self._default_receipt_path()
        with open(receipt_path, "w", encoding="utf-8") as fh:
            json.dump(receipt, fh, ensure_ascii=False, indent=2)
        return receipt

    @staticmethod
    def _carried_id(ref: tuple[str, int], fmap: dict, tmap: dict) -> int | None:
        kind, nid = ref
        mapping = fmap if kind == KIND_FINDING else tmap if kind == KIND_TICKET else None
        return mapping.get(nid) if mapping is not None else None

    def closeout_verify_carry(self, receipt_path: str | None = None) -> dict | None:
        """#352 gate: if open items exist, a receipt must carry all of them.
        Comparison uses the FORK-TIME snapshot as baseline: a subset at delete time is
        fine (items disposed after fork); a snapshot-outsider is E_OPEN_ITEMS_ADDED_AFTER_FORK.
        No open items ⇒ no receipt needed (backward compatible)."""
        open_ids = self.closeout_open_ids()
        if not open_ids["findings"] and not open_ids["tickets"]:
            return None
        path = receipt_path or self._default_receipt_path()
        if not os.path.exists(path):
            raise DpDrivenError("E_OPEN_ITEMS_UNCARRIED", f"open 项未搬运，缺 receipt: {path}")
        with open(path, encoding="utf-8") as fh:
            try:
                receipt = json.loads(fh.read())
            except json.JSONDecodeError as e:
                raise DpDrivenError("E_OPEN_ITEMS_UNCARRIED", f"receipt 非法 JSON: {e}")
        snap = receipt.get("source_open_at_fork") or {}
        carried = receipt.get("carried_open") or {}
        imap = receipt.get("id_map") or {}
        expected = {
            "findings": sorted(int(imap.get("finding", {}).get(str(i)))
                               for i in snap.get("findings", [])),
            "tickets": sorted(int(imap.get("ticket", {}).get(str(i)))
                              for i in snap.get("tickets", [])),
        }
        actual = {
            "findings": sorted(int(i) for i in carried.get("findings", [])),
            "tickets": sorted(int(i) for i in carried.get("tickets", [])),
        }
        if actual != expected:
            raise DpDrivenError("E_OPEN_ITEMS_UNCARRIED",
                                f"receipt 搬运集合与 fork 快照映射不符: {actual} != {expected}")
        for kind in ("findings", "tickets"):
            if any(i not in snap.get(kind, []) for i in open_ids[kind]):
                raise DpDrivenError("E_OPEN_ITEMS_ADDED_AFTER_FORK",
                                    f"fork 后出现快照外的新 open {kind}: {open_ids[kind]}")
        return receipt

    def _default_receipt_path(self) -> str:
        base = self.db_path
        for ext in (".sqlite", ".sqlite3", ".db"):
            if base.endswith(ext):
                base = base[: -len(ext)]
                break
        return base + ".successor.json"

    def _default_marker_path(self) -> str:
        base = self.db_path
        for ext in (".sqlite", ".sqlite3", ".db"):
            if base.endswith(ext):
                base = base[: -len(ext)]
                break
        return base + ".governed.json"

    # ── invariants ────────────────────────────────────────

    def validate(self) -> list[str]:
        """Mechanical checks of the §3 invariants. Returns a list of violation strings
        (empty = consistent). The blocked-derivation and single-source rules are asserted
        positively by tests; here we catch structural drift (dangling refs, illegal stored
        status, plan↔task 1:1 breach)."""
        errs: list[str] = []
        for tid in self.data["tasks"]:
            if tid not in self.data["plans"]:
                errs.append(f"E_PLAN_NOT_1TO1: task {tid} 没有对应 task_plan")
        for tid in self.data["plans"]:
            if tid not in self.data["tasks"]:
                errs.append(f"E_PLAN_NOT_1TO1: task_plan {tid} 没有对应 task")
        for p in self.data["plans"].values():
            if p["status"] not in STORED_STATUSES:
                errs.append(f"E_INVALID_STATUS: task_plan {p['task_id']}.status={p['status']!r} 非法")
        for kind, table in ((KIND_FINDING, "findings"), (KIND_TICKET, "tickets")):
            for n in self.data[table].values():
                if n["status"] not in STORED_STATUSES:
                    errs.append(f"E_INVALID_STATUS: {kind} {n['id']}.status={n['status']!r} 非法")
        for t in self.data["tickets"].values():
            if t["task_id"] is not None and str(t["task_id"]) not in self.data["tasks"]:
                errs.append(f"E_REF_MISSING: ticket {t['id']} 归属不存在的 task {t['task_id']}")
            if t["derived_from_finding"] is not None and str(t["derived_from_finding"]) not in self.data["findings"]:
                errs.append(f"E_REF_MISSING: ticket {t['id']} derived_from_finding 指向不存在的 finding")
            if t["parent_id"] is not None and str(t["parent_id"]) not in self.data["tickets"]:
                errs.append(f"E_REF_MISSING: ticket {t['id']} parent 指向不存在的 ticket")
        for m in self.data["memberships"]:
            if str(m["finding_id"]) not in self.data["findings"]:
                errs.append(f"E_REF_MISSING: membership 指向不存在的 finding {m['finding_id']}")
            if str(m["task_id"]) not in self.data["tasks"]:
                errs.append(f"E_REF_MISSING: membership 指向不存在的 task {m['task_id']}")
        # §3.5 form-②③ provenance: finding.derived_from_finding and task.derived_from_finding
        # must reference an existing finding (E_REF_MISSING).
        for kind, table in (("finding", "findings"), ("task", "tasks")):
            for n in self.data[table].values():
                src = n.get("derived_from_finding")
                if src is not None and str(src) not in self.data["findings"]:
                    errs.append(f"E_REF_MISSING: {kind} {n['id']}.derived_from_finding "
                                f"指向不存在的 finding {src}")
        for e in self.data["edges"]:
            if e["type"] not in EDGE_TYPES:
                errs.append(f"E_INVALID_EDGE_TYPE: edge {e['id']}.type={e['type']!r} 不支持")
            # §3.5 双型：guardrail 永不 `已完成`，作 blocks 前驱会造成下游永久阻塞 → 一致性违例
            if e["type"] == EDGE_BLOCKS and e["from_kind"] == KIND_FINDING:
                _frow = self.data["findings"].get(str(e["from_id"]))
                if _frow is not None and _frow.get("kind") == self.FINDING_GUARDRAIL:
                    errs.append(f"E_GUARDRAIL_NOT_PREREQ: 护栏型 finding {e['from_id']} "
                                f"不得作 edge {e['id']} 的 blocks 前驱（§3.5，永不完成）")
            for kind, nid in ((e["from_kind"], e["from_id"]), (e["to_kind"], e["to_id"])):
                try:
                    self._resolve(kind, nid)
                except DpDrivenError:
                    errs.append(f"E_EDGE_ENDPOINT_MISSING: edge {e['id']} 端点 {kind}#{nid} 不存在")
        seen_claim: set[tuple[str, int]] = set()
        for c in self.data["claims"]:
            key = (c["kind"], c["ref_id"])
            if key in seen_claim:
                errs.append(f"E_DUP_CLAIM: {c['kind']}#{c['ref_id']} 重复 claim")
            seen_claim.add(key)
            if c["kind"] == CLAIM_PLAN:
                if str(c["ref_id"]) not in self.data["tasks"]:
                    errs.append(f"E_CLAIM_REF_MISSING: plan claim → 不存在的 task {c['ref_id']}")
            elif c["kind"] == CLAIM_TICKET:
                if str(c["ref_id"]) not in self.data["tickets"]:
                    errs.append(f"E_CLAIM_REF_MISSING: ticket claim → 不存在的 ticket {c['ref_id']}")
            else:
                errs.append(f"E_CLAIM_KIND: 未知 claim.kind={c['kind']!r}")
            ls = c.get("lease_seconds")
            if ls is not None and (not isinstance(ls, int) or ls <= 0):
                errs.append(f"E_CLAIM_LEASE_INVALID: {c['kind']}#{c['ref_id']} lease_seconds={ls!r} 非法")
        # §3.2/§4.5 (issue #371 ① 防线 2): 存量库（fork / 手改带入）含环 → 结构违例
        cycle = self._blocks_cycle()
        if cycle is not None:
            errs.append(f"E_CYCLE: blocks 依赖成环 {_fmt_cycle(cycle)}")
        return errs

    # ── helpers ───────────────────────────────────────────

    def _plan_inner_nodes(self, task_id: int) -> set[tuple[str, int]]:
        nodes: set[tuple[str, int]] = set()
        for t in self.data["tickets"].values():
            if t["task_id"] == task_id:
                nodes.add((KIND_TICKET, t["id"]))
        for m in self.data["memberships"]:
            if m["task_id"] == task_id:
                nodes.add((KIND_FINDING, m["finding_id"]))
        return nodes

    def _find_claim(self, kind: str, ref_id: int) -> dict | None:
        for c in self.data["claims"]:
            if c["kind"] == kind and c["ref_id"] == ref_id:
                return c
        return None

    def _require_claim_free_or_mine(self, kind: str, ref_id: int, agent: str, epoch: int | None = None) -> None:
        """§4.4 gate: free/same-holder/settlement/EXPIRED ⇒ allowed; another live holder → E_CLAIM_HELD_BY_OTHER; #347① free ticket under a live container ancestor is reserved."""
        existing = self._find_claim(kind, ref_id)
        if existing is not None and (existing["agent"] == agent
                                     or (kind == CLAIM_PLAN and existing["agent"] == SETTLEMENT_AGENT)):
            # same holder (live or expired) or the settlement-plan sentinel ⇒ always allowed
            return
        if existing is not None and not self._is_expired(existing, epoch):
            # another holder's claim is still live ⇒ reserved
            raise DpDrivenError("E_CLAIM_HELD_BY_OTHER", f"{kind}#{ref_id} 由 {existing['agent']!r} 持有，{agent!r} 无权改写")
        # No direct claim, or an EXPIRED (inert) one → free-ticket path. #371⑥: an expired
        # direct claim no longer masks the container reservation — it falls through here too,
        # so a stale row cannot let a third party write a ticket a live container still holds.
        container = self.container_owner(ref_id, epoch) if kind == CLAIM_TICKET else None
        if container is not None and container != agent:
            raise DpDrivenError("E_CLAIM_HELD_BY_OTHER", f"{kind}#{ref_id} 由容器祖先 {container!r} 保留，{agent!r} 无权改写")

    def _item_plan(self, kind: str, node_id: int) -> int | None:
        """Return the task_id an item currently belongs to (ticket.owner / first membership)."""
        if kind == KIND_TICKET:
            return self._require_ticket(node_id).get("task_id")
        plans = self.find_memberships(node_id)
        return plans[0] if plans else None

    def _topo_order_pool(self, items: list[dict]) -> list[dict]:
        """§4.5 结算轮次序：blocks 拓扑优先，剩余按 (kind=ticket-first, id) 递增。
        使用 Kahn 分层；只考虑 pool 内部边（in-pool from & to）。"""
        ids = {(it["kind"], it["id"]) for it in items}
        indeg = {k: 0 for k in ids}
        adj: dict[tuple, list[tuple]] = {k: [] for k in ids}
        for e in self.data["edges"]:
            if e["type"] != EDGE_BLOCKS:
                continue
            src = (e["from_kind"], e["from_id"])
            dst = (e["to_kind"], e["to_id"])
            if src in ids and dst in ids:
                adj[src].append(dst)
                indeg[dst] += 1
        def order_key(k: tuple) -> tuple:
            # ticket before finding at same "level"; then by id
            return (0 if k[0] == KIND_TICKET else 1, k[1])
        ready = sorted([k for k, d in indeg.items() if d == 0], key=order_key)
        out: list[dict] = []
        by_id = {("ticket", it["id"]): it for it in items if it["kind"] == KIND_TICKET}
        by_id.update({("finding", it["id"]): it for it in items if it["kind"] == KIND_FINDING})
        visited: set[tuple] = set()
        while ready:
            cur = ready.pop(0)
            out.append(by_id[cur])
            visited.add(cur)
            for nxt in adj[cur]:
                indeg[nxt] -= 1
                if indeg[nxt] == 0:
                    ready.append(nxt)
            ready.sort(key=order_key)
        leftover = sorted([it for it in items if (it["kind"], it["id"]) not in visited],
                          key=lambda it: order_key((it["kind"], it["id"])))
        out.extend(leftover)
        return out

    def _require_task(self, task_id: int) -> dict:
        t = self.data["tasks"].get(str(task_id))
        if t is None:
            raise DpDrivenError("E_NO_SUCH_TASK", f"task {task_id} 不存在")
        return t

    def _require_finding(self, finding_id: int) -> dict:
        f = self.data["findings"].get(str(finding_id))
        if f is None:
            raise DpDrivenError("E_NO_SUCH_FINDING", f"finding {finding_id} 不存在")
        return f

    def _require_ticket(self, ticket_id: int) -> dict:
        t = self.data["tickets"].get(str(ticket_id))
        if t is None:
            raise DpDrivenError("E_NO_SUCH_TICKET", f"ticket {ticket_id} 不存在")
        return t

    def _require_layer2_node(self, kind: str, node_id: int) -> dict:
        if kind == KIND_TICKET:
            return self._require_ticket(node_id)
        if kind == KIND_FINDING:
            return self._require_finding(node_id)
        raise DpDrivenError("E_INVALID_KIND", f"未知 layer-2 节点类型: {kind}")

    # ── orchestration input helpers (read-only; Phase-3a optimizer) ──
    # Appended at EOF so every existing `basename.py:line` anchor above stays valid.

    def in_flight_plans(self, epoch: int | None = None) -> list[int]:
        """§4.2 optimizer 输入：未到终态、非结算哨兵（§4.5）、且持有一条 **live CLAIM_PLAN** 的
        in-flight plan = 可被热插目标。#371⑤：§4.2 要求热插目标必须有有效 Plan Claim，故未认领
        或租约已过期的 plan 被剔除。`epoch=None` ⇒ 不评估过期（仅要求存在认领行），无时钟处保持
        确定性。纯只读，不新增存储列（不违反 §3.1 状态单一源）。"""
        out = []
        for tid, p in self.data["plans"].items():
            if p["status"] != S_OPEN:
                continue
            if self._is_settlement_plan(int(tid)):
                continue
            claim = self._find_claim(CLAIM_PLAN, int(tid))
            if claim is None or self._is_expired(claim, epoch):
                continue
            out.append(int(tid))
        return sorted(out)

    def _is_settlement_plan(self, task_id: int) -> bool:
        c = self._find_claim(CLAIM_PLAN, task_id)
        return bool(c and c["agent"] == SETTLEMENT_AGENT)

    # Appended at EOF (per the file convention) so no existing `basename.py:line` anchor shifts.
    def closeout_audit_corpus(self, marker_payload: dict | None) -> dict:
        """§5.2 (ADVISORY, non-gating): cross-check the marker's self-declared `corpus` against
        the .md files actually present in the carrier directory. NEVER raises / never blocks
        closeout — dp-driven reads only its own carrier dir (§5.4), so this is a LOCAL consistency
        signal, distinct from the ontology-owned UNGOVERNED_CORPUS (which needs the target docs map).
        Basename-normalized so relative/absolute path forms compare equally (Q1)."""
        carrier_dir = os.path.dirname(os.path.abspath(self.db_path))
        on_disk = ({f for f in os.listdir(carrier_dir) if f.endswith(".md")}
                   if os.path.isdir(carrier_dir) else set())
        declared = marker_payload.get("corpus") if isinstance(marker_payload, dict) else None
        sig = {"consistent": True, "missing_on_disk": [], "undeclared_md": []}
        if declared is None:
            sig["corpus_absent"] = True
        else:
            d = {os.path.basename(p) for p in declared}
            sig["missing_on_disk"] = sorted(b for b in d if b not in on_disk)
            sig["undeclared_md"] = sorted(m for m in on_disk if m not in d)
        sig["consistent"] = not (sig["missing_on_disk"] or sig["undeclared_md"]
                                 or sig.get("corpus_absent", False))
        return sig

    # Appended at EOF (per the file convention) so no existing `basename.py:line` anchor shifts.
    # #347 ② · release 判别码 —— observability，非缺陷：`release() -> bool` 的幂等语义保留
    # (True=释放了一条在租 claim / False=无状态可释放)，wrong-owner 仍抛 E_CLAIM_NOT_OWNER。
    # 三者本就可在调用方区分（True / False / raise），本方法只把「判别」显式化为业务码，免去
    # 调用方靠 True/False 约定反推。返回值取模块级常量 RELEASE_OUTCOME_*（见文件末尾，对齐
    # CLAIM_PLAN/S_DONE 的模块级约定），置于 EOF 以守住 `dp_driven_model.py:34-61` 与
    # `:507/:526/:533/:544/:785/:806` 全部 file:line 锚点零漂移。
    def claim_release_reason(self, kind: str, ref_id: int, agent: str | None = None,
                             force: bool = False) -> str:
        """纯只读判别 `release(kind, ref_id, agent, force)` 将落到哪个结局，返回一个
        RELEASE_OUTCOME_* 业务码，绝不改状态、绝不抛 not-owner。

        分支谓词与 `release()` (dp_driven_model.py:507) 逐字镜像：`release()` 仍保留其
        bool 返回与 E_CLAIM_NOT_OWNER 抛出语义（见 #327 对账），本方法只是把同一判据
        的第二种消费形态（不 try/except 即可判别）暴露出来。二者一致性由
        `test_dp_driven_claim.py::ReleaseOutcomeDiscrimination` 的漂移锁（对全矩阵断言
        reason ↔ release 行为一致）守死，非靠注释。不校验 kind——与 release() 一样对未知
        kind 视作无 claim → NO_CLAIM。"""
        existing = self._find_claim(kind, ref_id)
        if existing is None:
            return RELEASE_OUTCOME_NO_CLAIM
        if force or agent is None or existing["agent"] == agent:
            return RELEASE_OUTCOME_RELEASED
        return RELEASE_OUTCOME_NOT_OWNER

    # ── #347① 容器 claim：derived container_owner（不落新列） ──────────
    def container_owner(self, ticket_id: int, epoch: int | None = None) -> str | None:
        """#347① 只读派生：返回沿 `parent_id` 上溯、**最近一个仍 live 且 opt-in `covers`**
        的祖先 ticket claim 的持有者，否则 None。

        容器 = 一张被 `covers=True` claim 的**父 ticket**；其 live 租约覆盖 fan-out 子树，
        使持有者免逐片 claim/renew 即可独占整棵 fan-out。判据全部**读时派生**，容器覆盖本身
        **不落新列**——沿既有 `parent_id`（ticket 列）+ claim 表 `covers` 旗标计算（§3.1/§3.2
        反漂移）。「仅覆盖无自身 claim 的子票」由调用方 `existing is None` 保证；子票若有他人
        live 自身 claim，容器不抢占（见 `_require_claim_free_or_mine`）。plan 层不进入本方法
        → §4.4「两层 claim 独立」仍成立，容器语义只发生在 **ticket 层内部**。环防御：visited 集合。"""
        seen: set[int] = set()
        node = self._require_ticket(ticket_id)
        parent_id = node.get("parent_id")
        while parent_id is not None and parent_id not in seen:
            seen.add(parent_id)
            row = self.data["tickets"].get(str(parent_id))
            if row is None:
                break
            c = self._find_claim(CLAIM_TICKET, parent_id)
            if c is not None and c.get("covers") and not self._is_expired(c, epoch):
                return c["agent"]
            parent_id = row.get("parent_id")
        return None

    # Appended at EOF (per the file convention) so no `basename.py:line` anchor ABOVE it shifts.
    # #348 ② · marker 治理抓手 —— advisory，非 gating：`closeout_audit_provenance` 只读 marker
    # payload 里的可选 `audit_ref`（ontology 报告路径/URL/hash），给事后复核一个独立于「marker 仅
    # 存在」的证据面。门仍是 `is_complete + marker 存在 + governed_at`——`audit_ref` 缺失不新增错误码、
    # 不改 exit code，`closeout delete --force` 照删。值对本 skill 不透明：dp-driven 绝不重算/核验
    # hash（那会把两 skill 的 hash 规则耦合、破坏 §5.4 边界），只回声呈现。
    def closeout_audit_provenance(self, marker_payload: dict | None) -> dict:
        """§5.2 (ADVISORY, non-gating) #348 ②: surface the marker's optional ontology-report handle.
        Reads only the payload — no file, no `docs/` (§5.4). Mirrors `closeout_audit_corpus`: never
        raises, never blocks. `declared` = the key was present (even if not a usable string);
        `handle_present` = a non-empty string usable for post-hoc tracing."""
        payload = marker_payload if isinstance(marker_payload, dict) else {}
        declared = "audit_ref" in payload
        raw = payload.get("audit_ref")
        ref = raw if isinstance(raw, str) else None
        return {"declared": declared, "audit_ref": ref, "handle_present": bool(ref)}

    # ── §3.2/§4.5 依赖环闸门 (issue #371 ①) ───────────────────────
    # blocks 图必须是 DAG。以下只读 helper 供 add_blocks / validate / settlement_run 复用；
    # 追加于类末尾，不推移上方任一 `basename.py:line` 锚点。
    def _blocks_adj(self, nodes=None) -> dict:
        """有向 blocks 邻接表 (kind,id)→[targets]。给定 `nodes` 时只保留两端都在其中的边
        （pool 内子图）。"""
        adj: dict = {}
        for e in self.data["edges"]:
            if e["type"] != EDGE_BLOCKS:
                continue
            src = (e["from_kind"], e["from_id"])
            dst = (e["to_kind"], e["to_id"])
            if nodes is not None and (src not in nodes or dst not in nodes):
                continue
            adj.setdefault(src, []).append(dst)
            adj.setdefault(dst, [])
        return adj

    def _blocks_path(self, src: tuple, dst: tuple):
        """现有 blocks 边中 src→…→dst 的一条有向路径（含两端），不可达返回 None。
        add_blocks 用它判断「加 from→to 前，to 是否已能到达 from」——能则新边成环。"""
        adj = self._blocks_adj()
        prev: dict = {}
        seen = {src}
        stack = [src]
        while stack:
            cur = stack.pop()
            if cur == dst:
                path = [cur]
                while path[-1] != src:
                    path.append(prev[path[-1]])
                return list(reversed(path))
            for nxt in adj.get(cur, []):
                if nxt not in seen:
                    seen.add(nxt)
                    prev[nxt] = cur
                    stack.append(nxt)
        return None

    def _blocks_cycle(self, nodes=None):
        """blocks 子图（全图或 `nodes` 内）中的一个环 [n, …, n]（首尾同节点），无环返回 None。
        迭代三色 DFS；GRAY 回边即环。"""
        adj = self._blocks_adj(nodes)
        WHITE, GRAY, BLACK = 0, 1, 2
        color: dict = {}
        for root in adj:
            if color.get(root, WHITE) != WHITE:
                continue
            color[root] = GRAY
            path = [root]
            stack = [(root, iter(adj[root]))]
            while stack:
                node, it = stack[-1]
                advanced = False
                for nxt in it:
                    state = color.get(nxt, WHITE)
                    if state == GRAY:
                        return path[path.index(nxt):] + [nxt]
                    if state == WHITE:
                        color[nxt] = GRAY
                        path.append(nxt)
                        stack.append((nxt, iter(adj.get(nxt, []))))
                        advanced = True
                        break
                if not advanced:
                    color[node] = BLACK
                    stack.pop()
                    path.pop()
        return None

    def _carry_unmet_deps(self) -> list:
        """#371 ②: 列出 fork 会丢弃、且会把某个 open 被搬运依赖从「已放弃前驱」上错误解开的 blocks 边。
        命中条件：前驱 src 不在被搬运集合（=终态）且 status==已放弃；依赖 dst 被搬运（=open）。
        已完成前驱的丢弃合法（§3.2 前置已满足），故不计。只读，供 closeout_fork 写前拒用。"""
        open_ids = self.closeout_open_ids()
        carried = {("finding", i) for i in open_ids["findings"]}
        carried |= {("ticket", i) for i in open_ids["tickets"]}
        unmet: list = []
        for e in self.data["edges"]:
            if e["type"] != EDGE_BLOCKS:
                continue
            src = (e["from_kind"], e["from_id"])
            dst = (e["to_kind"], e["to_id"])
            if src in carried or dst not in carried:
                continue
            row = self._resolve(src[0], src[1])
            if row["status"] != S_ABANDONED:
                continue
            unmet.append({"edge_id": e["id"], "prereq": src,
                          "prereq_status": row["status"], "dependent": dst})
        return unmet


# #347 ② · release 结局判别码（字符串业务码收成模块级常量，禁字面量散落；测试断言同样
# 引用本组常量）。置于类之后 / 文件末尾是为避免推移上方任一 `basename.py:line` 锚点；
# claim_release_reason 在运行期按全局名解析它们（类定义顺序无关）。
RELEASE_OUTCOME_RELEASED = "released"     # 有一条在租 claim 被释放
RELEASE_OUTCOME_NO_CLAIM = "no_claim"     # 无状态可释放（幂等 no-op，release 返回 False）
RELEASE_OUTCOME_NOT_OWNER = "not_owner"   # 被拒：他人持有（release 侧抛 E_CLAIM_NOT_OWNER）


# §3.2/§4.5 (issue #371 ①): 依赖环路径的可读串（如 `ticket:0 → ticket:1 → ticket:0`），
# 供 add_blocks / validate / settlement_run 的 E_CYCLE 复用。置于文件末尾不推移上方锚点。
def _fmt_cycle(nodes) -> str:
    return " → ".join(f"{kind}:{nid}" for kind, nid in nodes)
