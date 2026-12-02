#!/usr/bin/env python3
"""§4 CLI — end-to-end subprocess tests for dp_driven_cli.py.

The CLI is a thin wrapper around DpDriven, so these tests target: (a) exit-code mapping
(0/1/2/3/4), (b) stdout JSON shape for read commands, (c) that a happy orchestration
sequence (init → task → ticket → status → closeout) drives the carrier correctly.
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
CLI = SKILL_DIR / "scripts" / "dp_driven_cli.py"


class CliHarness(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = str(Path(self.tmp.name) / "dp_driven.sqlite")

    def run_cli(self, *args, expect_code=0, stdin=None):
        proc = subprocess.run(
            [sys.executable, str(CLI), *args],
            capture_output=True, text=True, input=stdin,
        )
        self.assertEqual(
            proc.returncode, expect_code,
            f"cmd={args}\nstdout={proc.stdout}\nstderr={proc.stderr}",
        )
        return proc


class HappyPath(CliHarness):
    def test_full_run(self):
        # §4.0 init
        p = self.run_cli("init", self.db, "--destination", "上线 v2")
        self.assertEqual(json.loads(p.stdout)["destination"], "上线 v2")
        # task
        p = self.run_cli("task", "add", self.db, "--name", "后端登录",
                         "--context-md", "c.md")
        tid = json.loads(p.stdout)["task_id"]
        # tickets + blocks
        p = self.run_cli("ticket", "add", self.db, "--task", str(tid), "--ref", "gh#1")
        a = json.loads(p.stdout)["ticket_id"]
        p = self.run_cli("ticket", "add", self.db, "--task", str(tid))
        b = json.loads(p.stdout)["ticket_id"]
        p = self.run_cli("blocks", "add", self.db, "--from", f"ticket:{a}", "--to", f"ticket:{b}")
        eid = json.loads(p.stdout)["edge_id"]
        # derived: b blocked
        p = self.run_cli("status", self.db, f"ticket:{b}")
        self.assertTrue(json.loads(p.stdout)["derived_blocked"])
        # claim → status → complete (single agent)
        self.run_cli("claim", self.db, "plan", str(tid), "--agent", "alice")
        self.run_cli("ticket", "status", self.db, str(a), "--set", "已完成", "--agent", "alice")
        # b unblocked now
        p = self.run_cli("status", self.db, f"ticket:{b}")
        self.assertNotIn("blocked", json.loads(p.stdout))
        self.run_cli("ticket", "status", self.db, str(b), "--set", "已完成", "--agent", "alice")
        p = self.run_cli("task", "status", self.db, str(tid), "--set", "已完成",
                         "--agent", "alice", "--summary", "上线")
        p = self.run_cli("complete-check", self.db)
        self.assertTrue(json.loads(p.stdout)["is_complete"])
        # claims list reflects plan claim persists
        p = self.run_cli("claims", "list", self.db)
        rows = json.loads(p.stdout)
        self.assertTrue(any(r["kind"] == "plan" and r["agent"] == "alice" for r in rows))


class PoolAndSettlement(CliHarness):
    def test_pool_and_settlement_roundtrip(self):
        self.run_cli("init", self.db, "--destination", "d")
        self.run_cli("ticket", "add", self.db, "--task", "999") if False else None  # skip; task 999 missing
        # init a real task then create pool items
        self.run_cli("task", "add", self.db, "--name", "主")
        # add 2 unassigned tickets + 1 orphan finding
        a = json.loads(self.run_cli("ticket", "add", self.db).stdout)["ticket_id"]
        b = json.loads(self.run_cli("ticket", "add", self.db).stdout)["ticket_id"]
        f = json.loads(self.run_cli("finding", "add", self.db).stdout)["finding_id"]
        p = self.run_cli("pool", self.db)
        self.assertEqual(
            {(i["kind"], i["id"]) for i in json.loads(p.stdout)},
            {("ticket", a), ("ticket", b), ("finding", f)},
        )
        p = self.run_cli("settlement", "run", self.db, "--name", "收尾")
        out = json.loads(p.stdout)
        self.assertEqual(len(out["items"]), 3)
        # pool now empty
        p = self.run_cli("pool", self.db)
        self.assertEqual(json.loads(p.stdout), [])


class ErrorMapping(CliHarness):
    def test_missing_db_exit3(self):
        self.run_cli("pool", "/nonexistent/dir/foo.sqlite", expect_code=3)

    def test_business_error_exit2(self):
        self.run_cli("init", self.db, "--destination", "d")
        # set_plan_status on nonexistent → E_NO_SUCH_PLAN → exit 2
        self.run_cli("task", "status", self.db, "999", "--set", "已完成", expect_code=2)

    def test_claim_conflict_exit2(self):
        self.run_cli("init", self.db, "--destination", "d")
        tid = json.loads(self.run_cli("task", "add", self.db, "--name", "x").stdout)["task_id"]
        self.run_cli("claim", self.db, "plan", str(tid), "--agent", "alice")
        # bob claim → E_CLAIM_HELD_BY_OTHER → exit 2
        self.run_cli("claim", self.db, "plan", str(tid), "--agent", "bob", expect_code=2)


class Closeout(CliHarness):
    def test_closeout_summary_then_delete(self):
        self.run_cli("init", self.db, "--destination", "d")
        tid = json.loads(self.run_cli("task", "add", self.db, "--name", "x").stdout)["task_id"]
        self.run_cli("task", "status", self.db, str(tid), "--set", "已完成")
        out_md = str(Path(self.tmp.name) / "process-summary.md")
        self.run_cli("closeout", "summary", self.db, "--out", out_md)
        self.assertTrue(Path(out_md).exists())
        # check without marker → E_CLOSEOUT_NOT_GOVERNED → 2
        self.run_cli("closeout", "check", self.db, expect_code=2)
        # drop marker → check passes
        marker = Path(self.tmp.name) / "dp_driven.governed.json"
        marker.write_text(json.dumps({"governed_at": "t1", "corpus": [out_md]}))
        self.run_cli("closeout", "check", self.db)
        # delete without --force → 2
        self.run_cli("closeout", "delete", self.db, expect_code=2)
        # with --force → 0, sqlite gone
        self.run_cli("closeout", "delete", self.db, "--force")
        self.assertFalse(Path(self.db).exists())


class CloseoutProvenanceCli(CliHarness):
    """#348 ②: closeout check surfaces the marker's optional audit_ref as a non-gating provenance
    handle; absent handle leaves exit code and delete behavior untouched."""

    def completed(self):
        self.run_cli("init", self.db, "--destination", "d")
        tid = json.loads(self.run_cli("task", "add", self.db, "--name", "x").stdout)["task_id"]
        self.run_cli("task", "status", self.db, str(tid), "--set", "已完成")

    def test_check_reports_absent_handle_without_blocking(self):
        self.completed()
        marker = Path(self.tmp.name) / "dp_driven.governed.json"
        marker.write_text(json.dumps({"governed_at": "t1", "corpus": []}))
        p = self.run_cli("closeout", "check", self.db)      # exit 0 despite no audit_ref
        prov = json.loads(p.stdout)["provenance"]
        self.assertFalse(prov["handle_present"])
        self.assertIn("NOTE", p.stderr)                      # advisory, non-gating

    def test_check_surfaces_declared_handle(self):
        self.completed()
        marker = Path(self.tmp.name) / "dp_driven.governed.json"
        marker.write_text(json.dumps({"governed_at": "t1", "corpus": [], "audit_ref": "onto#run-a"}))
        p = self.run_cli("closeout", "check", self.db)
        prov = json.loads(p.stdout)["provenance"]
        self.assertTrue(prov["handle_present"])
        self.assertEqual(prov["audit_ref"], "onto#run-a")
        self.assertNotIn("NOTE", p.stderr)

    def test_delete_still_removes_without_handle(self):
        self.completed()
        marker = Path(self.tmp.name) / "dp_driven.governed.json"
        marker.write_text(json.dumps({"governed_at": "t1", "corpus": []}))  # no audit_ref
        self.run_cli("closeout", "delete", self.db, "--force")             # still deletes
        self.assertFalse(Path(self.db).exists())


class OutputContract(CliHarness):
    def test_read_commands_emit_json(self):
        self.run_cli("init", self.db, "--destination", "d")
        for cmd in (["pool", self.db], ["validate", self.db], ["complete-check", self.db]):
            p = self.run_cli(*cmd)
            json.loads(p.stdout)   # must parse


class ClaimTtlCli(CliHarness):
    """§4.4 Phase-4a: lease/takeover/renew driven end-to-end via --now EPOCH."""

    def test_claim_then_expired_takeover(self):
        self.run_cli("init", self.db, "--destination", "d")
        self.run_cli("task", "add", self.db, "--name", "x")
        self.run_cli("claim", self.db, "plan", "0", "--agent", "alice",
                     "--lease-seconds", "100", "--now", "1000")
        # alice still holds at 1050
        rows = json.loads(self.run_cli("claims", "list", self.db, "--now", "1050").stdout)
        self.assertFalse([r for r in rows if r["kind"] == "plan"][0]["expired"])
        # expired at 1200 → bob takes over
        rows = json.loads(self.run_cli("claims", "list", self.db, "--now", "1200").stdout)
        self.assertTrue([r for r in rows if r["kind"] == "plan"][0]["expired"])
        self.run_cli("claim", self.db, "plan", "0", "--agent", "bob",
                     "--lease-seconds", "100", "--now", "1200")
        self.assertEqual(json.loads(self.run_cli("claims", "list", self.db, "--now", "1200").stdout)
                         [0]["agent"], "bob")

    def test_renew_extends(self):
        self.run_cli("init", self.db, "--destination", "d")
        self.run_cli("task", "add", self.db, "--name", "x")
        self.run_cli("claim", self.db, "plan", "0", "--agent", "alice",
                     "--lease-seconds", "100", "--now", "1000")
        self.run_cli("renew", self.db, "plan", "0", "--agent", "alice", "--now", "1080")
        rows = json.loads(self.run_cli("claims", "list", self.db, "--now", "1150").stdout)
        self.assertFalse([r for r in rows if r["kind"] == "plan"][0]["expired"])

    def test_no_lease_flag(self):
        self.run_cli("init", self.db, "--destination", "d")
        self.run_cli("task", "add", self.db, "--name", "x")
        self.run_cli("claim", self.db, "plan", "0", "--agent", "alice", "--no-lease", "--now", "0")
        rows = json.loads(self.run_cli("claims", "list", self.db, "--now", "1000000000").stdout)
        self.assertFalse([r for r in rows if r["kind"] == "plan"][0]["expired"])


class SoloMode(CliHarness):
    """A #327 P2: `--solo` is parameter sugar for single-operator runs — it translates to
    existing defaults (pin lease / agent=None) and guards contradictory combos as usage errors.
    No carrier state, no new DpDriven method (so #330's enum lock is untouched)."""

    def seeded(self):
        self.run_cli("init", self.db, "--destination", "solo")
        self.run_cli("task", "add", self.db, "--name", "T")
        for _ in range(3):
            self.run_cli("ticket", "add", self.db, "--task", "0")

    def test_solo_ticket_status_bypasses_live_claim_gate(self):
        self.seeded()
        self.run_cli("claim", self.db, "ticket", "0", "--agent", "alice", "--now", "1000")
        # contrast: an unexpired claim by another holder IS gated (exit 2)
        self.run_cli("ticket", "status", self.db, "0", "--set", "已完成",
                     "--agent", "bob", "--now", "1050", expect_code=2)
        # --solo forces agent=None (Human direct) → bypasses the gate (exit 0)
        p = self.run_cli("ticket", "status", self.db, "0", "--set", "已完成", "--solo", "--now", "1050")
        self.assertEqual(json.loads(p.stdout)["status"], "已完成")

    def test_solo_claim_pins_lease_no_expiry(self):
        self.seeded()
        self.run_cli("claim", self.db, "ticket", "1", "--agent", "carol", "--solo", "--now", "1000")
        rows = json.loads(self.run_cli("claims", "list", self.db, "--now", "9999999999").stdout)
        row = [r for r in rows if r["kind"] == "ticket" and r["ref_id"] == 1][0]
        self.assertFalse(row["expired"])            # pinned: never expires → no renew needed

    def test_solo_plus_agent_is_usage_error(self):
        self.seeded()
        p = self.run_cli("ticket", "status", self.db, "0", "--set", "未完成",
                         "--solo", "--agent", "bob", expect_code=1)
        self.assertIn("SOLO", p.stderr)

    def test_solo_plus_explicit_lease_is_usage_error(self):
        self.seeded()
        p = self.run_cli("claim", self.db, "ticket", "2", "--agent", "d",
                         "--solo", "--lease-seconds", "60", expect_code=1)
        self.assertIn("SOLO", p.stderr)

    def test_solo_renew_is_advised_noop(self):
        self.seeded()
        self.run_cli("claim", self.db, "ticket", "0", "--agent", "alice", "--solo", "--now", "1000")
        p = self.run_cli("renew", self.db, "ticket", "0", "--agent", "alice", "--solo", "--now", "1500")
        self.assertEqual(p.returncode, 0)
        self.assertIn("NOTE", p.stderr)             # tells the operator renew is unnecessary


class CarrySealedWindow(CliHarness):
    """tk2 — 封存窗口：fork 后到旧库 delete 成功前，后继库是只读的。
    RED until `closeout fork` / `init --from` and the centralized seal guard exist."""

    def setUp(self):
        super().setUp()
        self.root = Path(self.tmp.name)
        self.succ = str(self.root / "next.sqlite")
        self.md = str(self.root / "corpus.md")
        Path(self.md).write_text("# durable\n")

    def fork_ready(self) -> dict:
        """建一个所有 plan 终态、但带 open ticket 的源库，再 fork 出 sealed 后继。"""
        self.run_cli("init", self.db, "--destination", "d")
        p = self.run_cli("task", "add", self.db, "--name", "甲", "--context-md", self.md)
        tid = json.loads(p.stdout)["task_id"]
        self.run_cli("ticket", "add", self.db, "--task", str(tid), "--ref", "gh#1")
        self.run_cli("task", "status", self.db, str(tid), "--set", "已完成", "--solo")
        (self.root / "dp_driven.governed.json").write_text(
            json.dumps({"governed_at": "t1", "corpus": [self.md]})
        )
        p = self.run_cli("closeout", "fork", self.db, "--to", self.succ)
        return json.loads(p.stdout)

    def test_sealed_blocks_every_mutating_command(self):
        self.fork_ready()
        cases = (
            ("task", "add", self.succ, "--name", "x"),
            ("task", "status", self.succ, "0", "--set", "已完成", "--solo"),
            ("task", "summary", self.succ, "0", "--text", "x"),
            ("finding", "add", self.succ),
            ("finding", "dispose", self.succ, "0", "--to", "已完成"),
            ("ticket", "add", self.succ, "--task", "0"),
            ("ticket", "assign", self.succ, "0", "--task", "NULL"),
            ("ticket", "status", self.succ, "0", "--set", "已完成", "--solo"),
            ("blocks", "add", self.succ, "--from", "ticket:0", "--to", "ticket:1"),
            ("edge", "remove", self.succ, "0"),
            ("hold", self.succ, "ticket:0", "--reason", "x"),
            ("claim", self.succ, "ticket", "0", "--agent", "a", "--solo"),
            ("release", self.succ, "ticket", "0", "--agent", "a"),
            ("settlement", "run", self.succ, "--name", "s"),
            ("orchestrate", self.succ, "--agent", "a", "--execute"),
        )
        for args in cases:
            with self.subTest(cmd=args[0:2]):
                p = self.run_cli(*args, expect_code=2)
                self.assertIn("E_CARRY_SEALED", p.stderr)

    def test_sealed_allows_read_commands(self):
        self.fork_ready()
        for args in (
            ("status", self.succ, "ticket:0"),
            ("pool", self.succ),
            ("validate", self.succ),
            ("complete-check", self.succ),
            ("suggest", self.succ),
            ("viz", self.succ),
            ("metrics", "report", self.succ),
        ):
            with self.subTest(cmd=args[0:2]):
                self.run_cli(*args, expect_code=0)

    def test_init_from_does_not_copy_or_unseal(self):
        self.fork_ready()
        before = sorted(p.name for p in self.root.glob("*.sqlite"))
        self.run_cli("init", self.succ, "--from", self.db, "--destination", "next run")
        after = sorted(p.name for p in self.root.glob("*.sqlite"))
        self.assertEqual(before, after)                    # 不产生第三个库
        p = self.run_cli("ticket", "status", self.succ, "0", "--set", "已完成", "--solo",
                         expect_code=2)
        self.assertIn("E_CARRY_SEALED", p.stderr)           # init 不解封

    def test_delete_success_unseals_successor(self):
        self.fork_ready()
        self.run_cli("closeout", "delete", self.db, "--force")
        self.assertFalse(os.path.exists(self.db))           # 旧库已删
        self.run_cli("ticket", "status", self.succ, "0", "--set", "已完成", "--solo")

    def test_refork_rejected_after_unseal(self):
        self.fork_ready()
        self.run_cli("closeout", "delete", self.db, "--force")
        p = self.run_cli("closeout", "fork", self.db, "--to", self.succ, expect_code=3)
        self.assertIn("E_DB_MISSING", p.stderr)             # 旧库没了，重新 fork 自然不可能


if __name__ == "__main__":
    unittest.main(verbosity=2)
