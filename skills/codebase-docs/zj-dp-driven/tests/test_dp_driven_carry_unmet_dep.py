#!/usr/bin/env python3
"""§3.2/§5.2/#352 跨库交接丢「已放弃前置」边 (issue #371 规则②) — fork must not fake-unblock.

Design:
- §3.2「只有已完成才满足前置」：blocks 前驱未达成 已完成 则依赖项恒阻塞。
- #352/ADR 0014 决策 2：fork 只搬 open 节点，未搬运端点的 blocks 边丢弃留痕（receipt.dropped.edges）。
- 冲突点：当被丢弃的前驱 A 是 **已放弃**（终态但永不满足）而依赖 B 仍是 open 被搬运时，
  丢弃边会让 B 在后继库里**凭空失去阻塞**——把「A 永不满足」这个事实静默抹成「无阻塞」。

fix（本测试锁死）：closeout_fork 在写任何后继状态前检测此类边，命中则抛 E_CARRY_UNMET_DEP
并列出受影响 {edge, prereq, dependent}，交接暂停（源库与 successor 均不产出）。

对照不变：前驱 A 为 **已完成** 时丢弃该边是合法的（前置已满足），fork 照常成功。

Run: python tests/test_dp_driven_carry_unmet_dep.py
"""

import os
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
for p in (str(SKILL_DIR), str(SKILL_DIR / "scripts")):
    if p not in __import__("sys").path:
        __import__("sys").path.insert(0, p)

import dp_driven_model as m
from dp_driven_model import (DpDriven, DpDrivenError,
                             KIND_TICKET, KIND_FINDING)


class CarryUnmetDep(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.src = str(Path(self.dir.name) / "src.sqlite")
        self.succ = str(Path(self.dir.name) / "succ.sqlite")

    def _model_with_terminal_task(self):
        n = DpDriven.init(self.src, destination="d", now="t0")
        tid = n.add_task("done")
        n.set_plan_status(tid, m.S_DONE, now="t1")   # 满足 closeout 前置 is_complete()
        return n

    def test_fork_refuses_abandoned_prereq_with_open_dependent(self):
        n = self._model_with_terminal_task()
        a = n.add_finding(now="t0")
        n.dispose_finding(a, m.S_ABANDONED, now="t0")
        b = n.add_ticket(now="t0")                    # open, unassigned ⇒ carried
        n.add_blocks(KIND_FINDING, a, KIND_TICKET, b)
        self.assertTrue(n.node_view(KIND_TICKET, b).get("derived_blocked"))  # 源库内 B 确被阻塞
        with self.assertRaises(DpDrivenError) as cm:
            n.closeout_fork(self.succ, now="t2")
        self.assertEqual(cm.exception.code, "E_CARRY_UNMET_DEP")

    def test_refusal_writes_no_successor_and_keeps_source(self):
        n = self._model_with_terminal_task()
        a = n.add_finding(now="t0")
        n.dispose_finding(a, m.S_ABANDONED, now="t0")
        b = n.add_ticket(now="t0")
        n.add_blocks(KIND_FINDING, a, KIND_TICKET, b)
        n.save()                                              # 持久化源库（变更仅内存需显式落盘）
        with self.assertRaises(DpDrivenError):
            n.closeout_fork(self.succ, now="t2")
        self.assertFalse(os.path.exists(self.succ))   # 暂停：不产出后继
        self.assertTrue(os.path.exists(self.src))     # 源库不动
        reload = DpDriven.open(self.src)
        self.assertTrue(any("blocks" == e["type"] for e in reload.data["edges"]))  # 边仍在

    def test_error_lists_affected_edge(self):
        n = self._model_with_terminal_task()
        a = n.add_finding(now="t0")
        n.dispose_finding(a, m.S_ABANDONED, now="t0")
        b = n.add_ticket(now="t0")
        n.add_blocks(KIND_FINDING, a, KIND_TICKET, b)
        with self.assertRaises(DpDrivenError) as cm:
            n.closeout_fork(self.succ, now="t2")
        text = str(cm.exception)
        self.assertIn(str(a), text)                   # prereq finding id
        self.assertIn(str(b), text)                   # dependent ticket id

    def test_fork_allows_done_prereq_open_dependent(self):
        # 前驱已完成 = 前置已满足；丢弃该边合法，B 在后继库无阻塞是正确的。
        n = self._model_with_terminal_task()
        a = n.add_finding(now="t0")
        n.dispose_finding(a, m.S_DONE, now="t1")
        b = n.add_ticket(now="t0")
        n.add_blocks(KIND_FINDING, a, KIND_TICKET, b)
        rc = n.closeout_fork(self.succ, now="t2")
        self.assertTrue(os.path.exists(self.succ))
        self.assertTrue(rc["dropped"]["edges"])       # 边按 #352 丢弃留痕

    def test_fork_allows_open_prereq_both_carried(self):
        # 前驱仍是 open finding（被搬运）→ 边两端都搬运，边保留，B 继续阻塞。
        n = self._model_with_terminal_task()
        a = n.add_finding(now="t0")                   # open, not disposed → carried
        b = n.add_ticket(now="t0")
        n.add_blocks(KIND_FINDING, a, KIND_TICKET, b)
        rc = n.closeout_fork(self.succ, now="t2")
        self.assertTrue(os.path.exists(self.succ))
        succ = DpDriven.open(self.succ)
        b2 = rc["id_map"]["ticket"][str(b)]
        self.assertTrue(succ.node_view(KIND_TICKET, b2).get("derived_blocked"))  # 仍阻塞

    def test_fork_unaffected_when_no_abandoned_prereq(self):
        # 纯 open 依赖链，无已放弃前置 → 正常 fork。
        n = self._model_with_terminal_task()
        b1 = n.add_ticket(now="t0")
        b2 = n.add_ticket(now="t0")
        n.add_blocks(KIND_TICKET, b1, KIND_TICKET, b2)
        rc = n.closeout_fork(self.succ, now="t2")
        self.assertTrue(os.path.exists(self.succ))


if __name__ == "__main__":
    unittest.main()
