#!/usr/bin/env python3
"""Slice 4 canaries — every invariant is red in its defect state, green when fixed.

Run:  python3 -m unittest discover -s tests -t ..
(the -s tests -t .. form keeps `import validate` resolvable from slice4/).
"""
from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import adjudication as adj  # noqa: E402
import validate as val  # noqa: E402

SOT = val.load_sot()
CUR = "G2"
TERMINAL = SOT["dual_criteria"]["terminal_status_token"]
UNRESOLVED = SOT["dual_criteria"]["unresolved_status_token"]
FORGED = SOT["adjudication"]["forged_code"]


def codes(diags: list[dict]) -> set[str]:
    return {d["code"] for d in diags}


def make_state(
    sot: dict,
    *,
    signed: bool = False,
    closed: bool = False,
    downstream_empty: bool = True,
    doubts: int = 0,
    rounds: int = 0,
    red_lines: str = "pass",
    dri_coverage: float = 1.0,
    participants: bool = True,
    agenda: str = CUR,
) -> dict:
    """Build a state whose keys/sections come from the SoT, not hardcoded."""
    keys = sot["agenda_meta"][agenda]["decisions"]
    sections = {
        sec: ("" if downstream_empty else "filled")
        for meta in sot["agenda_meta"].values()
        for sec in meta["downstream_sections"]
    }
    return {
        "agenda_status": {
            g: (TERMINAL if g == agenda else UNRESOLVED) if closed else UNRESOLVED
            for g in sot["agenda_order"]
        },
        "decisions": {k: signed for k in keys},
        "north_star_resolved": signed and "P1-north-star" in keys,
        "participants_declared": participants,
        "dri_coverage": dri_coverage,
        "suan_sheng": {"red_lines": red_lines, "doubts": doubts, "rounds": rounds},
        "tension": 0,
        "current_agenda": agenda,
        "downstream_sections": sections,
    }


class DualCriteriaCanary(unittest.TestCase):
    def test_A_signed_but_not_closed_is_red_then_green(self):
        s = make_state(SOT, signed=True)          # key signed, agenda not closed
        self.assertIn("E_DUAL_AGENDA_NOT_TERMINAL", codes(val.validate(s, SOT)))
        self.assertFalse(val.is_admissible(s, SOT))
        self.assertNotEqual(val.thought(s, SOT)["route"], "ADVANCE")  # F-12
        adj.close_agenda(s, CUR, adj.HUMAN_WITNESS, SOT)             # fix
        self.assertEqual(val.validate(s, SOT), [])
        self.assertTrue(val.is_admissible(s, SOT))
        self.assertEqual(val.thought(s, SOT)["route"], "ADVANCE")

    def test_B_closed_but_unsigned_is_red_then_green(self):
        s = make_state(SOT, closed=True)          # agenda closed, key not signed
        self.assertIn("E_DUAL_DECISIONS_UNSIGNED", codes(val.validate(s, SOT)))
        self.assertFalse(val.is_admissible(s, SOT))
        for k in list(s["decisions"]):
            adj.sign_decision(s, k, adj.HUMAN_WITNESS, SOT)          # fix
        self.assertEqual(val.validate(s, SOT), [])
        self.assertTrue(val.is_admissible(s, SOT))


class UpstreamGateCanary(unittest.TestCase):
    def test_unresolved_forbids_downstream_then_green(self):
        s = make_state(SOT, signed=False, downstream_empty=False)
        self.assertIn("E_UPSTREAM_NOT_ALIGNED", codes(val.validate(s, SOT)))
        self.assertFalse(val.is_admissible(s, SOT))
        for k in list(s["decisions"]):
            adj.sign_decision(s, k, adj.HUMAN_WITNESS, SOT)          # upstream aligned
        adj.close_agenda(s, CUR, adj.HUMAN_WITNESS, SOT)             # dual criteria complete
        self.assertEqual(val.validate(s, SOT), [])                    # fix
        self.assertTrue(val.is_admissible(s, SOT))

    def test_unresolved_with_empty_downstream_is_clean(self):
        s = make_state(SOT, signed=False, downstream_empty=True)
        self.assertNotIn("E_UPSTREAM_NOT_ALIGNED", codes(val.validate(s, SOT)))


class FlowCannotSignCanary(unittest.TestCase):
    def test_agent_witness_and_no_witness_are_red(self):
        for witness in (None, adj.AGENT_WITNESS):
            s = make_state(SOT)
            with self.assertRaises(PermissionError) as ctx:
                adj.sign_decision(s, list(s["decisions"])[0], witness, SOT)
            self.assertIn(FORGED, str(ctx.exception))
            self.assertFalse(any(s["decisions"].values()))

    def test_human_witness_is_green(self):
        s = make_state(SOT)
        adj.sign_decision(s, list(s["decisions"])[0], adj.HUMAN_WITNESS, SOT)
        self.assertTrue(any(s["decisions"].values()))

    def test_validator_module_exposes_no_writer(self):
        for name in ("sign_decision", "close_agenda", "write", "set_decision"):
            self.assertFalse(hasattr(val, name), f"validator leaked a writer: {name}")


