#!/usr/bin/env python3
"""Ship-surface build-ledger (release-time governance).

The map-anchored checks never read a skill's SKILL.md / references/*.md — they
are not in the docs map — yet those are exactly the files installed on a user's
machine that carry the ``#NNN`` / ``Phase-N`` / ``随…落地`` / ``~~`` build ledger.
``scan_ship_surface`` reads the shipped surface directly and encodes the Human
tiering (SKILL.md hard, refs soft) as two codes, because ``check_gate.py`` gates
by code and stays unmodified.

The scenario is built in a temporary directory rather than a committed fixture:
the repository-wide skill-layout validator (``validate-zagentic-plugin.py``)
rejects any ``SKILL.md`` outside ``skills/<bucket>/<name>/`` with errors empty,
so a committed ``SKILL.md`` under ``tests/fixtures`` would break ``closure-lint``
and ``ui-contract``. A temp tree keeps the test hermetic and the validator clean
while still driving the real ``report()`` / ``scan_ship_surface`` / ``scan_doc_slop``
seams.
"""

from __future__ import annotations

import importlib.util
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL_ROOT / "scripts"


def _load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


TOOL = _load("docs_governance_ship", "docs_governance.py")
GATE = _load("check_gate_ship", "check_gate.py")


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text).lstrip("\n"), encoding="utf-8")


def build_ship_repo(root: Path) -> None:
    """A mini repo: docs map + a design page with a §10 landing index + a shipped
    skill (SKILL.md hard, references soft)."""
    _write(root / "AGENTS.md", """\
        docs-map: docs/team-map.md
        """)
    _write(root / "docs/team-map.md", """\
        # Team map

        - [Ledger design](designs/ledger.md)
        """)
    # line 6 body ledger -> advisory hit; the §10 section is the exempt landing index
    _write(root / "docs/designs/ledger.md", """\
        ---
        doc-kind: design
        ---
        # Exporter design

        The sink schema landed 随 PR #306 落地.

        ## 10. 实现回灌（landing index）

        | 项 | 锚点 |
        |---|---|
        | claims lease | 随 Phase-4a PR #313 落地 |
        | viz html | 随 Phase-4b 落地 |
        """)
    _write(root / "skills/demo/SKILL.md", """\
        ---
        name: demo
        description: demo skill entry.
        ---
        # demo

        Open-item carry (#347): fork copies state.
        The TTL lease shipped in Phase-4b.
        ~~旧框架问法~~ was redefined.
        """)
    _write(root / "skills/demo/references/cli.md", """\
        # demo CLI

        The carry gate was added in #352; the clock is wired on every path.
        """)


def hits(payload: dict, code: str) -> list[dict]:
    return [d for d in payload["diagnostics"] if d["code"] == code]


class ShipSurfaceLedgerTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        build_ship_repo(self.root)

    def payload(self) -> dict:
        return TOOL.report(self.root, validate_links=True)

    def test_codes_are_signals_not_errors(self) -> None:
        self.assertIn(TOOL.SLOP_BUILD_LEDGER, TOOL.SIGNAL_CODES)
        self.assertIn(TOOL.SLOP_BUILD_LEDGER_ADVISORY, TOOL.SIGNAL_CODES)
        self.assertNotIn(TOOL.SLOP_BUILD_LEDGER, TOOL.ERROR_CODES)
        self.assertNotIn(TOOL.SLOP_BUILD_LEDGER_ADVISORY, TOOL.ERROR_CODES)

    def test_skill_md_hits_the_hard_code(self) -> None:
        paths = {h["path"] for h in hits(self.payload(), TOOL.SLOP_BUILD_LEDGER)}
        self.assertEqual({"skills/demo/SKILL.md"}, paths)

    def test_the_hard_hit_names_path_line_and_matched_text(self) -> None:
        hit = next(h for h in hits(self.payload(), TOOL.SLOP_BUILD_LEDGER)
                   if h["matched"] == "#347")
        self.assertEqual("skills/demo/SKILL.md", hit["path"])
        self.assertIsInstance(hit["line"], int)
        self.assertTrue(hit["signal"])

    def test_phase_and_strikethrough_also_fire_on_skill_md(self) -> None:
        matched = {h["matched"] for h in hits(self.payload(), TOOL.SLOP_BUILD_LEDGER)
                   if h["path"] == "skills/demo/SKILL.md"}
        self.assertIn("Phase-4b", matched)
        self.assertIn("~~", matched)

    def test_references_and_design_hit_the_advisory_code(self) -> None:
        paths = {h["path"] for h in hits(self.payload(), TOOL.SLOP_BUILD_LEDGER_ADVISORY)}
        self.assertIn("skills/demo/references/cli.md", paths)  # refs = soft
        self.assertIn("docs/designs/ledger.md", paths)         # map-covered design = not shipped

    def test_tiering_is_isolated_between_codes(self) -> None:
        hard = {h["path"] for h in hits(self.payload(), TOOL.SLOP_BUILD_LEDGER)}
        soft = {h["path"] for h in hits(self.payload(), TOOL.SLOP_BUILD_LEDGER_ADVISORY)}
        self.assertFalse(hard & soft)

    def test_ledger_home_index_section_is_exempt(self) -> None:
        """§10-style 实现回灌 index is the ledger's one designated home: anchors /
        Phase refs inside it must NOT be flagged, while the same patterns in body
        prose (before the section) still fire. Mirrors adr-exempts-history."""
        design_hits = [
            h for h in hits(self.payload(), TOOL.SLOP_BUILD_LEDGER_ADVISORY)
            if h["path"] == "docs/designs/ledger.md"
        ]
        self.assertEqual(1, len(design_hits))
        self.assertEqual(6, design_hits[0]["line"])          # the body line only
        self.assertNotIn("Phase-4a", design_hits[0]["matched"])  # §10 lines absent

    def test_the_signals_do_not_change_exit_semantics(self) -> None:
        self.assertFalse(TOOL.has_error(self.payload()))


class GateTieringTest(unittest.TestCase):
    """check_gate escalates only the requested code: gating the hard tier must not
    block the refs / design (advisory) surface, which is how 'refs soft' holds
    without any change to check_gate.py."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        root = Path(self._tmp.name)
        build_ship_repo(root)
        self.rules = GATE.load_rules(GATE.DEFAULT_RULES)
        self.report = TOOL.report(root, validate_links=True)

    def test_hard_code_is_escalatable(self) -> None:
        self.assertIn(TOOL.SLOP_BUILD_LEDGER, self.rules["escalatable_signals"])

    def test_no_escalation_passes(self) -> None:
        verdict = GATE.decide(self.report, self.rules, set())
        self.assertEqual("pass", verdict["verdict"])

    def test_escalating_hard_code_fails_without_naming_advisory(self) -> None:
        verdict = GATE.decide(self.report, self.rules, {TOOL.SLOP_BUILD_LEDGER})
        self.assertEqual("fail", verdict["verdict"])
        self.assertEqual([TOOL.SLOP_BUILD_LEDGER], verdict["reasons"])
        self.assertNotIn(TOOL.SLOP_BUILD_LEDGER_ADVISORY, verdict["reasons"])


if __name__ == "__main__":
    unittest.main()
