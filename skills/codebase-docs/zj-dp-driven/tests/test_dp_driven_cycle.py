#!/usr/bin/env python3
"""§3.2 / §4.5 依赖环一致性闸门 (issue #371 规则①) — the blocks graph must stay a DAG.

Three defenses, all encoding the same invariant:
1. `add_blocks` refuses an edge that would close a cycle → E_CYCLE + the cycle path.
2. `validate` surfaces a cycle already present in stock data (fork / 手改带入) → E_CYCLE.
3. `settlement_run` refuses to build a plan over a cyclic pool → E_CYCLE, no task created.

Each test is a 可失败 encoding of a design rule; before the fix all three groups fail
(the cycle is silently accepted, validate passes, settlement appends leftover nodes as a
bogus total order).

Run: python tests/test_dp_driven_cycle.py
"""

import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
for p in (str(SKILL_DIR), str(SKILL_DIR / "scripts")):
    if p not in __import__("sys").path:
        __import__("sys").path.insert(0, p)

import dp_driven_model as m
from dp_driven_model import (DpDriven, DpDrivenError, EDGE_BLOCKS,
                             KIND_TICKET, KIND_FINDING)


def fresh():
    tmp = tempfile.TemporaryDirectory()
    model = DpDriven.init(str(Path(tmp.name) / "dp_driven.sqlite"),
                          destination="cycle", now="t0")
    return model, tmp


def seed_edge(model, from_kind, from_id, to_kind, to_id):
    """Append a blocks edge directly, bypassing add_blocks — models legacy / forked
    stock where the cycle was introduced without going through the write guard."""
    eid = max((e["id"] for e in model.data["edges"]), default=-1) + 1
    model.data["edges"].append({
        "id": eid, "type": EDGE_BLOCKS,
        "from_kind": from_kind, "from_id": from_id, "to_kind": to_kind, "to_id": to_id,
    })
    return eid


class BlocksAddRejectsCycle(unittest.TestCase):
    def setUp(self):
        self.model, self.tmp = fresh()
        self.addCleanup(self.tmp.cleanup)

    def test_self_edge_still_rejected(self):
        tid = self.model.add_task("t")
        a = self.model.add_ticket(task_id=tid)
        with self.assertRaises(DpDrivenError) as cm:
            self.model.add_blocks(KIND_TICKET, a, KIND_TICKET, a)
        self.assertEqual(cm.exception.code, "E_SELF_EDGE")

    def test_two_node_cycle_rejected(self):
        tid = self.model.add_task("t")
        a = self.model.add_ticket(task_id=tid)
        b = self.model.add_ticket(task_id=tid)
        self.model.add_blocks(KIND_TICKET, a, KIND_TICKET, b)
        with self.assertRaises(DpDrivenError) as cm:
            self.model.add_blocks(KIND_TICKET, b, KIND_TICKET, a)
        self.assertEqual(cm.exception.code, "E_CYCLE")

    def test_three_node_cycle_rejected(self):
        tid = self.model.add_task("t")
        a = self.model.add_ticket(task_id=tid)
        b = self.model.add_ticket(task_id=tid)
        c = self.model.add_ticket(task_id=tid)
        self.model.add_blocks(KIND_TICKET, a, KIND_TICKET, b)
        self.model.add_blocks(KIND_TICKET, b, KIND_TICKET, c)
        with self.assertRaises(DpDrivenError) as cm:
            self.model.add_blocks(KIND_TICKET, c, KIND_TICKET, a)
        self.assertEqual(cm.exception.code, "E_CYCLE")

    def test_cycle_message_names_all_members(self):
        tid = self.model.add_task("t")
        a = self.model.add_ticket(task_id=tid)
        b = self.model.add_ticket(task_id=tid)
        c = self.model.add_ticket(task_id=tid)
        self.model.add_blocks(KIND_TICKET, a, KIND_TICKET, b)
        self.model.add_blocks(KIND_TICKET, b, KIND_TICKET, c)
        with self.assertRaises(DpDrivenError) as cm:
            self.model.add_blocks(KIND_TICKET, c, KIND_TICKET, a)
        text = str(cm.exception)
        for nid in (a, b, c):
            self.assertIn(str(nid), text)

    def test_rejected_cycle_is_not_persisted(self):
        tid = self.model.add_task("t")
        a = self.model.add_ticket(task_id=tid)
        b = self.model.add_ticket(task_id=tid)
        self.model.add_blocks(KIND_TICKET, a, KIND_TICKET, b)
        before = len(self.model.data["edges"])
        with self.assertRaises(DpDrivenError):
            self.model.add_blocks(KIND_TICKET, b, KIND_TICKET, a)
        self.assertEqual(len(self.model.data["edges"]), before)  # no half-write

    def test_diamond_is_not_a_cycle(self):
        tid = self.model.add_task("t")
        a = self.model.add_ticket(task_id=tid)
        b = self.model.add_ticket(task_id=tid)
        c = self.model.add_ticket(task_id=tid)
        d = self.model.add_ticket(task_id=tid)
        self.model.add_blocks(KIND_TICKET, a, KIND_TICKET, b)
        self.model.add_blocks(KIND_TICKET, a, KIND_TICKET, c)
        self.model.add_blocks(KIND_TICKET, b, KIND_TICKET, d)
        self.model.add_blocks(KIND_TICKET, c, KIND_TICKET, d)   # diamond, DAG
        self.assertEqual(self.model.validate(), [])

    def test_finding_to_ticket_cycle_rejected(self):
        tid = self.model.add_task("t")
        f = self.model.add_finding()
        self.model.add_finding_membership(f, tid)
        t = self.model.add_ticket(task_id=tid)
        self.model.add_blocks(KIND_FINDING, f, KIND_TICKET, t)
        with self.assertRaises(DpDrivenError) as cm:
            self.model.add_blocks(KIND_TICKET, t, KIND_FINDING, f)
        self.assertEqual(cm.exception.code, "E_CYCLE")


