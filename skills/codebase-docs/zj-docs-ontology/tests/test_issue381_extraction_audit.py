#!/usr/bin/env python3
"""Issue #381: review-process-material gets a mechanical extraction audit.

The confirmation text asks the Human to confirm "any durable extraction", but
the report gives no structured view of which process units already have a
durable landing site. This seam adds an ``extraction_audit`` block to the
report: per-unit three-state verdict (landed / gap / process-only) plus a
signal-only ``EXTRACTION_GAP`` diagnostic for unresolved units.

Signal-only discipline: never an ERROR, never changes exit semantics (same as
DEBRIEF_NOT_EXTRACTED / doc-slop). The audit is a proposal input, not a gate.
"""
from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = SKILL_ROOT / "tests" / "fixtures"
SPEC_NAME = "docs_governance_issue381"
SPEC = importlib.util.spec_from_file_location(
    SPEC_NAME, SKILL_ROOT / "scripts" / "docs_governance.py"
)
assert SPEC and SPEC.loader
TOOL = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = TOOL
SPEC.loader.exec_module(TOOL)


def payload() -> dict:
    return TOOL.report(FIXTURES / "debrief-extracted-to", validate_links=True)


class ExtractionAuditTest(unittest.TestCase):
    def test_01_report_exposes_extraction_audit_block(self):
        # A fresh reviewer must see the value->landing-site view without
        # opening any process file. Absence = the #381 gap.
        self.assertIn("extraction_audit", payload())

    def test_02_three_states_from_receipts(self):
        audit = payload()["extraction_audit"]
        entries = audit["entries"] if isinstance(audit, dict) else audit
        by_name = {
            e["entry"] if isinstance(e, dict) else e[0]: e
            for e in entries
        }
        self.assertEqual(
            "landed",
            by_name["09:00 — Task: extracted to a durable page"]["state"],
        )
        self.assertEqual(
            "process-only",
            by_name["10:00 — Task: adjudicated no durable value"]["state"],
        )
        self.assertIn(
            "11:00 — Task: awaiting extraction",
            by_name,
        )
        self.assertEqual(
            "gap",
            by_name["11:00 — Task: awaiting extraction"]["state"],
        )

    def test_03_gap_fires_signal_only_not_error(self):
        diagnostics = payload()["diagnostics"]
        gaps = [d for d in diagnostics if d["code"] == "EXTRACTION_GAP"]
        self.assertEqual(2, len(gaps))  # pending + missing field
        for d in gaps:
            self.assertTrue(d.get("signal"))
            self.assertNotIn(d["code"], TOOL.ERROR_CODES)

    def test_05_confirmation_is_structured_with_audit_input(self):
        actions = [a for a in payload()["proposed_actions"]
                   if a.get("action") == "review-process-material"]
        self.assertEqual(1, len(actions))
        confirmation = actions[0]["confirmation"]
        self.assertIsInstance(confirmation, dict)
        self.assertIn("confirm_extraction", confirmation)
        self.assertIn("confirm_deletion", confirmation)
        self.assertIn("extraction_audit", confirmation["confirm_extraction"])

    def test_04_landed_names_the_target_path(self):
        audit = payload()["extraction_audit"]
        entries = audit["entries"] if isinstance(audit, dict) else audit
        landed = [e for e in entries if isinstance(e, dict) and e.get("state") == "landed"]
        self.assertTrue(landed)
        self.assertTrue(any(e.get("target") for e in landed))
