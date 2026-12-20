#!/usr/bin/env python3
"""§4.2 #371⑤: hot-insert eligibility gates.

1. An in-flight plan must hold a live (or epoch=None) CLAIM_PLAN row to be a hotplug
   target; unclaimed or lease-expired plans must be excluded (§4.2).
2. A ticket with `external_hold` (shown_blocked=true) may still be grouped into the
   plan (per contributor: "允许归入，等待解除前不可执行"), but the suggestion reason
   must NOT claim "无阻塞" — it must reflect the hold.
"""
import os, sys, tempfile, unittest
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (SKILL_DIR, os.path.join(SKILL_DIR, "scripts")):
    if p not in sys.path:
        sys.path.insert(0, p)
import dp_driven_optimize as opt
from dp_driven_model import DpDriven, KIND_TICKET
from dp_driven_cli import CLAIM_PLAN, CLAIM_TICKET


def fresh():
    d = tempfile.TemporaryDirectory()
    m = DpDriven.init(os.path.join(d.name, "x.sqlite"), destination="d")
    m._tmp = d
    return m


class HotplugClaim(unittest.TestCase):
    def test_hotplug_denied_for_unclaimed_plan(self):
        """⑤a: unclaimed plan → not a valid hot-insert target (§4.2)."""
        m = fresh(); self.addCleanup(m._tmp.cleanup)
        tid = m.add_task("P")  # no claim
        x = m.add_ticket(task_id=tid, now="t0")
        y = m.add_ticket(now="t1")
        m.data["tickets"][str(y)]["parent_id"] = x
        steps = opt.suggest(m)
        self.assertTrue(all(s.action != opt.ACT_HOTPLUG for s in steps),
                        f"unclaimed plan should not receive hotplug, got {[s.action for s in steps]}")

    def test_hotplug_denied_for_expired_plan_claim(self):
        """⑤a: plan claim expired at epoch → not eligible."""
        m = fresh(); self.addCleanup(m._tmp.cleanup)
        tid = m.add_task("P")
        m.claim(CLAIM_PLAN, tid, "alice", epoch=100, lease_seconds=10)
        x = m.add_ticket(task_id=tid, now="t0")
        y = m.add_ticket(now="t1")
        m.data["tickets"][str(y)]["parent_id"] = x
        steps = opt.suggest(m, epoch=200)
        self.assertTrue(all(s.action != opt.ACT_HOTPLUG for s in steps),
                        f"expired plan claim should not receive hotplug")

    def test_hotplug_allowed_for_live_plan_claim(self):
        """Positive control: live plan claim → eligible (baseline)."""
        m = fresh(); self.addCleanup(m._tmp.cleanup)
        tid = m.add_task("P")
        m.claim(CLAIM_PLAN, tid, "alice", epoch=100, lease_seconds=1000)
        x = m.add_ticket(task_id=tid, now="t0")
        y = m.add_ticket(now="t1")
        m.data["tickets"][str(y)]["parent_id"] = x
        steps = opt.suggest(m, epoch=200)
        hp = [s for s in steps if s.action == opt.ACT_HOTPLUG]
        self.assertTrue(len(hp) > 0, "live claim should allow hotplug")


class ExternalHoldLabel(unittest.TestCase):
    def test_hotplug_external_hold_rationale_reflects_hold(self):
        """⑤b: ticket with external_hold may be hot-plugged (allow grouping), but
        the rationale must NOT say '无阻塞'; it must mention the hold wait."""
        m = fresh(); self.addCleanup(m._tmp.cleanup)
        tid = m.add_task("P")
        m.claim(CLAIM_PLAN, tid, "alice")
        x = m.add_ticket(task_id=tid, now="t0")
        y = m.add_ticket(now="t1", external_hold="等外部审批")
        m.data["tickets"][str(y)]["parent_id"] = x
        steps = opt.suggest(m)
        hp = [s for s in steps if s.action == opt.ACT_HOTPLUG]
        self.assertTrue(len(hp) > 0, "external_hold ticket should still be groupable")
        rationale = hp[0].rationale
        self.assertNotIn("无阻塞", rationale,
                         f"external_hold ticket should not be labeled '无阻塞', got {rationale!r}")
        # The rationale should mention the hold / waiting / external
        self.assertTrue("hold" in rationale.lower() or "审批" in rationale or "等待" in rationale,
                        f"rationale should reflect hold, got {rationale!r}")
