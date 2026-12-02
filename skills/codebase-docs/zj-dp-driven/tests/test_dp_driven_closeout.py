#!/usr/bin/env python3
"""§5.2 two-stage closeout — invariant locks.

Design:
  完成判定 → 导出 process-summary.md → Human 治理 md → 删 sqlite。
  顺序门 = is_complete + .governed.json marker + 显式 force。
"""

import json
import os
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
for p in (str(SKILL_DIR), str(SKILL_DIR / "scripts")):
    if p not in __import__("sys").path:
        __import__("sys").path.insert(0, p)

from dp_driven_model import (DpDriven, DpDrivenError, KIND_TICKET, KIND_FINDING,
                             S_DONE, S_ABANDONED, CLAIM_TICKET, CLAIM_PLAN)


class CloseoutSummary(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.db = str(self.root / "dp_driven.sqlite")
        self.md_a = str(self.root / "task_a.md")
        Path(self.md_a).write_text("# ctx a\n")
        self.md_f = str(self.root / "finding_0.md")
        Path(self.md_f).write_text("# finding\n")

    def build(self) -> DpDriven:
        m = DpDriven.init(self.db, destination="上线", now="t0")
        t1 = m.add_task("甲", context_md=self.md_a)
        t2 = m.add_task("乙")
        f0 = m.add_finding(md_path=self.md_f)             # finding first (id=0)
        up = m.add_ticket(task_id=t1, ref="gh#1")
        dn = m.add_ticket(task_id=t2, derived_from_finding=f0)
        m.add_finding_membership(f0, t1)
        m.add_finding_membership(f0, t2)      # 多归属
        m.add_blocks(KIND_TICKET, up, KIND_TICKET, dn)
        m.save()
        return m

    def test_summary_written_to_disk(self):
        m = self.build()
        out = str(self.root / "process-summary.md")
        m.closeout_export_summary(out)
        text = Path(out).read_text(encoding="utf-8")
        self.assertIn("# Process summary", text)
        self.assertIn("上线", text)
        self.assertIn("甲", text)
        self.assertIn("gh#1", text)                        # §2 ticket ref column
        self.assertIn("Cross-plan blocks", text)           # §3.6 F2 section header
        self.assertIn("Finding multi-membership", text)    # §3.4 section header
        self.assertIn("Ticket materialization", text)      # §7 Q1 section header
        # finding 0 belongs to plans 0,1 (多归属)
        self.assertIn("| 0 | 0,1 | 未完成 |", text)

    def test_summary_is_deterministic_byte_equal(self):
        m = self.build()
        a = str(self.root / "s1.md")
        b = str(self.root / "s2.md")
        m.closeout_export_summary(a)
        m.closeout_export_summary(b)
        self.assertEqual(Path(a).read_bytes(), Path(b).read_bytes())

    def test_closeout_export_does_not_delete_carrier(self):
        # §5.2 步 1: sqlite 仍在。
        m = self.build()
        out = str(self.root / "s.md")
        m.closeout_export_summary(out)
        self.assertTrue(os.path.exists(self.db))


class CloseoutGovernedGate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.db = str(self.root / "dp_driven.sqlite")

    def build_and_complete(self) -> DpDriven:
        m = DpDriven.init(self.db, destination="d")
        t = m.add_task("只一个")
        m.set_plan_status(t, S_DONE)
        m.save()
        return m

    def test_refuses_when_not_complete(self):
        m = DpDriven.init(self.db, destination="d")
        m.add_task("甲")   # still open
        with self.assertRaises(DpDrivenError) as cm:
            m.closeout_verify_governed()
        self.assertEqual(cm.exception.code, "E_NOT_COMPLETE")

    def test_refuses_when_marker_missing(self):
        m = self.build_and_complete()
        with self.assertRaises(DpDrivenError) as cm:
            m.closeout_verify_governed()
        self.assertEqual(cm.exception.code, "E_CLOSEOUT_NOT_GOVERNED")

    def test_marker_malformed_rejected(self):
        m = self.build_and_complete()
        marker = self.root / "dp_driven.governed.json"
        marker.write_text("not-json")
        with self.assertRaises(DpDrivenError) as cm:
            m.closeout_verify_governed(str(marker))
        self.assertEqual(cm.exception.code, "E_CLOSEOUT_MARKER_MALFORMED")

    def test_marker_without_governed_at_rejected(self):
        m = self.build_and_complete()
        marker = self.root / "x.governed.json"
        marker.write_text(json.dumps({"corpus": []}))
        with self.assertRaises(DpDrivenError) as cm:
            m.closeout_verify_governed(str(marker))
        self.assertEqual(cm.exception.code, "E_CLOSEOUT_MARKER_MALFORMED")

    def test_valid_marker_passes(self):
        m = self.build_and_complete()
        marker = self.root / "x.governed.json"
        marker.write_text(json.dumps({"governed_at": "t", "corpus": ["a.md"]}))
        payload = m.closeout_verify_governed(str(marker))
        self.assertEqual(payload["governed_at"], "t")


class CloseoutDelete(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.db = str(self.root / "dp_driven.sqlite")
        self.md = str(self.root / "corpus.md")
        Path(self.md).write_text("# durable\n")

    def ready(self) -> DpDriven:
        m = DpDriven.init(self.db, destination="d")
        t = m.add_task("甲", context_md=self.md)
        m.set_plan_status(t, S_DONE)
        m.save()
        marker = self.root / "dp_driven.governed.json"
        marker.write_text(json.dumps({"governed_at": "t1", "corpus": [self.md]}))
        return m

    def test_delete_requires_force(self):
        m = self.ready()
        with self.assertRaises(DpDrivenError) as cm:
            m.closeout_delete_carrier(force=False)
        self.assertEqual(cm.exception.code, "E_CLOSEOUT_CONFIRM_REQUIRED")

    def test_delete_with_force_removes_sqlite_and_sidecars(self):
        m = self.ready()
        # simulate sidecars
        (self.root / "dp_driven.sqlite-wal").write_text("")
        (self.root / "dp_driven.sqlite-shm").write_text("")
        (self.root / "dp_driven.sqlite.lock").write_text("")
        deleted = m.closeout_delete_carrier(force=True)
        self.assertEqual(deleted, self.db)
        self.assertFalse(os.path.exists(self.db))
        self.assertFalse(os.path.exists(self.db + "-wal"))
        self.assertFalse(os.path.exists(self.db + "-shm"))
        self.assertFalse(os.path.exists(self.db + ".lock"))

    def test_md_corpus_survives_delete(self):
        """§5.3 md 是长期语料；sqlite 是过程燃料。删除不得触碰 md。"""
        m = self.ready()
        m.closeout_delete_carrier(force=True)
        self.assertTrue(os.path.exists(self.md))
        self.assertEqual(Path(self.md).read_text(encoding="utf-8"), "# durable\n")


class GovernedCorpusAudit(unittest.TestCase):
    """#326 P2: the marker's self-declared `corpus` is cross-checked against the .md files
    actually in the carrier dir — but as an ADVISORY signal that never raises and never
    blocks closeout (the marker itself is owned by zj-docs-ontology)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.db = str(self.root / "dp_driven.sqlite")
        self.m = DpDriven.init(self.db, destination="d")

    def test_consistent(self):
        (self.root / "a.md").write_text("# a\n")
        sig = self.m.closeout_audit_corpus({"corpus": ["a.md"]})
        self.assertTrue(sig["consistent"])
        self.assertEqual(sig["missing_on_disk"], [])
        self.assertEqual(sig["undeclared_md"], [])

    def test_missing_on_disk(self):
        (self.root / "a.md").write_text("# a\n")
        sig = self.m.closeout_audit_corpus({"corpus": ["a.md", "ghost.md"]})
        self.assertFalse(sig["consistent"])
        self.assertEqual(sig["missing_on_disk"], ["ghost.md"])

    def test_undeclared_md(self):
        (self.root / "a.md").write_text("# a\n")
        (self.root / "orphan.md").write_text("# orphan\n")   # governed md not listed → the P1 handoff gap
        sig = self.m.closeout_audit_corpus({"corpus": ["a.md"]})
        self.assertEqual(sig["undeclared_md"], ["orphan.md"])
        self.assertFalse(sig["consistent"])

    def test_basename_robust_to_path_form(self):
        (self.root / "a.md").write_text("# a\n")
        # an absolute path entry must still compare equal to the on-disk basename (Q1)
        sig = self.m.closeout_audit_corpus({"corpus": [str(self.root / "a.md")]})
        self.assertTrue(sig["consistent"], sig)

    def test_corpus_absent_is_signaled_not_fatal(self):
        sig = self.m.closeout_audit_corpus({"governed_at": "t"})
        self.assertTrue(sig.get("corpus_absent"))
        self.assertFalse(sig["consistent"])

    def test_never_raises_on_garbage(self):
        for bad in (None, {}, {"corpus": None}, {"corpus": "not-a-list"}):
            try:
                self.m.closeout_audit_corpus(bad)
            except Exception as e:   # noqa: BLE001 - must never raise (non-gating)
                self.fail(f"audit raised on {bad!r}: {e}")


class GovernedProvenanceAudit(unittest.TestCase):
    """#348 ②: the marker's optional `audit_ref` is surfaced as an ADVISORY provenance handle —
    it never raises, never gates delete, and never changes the corpus-consistency verdict. This is
    the post-hoc audit trail independent of mere marker existence (§5.2)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.db = str(self.root / "dp_driven.sqlite")
        self.m = DpDriven.init(self.db, destination="d")

    def test_handle_present_when_nonempty_str(self):
        prov = self.m.closeout_audit_provenance({"audit_ref": "docs/ontology/report.md#run-a"})
        self.assertTrue(prov["declared"])
        self.assertTrue(prov["handle_present"])
        self.assertEqual(prov["audit_ref"], "docs/ontology/report.md#run-a")

    def test_absent_when_key_missing(self):
        prov = self.m.closeout_audit_provenance({"governed_at": "t", "corpus": ["a.md"]})
        self.assertFalse(prov["declared"])
        self.assertFalse(prov["handle_present"])
        self.assertIsNone(prov["audit_ref"])

    def test_declared_but_not_present_on_empty_or_nonstring(self):
        # an empty string or a non-string is "declared" (key exists) but not a usable handle
        for payload in ({"audit_ref": ""}, {"audit_ref": 42}, {"audit_ref": None}):
            prov = self.m.closeout_audit_provenance(payload)
            self.assertTrue(prov["declared"], payload)
            self.assertFalse(prov["handle_present"], payload)

    def test_never_raises_on_garbage(self):
        for bad in (None, {}, {"audit_ref": None}, {"audit_ref": "x"}, "not-a-dict", 123):
            try:
                self.m.closeout_audit_provenance(bad)
            except Exception as e:   # noqa: BLE001 - must never raise (non-gating)
                self.fail(f"provenance raised on {bad!r}: {e}")

    def test_independent_of_corpus_verdict(self):
        # a provenance handle neither creates nor masks a corpus inconsistency (separate signals)
        (self.root / "orphan.md").write_text("# o\n")
        corpus = self.m.closeout_audit_corpus({"corpus": ["ghost.md"]})
        self.assertFalse(corpus["consistent"])
        prov = self.m.closeout_audit_provenance({"corpus": ["ghost.md"], "audit_ref": "r"})
        self.assertTrue(prov["handle_present"])


class OpenItemCarry(unittest.TestCase):
    """#352 / fork-on-closeout: open items must be carried to a successor carrier before
    the source sqlite is deleted. RED until `closeout_open_ids` / `closeout_verify_carry`
    and the delete gate exist. This class is the tk0 contract — do not implement here."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.db = str(self.root / "dp_driven.sqlite")
        self.md = str(self.root / "corpus.md")
        Path(self.md).write_text("# durable\n")
        self.receipt_path = self.root / "dp_driven.successor.json"

    def ready(self) -> DpDriven:
        """所有 plan 终态，但保留一条 open finding + 一条 open ticket (issue #352 的形状)。"""
        m = DpDriven.init(self.db, destination="d")
        t = m.add_task("甲", context_md=self.md)
        m.set_plan_status(t, S_DONE)
        m.add_finding(md_path=self.md)               # finding 0, open
        m.add_ticket(task_id=t, ref="gh#1")          # ticket 0, open
        m.save()
        (self.root / "dp_driven.governed.json").write_text(
            json.dumps({"governed_at": "t1", "corpus": [self.md]})
        )
        return m

    def receipt(self, *, carried_findings=None, carried_tickets=None,
                source_tickets=None) -> str:
        payload = {
            "forked_at": "t2",
            "source": "dp_driven.sqlite",
            "successor": "next.sqlite",
            "id_map": {"finding": {"0": 0}, "ticket": {"0": 0}},
            "source_open_at_fork": {
                "findings": [0],
                "tickets": [0] if source_tickets is None else source_tickets,
            },
            "carried_open": {
                "findings": [0] if carried_findings is None else carried_findings,
                "tickets": [0] if carried_tickets is None else carried_tickets,
            },
            "promoted_guardrails": [],
            "dropped": {"edges": [], "memberships": [], "refs": []},
        }
        self.receipt_path.write_text(json.dumps(payload))
        return str(self.receipt_path)

    def test_no_receipt_blocks_check_and_delete_and_keeps_sidecars(self):
        m = self.ready()
        for sfx in ("-wal", "-shm", ".lock"):
            (self.root / ("dp_driven.sqlite" + sfx)).write_text("")
        self.assertEqual(m.closeout_open_ids(), {"findings": [0], "tickets": [0]})
        with self.assertRaises(DpDrivenError) as cm:
            m.closeout_verify_carry()
        self.assertEqual(cm.exception.code, "E_OPEN_ITEMS_UNCARRIED")
        with self.assertRaises(DpDrivenError) as cm2:
            m.closeout_delete_carrier(force=True)
        self.assertEqual(cm2.exception.code, "E_OPEN_ITEMS_UNCARRIED")
        for sfx in ("", "-wal", "-shm", ".lock"):
            self.assertTrue(os.path.exists(self.db + sfx), sfx)
        self.assertTrue(os.path.exists(self.md))

    def test_partial_coverage_is_error(self):
        m = self.ready()
        self.receipt(carried_tickets=[])
        with self.assertRaises(DpDrivenError) as cm:
            m.closeout_verify_carry(str(self.receipt_path))
        self.assertEqual(cm.exception.code, "E_OPEN_ITEMS_UNCARRIED")
        self.assertTrue(os.path.exists(self.db))

    def test_ghost_carried_id_is_error(self):
        m = self.ready()
        self.receipt(carried_tickets=[99])          # 不在 source_open_at_fork 映射结果里
        with self.assertRaises(DpDrivenError) as cm:
            m.closeout_verify_carry(str(self.receipt_path))
        self.assertEqual(cm.exception.code, "E_OPEN_ITEMS_UNCARRIED")

    def test_new_open_id_after_fork_is_error(self):
        m = self.ready()
        self.receipt()
        m.add_ticket(task_id=0, ref="gh#2")          # ticket 1 = 快照外新增
        m.save()
        with self.assertRaises(DpDrivenError) as cm:
            m.closeout_verify_carry(str(self.receipt_path))
        self.assertEqual(cm.exception.code, "E_OPEN_ITEMS_ADDED_AFTER_FORK")
        self.assertTrue(os.path.exists(self.db))

    def test_subset_of_snapshot_passes(self):
        """fork 后某 open 项被处置 → 旧集合是快照子集，gate 必须放行。"""
        m = self.ready()
        self.receipt()
        m.set_ticket_status(0, S_DONE)
        m.save()
        m.closeout_verify_carry(str(self.receipt_path))   # must not raise

    def test_valid_receipt_allows_delete_and_removes_receipt(self):
        m = self.ready()
        rp = self.receipt()
        m.closeout_delete_carrier(force=True, receipt_path=rp)
        self.assertFalse(os.path.exists(self.db))
        self.assertFalse(os.path.exists(rp))
        self.assertTrue(os.path.exists(self.md))          # md corpus 仍存活


class OpenItemForkContract(unittest.TestCase):
    """tk1 — fork 搬运契约的红测 (RED until `closeout_fork` exists).

    核心不变量：后继库 `validate()==[]`。任何内部指针指向未搬运节点一律置 NULL
    并记入 dropped.refs；不允许「保留原值 + receipt 标注悬空」蒙混过关。
    """

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.db = str(self.root / "dp_driven.sqlite")
        self.succ = str(self.root / "next.sqlite")
        self.receipt_path = self.root / "dp_driven.successor.json"
        self.md = str(self.root / "corpus.md")
        Path(self.md).write_text("# durable\n")

    def build(self) -> DpDriven:
        """制造 issue #352 的形状 + 各种悬空引用：
        - task 0 终态（不搬运），task 1 终态（不搬运）
        - finding 0 open observation（搬运）；finding 1 open guardrail（不搬运，promote）
        - ticket 0 open，task_id=0（指向未搬运 task → 置 NULL）
        - ticket 1 open，parent_id=2（指向未搬运终态 ticket → 置 NULL）
        - ticket 2 终态（不搬运）
        - ticket 3 open，derived_from_finding=1（guardrail 作前驱非法 → 置 NULL）
        - ticket 4 open，derived_from_finding=0（搬运集内 → 重映射）
        - blocks edge 0→4 两端搬运 → 重映射；edge 2→4 一端未搬运 → 丢弃
        - claim(ticket 0) 与 claim(plan 0) 不跨代
        """
        m = DpDriven.init(self.db, destination="d")
        t0 = m.add_task("甲", context_md=self.md)
        t1 = m.add_task("乙")
        m.set_plan_status(t0, S_DONE)
        m.set_plan_status(t1, S_DONE)
        f0 = m.add_finding(md_path=self.md)
        f1 = m.add_finding(md_path=self.md, kind=DpDriven.FINDING_GUARDRAIL)
        m.add_finding_membership(f1, t0)
        tk0 = m.add_ticket(task_id=t0, ref="gh#0")            # ticket 0 (open)
        tk2 = m.add_ticket(task_id=t1)                        # ticket 1 (terminal, NOT carried)
        m.set_ticket_status(tk2, S_DONE)
        tk1 = m.add_ticket(parent_id=tk2)                     # ticket 2 (open, parent → 1)
        tk3 = m.add_ticket(derived_from_finding=f1)           # ticket 3 (guardrail-derived → NULL)
        tk4 = m.add_ticket(derived_from_finding=f0)           # ticket 4 (carried finding-derived)
        m.add_blocks(KIND_TICKET, tk0, KIND_TICKET, tk4)
        m.add_blocks(KIND_TICKET, tk2, KIND_TICKET, tk4)
        m.claim(CLAIM_TICKET, tk0, "stale-agent", lease_seconds=None)
        m.claim(CLAIM_PLAN, t0, "stale-agent", lease_seconds=None)
        m.save()
        return m

    def receipt(self) -> dict:
        m = self.build()
        return m.closeout_fork(self.succ)

    def test_fork_keeps_source_and_writes_sealed_successor(self):
        r = self.receipt()
        self.assertTrue(os.path.exists(self.db))            # 源库不动
        self.assertTrue(os.path.exists(self.succ))           # 后继库已建
        succ = DpDriven.open(self.succ)
        self.assertEqual(succ.validate(), [])                # 结构合法，铁律
        self.assertTrue(succ.data["meta"].get("carry_sealed"))
        self.assertEqual(r["source_open_at_fork"], {"findings": [0], "tickets": [0, 2, 3, 4]})

    def test_dangling_task_id_and_parent_id_become_null(self):
        r = self.receipt()
        succ = DpDriven.open(self.succ)
        imap_t = r["id_map"]["ticket"]
        tk0 = succ.data["tickets"][str(imap_t["0"])]        # task_id 指向未搬运 task 0
        self.assertIsNone(tk0["task_id"])
        tk1 = succ.data["tickets"][str(imap_t["2"])]        # parent_id 指向未搬运 ticket 1
        self.assertIsNone(tk1["parent_id"])
        self.assertIn("task_id", json.dumps(r["dropped"]["refs"]))
        self.assertIn("parent_id", json.dumps(r["dropped"]["refs"]))

    def test_guardrail_derived_ref_becomes_null_not_dangling(self):
        r = self.receipt()
        succ = DpDriven.open(self.succ)
        tk3 = succ.data["tickets"][str(r["id_map"]["ticket"]["3"])]
        self.assertIsNone(tk3["derived_from_finding"])        # guardrail 未搬运
        tk4 = succ.data["tickets"][str(r["id_map"]["ticket"]["4"])]
        self.assertEqual(tk4["derived_from_finding"], r["id_map"]["finding"]["0"])

    def test_guardrail_not_carried_and_membership_to_unmoved_task_dropped(self):
        r = self.receipt()
        succ = DpDriven.open(self.succ)
        self.assertNotIn("1", r["id_map"]["finding"])        # guardrail finding 1 不搬运
        self.assertEqual(r["promoted_guardrails"], [1])
        self.assertNotIn("1", [str(f["id"]) for f in succ.data["findings"].values()])
        f0 = succ.data["findings"][str(r["id_map"]["finding"]["0"])]
        self.assertEqual(f0.get("kind"), DpDriven.FINDING_OBSERVATION)
        # finding 0 的 membership 若指向未搬运 task 必须丢弃（这里未建 membership，断言结构为空）
        self.assertEqual(succ.data["memberships"], [])

    def test_blocks_edges_remap_or_drop_and_claims_do_not_cross(self):
        r = self.receipt()
        succ = DpDriven.open(self.succ)
        edges = [e for e in succ.data["edges"] if e["type"] == "blocks"]
        self.assertEqual(len(edges), 1)                       # 1→4 丢弃（ticket 1 终态），0→4 保留
        imap_t = r["id_map"]["ticket"]
        self.assertEqual((edges[0]["from_id"], edges[0]["to_id"]),
                         (imap_t["0"], imap_t["4"]))
        self.assertIn("1", json.dumps(r["dropped"]["edges"]))
        self.assertEqual(succ.data["claims"], [])             # claim/lease 不跨代
        self.assertFalse(os.path.exists(str(self.root / "next.events.jsonl")))
        self.assertFalse(os.path.exists(str(self.root / "next.governed.json")))

    def test_fork_rejects_incomplete_source_and_cross_dir_target(self):
        m = DpDriven.init(self.db, destination="d")
        m.add_task("未完")
        with self.assertRaises(DpDrivenError) as cm:
            m.closeout_fork(self.succ)
        self.assertEqual(cm.exception.code, "E_NOT_COMPLETE")
        m.set_plan_status(0, S_DONE)                          # 终态后再试
        other = str(self.root / "elsewhere" / "next.sqlite")
        (self.root / "elsewhere").mkdir()
        with self.assertRaises(DpDrivenError) as cm2:
            m.closeout_fork(other)
        self.assertEqual(cm2.exception.code, "E_CARRY_DIR_MISMATCH")

    # ── D3 恢复动作：重新 fork 幂等覆盖（方案 §3.1/§100）─────────────

    def test_refork_overwrites_sealed_successor_idempotently(self):
        m = self.build()
        self.closeout_fork_succ = m.closeout_fork(self.succ)
        # fork 后、delete 前：旧库出现新的 open 项（E_OPEN_ITEMS_ADDED_AFTER_FORK 场景）
        m.add_finding(md_path=self.md)                        # finding 2: open
        m.add_ticket(ref="gh#late")                           # ticket 5: open
        m.save()
        # 重新 fork 到同一 successor：sealed 态必须幂等覆盖，不得 E_CARRY_SUCCEEDED_EXISTS
        r2 = m.closeout_fork(self.succ)
        self.assertEqual(r2["source"], "dp_driven.sqlite")
        self.assertEqual(r2["carried_open"]["findings"], [0, 1])   # src 0 + 新 src 2
        self.assertEqual(len(r2["carried_open"]["tickets"]),
                         len(self.closeout_fork_succ["carried_open"]["tickets"]) + 1)
        succ = DpDriven.open(self.succ)
        self.assertEqual(succ.data["meta"]["carry_from"], "dp_driven.sqlite")
        self.assertEqual(str(succ.data["meta"]["carry_sealed"]).lower(), "true")
        self.assertEqual(len(succ.data["findings"]), 2)       # rebuilt, no stale rows
        # receipt 被覆盖为最新 fork 结果（tuple→list 经 JSON 规范化后比较）
        with open(self.receipt_path, encoding="utf-8") as fh:
            self.assertEqual(json.loads(json.dumps(r2)), json.load(fh))

    def test_refork_rejected_when_successor_unsealed(self):
        m = self.build()
        m.closeout_fork(self.succ)
        succ = DpDriven.open(self.succ)                       # 模拟 delete 成功后的解封态
        succ.data["meta"]["carry_sealed"] = False
        succ.save()
        with self.assertRaises(DpDrivenError) as cm:
            m.closeout_fork(self.succ)
        self.assertEqual(cm.exception.code, "E_CARRY_SUCCEEDED_EXISTS")

    def test_refork_rejected_for_foreign_successor(self):
        m = self.build()
        m.closeout_fork(self.succ)
        succ = DpDriven.open(self.succ)                       # sealed 但血统不符 → 不可覆盖
        succ.data["meta"]["carry_from"] = "other.sqlite"
        succ.save()
        with self.assertRaises(DpDrivenError) as cm:
            m.closeout_fork(self.succ)
        self.assertEqual(cm.exception.code, "E_CARRY_SUCCEEDED_EXISTS")


class OpenItemsAdvisory(unittest.TestCase):
    """#352 §3.6 / tk4: `complete-check` surfaces a derived advisory `open_items`
    (total + per-kind breakdown INCLUDING guardrails) so live state stays visible.
    Non-gating by contract: `is_complete()` semantics are untouched (§5.1), and the
    advisory deliberately counts guardrails even though `closeout_open_ids` (the
    carry gate) excludes them — observability and gating are different consumers."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.db = str(self.root / "dp_driven.sqlite")
        self.md = str(self.root / "corpus.md")
        Path(self.md).write_text("# durable\n")

    def build(self) -> DpDriven:
        m = DpDriven.init(self.db, destination="d")
        t = m.add_task("甲", context_md=self.md)
        m.set_plan_status(t, S_DONE)                      # plan terminal ⇒ complete
        m.add_finding(md_path=self.md)                    # finding 0: observation, open
        m.add_finding(md_path=self.md, kind=DpDriven.FINDING_GUARDRAIL)  # finding 1: guardrail, open
        m.add_ticket(task_id=t, ref="gh#1")               # ticket 0: open
        m.save()
        return m

    def test_advisory_counts_all_kinds_and_is_pure_readonly(self):
        m = self.build()
        before = (Path(self.db).read_bytes(), Path(self.db + "-wal").read_bytes()
                  if Path(self.db + "-wal").exists() else None)
        adv = m.open_items_advisory()
        after = (Path(self.db).read_bytes(), Path(self.db + "-wal").read_bytes()
                 if Path(self.db + "-wal").exists() else None)
        self.assertEqual(before, after)                   # pure read, no persistence (§3.1)
        self.assertEqual(adv["findings"], [0])
        self.assertEqual(adv["guardrails"], [1])          # guardrail IS visible here
        self.assertEqual(adv["tickets"], [0])
        self.assertEqual(adv["total"], 3)

    def test_advisory_is_non_gating_on_is_complete(self):
        m = self.build()
        self.assertTrue(m.is_complete())                  # §5.1 untouched: plan terminal ⇒ complete
        self.assertNotEqual(m.open_items_advisory()["total"], 0)

    def test_advisory_empty_on_clean_carrier(self):
        m = DpDriven.init(self.db, destination="d")
        t = m.add_task("净")
        m.set_plan_status(t, S_DONE)
        m.save()
        self.assertEqual(m.open_items_advisory(),
                         {"total": 0, "findings": [], "tickets": [], "guardrails": []})


if __name__ == "__main__":
    unittest.main(verbosity=2)
