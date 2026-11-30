#!/usr/bin/env python3
"""UNGOVERNED_CORPUS — post-closeout governed-directory coverage (issue #336).

Downstream of trial-run feedback #326 P1: after a zj-dp-driven run closes out,
its carrier directory leaves markdown behind that neither side owns — dp-driven
declares it durable-and-handed-off, ontology classifies the whole dir as
process material and (via UNMAPPED_PAGE's deliberate process-material exemption)
never map-checks it. A governed dir (one carrying a `.governed.json` marker)
whose pages resolve from no map link is therefore invisible to every check while
validate exits green. This signal closes that hole.

Design calls confirmed by the ontology owner (#336): independent code (not an
extension of UNMAPPED_PAGE), escalatable, requires a `.governed.json` marker as
the scan precondition, and map-link resolution is the sole truth of "governed"
(the marker's own `corpus` field is NOT read for the verdict).

Signal-only, like UNMAPPED_PAGE: the remedy is to register, reclassify, or
retire the page — never to delete on this signal.
"""

from __future__ import annotations

import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = SKILL_ROOT / "tests" / "fixtures"
SPEC_NAME = "docs_governance_ungoverned"

import importlib.util
import sys

SPEC = importlib.util.spec_from_file_location(
    SPEC_NAME, SKILL_ROOT / "scripts" / "docs_governance.py"
)
assert SPEC and SPEC.loader
TOOL = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = TOOL
SPEC.loader.exec_module(TOOL)


def ungoverned(payload: dict) -> list[dict[str, str]]:
    return [item for item in payload["diagnostics"] if item["code"] == "UNGOVERNED_CORPUS"]


class UngovernedCorpusDefectTest(unittest.TestCase):
    """缺陷态：a stranded page under a governed (marker-present) process dir fires."""

    def payload(self) -> dict:
        return TOOL.report(FIXTURES / "ungoverned-corpus", validate_links=True)

    def test_the_stranded_governed_page_fires(self) -> None:
        self.assertEqual(1, len(ungoverned(self.payload())))

    def test_the_signal_names_the_stranded_page(self) -> None:
        self.assertEqual(
            "docs/plans/run-a/stranded.md", ungoverned(self.payload())[0]["path"]
        )

    def test_the_registered_governed_page_stays_silent(self) -> None:
        paths = {item["path"] for item in ungoverned(self.payload())}
        self.assertNotIn("docs/plans/run-a/governing.md", paths)

    def test_the_remedy_is_register_reclassify_or_retire_never_delete(self) -> None:
        message = ungoverned(self.payload())[0]["message"]
        self.assertIn("register", message)
        self.assertIn("reclassify", message)
        self.assertIn("retire", message)
        self.assertIn("never delete", message)


class UngovernedCorpusMarkerPreconditionTest(unittest.TestCase):
    """前置门：only dirs carrying a `.governed.json` marker are scanned; a loose
    process page that is neither governed nor retired must stay silent (#336)."""

    def payload(self) -> dict:
        return TOOL.report(FIXTURES / "ungoverned-corpus", validate_links=True)

    def test_only_the_governed_dir_is_reported(self) -> None:
        self.assertEqual(1, len(ungoverned(self.payload())))

    def test_an_unmarked_process_page_stays_silent(self) -> None:
        paths = {item["path"] for item in ungoverned(self.payload())}
        self.assertNotIn("docs/plans/loose/stranded.md", paths)


class UngovernedCorpusExitSemanticsTest(unittest.TestCase):
    """§exit-seam：UNGOVERNED_CORPUS is a registered signal, never an error, and
    leaves has_error unchanged — mirroring UNMAPPED_PAGE's classification."""

    def payload(self) -> dict:
        return TOOL.report(FIXTURES / "ungoverned-corpus", validate_links=True)

    def test_registered_as_a_signal_not_an_error(self) -> None:
        self.assertIn("UNGOVERNED_CORPUS", TOOL.SIGNAL_CODES)
        self.assertNotIn("UNGOVERNED_CORPUS", TOOL.ERROR_CODES)

    def test_every_item_is_marked_signal(self) -> None:
        items = ungoverned(self.payload())
        self.assertTrue(items)
        self.assertTrue(all(item.get("signal") for item in items))

    def test_the_signal_does_not_change_exit_semantics(self) -> None:
        self.assertFalse(TOOL.has_error(self.payload()))


if __name__ == "__main__":
    unittest.main()
