#!/usr/bin/env python3
"""§7 Q1 #371④: optional idempotency_key for finding-derived tickets.

Recovering after an interrupt (finding still open) and replaying the "create the same
expected product" command must NOT mint a second ticket. When an `idempotency_key` is
supplied, a second add_ticket with the same (derived_from_finding, key) returns the
existing ticket id (no new write). One-to-many derivation is preserved: different keys,
or no key at all, behave exactly as before.
"""
import os, sys, tempfile, unittest
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (SKILL_DIR, os.path.join(SKILL_DIR, "scripts")):
    if p not in sys.path:
        sys.path.insert(0, p)
from dp_driven_model import DpDriven


def fresh():
    d = tempfile.TemporaryDirectory()
    m = DpDriven.init(os.path.join(d.name, "x.sqlite"), destination="d")
    m._tmp = d
    return m


class DerivationIdempotency(unittest.TestCase):
    def test_replay_same_key_reuses_ticket(self):
        m = fresh(); self.addCleanup(m._tmp.cleanup)
        F = m.add_finding(md_path="f.md")
        t1 = m.add_ticket(derived_from_finding=F, idempotency_key="fix-login")
        t2 = m.add_ticket(derived_from_finding=F, idempotency_key="fix-login")
        self.assertEqual(t1, t2, "same (finding,key) replay must reuse the ticket")
        self.assertEqual(len(m.data["tickets"]), 1, "no duplicate ticket created")

    def test_different_key_creates_distinct(self):
        m = fresh(); self.addCleanup(m._tmp.cleanup)
        F = m.add_finding(md_path="f.md")
        t1 = m.add_ticket(derived_from_finding=F, idempotency_key="fix-login")
        t2 = m.add_ticket(derived_from_finding=F, idempotency_key="add-test")
        self.assertNotEqual(t1, t2, "different keys → distinct tickets (one-to-many)")

    def test_no_key_always_new(self):
        m = fresh(); self.addCleanup(m._tmp.cleanup)
        F = m.add_finding(md_path="f.md")
        t1 = m.add_ticket(derived_from_finding=F, ref="x")
        t2 = m.add_ticket(derived_from_finding=F, ref="x")
        self.assertNotEqual(t1, t2, "no idempotency_key → unchanged behavior (backward compat)")

    def test_key_scoped_per_finding(self):
        m = fresh(); self.addCleanup(m._tmp.cleanup)
        F1 = m.add_finding(md_path="a.md")
        F2 = m.add_finding(md_path="b.md")
        t1 = m.add_ticket(derived_from_finding=F1, idempotency_key="same")
        t2 = m.add_ticket(derived_from_finding=F2, idempotency_key="same")
        self.assertNotEqual(t1, t2, "same key under different findings → distinct")

    def test_key_without_finding_global_dedup(self):
        m = fresh(); self.addCleanup(m._tmp.cleanup)
        # idempotency_key with no derived_from_finding dedups on (None, key)
        t1 = m.add_ticket(idempotency_key="solo")
        t2 = m.add_ticket(idempotency_key="solo")
        self.assertEqual(t1, t2)

    def test_idempotency_key_survives_round_trip(self):
        m = fresh(); self.addCleanup(m._tmp.cleanup)
        F = m.add_finding(md_path="f.md")
        t1 = m.add_ticket(derived_from_finding=F, idempotency_key="k")
        m.save()
        m2 = DpDriven.open(m.db_path)
        t2 = m2.add_ticket(derived_from_finding=F, idempotency_key="k")
        self.assertEqual(t1, t2, "dedup must work after reload (persisted field)")
