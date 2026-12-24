#!/usr/bin/env python3
"""Slice #6 (decision #24): render_derived must honor the opm-contract mapping.

Mermaid: object -> ["id"], process -> ("id"), typed edge labels, state notes,
OPD subgraphs. OPL: process-subject sentences (process consumes object), and the
four ISO 19450:2024 structural links (aggregation/generalization/
characterization/classification-instantiation). Audit accepts the four structural
types with both endpoints object (special-cased, not EDGE_DIRECTION).
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))
import _core as C  # noqa: E402


def entry(eid: str, kind: str, states=None, opd_id="opds/root"):
    opm = {"kind": kind, "id": eid, "opd_id": opd_id}
    if states is not None:
        opm["states"] = states
    return {"id": eid, "fm": {"x-zj-opm": opm}}


class RenderMapping(unittest.TestCase):
    def test_01_object_uses_square_process_uses_round(self):
        g = {"edges": [], "opds": []}
        obj = C.render_derived(entry("topic/obj", "object"), g)
        self.assertIn('["topic/obj"]', obj)
        self.assertNotIn('("topic/obj")', obj)
        proc = C.render_derived(entry("topic/proc", "process"), g)
        self.assertIn('("topic/proc")', proc)
        self.assertNotIn('["topic/proc"]', proc)

    def test_02_consumption_opl_process_is_subject(self):
        # ISO direction: object -> process. OPL template: <process> consumes <object>.
        g = {"edges": [{"type": "consumption", "source": "topic/obj", "target": "topic/proc"}], "opds": []}
        out = C.render_derived(entry("topic/proc", "process"), g)
        self.assertIn("topic/proc consumes topic/obj.", out)

    def test_03_result_opl_process_is_subject(self):
        # ISO direction: process -> object. OPL: <process> yields <object>.
        g = {"edges": [{"type": "result", "source": "topic/proc", "target": "topic/obj"}], "opds": []}
        out = C.render_derived(entry("topic/proc", "process"), g)
        self.assertIn("topic/proc yields topic/obj.", out)

    def test_04_effect_opl_process_is_subject(self):
        g = {"edges": [{"type": "effect", "source": "topic/obj", "target": "topic/proc",
                        "from_state": "draft", "to_state": "confirmed"}], "opds": []}
        out = C.render_derived(entry("topic/proc", "process"), g)
        self.assertIn("changes topic/obj from state draft to state confirmed.", out)
        self.assertIn("topic/proc changes", out)

    def test_05_mermaid_edge_labels(self):
        g = {"edges": [{"type": "consumption", "source": "topic/obj", "target": "topic/proc"}], "opds": []}
        out = C.render_derived(entry("topic/proc", "process"), g)
        self.assertIn("consumes", out)
        self.assertIn("-->", out)

    def test_06_state_note_in_mermaid(self):
        g = {"edges": [], "opds": []}
        out = C.render_derived(entry("topic/obj", "object", states=["draft", "confirmed"]), g)
        self.assertIn("draft", out)
        self.assertIn("state", out.lower())

    def test_07_opd_subgraph(self):
        g = {"edges": [], "opds": [{"id": "opds/root", "parent_id": None, "members": ["topic/obj"]}]}
        out = C.render_derived(entry("topic/obj", "object"), g)
        self.assertIn("subgraph", out)

    def test_08_four_structural_opl_templates(self):
        cases = [
            ("aggregation-participation", "topic/part", "topic/whole", "is a part of"),
            ("generalization-specialization", "topic/cat", "topic/dog", "is a"),
            ("exhibition-characterization", "topic/obj", "topic/feat", "is characterized by"),
            ("classification-instantiation", "topic/inst", "topic/class", "is an instance of"),
        ]
        for typ, src, tgt, phrase in cases:
            g = {"edges": [{"type": typ, "source": src, "target": tgt}], "opds": []}
            out = C.render_derived(entry(src, "object"), g)
            self.assertIn(phrase, out, typ)
            self.assertIn(tgt, out, typ)

    def test_09_control_link_opl_sentences(self):
        """ISO 19450:2024 §3.14 / §9.5: control modifiers render as OPL sentences."""
        cases = [
            ("agent", {"control_modifier": "event"}, "topic/obj", "topic/proc",
             "topic/obj triggers and handles topic/proc."),
            ("consumption", {"control_modifier": "condition"}, "topic/obj", "topic/proc",
             "topic/proc occurs if topic/obj exists."),
            ("exception", {}, "topic/proc1", "topic/proc2",
             "topic/proc1 is interrupted by topic/proc2."),
        ]
        for typ, extra, src, tgt, sentence in cases:
            g = {"edges": [{"type": typ, "source": src, "target": tgt, **extra}], "opds": []}
            out = C.render_derived(entry(src, "process"), g)
            self.assertIn(sentence, out, typ)
            self.assertNotIn(f"{typ}: ", out, typ)


if __name__ == "__main__":
    unittest.main()
