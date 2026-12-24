#!/usr/bin/env python3
"""§5.4 OPM graph/rendering #11–16 + #27–29 — red tests (no implementation yet).

One assertion theme per test. Drive the CLI seam against a temporary external git
bundle; check exit code / stdout / derived files only.
"""

import unittest

from _fixture import new_fixture


class OpdRendering(unittest.TestCase):
    # 11. OPD parent cycle -> ERROR
    def test_11_opd_parent_cycle_is_error(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            b.write_graph({"edges": [], "opds": [
                {"id": "a", "parent_id": "b", "members": []},
                {"id": "b", "parent_id": "a", "members": []},
            ]})
            b.run("audit", expect_code=1)

    # 12. OPD dangling parent -> ERROR
    def test_12_opd_dangling_parent_is_error(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            b.write_graph({"edges": [], "opds": [
                {"id": "child", "parent_id": "ghost", "members": []}
            ]})
            b.run("audit", expect_code=1)

    # 13. hand-edited OPL conflicts with structure -> ERROR; rebuild restores template
    def test_13_opl_conflict_errors_and_rebuild_restores(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            p = b.root / "topic-a/entities/foo.md"
            p.write_text(p.read_text(encoding="utf-8") + "\nProcess named HAND-EDIT occurs.\n",
                         encoding="utf-8")
            b.run("audit", expect_code=1)
            b.run("curate", expect_code=0)
            self.assertNotIn("HAND-EDIT", p.read_text(encoding="utf-8"))

    # 14. OPL sentence not matching opm-contract template -> ERROR
    def test_14_bad_opl_syntax_is_error(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            p = b.root / "topic-a/entities/foo.md"
            p.write_text(p.read_text(encoding="utf-8") + "\n@@not an OPL sentence@@\n",
                         encoding="utf-8")
            b.run("audit", expect_code=1)

    # 15. Mermaid block not matching OPD->Mermaid mapping -> ERROR
    def test_15_bad_mermaid_mapping_is_error(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            p = b.root / "topic-a/entities/foo.md"
            p.write_text(p.read_text(encoding="utf-8") + "\n```mermaid\nflowchart LR\nX-->Y\n```\n",
                         encoding="utf-8")
            b.run("audit", expect_code=1)

    # 16. cross-topic edge lives in the single root graph file -> parse OK
    def test_16_cross_topic_edge_in_root_file(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            b.write_entry("topic-b/processes/assemble.md", opm={
                "kind": "process", "id": "topic-b/processes/assemble",
                "opd_id": "topic-a/opds/root",
            })
            b.write_graph({"edges": [
                {"type": "consumption", "source": "topic-a/entities/foo",
                 "target": "topic-b/processes/assemble"}
            ], "opds": []})
            b.run("audit", expect_code=0)


class EdgeDirectionAndState(unittest.TestCase):
    # 27. edge direction by type: consumption object->process, result process->object,
    #     effect/agent/instrument object->process, exception process->process.
    def test_27_wrong_edge_direction_is_error(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            b.write_entry("topic-a/processes/p.md", opm={
                "kind": "process", "id": "topic-a/processes/p",
                "opd_id": "topic-a/opds/root",
            })
            # consumption must be object->process; here process->object (reversed)
            b.write_graph({"edges": [
                {"type": "consumption", "source": "topic-a/processes/p",
                 "target": "topic-a/entities/foo"}
            ], "opds": []})
            b.run("audit", expect_code=1)

    # 28. from_state/to_state only on effect; effect needs both; values from source states.
    def test_28_state_fields_only_on_effect(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            b.write_entry("topic-a/processes/p.md", opm={
                "kind": "process", "id": "topic-a/processes/p",
                "opd_id": "topic-a/opds/root",
            })
            b.write_graph({"edges": [
                {"type": "agent", "source": "topic-a/entities/foo",
                 "target": "topic-a/processes/p", "from_state": "draft"}
            ], "opds": []})
            b.run("audit", expect_code=1)

    # 29. consumption/result carrying state fields -> ERROR (existence change, ISO 19450:2024)
    def test_29_existence_change_has_no_state(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            b.write_entry("topic-a/processes/p.md", opm={
                "kind": "process", "id": "topic-a/processes/p",
                "opd_id": "topic-a/opds/root",
            })
            b.write_graph({"edges": [
                {"type": "consumption", "source": "topic-a/entities/foo",
                 "target": "topic-a/processes/p", "from_state": "draft", "to_state": "confirmed"}
            ], "opds": []})
            b.run("audit", expect_code=1)


class Iso19450Conformance(unittest.TestCase):
    """ISO 19450:2024 §3.3/§3.10/§3.16/§3.20/§3.69 semantic conformance."""

    def _add_process(self, b, *, states=None):
        opm = {"kind": "process", "id": "topic-a/processes/p",
               "opd_id": "topic-a/opds/root"}
        if states is not None:
            opm["states"] = states
        b.write_entry("topic-a/processes/p.md", opm=opm)

    def test_30_event_control_modifier_must_be_object_to_process(self):
        # §3.14 event control modifier on a procedural base link: object -> process.
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            self._add_process(b)
            b.write_graph({"edges": [
                {"type": "agent", "source": "topic-a/entities/foo",
                 "target": "topic-a/processes/p", "control_modifier": "event"}
            ], "opds": []})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=0)
            # Reversed direction must be rejected (regenerate derived text so
            # the failure cannot come from a stale derived block).
            b.write_graph({"edges": [
                {"type": "agent", "source": "topic-a/processes/p",
                 "target": "topic-a/entities/foo", "control_modifier": "event"}
            ], "opds": []})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=1)

    def test_31_condition_control_modifier_must_be_object_to_process(self):
        # §3.14 condition control modifier on a procedural base link: object -> process.
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            self._add_process(b)
            b.write_graph({"edges": [
                {"type": "consumption", "source": "topic-a/entities/foo",
                 "target": "topic-a/processes/p", "control_modifier": "condition"}
            ], "opds": []})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=0)
            b.write_graph({"edges": [
                {"type": "consumption", "source": "topic-a/processes/p",
                 "target": "topic-a/entities/foo", "control_modifier": "condition"}
            ], "opds": []})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=1)

    def test_32_process_node_must_not_have_states(self):
        # §3.3/§3.16/§3.69: state is an attribute of an object, never a process.
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            self._add_process(b, states=["draft"])
            b.run("audit", expect_code=1)

    def test_33_effect_requires_actual_state_change(self):
        # §3.16: effect is a change in the state of an object.
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            self._add_process(b)
            b.write_graph({"edges": [
                {"type": "effect", "source": "topic-a/entities/foo",
                 "target": "topic-a/processes/p",
                 "from_state": "draft", "to_state": "confirmed"}
            ], "opds": []})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=0)
            b.write_graph({"edges": [
                {"type": "effect", "source": "topic-a/entities/foo",
                 "target": "topic-a/processes/p",
                 "from_state": "draft", "to_state": "draft"}
            ], "opds": []})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=1)


class NodeIdentity(unittest.TestCase):
    # red-team #1: x-zj-opm.id MUST equal the entry path relative to bundle root minus .md.
    def test_opm_id_must_equal_entry_path(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            # overwrite the entry with a frontmatter id that does not match its path
            b.write_entry("topic-a/entities/foo.md", opm={
                "kind": "object", "id": "WRONG/NODE/ID",
                "opd_id": "topic-a/opds/root", "states": ["draft", "confirmed"],
            })
            b.run("audit", expect_code=1)


class StructuralLinks(unittest.TestCase):
    # Amendment (2026-12-24b) #37 + (2026-12-24c) #43: four full standard names,
    # §10.1 process endpoints, §10.3 explicit role pair + direction consistency.
    ROLES = {
        "aggregation-participation": ("part", "whole"),
        "generalization-specialization": ("specific", "general"),
        "exhibition-characterization": ("object", "feature"),
        "classification-instantiation": ("instance", "class"),
    }

    def test_01_four_structural_types_between_objects_pass(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            b.write_entry("topic-a/entities/bar.md", opm={
                "kind": "object", "id": "topic-a/entities/bar",
                "opd_id": "topic-a/opds/root",
            })
            opds = [{"id": "topic-a/opds/root", "parent_id": None,
                     "members": ["topic-a/entities/foo", "topic-a/entities/bar"]}]
            # One edge per graph: same unordered node pair is not duplicated.
            for t, (sr, tr) in self.ROLES.items():
                b.write_graph({"edges": [
                    {"type": t, "source": "topic-a/entities/foo",
                     "target": "topic-a/entities/bar",
                     "source_role": sr, "target_role": tr}
                ], "opds": opds})
                b.run("curate", expect_code=0)
                b.run("audit", expect_code=0)

    def test_02_structural_link_with_process_endpoint_allowed(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            b.write_entry("topic-a/processes/p.md", opm={
                "kind": "process", "id": "topic-a/processes/p",
                "opd_id": "topic-a/opds/root",
            })
            b.write_graph({"edges": [
                {"type": "aggregation-participation",
                 "source": "topic-a/entities/foo", "target": "topic-a/processes/p",
                 "source_role": "part", "target_role": "whole"}
            ], "opds": []})
            b.run("curate", expect_code=0)
            b.run("audit", expect_code=0)


if __name__ == "__main__":
    unittest.main()
