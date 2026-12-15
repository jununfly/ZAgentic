#!/usr/bin/env python3
"""Slice 6a canaries — handoff closure gate + plan-skeleton builder.

Run: python3 -m unittest discover -s tests -t .
Each invariant is red in its defect state, green when fixed.
"""
from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import cli_handoff  # noqa: E402
import handoff  # noqa: E402

CONFIG = handoff.load_config()


def signed_fixture(**overrides) -> dict:
    base = {
        "topic": "raw-to-bundle",
        "signed_at": "2026-12-14T23:50:02+0800",
        "closure": {
            "all_agendas": "G1-G6 全部完成",
            "decisions_signed_total": 10,
        },
        "decisions": {
            "G5-poc-verdict": {"status": "resolved", "verdict": "转 B"},
            "G5-suan-sheng": {"status": "resolved", "verdict": "通过"},
            "G6-handoff": {"status": "resolved", "verdict": "移交"},
        },
        "handoff_contract": {
            "Context": "北极星：raw/ 可读写 + decisions 固化",
            "Goals": "Human 零介入生成 decisions，召准率达门槛",
            "Non-goals": "离线全文检索、effect 边精细建模",
            "Scope": "确定性代码 + 可替换 Provider + Harness",
            "Verification": "固定 raw/ 做 AB test",
        },
    }
    base.update(overrides)
    return base


def codes(exc) -> set[str]:
    return {getattr(exc, "code", "")}


class ClosureGateCanary(unittest.TestCase):
    def test_valid_snapshot_passes(self):
        ok = handoff.verify_handoff(signed_fixture(), CONFIG)
        self.assertTrue(ok["ok"])
        self.assertEqual(ok["decisions_in_snapshot"], 3)
        self.assertEqual(ok["decisions_signed_total"], 10)

    def test_cumulative_count_not_snapshot_size(self):
        # regression: count=10 (run total) but snapshot has only 3 decisions —
        # must NOT fail on the count/map-size mismatch.
        s = signed_fixture()
        s["closure"]["decisions_signed_total"] = 10
        self.assertTrue(handoff.verify_handoff(s, CONFIG)["ok"])

    def test_missing_agenda_marker_is_red(self):
        s = signed_fixture()
        s["closure"]["all_agendas"] = "G1-G5 完成"
        with self.assertRaises(handoff.HandoffError) as ctx:
            handoff.verify_handoff(s, CONFIG)
        self.assertIn(CONFIG["closure_gate"]["error_code"], codes(ctx.exception))

    def test_unresolved_decision_is_red_then_green(self):
        s = signed_fixture()
        s["decisions"]["G6-handoff"]["status"] = "open"
        with self.assertRaises(handoff.HandoffError) as ctx:
            handoff.verify_handoff(s, CONFIG)
        self.assertIn("E_HANDOFF_NOT_PASSED", codes(ctx.exception))
        s["decisions"]["G6-handoff"]["status"] = "resolved"          # fix
        self.assertTrue(handoff.verify_handoff(s, CONFIG)["ok"])

    def test_missing_closure_is_red(self):
        s = signed_fixture()
        del s["closure"]
        with self.assertRaises(handoff.HandoffError):
            handoff.verify_handoff(s, CONFIG)

    def test_nonpositive_count_is_red(self):
        s = signed_fixture()
        s["closure"]["decisions_signed_total"] = 0
        with self.assertRaises(handoff.HandoffError):
            handoff.verify_handoff(s, CONFIG)


class SkeletonBuilderCanary(unittest.TestCase):
    def test_seven_sections_draft_not_frozen(self):
        sk = handoff.build_plan_skeleton(signed_fixture(), "raw-to-bundle", "2026-12-15", CONFIG)
        self.assertEqual(sk["status"], CONFIG["plan_status"])
        self.assertEqual(sk["frozen"], False)
        self.assertEqual(len(sk["sections"]), 7)
        for sec in CONFIG["sections"]:
            self.assertIn(f"## {sec['heading']}", sk["md"])
        self.assertIn("status: draft", sk["md"])
        self.assertNotIn("status: frozen", sk["md"])

    def test_five_sections_mapped_two_placeholder(self):
        s = signed_fixture()
        sk = handoff.build_plan_skeleton(s, "raw-to-bundle", "2026-12-15", CONFIG)
        # 5 contract values land verbatim
        for key, value in s["handoff_contract"].items():
            self.assertIn(value.strip(), sk["md"])
        # 2 non-contract sections carry the placeholder (Implementation Steps +
        # Risks; "Context / Background" is ONE section mapped from handoff).
        placeholder = CONFIG["placeholder"]
        self.assertEqual(sk["md"].count(placeholder), 2)

    def test_missing_contract_section_is_red_then_green(self):
        s = signed_fixture()
        del s["handoff_contract"]["Verification"]
        with self.assertRaises(handoff.HandoffError):
            handoff.build_plan_skeleton(s, "raw-to-bundle", "2026-12-15", CONFIG)
        s["handoff_contract"]["Verification"] = "固定 raw/ AB test"     # fix
        sk = handoff.build_plan_skeleton(s, "raw-to-bundle", "2026-12-15", CONFIG)
        self.assertIn("固定 raw/ AB test", sk["md"])

    def test_topic_naming_red_then_green(self):
        with self.assertRaises(handoff.HandoffError) as ctx:
            handoff.build_plan_skeleton(signed_fixture(), "Bad_Topic", "2026-12-15", CONFIG)
        self.assertIn("E_TOPIC_INVALID", codes(ctx.exception))
        sk = handoff.build_plan_skeleton(signed_fixture(), "good-topic", "2026-12-15", CONFIG)  # fix
        self.assertEqual(sk["topic"], "good-topic")

    def test_three_file_layout(self):
        sk = handoff.build_plan_skeleton(signed_fixture(), "raw-to-bundle", "2026-12-15", CONFIG)
        self.assertEqual(sk["files"], ["raw-to-bundle.md", "raw-to-bundle.mod.jsonl",
                                        "raw-to-bundle.diff.jsonl"])

    def test_purity(self):
        s = signed_fixture()
        snap = copy.deepcopy(s)
        handoff.verify_handoff(s, CONFIG)
        handoff.build_plan_skeleton(s, "raw-to-bundle", "2026-12-15", CONFIG)
        self.assertEqual(s, snap)