class ReadsSoTCanary(unittest.TestCase):
    """Inject a value into the SoT and prove the validator flips — never a hardcoded enum."""

    def test_doubts_threshold_injection_flips_verdict(self):
        s = make_state(SOT, signed=True, closed=True, doubts=2)
        self.assertIn("E_DOUBTS_EXCEEDED", codes(val.validate(s, SOT)))       # baseline red
        sot2 = copy.deepcopy(SOT)
        sot2["route_thresholds"]["doubts_max"] = 5                             # inject
        self.assertNotIn("E_DOUBTS_EXCEEDED", codes(val.validate(s, sot2)))    # green
        self.assertTrue(val.is_admissible(s, sot2))

    def test_terminal_token_injection_flips_gate(self):
        s = make_state(SOT, signed=True, closed=True)
        self.assertTrue(val.is_admissible(s, SOT))                             # baseline green
        sot2 = copy.deepcopy(SOT)
        sot2["dual_criteria"]["terminal_status_token"] = "DONE"                # inject
        ok, key_ok, agenda_ok = val.dual_criteria(s, sot2)
        self.assertTrue(key_ok)
        self.assertFalse(agenda_ok)
        self.assertFalse(ok)                                                   # red

    def test_decision_key_subset_injection_flips_gate(self):
        sot2 = copy.deepcopy(SOT)
        sot2["agenda_meta"][CUR]["decisions"] = []                             # inject: no key needed
        # Rebuild the state FROM the injected SoT so id-closure agrees with it.
        s2 = make_state(sot2, signed=False, closed=True)
        self.assertFalse(val.is_admissible(make_state(SOT, signed=False, closed=True), SOT))  # baseline red
        self.assertTrue(val.is_admissible(s2, sot2))                           # green: empty key set is signed


class PurityAndSchemaCanary(unittest.TestCase):
    def test_all_reads_are_pure(self):
        s = make_state(SOT, signed=False, downstream_empty=False)
        s_snap, sot_snap = val.snapshot(s, SOT)
        val.read_state_variables(s, SOT)
        val.dual_criteria(s, SOT)
        val.thought(s, SOT)
        val.validate(s, SOT)
        val.is_admissible(s, SOT)
        self.assertEqual(s, s_snap)
        self.assertEqual(SOT, sot_snap)

    def test_missing_schema_field_is_red_then_green(self):
        s = make_state(SOT, signed=True, closed=True)                          # admissible base
        del s["tension"]
        self.assertIn("E_SCHEMA_FIELD_MISSING", codes(val.validate(s, SOT)))
        s["tension"] = 0                                                       # fix
        self.assertEqual(val.validate(s, SOT), [])

    def test_id_closure_red_then_green(self):
        s = make_state(SOT, signed=True, closed=True)                          # admissible base
        s["decisions"]["P-ghost"] = True
        s["downstream_sections"]["G-GHOST"] = "x"
        c = codes(val.validate(s, SOT))
        self.assertIn("E_DECISION_KEY_UNDECLARED", c)
        self.assertIn("E_DOWNSTREAM_SECTION_UNKNOWN", c)
        del s["decisions"]["P-ghost"]
        del s["downstream_sections"]["G-GHOST"]
        self.assertEqual(val.validate(s, SOT), [])

    def test_undeclared_diagnostic_code_fails_loud(self):
        s = make_state(SOT)
        sot2 = copy.deepcopy(SOT)
        sot2["diagnostic_codes"] = []                                          # no codes declared
        with self.assertRaises(ValueError):
            val.validate(make_state(SOT), sot2)


class RouteGateConsistencyF12(unittest.TestCase):
    def test_thought_never_advances_while_gate_closed(self):
        for signed, closed in ((False, False), (True, False), (False, True)):
            s = make_state(SOT, signed=signed, closed=closed,
                           downstream_empty=not signed)
            self.assertNotEqual(val.thought(s, SOT)["route"], "ADVANCE")
        s = make_state(SOT, signed=True, closed=True)
        self.assertEqual(val.thought(s, SOT)["route"], "ADVANCE")

    def test_redline_and_round_limits(self):
        s = make_state(SOT, signed=True, closed=True, red_lines="fail")
        self.assertNotEqual(val.thought(s, SOT)["route"], "ADVANCE")
        s = make_state(SOT, signed=True, closed=True, rounds=4)
        self.assertIn("E_ROUNDS_EXCEEDED", codes(val.validate(s, SOT)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
