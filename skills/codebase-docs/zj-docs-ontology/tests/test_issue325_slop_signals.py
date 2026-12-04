#!/usr/bin/env python3
"""Slop → mechanical signal (issue #325).

The doc-slop checklist long stayed an audit-only list: nine rot classes a
reader spots by eye, none of them reachable from `docs_governance.py
--validate`. A green run therefore said nothing about page health — exactly the
"rule written but never executed" gap #325 removes. These tests pin the two
tractable classes as *coarse-filter signals*: a hit names path + line + matched
text, never changes the exit code, and the plan/design status exemption holds.

Seam under test: `report(validate_links=True)` diagnostics + `has_error()`, and
`check_gate.decide()` for the consumer-side escalation. No internal helper is
reached into — the scan is exercised only through the public report.
"""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = SKILL_ROOT / "tests" / "fixtures"
SCRIPTS = SKILL_ROOT / "scripts"

SPEC = importlib.util.spec_from_file_location(
    "docs_governance_issue325", SCRIPTS / "docs_governance.py"
)
assert SPEC and SPEC.loader
TOOL = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = TOOL
SPEC.loader.exec_module(TOOL)


def slop(payload: dict, code: str) -> list[dict]:
    return [item for item in payload["diagnostics"] if item["code"] == code]


class HistoryLeakSignalTest(unittest.TestCase):
    """SLOP_HISTORY_LEAK fires on a covered page that narrates its own past."""

    def payload(self) -> dict:
        return TOOL.report(FIXTURES / "slop-leak", validate_links=True)

    def test_code_is_an_exported_signal_not_an_error(self) -> None:
        self.assertIn(TOOL.SLOP_HISTORY_LEAK, TOOL.SIGNAL_CODES)
        self.assertNotIn(TOOL.SLOP_HISTORY_LEAK, TOOL.ERROR_CODES)

    def test_the_history_line_fires(self) -> None:
        hits = slop(self.payload(), TOOL.SLOP_HISTORY_LEAK)
        self.assertEqual(1, len(hits))

    def test_the_hit_names_path_line_and_matched_text(self) -> None:
        hit = slop(self.payload(), TOOL.SLOP_HISTORY_LEAK)[0]
        self.assertEqual("docs/prds/sloppy.md", hit["path"])
        self.assertEqual(6, hit["line"])
        self.assertIn("was renamed", hit["matched"])

    def test_a_clean_page_does_not_fire(self) -> None:
        paths = {item["path"] for item in slop(self.payload(), TOOL.SLOP_HISTORY_LEAK)}
        self.assertNotIn("docs/prds/clean.md", paths)

    def test_an_adr_page_is_exempt(self) -> None:
        """An ADR is the contract's designated home for history, so narrating a
        rename there is correct, not slop — the same template-reuse immunity
        FACT_NO_SINGLE_HOME gives ADR headings (found on the repo's own --validate:
        SLOP_HISTORY_LEAK fired on every ADR page)."""
        paths = {item["path"] for item in slop(self.payload(), TOOL.SLOP_HISTORY_LEAK)}
        self.assertNotIn("docs/zj-adr/0001-legacy-name.md", paths)

    def test_the_signal_does_not_change_exit_semantics(self) -> None:
        self.assertFalse(TOOL.has_error(self.payload()))


class StatusAnnotationSignalTest(unittest.TestCase):
    """SLOP_STATUS_ANNOTATION fires on a durable page, but plan/design are exempt."""

    def payload(self) -> dict:
        return TOOL.report(FIXTURES / "slop-leak", validate_links=True)

    def test_code_is_an_exported_signal_not_an_error(self) -> None:
        self.assertIn(TOOL.SLOP_STATUS_ANNOTATION, TOOL.SIGNAL_CODES)
        self.assertNotIn(TOOL.SLOP_STATUS_ANNOTATION, TOOL.ERROR_CODES)

    def test_a_prd_status_line_fires(self) -> None:
        hits = [h for h in slop(self.payload(), TOOL.SLOP_STATUS_ANNOTATION)
                if h["path"] == "docs/prds/sloppy.md"]
        self.assertEqual(1, len(hits))

    def test_the_hit_names_path_line_and_matched_text(self) -> None:
        hit = next(h for h in slop(self.payload(), TOOL.SLOP_STATUS_ANNOTATION)
                   if h["path"] == "docs/prds/sloppy.md")
        self.assertEqual(8, hit["line"])
        self.assertIn("not yet wired", hit["matched"])

    def test_a_design_page_stating_status_is_now_reported(self) -> None:
        """Design is no longer exempt (Human ruling 2026-12-04, superseding #325's
        blanket design exemption): the [定稿·已实现] markers on a design page were the
        original 'rough' complaint, so they surface now; only plan stays exempt.
        Advisory — the ship gate blocks solely on SLOP_BUILD_LEDGER."""
        paths = {h["path"] for h in slop(self.payload(), TOOL.SLOP_STATUS_ANNOTATION)}
        self.assertIn("docs/designs/status.md", paths)

    def test_a_clean_page_does_not_fire(self) -> None:
        paths = {h["path"] for h in slop(self.payload(), TOOL.SLOP_STATUS_ANNOTATION)}
        self.assertNotIn("docs/prds/clean.md", paths)

    def test_the_signal_does_not_change_exit_semantics(self) -> None:
        self.assertFalse(TOOL.has_error(self.payload()))


if __name__ == "__main__":
    unittest.main()
