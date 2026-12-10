#!/usr/bin/env python3
"""UNRESOLVED_SOURCE_ID — a plan-modification source must resolve to a spec ID.

T12 two-log model: the mod-log carries ``source_why_what`` — the stable ID of
the originating spec decision. At debrief consumption the ID is written into
the `## Plan 修改复盘` H2. This signal fires when that ID cannot be found
among the `[US-<slug>]` / `[D-<slug>]` IDs in the repository's specs area
(`docs/specs/*.md`). It is signal-only, never a gate: an unresolved reference
is a review signal, not a reason to block or delete process material.
"""

from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "source-id-check"

spec = importlib.util.spec_from_file_location(
    "docs_governance_source_id", SKILL_ROOT / "scripts" / "docs_governance.py"
)
assert spec and spec.loader
TOOL = importlib.util.module_from_spec(spec)
spec.loader.exec_module(TOOL)


class SourceIdReceiptTest(unittest.TestCase):
    def test_scanner_exists(self) -> None:
        self.assertTrue(hasattr(TOOL, "scan_source_id_receipts"))

    def test_unresolved_source_id_fires_signal(self) -> None:
        diags = TOOL.scan_source_id_receipts(FIXTURES, ["plans", "debriefs", "specs"], [])
        codes = [d["code"] for d in diags]
        self.assertIn("UNRESOLVED_SOURCE_ID", codes)
        unresolved = [d for d in diags if d["code"] == "UNRESOLVED_SOURCE_ID"]
        self.assertEqual(1, len(unresolved))
        self.assertIn("US-does-not-exist", unresolved[0]["message"])

    def test_resolved_ids_do_not_fire(self) -> None:
        diags = TOOL.scan_source_id_receipts(FIXTURES, ["plans", "debriefs", "specs"], [])
        unresolved = [d for d in diags if d["code"] == "UNRESOLVED_SOURCE_ID"]
        for d in unresolved:
            self.assertNotIn("US-login-retry", d["message"])

    def test_signal_is_never_a_gate(self) -> None:
        rules = json.loads((SKILL_ROOT / "references" / "gate-rules.json").read_text())
        self.assertIn("UNRESOLVED_SOURCE_ID", rules["never_gate_signals"])
        self.assertNotIn("UNRESOLVED_SOURCE_ID", rules["escalatable_signals"])

    def test_signal_registered_in_tool_codes(self) -> None:
        self.assertIn("UNRESOLVED_SOURCE_ID", TOOL.SIGNAL_CODES)


if __name__ == "__main__":
    unittest.main()
