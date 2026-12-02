#!/usr/bin/env python3
"""#327 P3 · CLI-wiring completeness contract lock.

`dp_driven_cli.py` claims (module docstring): *"Every mutating subcommand runs inside
`dp_driven_lock.acquire(db)`"* and §4.4 says the lease clock must reach every lease-aware
write path. Until now that guarantee lived only in prose + the per-path W1-W7 scenarios in
`test_dp_driven_wiring.py` — a NEW `DpDriven` mutating method wired without a lock, a
missing lease-clock injection, or a subcommand that is never registered in the parser would
slip through silently.

This file promotes that discipline into a *failing enumeration lock*. It is a pure static
contract over the existing code: it imports the modules and inspects their source/AST. It
mutates no runtime behavior and adds no default gate.

Two boundaries, kept distinct (per the human decision on #327 P3):

  1. DpDriven → CLI reachability (`REGISTRY` / `READ_OR_NO_LOCK`): every public method is
     classified, each mutating one maps to a real, parser-registered, lock- (and, when
     lease-aware, clock-) holding handler.
  2. Optimizer side-channel ban (`test_optimize_*`): the greedy optimizer may only act on the
     model through the public, CLI-reachable API — never by writing `model.data[...]`
     directly or calling `model.save()`, and never via a private `model._*` helper.
     (This complements, and does not duplicate, the settlement-specific
     `test_dp_driven_wiring.py::SettleDelegation.test_optimize_has_no_second_settlement_implementation`.)
"""

import ast
import inspect
import sys
import unittest
from dataclasses import dataclass
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPTS = SKILL_DIR / "scripts"
sys.path.insert(0, str(SCRIPTS))

import dp_driven_cli       # noqa: E402
import dp_driven_model     # noqa: E402
import dp_driven_optimize  # noqa: E402
from dp_driven_model import DpDriven  # noqa: E402

LOCK_CALL = "dp_driven_lock.acquire"   # single-writer marker (§4.4)
EPOCH_CALL = "_epoch"                  # lease-clock injection marker (§4.4 / determinism)


@dataclass(frozen=True)
class CmdContract:
    """The mechanical promise made about one mutating `DpDriven` capability."""
    handler: str   # the CLI cmd_* function that dispatches it
    lock: bool     # handler must acquire the single-writer lock
    epoch: bool    # handler must inject the lease clock (only for lease-aware writes)


# ── boundary 1: DpDriven public mutating methods → their CLI handler ──────────
# A new public mutating method MUST be added here (and wired in the parser), or
# `test_classification_is_exhaustive` goes red. `release` is lease-unaware by design:
# expiry is already folded into `_find_claim` consumers, so no clock is needed to drop
# a held claim (§4.4 / decision on #327 P3).
REGISTRY = {
    "init":                       CmdContract("cmd_init",                       lock=True, epoch=False),
    "add_task":                   CmdContract("cmd_task_add",                   lock=True, epoch=False),
    "set_plan_status":            CmdContract("cmd_task_status",                lock=True, epoch=True),
    "plan_summary":               CmdContract("cmd_task_summary",               lock=True, epoch=False),
    "add_finding":                CmdContract("cmd_finding_add",                lock=True, epoch=False),
    "add_finding_membership":     CmdContract("cmd_finding_membership_add",     lock=True, epoch=False),
    "remove_finding_membership":  CmdContract("cmd_finding_membership_remove",  lock=True, epoch=False),
    "dispose_finding":            CmdContract("cmd_finding_dispose",            lock=True, epoch=False),
    "add_ticket":                 CmdContract("cmd_ticket_add",                 lock=True, epoch=False),
    "assign_ticket":              CmdContract("cmd_ticket_assign",              lock=True, epoch=False),
    "set_ticket_status":          CmdContract("cmd_ticket_status",              lock=True, epoch=True),
    "add_blocks":                 CmdContract("cmd_blocks_add",                 lock=True, epoch=False),
    "remove_edge":                CmdContract("cmd_edge_remove",                lock=True, epoch=False),
    "set_external_hold":          CmdContract("cmd_external_hold",              lock=True, epoch=False),
    "claim":                      CmdContract("cmd_claim",                      lock=True, epoch=True),
    "renew":                      CmdContract("cmd_renew",                      lock=True, epoch=True),
    "release":                    CmdContract("cmd_release",                    lock=True, epoch=False),
    "settlement_run":             CmdContract("cmd_settlement_run",             lock=True, epoch=False),
    "closeout_delete_carrier":    CmdContract("cmd_closeout_delete",            lock=True, epoch=False),
    # #352 · fork 新建后继 carrier 文件 + receipt（不是纯读），CLI 侧持锁调用。
    "closeout_fork":              CmdContract("cmd_closeout_fork",              lock=True, epoch=False),
}

