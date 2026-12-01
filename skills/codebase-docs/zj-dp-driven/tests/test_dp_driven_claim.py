#!/usr/bin/env python3
"""§4.4 two-layer claim — invariant locks for zj-dp-driven.

Tests the plan-level / ticket-level claim gate + the lock-free exemptions that
design §4.4 explicitly names (finding disposition, hotplug add).
"""

import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
for p in (str(SKILL_DIR), str(SKILL_DIR / "scripts")):
    if p not in __import__("sys").path:
        __import__("sys").path.insert(0, p)

import dp_driven_model as m
from dp_driven_model import (
    DpDriven, DpDrivenError, SETTLEMENT_AGENT, S_DONE,
)


class ClaimBasic(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.model = DpDriven.init(str(Path(self.tmp.name) / "dp_driven.sqlite"),
                                   destination="d", now="t0")

    def test_plan_claim_newly_acquired(self):
        tid = self.model.add_task("甲")
        self.assertTrue(self.model.claim(m.CLAIM_PLAN, tid, agent="alice"))

    def test_claim_same_agent_twice_is_noop(self):
        tid = self.model.add_task("甲")
        self.model.claim(m.CLAIM_PLAN, tid, agent="alice")
        self.assertFalse(self.model.claim(m.CLAIM_PLAN, tid, agent="alice"))

    def test_claim_conflict_by_other_agent(self):
        tid = self.model.add_task("甲")
        self.model.claim(m.CLAIM_PLAN, tid, agent="alice")
        with self.assertRaises(DpDrivenError) as cm:
            self.model.claim(m.CLAIM_PLAN, tid, agent="bob")
        self.assertEqual(cm.exception.code, "E_CLAIM_HELD_BY_OTHER")

    def test_claim_missing_ref(self):
        with self.assertRaises(DpDrivenError) as cm:
            self.model.claim(m.CLAIM_PLAN, 999, agent="alice")
        self.assertEqual(cm.exception.code, "E_NO_SUCH_TASK")
        with self.assertRaises(DpDrivenError) as cm:
            self.model.claim(m.CLAIM_TICKET, 999, agent="alice")
        self.assertEqual(cm.exception.code, "E_NO_SUCH_TICKET")

    def test_claim_invalid_kind(self):
        with self.assertRaises(DpDrivenError) as cm:
            self.model.claim("bogus", 1, agent="alice")
        self.assertEqual(cm.exception.code, "E_INVALID_KIND")

    def test_release_by_owner(self):
        tid = self.model.add_task("甲")
        self.model.claim(m.CLAIM_PLAN, tid, agent="alice")
        self.assertTrue(self.model.release(m.CLAIM_PLAN, tid, agent="alice"))
        self.assertIsNone(self.model.claim_owner(m.CLAIM_PLAN, tid))

    def test_release_by_wrong_owner_rejected(self):
        tid = self.model.add_task("甲")
        self.model.claim(m.CLAIM_PLAN, tid, agent="alice")
        with self.assertRaises(DpDrivenError) as cm:
            self.model.release(m.CLAIM_PLAN, tid, agent="bob")
        self.assertEqual(cm.exception.code, "E_CLAIM_NOT_OWNER")

    def test_release_force_bypasses_owner(self):
        tid = self.model.add_task("甲")
        self.model.claim(m.CLAIM_PLAN, tid, agent="alice")
        self.assertTrue(self.model.release(m.CLAIM_PLAN, tid, force=True))
        self.assertIsNone(self.model.claim_owner(m.CLAIM_PLAN, tid))

    def test_claim_owner_and_list(self):
        t1 = self.model.add_task("甲")
        t2 = self.model.add_task("乙")
        tk = self.model.add_ticket()
        self.model.claim(m.CLAIM_PLAN, t1, agent="alice")
        self.model.claim(m.CLAIM_TICKET, tk, agent="bob")
        self.assertEqual(self.model.claim_owner(m.CLAIM_PLAN, t1), "alice")
        self.assertIsNone(self.model.claim_owner(m.CLAIM_PLAN, t2))
        rows = self.model.list_claims()
        self.assertEqual(len(rows), 2)
        self.assertEqual({(r["kind"], r["ref_id"]) for r in rows},
                         {(m.CLAIM_PLAN, t1), (m.CLAIM_TICKET, tk)})


class PlanStatusGate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.model = DpDriven.init(str(Path(self.tmp.name) / "dp_driven.sqlite"), "d")

    def test_agentless_write_bypasses_gate(self):
        tid = self.model.add_task("甲")
        self.model.set_plan_status(tid, S_DONE)   # no agent → Human direct
        self.assertEqual(self.model.task_view(tid)["status"], S_DONE)

    def test_owner_agent_writes_ok(self):
        tid = self.model.add_task("甲")
        self.model.claim(m.CLAIM_PLAN, tid, agent="alice")
        self.model.set_plan_status(tid, S_DONE, agent="alice")

    def test_other_agent_write_denied(self):
        tid = self.model.add_task("甲")
        self.model.claim(m.CLAIM_PLAN, tid, agent="alice")
        with self.assertRaises(DpDrivenError) as cm:
            self.model.set_plan_status(tid, S_DONE, agent="bob")
        self.assertEqual(cm.exception.code, "E_CLAIM_HELD_BY_OTHER")


class TicketStatusGate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.model = DpDriven.init(str(Path(self.tmp.name) / "dp_driven.sqlite"), "d")

    def test_ticket_claim_gates_status(self):
        tk = self.model.add_ticket()
        self.model.claim(m.CLAIM_TICKET, tk, agent="alice")
        with self.assertRaises(DpDrivenError) as cm:
            self.model.set_ticket_status(tk, S_DONE, agent="bob")
        self.assertEqual(cm.exception.code, "E_CLAIM_HELD_BY_OTHER")
        self.model.set_ticket_status(tk, S_DONE, agent="alice")   # owner ok
        self.assertEqual(self.model.data["tickets"][str(tk)]["status"], S_DONE)

    def test_unclaimed_ticket_is_free_for_any(self):
        tk = self.model.add_ticket()
        self.model.set_ticket_status(tk, S_DONE, agent="whoever")
        self.assertEqual(self.model.data["tickets"][str(tk)]["status"], S_DONE)


class LockFreeOperations(unittest.TestCase):
    """§4.4 [定稿]: finding 处置 + 热插 add 不受 claim 约束."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.model = DpDriven.init(str(Path(self.tmp.name) / "dp_driven.sqlite"), "d")

    def test_dispose_finding_lock_free(self):
        t1 = self.model.add_task("甲")
        t2 = self.model.add_task("乙")
        f = self.model.add_finding()
        self.model.add_finding_membership(f, t1)
        self.model.add_finding_membership(f, t2)
        self.model.claim(m.CLAIM_PLAN, t1, agent="alice")
        # Even with alice claiming plan t1, another agent may dispose a finding
        # hanging on that plan (finding is a global layer-2 node).
        self.model.dispose_finding(f, to=S_DONE)
        self.assertEqual(self.model.find_memberships(f), [])

    def test_hotplug_add_lock_free(self):
        tid = self.model.add_task("甲")
        self.model.claim(m.CLAIM_PLAN, tid, agent="alice")
        # §4.3 hotplug add — another agent's ticket can be added to a claimed plan.
        tk = self.model.add_ticket()
        self.model.assign_ticket(tk, tid)
        self.assertEqual(self.model.data["tickets"][str(tk)]["task_id"], tid)

    def test_blocks_edge_add_lock_free(self):
        tid = self.model.add_task("甲")
        self.model.claim(m.CLAIM_PLAN, tid, agent="alice")
        a = self.model.add_ticket()
        b = self.model.add_ticket()
        self.model.add_blocks(m.KIND_TICKET, a, m.KIND_TICKET, b)
        self.assertEqual(len(self.model.data["edges"]), 1)


class SettlementPlanGate(unittest.TestCase):
    """§4.5: settlement plan's plan-claim gate is bypassed for any agent."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.model = DpDriven.init(str(Path(self.tmp.name) / "dp_driven.sqlite"), "d")

    def test_settlement_plan_claim_bypass(self):
        tk = self.model.add_ticket()
        tid, _ = self.model.settlement_run()
        # Settlement sentinel is the plan claim's agent. Any caller can set status.
        self.assertEqual(self.model.claim_owner(m.CLAIM_PLAN, tid), SETTLEMENT_AGENT)
        self.model.set_plan_status(tid, S_DONE, agent="whoever")   # bypass
        self.assertEqual(self.model.task_view(tid)["status"], S_DONE)

    def test_release_of_settlement_needs_force(self):
        tk = self.model.add_ticket()
        tid, _ = self.model.settlement_run()
        with self.assertRaises(DpDrivenError) as cm:
            self.model.release(m.CLAIM_PLAN, tid, agent="whoever")
        self.assertEqual(cm.exception.code, "E_CLAIM_NOT_OWNER")
        self.assertTrue(self.model.release(m.CLAIM_PLAN, tid, force=True))


class ValidateClaims(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.model = DpDriven.init(str(Path(self.tmp.name) / "dp_driven.sqlite"), "d")

    def test_clean_claims_validate_empty(self):
        tid = self.model.add_task("甲")
        self.model.claim(m.CLAIM_PLAN, tid, agent="alice")
        self.assertEqual(self.model.validate(), [])

    def test_detects_unknown_kind_and_missing_ref(self):
        self.model.data["claims"].append({"kind": "bogus", "ref_id": 0, "agent": "a", "claimed_at": "t"})
        self.model.data["claims"].append({"kind": m.CLAIM_PLAN, "ref_id": 999, "agent": "a", "claimed_at": "t"})
        errs = self.model.validate()
        self.assertTrue(any("E_CLAIM_KIND" in e for e in errs))
        self.assertTrue(any("E_CLAIM_REF_MISSING" in e for e in errs))


class ReleaseOutcomeDiscrimination(unittest.TestCase):
    """#347 ② · release no-claim 判别码。锁两件事：(1) `release()->bool` 的幂等语义保留
    (无状态可释放 → False)——此前无测试断言，属漂移盲区；(2) 只读分类器 `claim_release_reason`
    与 `release()` 行为逐字一致（漂移锁，全矩阵，非注释保证）。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = str(Path(self.tmp.name) / "dp_driven.sqlite")

    def _model(self):
        return DpDriven.init(self.db, "d")

    def test_release_no_claim_returns_false_idempotent(self):
        # 无任何 claim 时 release 必须是幂等 no-op → False，且不抛错。
        model = self._model()
        self.assertFalse(model.release(m.CLAIM_PLAN, 0, agent="alice"))

    def test_reason_values_owner_other_force_none(self):
        model = self._model()
        tid = model.add_task("甲")
        model.claim(m.CLAIM_PLAN, tid, agent="alice")
        self.assertEqual(model.claim_release_reason(m.CLAIM_PLAN, tid, agent="alice"),
                         m.RELEASE_OUTCOME_RELEASED)
        self.assertEqual(model.claim_release_reason(m.CLAIM_PLAN, tid, agent="bob"),
                         m.RELEASE_OUTCOME_NOT_OWNER)
        self.assertEqual(model.claim_release_reason(m.CLAIM_PLAN, tid, agent="bob", force=True),
                         m.RELEASE_OUTCOME_RELEASED)
        self.assertEqual(model.claim_release_reason(m.CLAIM_PLAN, tid, agent=None),
                         m.RELEASE_OUTCOME_RELEASED)
        self.assertEqual(model.claim_release_reason(m.CLAIM_PLAN, tid + 99, agent="alice"),
                         m.RELEASE_OUTCOME_NO_CLAIM)

    def test_classifier_never_mutates_or_raises(self):
        model = self._model()
        tid = model.add_task("甲")
        model.claim(m.CLAIM_PLAN, tid, agent="alice")
        before = list(model.list_claims())
        # not_owner 只作为返回值，绝不抛（抛是 release 的职责）。
        self.assertEqual(model.claim_release_reason(m.CLAIM_PLAN, tid, agent="bob"),
                         m.RELEASE_OUTCOME_NOT_OWNER)
        self.assertEqual(model.list_claims(), before)

    def test_drift_lock_reason_matches_release(self):
        """全矩阵：对每个场景，claim_release_reason 的判别必须与 release() 的实际结局一致——
        RELEASED↔返回 True / NO_CLAIM↔返回 False / NOT_OWNER↔抛 E_CLAIM_NOT_OWNER。"""
        cases = [
            ("no_claim", False, dict(agent="alice"), m.RELEASE_OUTCOME_NO_CLAIM),
            ("owner", True, dict(agent="alice"), m.RELEASE_OUTCOME_RELEASED),
            ("other", True, dict(agent="bob"), m.RELEASE_OUTCOME_NOT_OWNER),
            ("other_force", True, dict(agent="bob", force=True), m.RELEASE_OUTCOME_RELEASED),
            ("agent_none", True, dict(agent=None), m.RELEASE_OUTCOME_RELEASED),
            ("none_no_claim", False, dict(agent=None), m.RELEASE_OUTCOME_NO_CLAIM),
        ]
        for label, do_claim, kwargs, expected in cases:
            with self.subTest(case=label):
                model = self._model()
                tid = model.add_task("甲")
                if do_claim:
                    model.claim(m.CLAIM_PLAN, tid, agent="alice")
                self.assertEqual(model.claim_release_reason(m.CLAIM_PLAN, tid, **kwargs), expected)
                if expected == m.RELEASE_OUTCOME_NOT_OWNER:
                    with self.assertRaises(DpDrivenError) as cm:
                        model.release(m.CLAIM_PLAN, tid, **kwargs)
                    self.assertEqual(cm.exception.code, "E_CLAIM_NOT_OWNER")
                elif expected == m.RELEASE_OUTCOME_RELEASED:
                    self.assertTrue(model.release(m.CLAIM_PLAN, tid, **kwargs))
                else:
                    self.assertFalse(model.release(m.CLAIM_PLAN, tid, **kwargs))

    def test_release_cli_emits_reason(self):
        # CLI 输出显式带回 reason，no-claim 与 released 可被外部消费方区分（#347 ② 目标）。
        import json
        import subprocess
        import sys
        cli = SKILL_DIR / "scripts" / "dp_driven_cli.py"
        subprocess.run([sys.executable, str(cli), "init", self.db, "--destination", "d"],
                       check=True, capture_output=True)
        subprocess.run([sys.executable, str(cli), "task", "add", self.db, "--name", "甲"],
                       check=True, capture_output=True)
        subprocess.run([sys.executable, str(cli), "claim", self.db, "plan", "0",
                        "--agent", "alice", "--no-lease"], check=True, capture_output=True)
        out = subprocess.run([sys.executable, str(cli), "release", self.db, "plan", "0",
                             "--agent", "alice"], check=True, capture_output=True).stdout
        self.assertEqual(json.loads(out)["reason"], m.RELEASE_OUTCOME_RELEASED)
        # 再释放一次 → 无状态 → no_claim（released:False）。
        out2 = subprocess.run([sys.executable, str(cli), "release", self.db, "plan", "0",
                              "--agent", "alice"], check=True, capture_output=True).stdout
        got = json.loads(out2)
        self.assertEqual(got["reason"], m.RELEASE_OUTCOME_NO_CLAIM)
        self.assertFalse(got["released"])


class ContainerClaim(unittest.TestCase):
    """#347① 容器 claim：父 ticket 的 live `covers` 租约沿 parent_id 覆盖无自身 claim 的子票。
    派生（不落新列），仅 ticket 层生效，plan 层 no-op（守住 §4.4「两层 claim 独立」）。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.model = DpDriven.init(str(Path(self.tmp.name) / "dp_driven.sqlite"), "d")

    def test_holder_writes_covered_child(self):
        p = self.model.add_ticket()
        c = self.model.add_ticket(parent_id=p)
        self.model.claim(m.CLAIM_TICKET, p, agent="alice", covers=True)
        self.model.set_ticket_status(c, S_DONE, agent="alice")   # 免逐片 claim/renew
        self.assertEqual(self.model.node_view(m.KIND_TICKET, c)["status"], S_DONE)

    def test_container_blocks_other_agent(self):
        p = self.model.add_ticket()
        c = self.model.add_ticket(parent_id=p)
        self.model.claim(m.CLAIM_TICKET, p, agent="alice", covers=True)
        with self.assertRaises(DpDrivenError) as cm:
            self.model.set_ticket_status(c, S_DONE, agent="bob")
        self.assertEqual(cm.exception.code, "E_CLAIM_HELD_BY_OTHER")

    def test_own_claim_preempts_container(self):
        # 子票被他人直接 claim（有自身 live claim）→ 容器不抢占，父持有者亦被挡。
        p = self.model.add_ticket()
        c = self.model.add_ticket(parent_id=p)
        self.model.claim(m.CLAIM_TICKET, p, agent="alice", covers=True)
        self.model.claim(m.CLAIM_TICKET, c, agent="bob")
        with self.assertRaises(DpDrivenError) as cm:
            self.model.set_ticket_status(c, S_DONE, agent="alice")
        self.assertEqual(cm.exception.code, "E_CLAIM_HELD_BY_OTHER")

    def test_no_covers_flag_no_container(self):
        p = self.model.add_ticket()
        c = self.model.add_ticket(parent_id=p)
        self.model.claim(m.CLAIM_TICKET, p, agent="alice")   # covers=False (默认)
        self.model.set_ticket_status(c, S_DONE, agent="bob")  # 自由子票，任何 agent 可写
        self.assertEqual(self.model.node_view(m.KIND_TICKET, c)["status"], S_DONE)

    def test_expired_container_releases_coverage(self):
        p = self.model.add_ticket()
        c = self.model.add_ticket(parent_id=p)
        self.model.claim(m.CLAIM_TICKET, p, agent="alice", lease_seconds=100, epoch=1000, covers=True)
        with self.assertRaises(DpDrivenError) as cm:            # live 租约挡 bob
            self.model.set_ticket_status(c, S_DONE, agent="bob", epoch=1050)
        self.assertEqual(cm.exception.code, "E_CLAIM_HELD_BY_OTHER")
        self.model.set_ticket_status(c, S_DONE, agent="bob", epoch=1200)  # 过期 → 覆盖失效

    def test_nested_subtree_covered(self):
        p = self.model.add_ticket()
        c1 = self.model.add_ticket(parent_id=p)
        c2 = self.model.add_ticket(parent_id=c1)               # 整棵子树
        self.model.claim(m.CLAIM_TICKET, p, agent="alice", covers=True)
        self.assertEqual(self.model.container_owner(c2, epoch=None), "alice")
        with self.assertRaises(DpDrivenError):
            self.model.set_ticket_status(c2, S_DONE, agent="bob")

    def test_container_owner_read(self):
        p = self.model.add_ticket()
        c = self.model.add_ticket(parent_id=p)
        self.assertIsNone(self.model.container_owner(c, epoch=None))    # 无容器
        self.model.claim(m.CLAIM_TICKET, p, agent="alice", covers=True)
        self.assertEqual(self.model.container_owner(c, epoch=None), "alice")
        self.assertEqual(self.model.release(m.CLAIM_TICKET, p, agent="alice"), True)
        self.assertIsNone(self.model.container_owner(c, epoch=None))    # 释放后覆盖消失

    def test_plan_claim_not_container(self):
        # plan 层 claim 带 covers 也不进入 ticket 门 → 两层独立不被破坏。
        tid = self.model.add_task("甲")
        c = self.model.add_ticket(task_id=tid)
        self.model.claim(m.CLAIM_PLAN, tid, agent="alice", covers=True)
        self.model.set_ticket_status(c, S_DONE, agent="bob")   # bob 可写自由 ticket（无 ticket 容器）


if __name__ == "__main__":
    unittest.main(verbosity=2)
