#!/usr/bin/env python3
"""DEBRIEF_NOT_EXTRACTED — L1 signal for the debrief extraction receipt.

F4 (docs-system-upgrade T3): zj-debrief writes retro entries into
``docs/debriefs/`` as process material; a later Human-invoked ontology pass
decides what to extract. Without a machine-readable receipt there is no way to
tell an entry that was already extracted from one still awaiting governance —
the extraction chain is not mechanically checkable.

This signal closes that hole: every retro H2 entry must carry an
``extracted-to:`` line. Accepted terminal values:

* a path/target — durable extraction happened (where it went);
* ``none`` — adjudicated as no durable value.

Anything else (``pending``, empty, or a missing field) fires one signal per
entry. It is **never a gate**: process material is not blocked by an audit
signal, exactly like the doc-slop and domain-term audit surfaces.
"""

from __future__ import annotations

import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = SKILL_ROOT / "tests" / "fixtures"
SPEC_NAME = "docs_governance_retro_receipt"

import importlib.util
import sys

SPEC = importlib.util.spec_from_file_location(
    SPEC_NAME, SKILL_ROOT / "scripts" / "docs_governance.py"
)
assert SPEC and SPEC.loader
TOOL = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = TOOL
SPEC.loader.exec_module(TOOL)


def not_extracted(payload: dict) -> list[dict]:
    return [
        item for item in payload["diagnostics"]
        if item["code"] == "DEBRIEF_NOT_EXTRACTED"
    ]


class RetroReceiptDefectTest(unittest.TestCase):
    """缺陷态：未抽取（pending / 字段缺失）的 retro 条目各发一条 signal。"""

    def payload(self) -> dict:
        return TOOL.report(FIXTURES / "debrief-extracted-to", validate_links=True)

    def test_pending_and_missing_each_fire(self) -> None:
        self.assertEqual(2, len(not_extracted(self.payload())))

    def test_signal_names_the_entry_and_line(self) -> None:
        found = {item.get("entry"): item.get("line") for item in not_extracted(self.payload())}
        self.assertEqual("35", found.get("11:00 — Task: awaiting extraction"))
        self.assertEqual("45", found.get("12:00 — Task: field missing entirely"))

    def test_the_remedy_is_extract_or_adjudicate_never_delete(self) -> None:
        message = not_extracted(self.payload())[0]["message"]
        self.assertIn("extract", message.lower())
        self.assertIn("never delete", message)


class RetroReceiptSilentTest(unittest.TestCase):
    """已抽取（路径 / none / 粗体标签）的条目保持静默。"""

    def payload(self) -> dict:
        return TOOL.report(FIXTURES / "debrief-extracted-to", validate_links=True)

    def test_resolved_entries_stay_silent(self) -> None:
        entries = {item.get("entry") for item in not_extracted(self.payload())}
        for silent in (
            "09:00 — Task: extracted to a durable page",
            "10:00 — Task: adjudicated no durable value",
            "13:00 — Task: bold label with resolved target",
        ):
            self.assertNotIn(silent, entries)

    def test_no_retro_dir_is_not_a_defect(self) -> None:
        payload = TOOL.report(FIXTURES / "existing-map", validate_links=True)
        self.assertEqual([], not_extracted(payload))


class RetroReceiptNeverGateTest(unittest.TestCase):
    """signal-only 不变式：不是 ERROR、不可被 consumer 升格。"""

    def test_code_is_declared_signal_not_error(self) -> None:
        self.assertIn("DEBRIEF_NOT_EXTRACTED", TOOL.SIGNAL_CODES)
        self.assertNotIn("DEBRIEF_NOT_EXTRACTED", TOOL.ERROR_CODES)
        self.assertFalse(
            "DEBRIEF_NOT_EXTRACTED".startswith(tuple(TOOL.ERROR_PREFIXES))
        )

    def test_gate_rules_pin_it_as_never_gate(self) -> None:
        import json
        rules = json.loads((SKILL_ROOT / "references" / "gate-rules.json").read_text())
        self.assertIn("DEBRIEF_NOT_EXTRACTED", rules["never_gate_signals"])
        self.assertNotIn("DEBRIEF_NOT_EXTRACTED", rules["escalatable_signals"])

    def test_escalation_is_rejected(self) -> None:
        import json
        payload = TOOL.report(FIXTURES / "debrief-extracted-to", validate_links=True)
        gate = SKILL_ROOT / "scripts" / "check_gate.py"
        spec = importlib.util.spec_from_file_location("check_gate_retro", gate)
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        result = module.decide(payload, json.loads(
            (SKILL_ROOT / "references" / "gate-rules.json").read_text()
        ), {"DEBRIEF_NOT_EXTRACTED"})
        self.assertIn("DEBRIEF_NOT_EXTRACTED", result["rejected_escalations"])
        self.assertEqual("pass", result["verdict"])


class DebriefFieldContractTest(unittest.TestCase):
    """debrief 侧必须写明 receipt 字段，链路两端才可机查。"""

    def test_debrief_skill_documents_extracted_to(self) -> None:
        text = (SKILL_ROOT.parent / "zj-debrief" / "SKILL.md").read_text()
        self.assertIn("extracted-to", text)


if __name__ == "__main__":
    unittest.main()
