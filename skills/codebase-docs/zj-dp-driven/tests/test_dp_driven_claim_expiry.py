#!/usr/bin/env python3
"""§4.4 #371⑥: an EXPIRED direct ticket claim must be inert — treated as "no direct
claim" and fall through to the container-ancestor reservation (#347①), NOT mask it.

Parent claimed covers=True (live) reserves the fan-out child subtree. A child that once
had its own claim (now expired) must still be reserved by the live container against a
third-party status write — matching the behavior of a child with no direct claim at all.
The #347 delegation (another agent may actively claim a child; live direct claim wins)
is on the claim() path and must stay intact.
"""
import os, sys, tempfile, unittest
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (SKILL_DIR, os.path.join(SKILL_DIR, "scripts")):
    if p not in sys.path:
        sys.path.insert(0, p)
from dp_driven_model import DpDriven, DpDrivenError, S_DONE
from dp_driven_cli import CLAIM_TICKET


def fresh():
    d = tempfile.TemporaryDirectory()
    m = DpDriven.init(os.path.join(d.name, "x.sqlite"), destination="d")
    m._tmp = d
    return m


class ExpiredChildClaim(unittest.TestCase):
    def test_expired_child_claim_still_reserved_by_container(self):
        """Child's own claim expired + live covering parent → third-party write DENIED."""
        m = fresh(); self.addCleanup(m._tmp.cleanup)
        p = m.add_ticket(now="t0")
        c = m.add_ticket(parent_id=p, now="t0")
        m.claim(CLAIM_TICKET, p, "alice", epoch=100, lease_seconds=1000, covers=True)
        m.claim(CLAIM_TICKET, c, "bob",   epoch=100, lease_seconds=10)  # expires at >110
        with self.assertRaises(DpDrivenError) as cm:
            m.set_ticket_status(c, S_DONE, agent="carol", epoch=200)
        self.assertEqual(cm.exception.code, "E_CLAIM_HELD_BY_OTHER")

    def test_expired_child_claim_no_container_allowed(self):
        """Expired own claim + NO live container → free → third-party write ALLOWED."""
        m = fresh(); self.addCleanup(m._tmp.cleanup)
        c = m.add_ticket(now="t0")  # no parent
        m.claim(CLAIM_TICKET, c, "bob", epoch=100, lease_seconds=10)
        m.set_ticket_status(c, S_DONE, agent="carol", epoch=200)  # must not raise
        self.assertEqual(m._require_ticket(c)["status"], S_DONE)

    def test_expired_child_claim_same_agent_allowed(self):
        """Original holder of the (now expired) direct claim may still write its own ticket."""
        m = fresh(); self.addCleanup(m._tmp.cleanup)
        p = m.add_ticket(now="t0")
        c = m.add_ticket(parent_id=p, now="t0")
        m.claim(CLAIM_TICKET, p, "alice", epoch=100, lease_seconds=1000, covers=True)
        m.claim(CLAIM_TICKET, c, "bob",   epoch=100, lease_seconds=10)
        m.set_ticket_status(c, S_DONE, agent="bob", epoch=200)  # bob was direct holder
        self.assertEqual(m._require_ticket(c)["status"], S_DONE)

    def test_live_child_claim_blocks_container_owner(self):
        """A live foreign direct claim on the child still blocks others (unchanged)."""
        m = fresh(); self.addCleanup(m._tmp.cleanup)
        p = m.add_ticket(now="t0")
        c = m.add_ticket(parent_id=p, now="t0")
        m.claim(CLAIM_TICKET, p, "alice", epoch=100, lease_seconds=1000, covers=True)
        m.claim(CLAIM_TICKET, c, "bob",   epoch=100, lease_seconds=1000)  # live
        with self.assertRaises(DpDrivenError) as cm:
            m.set_ticket_status(c, S_DONE, agent="carol", epoch=200)
        self.assertEqual(cm.exception.code, "E_CLAIM_HELD_BY_OTHER")

    def test_delegation_claim_child_still_allowed(self):
        """#347 delegation: another agent may actively claim a child under a live
        container — my gate change must not affect the claim() path."""
        m = fresh(); self.addCleanup(m._tmp.cleanup)
        p = m.add_ticket(now="t0")
        c = m.add_ticket(parent_id=p, now="t0")
        m.claim(CLAIM_TICKET, p, "alice", epoch=100, lease_seconds=1000, covers=True)
        self.assertTrue(m.claim(CLAIM_TICKET, c, "dave", epoch=100, lease_seconds=1000))