class ValidateDetectsStockCycle(unittest.TestCase):
    def setUp(self):
        self.model, self.tmp = fresh()
        self.addCleanup(self.tmp.cleanup)

    def test_injected_cycle_reported(self):
        tid = self.model.add_task("t")
        a = self.model.add_ticket(task_id=tid)
        b = self.model.add_ticket(task_id=tid)
        c = self.model.add_ticket(task_id=tid)
        seed_edge(self.model, KIND_TICKET, a, KIND_TICKET, b)
        seed_edge(self.model, KIND_TICKET, b, KIND_TICKET, c)
        seed_edge(self.model, KIND_TICKET, c, KIND_TICKET, a)
        errs = self.model.validate()
        self.assertTrue(any("E_CYCLE" in e for e in errs), errs)

    def test_plain_dag_not_flagged(self):
        tid = self.model.add_task("t")
        a = self.model.add_ticket(task_id=tid)
        b = self.model.add_ticket(task_id=tid)
        self.model.add_blocks(KIND_TICKET, a, KIND_TICKET, b)
        self.assertEqual(self.model.validate(), [])


class SettlementRefusesCycle(unittest.TestCase):
    def setUp(self):
        self.model, self.tmp = fresh()
        self.addCleanup(self.tmp.cleanup)

    def test_settlement_run_raises_on_cyclic_pool(self):
        # unassigned + open ⇒ in pool (ticket_id=None), then a seeded 3-cycle among them
        a = self.model.add_ticket()
        b = self.model.add_ticket()
        c = self.model.add_ticket()
        seed_edge(self.model, KIND_TICKET, a, KIND_TICKET, b)
        seed_edge(self.model, KIND_TICKET, b, KIND_TICKET, c)
        seed_edge(self.model, KIND_TICKET, c, KIND_TICKET, a)
        tasks_before = len(self.model.data["tasks"])
        with self.assertRaises(DpDrivenError) as cm:
            self.model.settlement_run()
        self.assertEqual(cm.exception.code, "E_CYCLE")
        self.assertEqual(len(self.model.data["tasks"]), tasks_before)  # no plan built

    def test_settlement_run_orders_a_dag(self):
        a = self.model.add_ticket()
        b = self.model.add_ticket()
        self.model.add_blocks(KIND_TICKET, a, KIND_TICKET, b)   # a must finish before b
        _, ordered = self.model.settlement_run()
        self.assertEqual([it["id"] for it in ordered], [a, b])


if __name__ == "__main__":
    unittest.main()