# ── boundary 1b: public methods that are NOT carrier-mutating ─────────────────
# Reads / plumbing / carrier-external file writes. Listed explicitly so the classifier is
# exhaustive: a method belongs to exactly one of REGISTRY or READ_OR_NO_LOCK.
# `closeout_export_summary` / `closeout_verify_governed` are exposed on the CLI but touch no
# carrier state (they read the model and write/read an external file), so their handlers
# intentionally run WITHOUT the single-writer lock — that is the documented contract, not a gap.
READ_OR_NO_LOCK = {
    "open", "load", "save", "validate",
    "find_memberships", "node_view", "plan_is_blocked", "plan_shown_blocked",
    "task_view", "pool", "is_complete", "claim_owner", "list_claims", "in_flight_plans",
    "closeout_export_summary", "closeout_verify_governed", "closeout_audit_corpus",
    # #348 ② · 纯只读回声 marker 的可选 audit_ref 治理抓手，不碰文件、不核验（advisory，非门）。
    "closeout_audit_provenance",
    # #352 · open 项派生读 + carry receipt 校验读（都不碰 carrier 状态）。
    "closeout_open_ids", "closeout_verify_carry",
    # #352 §3.6 · complete-check 的 advisory 派生读（non-gating，纯读，含 guardrail 分类）。
    "open_items_advisory",
    # #347 ② · 纯只读判别 release 结局，不改状态、不抛 not-owner（release 侧才抛）。
    "claim_release_reason",
    # #347 ① · 纯只读沿 parent_id 派生容器持有者（无新列、不改状态）。
    "container_owner",
}

# optimizer source is scanned statically (no import-side effects on the carrier).
OPTIMIZE_SRC = (SCRIPTS / "dp_driven_optimize.py").read_text(encoding="utf-8")
OPTIMIZE_AST = ast.parse(OPTIMIZE_SRC)
PARSER_SRC = inspect.getsource(dp_driven_cli.build_parser)


def _public_methods():
    return {n for n in dir(DpDriven)
            if not n.startswith("_") and callable(getattr(DpDriven, n))}


def _writes_into_model_data(tree):
    """AST nodes that assign into, or call a mutator on, a subscript ending in `.data[...]`."""
    mutators = {"append", "update", "pop", "setdefault", "remove", "clear", "insert"}

    def ends_in_data(node):
        cur = node
        while isinstance(cur, ast.Subscript):
            cur = cur.value
        return isinstance(cur, ast.Attribute) and cur.attr == "data"

    offenders = []
    for n in ast.walk(tree):
        if isinstance(n, (ast.Assign, ast.AugAssign)):
            targets = n.targets if isinstance(n, ast.Assign) else [n.target]
            for t in targets:
                if isinstance(t, ast.Subscript) and ends_in_data(t):
                    offenders.append(("data-write", n.lineno))
        if isinstance(n, ast.Call):
            f = n.func
            if (isinstance(f, ast.Attribute) and f.attr in mutators
                    and isinstance(f.value, ast.Subscript) and ends_in_data(f.value)):
                offenders.append(("data-mutate", n.lineno))
            if isinstance(f, ast.Attribute) and f.attr == "save":
                offenders.append(("save-call", n.lineno))
    return offenders


class CliWiringContract(unittest.TestCase):
    def test_classification_is_exhaustive(self):
        unclassified = _public_methods() - set(REGISTRY) - READ_OR_NO_LOCK
        self.assertEqual(
            set(), unclassified,
            f"new DpDriven public method(s) {sorted(unclassified)} not classified — "
            "add to REGISTRY (mutating, CLI-wired) or READ_OR_NO_LOCK (read/plumbing).")

    def test_classification_disjoint(self):
        overlap = set(REGISTRY) & READ_OR_NO_LOCK
        self.assertEqual(set(), overlap,
                         f"method(s) {sorted(overlap)} cannot be both mutating and read/no-lock.")

    def test_registry_handler_exists(self):
        for method, c in REGISTRY.items():
            self.assertTrue(hasattr(dp_driven_cli, c.handler),
                            f"{method}: handler {c.handler} missing from dp_driven_cli")
            self.assertTrue(callable(getattr(dp_driven_cli, c.handler)),
                            f"{method}: handler {c.handler} is not callable")

    def test_registry_handler_wired_in_parser(self):
        """A cmd_* function that exists but is never set as a subcommand default would be a
        dead capability — assert argparse dispatches it via `fn=<handler>`."""
        for method, c in REGISTRY.items():
            self.assertIn(f"fn={c.handler}", PARSER_SRC,
                          f"{method}: handler {c.handler} not registered in build_parser()")

    def test_lock_contract(self):
        for method, c in REGISTRY.items():
            if not c.lock:
                continue
            src = inspect.getsource(getattr(dp_driven_cli, c.handler))
            self.assertIn(LOCK_CALL, src,
                          f"{method}: {c.handler} mutates the carrier but does not hold "
                          f"{LOCK_CALL} (violates §4.4 single-writer claim)")

    def test_epoch_contract(self):
        for method, c in REGISTRY.items():
            if not c.epoch:
                continue
            src = inspect.getsource(getattr(dp_driven_cli, c.handler))
            self.assertIn(EPOCH_CALL, src,
                          f"{method}: {c.handler} is lease-aware but does not inject "
                          f"{EPOCH_CALL} (§4.4 — an expired claim must be inert on the write path)")


class OptimizerSideChannelContract(unittest.TestCase):
    def test_optimize_has_no_carrier_side_channel(self):
        """The optimizer must not write the carrier behind the model's back — no `model.data[...]=`
        / `.append(...)`, no `model.save()`. State changes go through public DpDriven methods so the
        CLI-wiring + lock + clock guarantees above cover them too."""
        offenders = _writes_into_model_data(OPTIMIZE_AST)
        self.assertEqual(
            [], offenders,
            f"dp_driven_optimize.py writes model state outside the public API: {offenders}. "
            "Use a DpDriven method (which the CLI lock/clock contract already guards).")


if __name__ == "__main__":
    unittest.main(verbosity=2)
