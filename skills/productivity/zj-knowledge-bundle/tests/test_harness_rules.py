#!/usr/bin/env python3
"""S3 contract tests: 首批 Harness 规则库（每条可追溯到 Human 基线 decisions）。

Authority: b-deterministic-bundle Plan §S3 / V3.
Core invariant: NO FABRICATED RULES — every rule must name a real decision in a
real signed snapshot (file + decision key). A rule with an unresolvable source is
rejected (E_UNTRACEABLE). Rules are reference-style: they anchor a Human decision
and distill its judgment; the machine never invents a rule without a Human basis.
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import harness_rules as hr  # noqa: E402


def baseline_dir(root: Path) -> Path:
    d = root / "baseline"
    d.mkdir(exist_ok=True)
    return d


def write_signed(d: Path, name: str, decisions: dict):
    p = d / name
    p.write_text(json.dumps({"decisions": decisions}, ensure_ascii=False), encoding="utf-8")
    return p


class HarnessRulesContract(unittest.TestCase):
    def test_01_rules_nonempty_and_traceable(self):
        """V3 part 1: rendered baseline yields >0 rules, each resolvable."""
        with tempfile.TemporaryDirectory() as t:
            d = baseline_dir(Path(t))
            # Fixture mirrors every decision key the seed rules anchor.
            write_signed(d, "p1_signed.json", {
                k: {"status": "resolved", "verdict": "x", "value": "y"}
                for k in ("P1-abandon", "P1-north-star", "P1-priority")
            })
            write_signed(d, "p2_route_signed.json", {
                k: {"status": "resolved", "verdict": "x", "value": "y"}
                for k in ("P2-dri-owner", "P2-route")
            })
            write_signed(d, "g5_g6_signed.json", {
                k: {"status": "resolved", "verdict": "x", "value": "y"}
                for k in ("G5-poc-verdict", "G5-suan-sheng", "G6-handoff")
            })
            rules = hr.seed_rules()
            self.assertGreater(len(rules), 0)
            report = hr.validate_traceability(rules, d)
            self.assertEqual(report["violations"], [], report)
            self.assertEqual(report["checked"], len(rules))

    def test_02_fabricated_rule_rejected(self):
        """V3 part 2: a rule citing a nonexistent decision is E_UNTRACEABLE."""
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            d = baseline_dir(root)
            write_signed(d, "p1_signed.json", {"P1-abandon": {"status": "resolved", "verdict": "x", "value": "y"}})
            bad = [{"id": "H-fake", "rule": "凭空规则",
                    "source": {"file": "p1_signed.json", "decision": "NO-SUCH-KEY"}}]
            with self.assertRaises(hr.HarnessError) as cm:
                hr.validate_traceability(bad, d, strict=True)
            self.assertEqual(cm.exception.code, hr.E_UNTRACEABLE)

    def test_03_missing_source_file_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            bad = [{"id": "H-x", "rule": "x", "source": {"file": "missing.json", "decision": "K"}}]
            with self.assertRaises(hr.HarnessError) as cm:
                hr.validate_traceability(bad, Path(t) / "none", strict=True)
            self.assertEqual(cm.exception.code, hr.E_UNTRACEABLE)

    def test_04_seed_rules_are_reference_style(self):
        """Every seed rule carries id/rule/source; source names file+decision."""
        for r in hr.seed_rules():
            self.assertIn("id", r)
            self.assertIn("rule", r)
            self.assertIn("source", r)
            self.assertIn("file", r["source"])
            self.assertIn("decision", r["source"])
            self.assertTrue(r["id"].startswith("H-"))

    def test_05_each_rule_maps_to_distinct_decision(self):
        """No two rules claim the same baseline decision (no double-counting)."""
        rules = hr.seed_rules()
        keys = [(r["source"]["file"], r["source"]["decision"]) for r in rules]
        self.assertEqual(len(keys), len(set(keys)), "duplicate baseline decision anchored")

    def test_06_rules_compatible_with_provider_input(self):
        """S3 rules feed S2 ProviderInput: each has an 'id' key."""
        import provider as prov
        rules = hr.seed_rules()
        inp = prov.ProviderInput(raw_entries=[], experiment={}, harness_rules=rules)
        self.assertEqual(inp.harness_rules[0]["id"], rules[0]["id"])

    def test_07_check_against_real_baseline_snapshots(self):
        """Against the actual slice3 signed snapshots: every seed rule resolves."""
        repo = Path(__file__).resolve().parents[4]  # skill -> ... -> repo root
        base = repo / "tmp" / "skills-outputs" / "zj-strategic-discuss" / "slice3"
        if not base.is_dir():
            self.skipTest("baseline snapshots not present (gitignored process zone)")
        report = hr.validate_traceability(hr.seed_rules(), base)
        self.assertEqual(report["violations"], [], report)


if __name__ == "__main__":
    unittest.main()
