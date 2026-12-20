#!/usr/bin/env python3
"""§3.5/§4.4 Finding 处置终态锁定 (issue #371 规则③) — a disposed finding is final.

Design intent:
- 首次处置 = 定钉：写终态 + completed_at + 摘除全部 membership（memo step）。
- §4.4 写明「已处置后的第二次写入应为空操作」→ 相同目标重试必须 no-op，不得刷新 completed_at。
- 冲突目标（如已完成后再要已放弃）不得静默改写终态——否则下游 blocks 派生会随终态翻转
  而在「解锁 / 重新阻塞」间跳动（#371 报告的正是这条），且违背 memo「解一次、处处命中」。

Run: python tests/test_dp_driven_disposal_idempotency.py
"""

import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
for p in (str(SKILL_DIR), str(SKILL_DIR / "scripts")):
    if p not in __import__("sys").path:
        __import__("sys").path.insert(0, p)

import dp_driven_model as m
from dp_driven_model import DpDriven, DpDrivenError, KIND_TICKET, KIND_FINDING


def fresh():
    tmp = tempfile.TemporaryDirectory()
    model = DpDriven.init(str(Path(tmp.name) / "dp_driven.sqlite"),
                          destination="d", now="t0")
    return model, tmp


class DisposalFirstWrite(unittest.TestCase):
    def setUp(self):
        self.model, self.tmp = fresh()
        self.addCleanup(self.tmp.cleanup)

    def test_first_dispose_writes_terminal_and_completed_at(self):
        f = self.model.add_finding()
        self.model.dispose_finding(f, m.S_DONE, now="t1")
        row = self.model._require_finding(f)
        self.assertEqual(row["status"], m.S_DONE)
        self.assertEqual(row["completed_at"], "t1")

    def test_first_dispose_clears_all_memberships(self):
        tid1 = self.model.add_task("a")
        tid2 = self.model.add_task("b")
        f = self.model.add_finding()
        self.model.add_finding_membership(f, tid1)
        self.model.add_finding_membership(f, tid2)
        self.model.dispose_finding(f, m.S_DONE, now="t1")
        self.assertEqual(self.model.find_memberships(f), [])


class DisposalReplay(unittest.TestCase):
    def setUp(self):
        self.model, self.tmp = fresh()
        self.addCleanup(self.tmp.cleanup)

    def test_same_target_retry_is_noop_preserves_first_completed_at(self):
        f = self.model.add_finding()
        self.model.dispose_finding(f, m.S_DONE, now="t1")
        # retry identical disposition with a different clock — must NOT refresh.
        self.model.dispose_finding(f, m.S_DONE, now="t9")
        row = self.model._require_finding(f)
        self.assertEqual(row["status"], m.S_DONE)
        self.assertEqual(row["completed_at"], "t1")

    def test_conflicting_target_is_rejected_keeps_first_result(self):
        f = self.model.add_finding()
        self.model.dispose_finding(f, m.S_DONE, now="t1")
        with self.assertRaises(DpDrivenError) as cm:
            self.model.dispose_finding(f, m.S_ABANDONED, now="t9")
        self.assertEqual(cm.exception.code, "E_FINDING_ALREADY_DISPOSED")
        row = self.model._require_finding(f)
        self.assertEqual(row["status"], m.S_DONE)      # first result preserved
        self.assertEqual(row["completed_at"], "t1")

    def test_conflicting_retry_does_not_reblock_downstream(self):
        # regression target of #371 ③: after a conflicting retry, a downstream ticket that
        # was unblocked by the first (DONE) dispose must remain unblocked.
        tid = self.model.add_task("t")
        tk = self.model.add_ticket(task_id=tid)
        f = self.model.add_finding()
        self.model.add_finding_membership(f, tid)
        self.model.add_blocks(KIND_FINDING, f, KIND_TICKET, tk)
        self.model.dispose_finding(f, m.S_DONE, now="t1")
        self.assertNotIn("blocked", self.model.node_view(KIND_TICKET, tk))
        with self.assertRaises(DpDrivenError):
            self.model.dispose_finding(f, m.S_ABANDONED, now="t9")
        self.assertNotIn("blocked", self.model.node_view(KIND_TICKET, tk))  # not re-blocked

    def test_abandoned_first_cannot_be_flipped_to_done(self):
        f = self.model.add_finding()
        self.model.dispose_finding(f, m.S_ABANDONED, now="t1")
        with self.assertRaises(DpDrivenError) as cm:
            self.model.dispose_finding(f, m.S_DONE, now="t9")
        self.assertEqual(cm.exception.code, "E_FINDING_ALREADY_DISPOSED")
        self.assertEqual(self.model._require_finding(f)["status"], m.S_ABANDONED)

    def test_conflict_message_names_first_result(self):
        f = self.model.add_finding()
        self.model.dispose_finding(f, m.S_DONE, now="t1")
        with self.assertRaises(DpDrivenError) as cm:
            self.model.dispose_finding(f, m.S_ABANDONED, now="t9")
        text = str(cm.exception)
        self.assertIn("已完成", text)     # the first terminal status is surfaced
        self.assertIn("t1", text)         # the first completed_at is surfaced

    def test_guardrail_force_path_still_works(self):
        # 护栏型仍需 force 才退役；一旦 force 处置为终态后同样受本闸门锁定。
        f = self.model.add_finding(kind=DpDriven.FINDING_GUARDRAIL)
        with self.assertRaises(DpDrivenError) as cm:
            self.model.dispose_finding(f, m.S_ABANDONED, now="t1")
        self.assertEqual(cm.exception.code, "E_GUARDRAIL_NOT_DISPOSABLE")
        self.model.dispose_finding(f, m.S_ABANDONED, now="t1", force=True)
        with self.assertRaises(DpDrivenError) as cm2:
            self.model.dispose_finding(f, m.S_DONE, now="t9", force=True)
        self.assertEqual(cm2.exception.code, "E_FINDING_ALREADY_DISPOSED")

    def test_invalid_target_still_rejected_before_terminal_guard(self):
        # 目标态非法（非终态）应在“已终态”判定之前先拒——避免非法值被误报为已处置冲突。
        f = self.model.add_finding()
        self.model.dispose_finding(f, m.S_DONE, now="t1")
        with self.assertRaises(DpDrivenError) as cm:
            self.model.dispose_finding(f, m.S_OPEN, now="t9")
        self.assertEqual(cm.exception.code, "E_INVALID_STATUS")


if __name__ == "__main__":
    unittest.main()
