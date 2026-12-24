#!/usr/bin/env python3
"""ISO 19450:2024 full-conformance red-green suite (Amendment 2026-12-24b).

Evidence boundary: public equivalent sources (Dov Dori OPL syntax, public OPM
specification summaries, ISO 19450:2024 official §3 terms and clause outline) —
NOT a clause-by-clause verification against the full ISO text.

Every assertion here targets a capability NOT YET implemented at the S2 baseline,
so the entire file must be RED before S3–S7 and GREEN after.
"""

import sqlite3
import sys
import unittest

from _fixture import SCRIPTS, new_fixture

sys.path.insert(0, str(SCRIPTS))
# Single authority for the structural role table (Amendment 2026-12-24c #43):
# import the contract constant rather than duplicating it in the test suite.
from _core import STRUCTURAL_ROLES  # noqa: E402

OBJ = "topic-a/entities/foo"
OBJ2 = "topic-a/entities/bar"
PROC = "topic-a/processes/p"
PROC2 = "topic-a/processes/p2"
OPD = "topic-a/opds/root"
CONFIG_V4 = 4


class IsoFullConformance(unittest.TestCase):
    def _setup(self, b, *, config_v4=True):
        b.standard()
        if config_v4:
            b.write_config(schema_version=CONFIG_V4)
        b.write_entry("topic-a/entities/bar.md", opm={
            "kind": "object", "id": OBJ2, "opd_id": OPD,
        })
        b.write_entry("topic-a/processes/p.md", opm={
            "kind": "process", "id": PROC, "opd_id": OPD,
        })
        b.write_entry("topic-a/processes/p2.md", opm={
            "kind": "process", "id": PROC2, "opd_id": OPD,
        })
        b.write_graph({"edges": [], "opds": [
            {"id": OPD, "parent_id": None, "members": [OBJ, OBJ2, PROC, PROC2]},
        ]})

    def _derived(self, b, rel="topic-a/processes/p.md"):
        return (b.root / rel).read_text(encoding="utf-8")

    # ── §9 procedural links & OPL standard sentences ─────────────────────
    def test_s9_agent_opl_handles(self):
        tmp, b = new_fixture()
        with tmp:
            self._setup(b)
            b.write_graph({"edges": [
                {"type": "agent", "source": OBJ, "target": PROC}
            ], "opds": []})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=0)
            out = self._derived(b)
            self.assertIn(f"{OBJ} handles {PROC}.", out)
            self.assertNotIn(f"{OBJ} triggers {PROC}.", out)

    def test_s9_instrument_opl_requires(self):
        tmp, b = new_fixture()
        with tmp:
            self._setup(b)
            b.write_graph({"edges": [
                {"type": "instrument", "source": OBJ, "target": PROC}
            ], "opds": []})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=0)
            out = self._derived(b)
            self.assertIn(f"{PROC} requires {OBJ}.", out)
            self.assertNotIn("is performed with", out)

    def test_s9_control_modifier_event_and_condition(self):
        # §3.14: event/condition are control modifiers on a base link, not edge types.
        tmp, b = new_fixture()
        with tmp:
            self._setup(b)
            b.write_graph({"edges": [
                {"type": "agent", "source": OBJ, "target": PROC,
                 "control_modifier": "event"},
                {"type": "consumption", "source": OBJ2, "target": PROC,
                 "control_modifier": "condition"},
            ], "opds": []})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=0)
            out = self._derived(b)
            self.assertIn("triggers and handles", out)
            self.assertIn(f"{PROC} occurs if {OBJ2} exists.", out)

    def test_s9_event_condition_as_type_are_unknown(self):
        tmp, b = new_fixture()
        with tmp:
            self._setup(b)
            for typ in ("event", "condition"):
                b.write_graph({"edges": [
                    {"type": typ, "source": OBJ, "target": PROC}
                ], "opds": []})
                b.run("curate", expect_code=0)
                b.run("audit", expect_code=1)

    def test_s9_invocation_direction_and_opl(self):
        tmp, b = new_fixture()
        with tmp:
            self._setup(b)
            b.write_graph({"edges": [
                {"type": "invocation", "source": PROC, "target": PROC2}
            ], "opds": []})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=0)
            self.assertIn(f"{PROC} invokes {PROC2}.", self._derived(b))
            b.write_graph({"edges": [
                {"type": "invocation", "source": OBJ, "target": PROC}
            ], "opds": []})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=1)

    def test_s9_state_spec_valid_and_invalid(self):
        tmp, b = new_fixture()
        with tmp:
            self._setup(b)
            b.write_graph({"edges": [
                {"type": "consumption", "source": OBJ, "target": PROC,
                 "state_spec": "draft"}
            ], "opds": []})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=0)
            self.assertIn("draft", self._derived(b))
            b.write_graph({"edges": [
                {"type": "consumption", "source": OBJ, "target": PROC,
                 "state_spec": "ghost-state"}
            ], "opds": []})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=1)

    # ── §10 structural links (public equivalent source, NOT full-text) ───
    def test_s10_full_names_accepted_abbreviation_rejected(self):
        tmp, b = new_fixture()
        with tmp:
            self._setup(b)
            for t, (sr, tr) in STRUCTURAL_ROLES.items():
                b.write_graph({"edges": [
                    {"type": t, "source": OBJ, "target": OBJ2,
                     "source_role": sr, "target_role": tr}
                ], "opds": []})
                b.run("curate", expect_code=0)
                b.run("audit", expect_code=0)
            b.write_graph({"edges": [
                {"type": "characterization", "source": OBJ, "target": OBJ2,
                 "source_role": "object", "target_role": "feature"}
            ], "opds": []})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=1)

    def test_s10_structural_link_process_endpoint_allowed(self):
        # §10.1 (public equivalent source): structural links may connect processes.
        tmp, b = new_fixture()
        with tmp:
            self._setup(b)
            b.write_graph({"edges": [
                {"type": "exhibition-characterization",
                 "source": OBJ, "target": PROC,
                 "source_role": "object", "target_role": "feature"}
            ], "opds": []})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=0)
            self.assertIn("is characterized by", self._derived(b))

    def test_s10_structural_roles_required_and_role_pairs_enforced(self):
        # Amendment (2026-12-24c) #43: §10.3 role direction is mechanically checked.
        tmp, b = new_fixture()
        with tmp:
            self._setup(b)
            good = {"type": "aggregation-participation", "source": OBJ, "target": OBJ2,
                    "source_role": "part", "target_role": "whole"}
            b.write_graph({"edges": [good], "opds": []})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=0)
            self.assertIn(f"{OBJ} is a part of {OBJ2}.", self._derived(b, "topic-a/entities/foo.md"))

            # missing roles -> ERROR
            for missing in ("source_role", "target_role"):
                edge = {k: v for k, v in good.items() if k != missing}
                b.write_graph({"edges": [edge], "opds": []})
                b.run("curate", expect_code=0)
                b.run("audit", expect_code=1)

            # role pair mismatched with type -> ERROR
            b.write_graph({"edges": [
                {**good, "source_role": "specific", "target_role": "general"}
            ], "opds": []})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=1)

            # procedural edge must not carry structural roles -> ERROR
            b.write_graph({"edges": [
                {"type": "agent", "source": OBJ, "target": PROC,
                 "source_role": "part", "target_role": "whole"}
            ], "opds": []})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=1)

    def test_s10_reverse_edge_and_cycle_rejected(self):
        # §10.3 direction consistency: no reverse pair, no directed cycle.
        tmp, b = new_fixture()
        with tmp:
            self._setup(b)
            a_to_b = {"type": "generalization-specialization", "source": OBJ, "target": OBJ2,
                      "source_role": "specific", "target_role": "general"}
            b_to_a = {"type": "generalization-specialization", "source": OBJ2, "target": OBJ,
                      "source_role": "specific", "target_role": "general"}
            b.write_graph({"edges": [a_to_b, b_to_a], "opds": []})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=1)

            b.write_graph({"edges": [
                {**a_to_b, "source": OBJ, "target": OBJ2},
                {**a_to_b, "source": OBJ2, "target": PROC},
                {**a_to_b, "source": PROC, "target": OBJ},
            ], "opds": []})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=1)

            # acyclic chain is valid
            b.write_graph({"edges": [
                {**a_to_b, "source": OBJ, "target": OBJ2},
                {**a_to_b, "source": OBJ2, "target": PROC},
            ], "opds": []})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=0)

    # ── §11 cardinality ─────────────────────────────────────────────────
    def test_s11_cardinality_valid_and_invalid(self):
        tmp, b = new_fixture()
        with tmp:
            self._setup(b)
            b.write_graph({"edges": [
                {"type": "consumption", "source": OBJ, "target": PROC,
                 "cardinality": "1..*"}
            ], "opds": []})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=0)
            self.assertIn("1..*", self._derived(b))
            b.write_graph({"edges": [
                {"type": "consumption", "source": OBJ, "target": PROC,
                 "cardinality": "many?"}
            ], "opds": []})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=1)

    # ── §12 logical operators ───────────────────────────────────────────
    def test_s12_logical_operator_requires_control_modifier(self):
        tmp, b = new_fixture()
        with tmp:
            self._setup(b)
            b.write_graph({"edges": [
                {"type": "agent", "source": OBJ, "target": PROC,
                 "control_modifier": "event", "logical_operator": "AND"}
            ], "opds": []})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=0)
            self.assertIn("AND", self._derived(b))
            b.write_graph({"edges": [
                {"type": "agent", "source": OBJ, "target": PROC,
                 "logical_operator": "AND"}
            ], "opds": []})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=1)
            b.write_graph({"edges": [
                {"type": "agent", "source": OBJ, "target": PROC,
                 "control_modifier": "event", "logical_operator": "NAND"}
            ], "opds": []})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=1)

    # ── §13 execution path labels ───────────────────────────────────────
    def test_s13_path_label_persists_and_renders(self):
        tmp, b = new_fixture()
        with tmp:
            self._setup(b)
            b.write_graph({"edges": [
                {"type": "agent", "source": OBJ, "target": PROC,
                 "path_label": "happy-path"}
            ], "opds": []})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=0)
            self.assertIn("happy-path", self._derived(b))

    # ── §14 OPD context management ──────────────────────────────────────
    def test_s14_opd_context_fields_valid_and_invalid(self):
        tmp, b = new_fixture()
        with tmp:
            self._setup(b)
            b.write_graph({"edges": [], "opds": [
                {"id": OPD, "parent_id": None, "members": [OBJ, PROC]},
                {"id": "topic-a/opds/zoom", "parent_id": OPD,
                 "members": [OBJ], "context_type": "in-zooming",
                 "context_of": OBJ},
            ]})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=0)
            b.write_graph({"edges": [], "opds": [
                {"id": OPD, "parent_id": None, "members": [OBJ, PROC]},
                {"id": "topic-a/opds/zoom", "parent_id": OPD,
                 "members": [OBJ], "context_type": "in-zooming"},
            ]})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=1)

    # ── schema & derived-protection ─────────────────────────────────────
    def test_schema_version_4_required_and_cache_meta_synced(self):
        tmp, b = new_fixture()
        with tmp:
            self._setup(b)
            b.write_config(schema_version=1)
            b.run("audit", expect_code=1)
            b.write_config(schema_version=3)
            b.run("audit", expect_code=1)
            b.write_config(schema_version=CONFIG_V4)
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=0)
            b.run("rebuild_index", expect_code=0)
            con = sqlite3.connect(str(b.root / "inprogress/cache/.zj-kb-cache.sqlite3"))
            try:
                got = dict(con.execute("select key, value from meta")).get("schema_version")
            finally:
                con.close()
            self.assertEqual(str(got), "4")

    def test_opl_line_re_protects_new_sentence_forms(self):
        tmp, b = new_fixture()
        with tmp:
            self._setup(b)
            b.write_graph({"edges": [
                {"type": "agent", "source": OBJ, "target": PROC}
            ], "opds": []})
            b.run("curate", expect_code=0)
            p = b.root / "topic-a/processes/p.md"
            p.write_text(p.read_text(encoding="utf-8")
                         + f"\n{OBJ} handles {PROC}.\n", encoding="utf-8")
            b.run("audit", expect_code=1)

    # ── review 2026-12-24: contract/regression fixes ────────────────────
    def test_opl_state_sentence_protected_and_prose_not_false_positive(self):
        # Every derived sentence form must be protected by OPL_LINE_RE, while
        # ordinary prose in the user body must not be mistaken for hand-edited OPL.
        tmp, b = new_fixture()
        with tmp:
            self._setup(b)
            b.run("curate", expect_code=0)
            p = b.root / "topic-a/entities/foo.md"
            p.write_text(p.read_text(encoding="utf-8")
                         + f"\n{OBJ} is in state draft.\n", encoding="utf-8")
            b.run("audit", expect_code=1)
            b.run("curate", expect_code=0)
            p.write_text(p.read_text(encoding="utf-8")
                         + "\nUsers requires training.\n", encoding="utf-8")
            b.run("audit", expect_code=0)

    def test_s11_cardinality_symbolic_forms_and_illegal_ranges(self):
        # opm-contract.md: 0..1, 1, 1..*, N, N..*, * — exact allowed set.
        tmp, b = new_fixture()
        with tmp:
            self._setup(b)
            for val in ("0..1", "1", "1..*", "N", "N..*", "*"):
                b.write_graph({"edges": [
                    {"type": "consumption", "source": OBJ, "target": PROC,
                     "cardinality": val}
                ], "opds": []})
                b.run("curate", expect_code=0)
                b.run("audit", expect_code=0)
                self.assertIn(f"cardinality {val}", self._derived(b))
            for bad in ("0..0", "5..2", "many?"):
                b.write_graph({"edges": [
                    {"type": "consumption", "source": OBJ, "target": PROC,
                     "cardinality": bad}
                ], "opds": []})
                b.run("curate", expect_code=0)
                b.run("audit", expect_code=1)

    def test_s12_all_logical_operators_and_illegal_combinations(self):
        tmp, b = new_fixture()
        with tmp:
            self._setup(b)
            for op in ("AND", "XOR", "OR"):
                b.write_graph({"edges": [
                    {"type": "agent", "source": OBJ, "target": PROC,
                     "control_modifier": "event", "logical_operator": op}
                ], "opds": []})
                b.run("curate", expect_code=0)
                b.run("audit", expect_code=0)
                self.assertIn(f"({op})", self._derived(b))
            for bad_edge in (
                {"type": "agent", "source": OBJ, "target": PROC,
                 "logical_operator": "AND"},
                {"type": "agent", "source": OBJ, "target": PROC,
                 "control_modifier": "event", "logical_operator": "NAND"},
            ):
                b.write_graph({"edges": [bad_edge], "opds": []})
                b.run("curate", expect_code=0)
                b.run("audit", expect_code=1)

    def test_s13_path_label_invalid_values_and_combination(self):
        tmp, b = new_fixture()
        with tmp:
            self._setup(b)
            for bad in ("", "   ", 123):
                b.write_graph({"edges": [
                    {"type": "agent", "source": OBJ, "target": PROC,
                     "path_label": bad}
                ], "opds": []})
                b.run("curate", expect_code=0)
                b.run("audit", expect_code=1)
            b.write_graph({"edges": [
                {"type": "agent", "source": OBJ, "target": PROC,
                 "control_modifier": "event", "logical_operator": "XOR",
                 "path_label": "retry-path"}
            ], "opds": []})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=0)
            derived = self._derived(b)
            self.assertIn("[path: retry-path]", derived)
            self.assertIn("(XOR)", derived)

    def test_event_modifier_on_non_agent_procedural_link_contract(self):
        # opm-contract.md / design.md §E define the non-agent event template.
        tmp, b = new_fixture()
        with tmp:
            self._setup(b)
            b.write_graph({"edges": [
                {"type": "consumption", "source": OBJ, "target": PROC,
                 "control_modifier": "event"}
            ], "opds": []})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=0)
            expected = f"{OBJ} triggers {PROC} occurs."
            self.assertIn(expected, self._derived(b))
            p = b.root / "topic-a/processes/p.md"
            p.write_text(p.read_text(encoding="utf-8")
                         + f"\n{expected}\n", encoding="utf-8")
            b.run("audit", expect_code=1)


if __name__ == "__main__":
    unittest.main()