class ConfigDrivenCanary(unittest.TestCase):
    def test_status_injection_flips_draft(self):
        cfg = copy.deepcopy(CONFIG)
        cfg["plan_status"] = "review"
        sk = handoff.build_plan_skeleton(signed_fixture(), "raw-to-bundle", "2026-12-15", cfg)
        self.assertIn("status: review", sk["md"])
        self.assertNotIn("status: draft", sk["md"])

    def test_placeholder_injection(self):
        cfg = copy.deepcopy(CONFIG)
        cfg["placeholder"] = "<!-- CUSTOM -->"
        sk = handoff.build_plan_skeleton(signed_fixture(), "raw-to-bundle", "2026-12-15", cfg)
        self.assertEqual(sk["md"].count("<!-- CUSTOM -->"), 2)

    def test_section_source_injection(self):
        cfg = copy.deepcopy(CONFIG)
        # flip Context to placeholder -> its contract value must vanish, placeholder count 4
        cfg["sections"][0]["source"] = "placeholder"
        sk = handoff.build_plan_skeleton(signed_fixture(), "raw-to-bundle", "2026-12-15", cfg)
        self.assertNotIn(signed_fixture()["handoff_contract"]["Context"].strip(), sk["md"])


class CLICanary(unittest.TestCase):
    def _cli(self, argv: list[str]) -> int:
        """Run CLI main with stdout suppressed (it prints a result JSON)."""
        import contextlib
        import io
        buf = io.StringIO()
        err = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
            rc = cli_handoff.main(argv)
        text = buf.getvalue().strip()
        self._last_output = json.loads(text) if text else None  # failed gate prints no JSON
        return rc

    def test_cli_writes_three_files_draft(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "signed.json"
            p.write_text(json.dumps(signed_fixture(), ensure_ascii=False), encoding="utf-8")
            out = Path(td) / "plan"
            rc = self._cli([str(p), "--topic", "raw-to-bundle", "--out", str(out),
                            "--created", "2026-12-15"])
            self.assertEqual(rc, 0)
            self.assertTrue((out / "raw-to-bundle.md").exists())
            self.assertTrue((out / "raw-to-bundle.mod.jsonl").exists())
            self.assertTrue((out / "raw-to-bundle.diff.jsonl").exists())
            self.assertIn("status: draft", (out / "raw-to-bundle.md").read_text(encoding="utf-8"))
            self.assertEqual((out / "raw-to-bundle.mod.jsonl").read_text(encoding="utf-8"), "")

    def test_cli_idempotent_and_force(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "signed.json"
            p.write_text(json.dumps(signed_fixture(), ensure_ascii=False), encoding="utf-8")
            out = Path(td) / "plan"
            argv = [str(p), "--topic", "raw-to-bundle", "--out", str(out)]
            self._cli(argv)
            (out / "raw-to-bundle.md").write_text("EDITED", encoding="utf-8")
            rc = self._cli(argv)                                         # no force -> skip
            self.assertEqual(rc, 0)
            self.assertEqual((out / "raw-to-bundle.md").read_text(encoding="utf-8"), "EDITED")
            rc = self._cli(argv + ["--force"])                           # force -> overwrite
            self.assertEqual(rc, 0)
            self.assertIn("status: draft", (out / "raw-to-bundle.md").read_text(encoding="utf-8"))

    def test_cli_failed_gate_exits_2(self):
        with tempfile.TemporaryDirectory() as td:
            s = signed_fixture()
            s["closure"]["all_agendas"] = "G1-G5"
            p = Path(td) / "signed.json"
            p.write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
            rc = self._cli([str(p), "--topic", "raw-to-bundle", "--out", str(Path(td) / "plan")])
            self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
