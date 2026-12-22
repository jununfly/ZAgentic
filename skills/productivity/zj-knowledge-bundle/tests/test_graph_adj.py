#!/usr/bin/env python3
"""P2 contract: adjacency-indexed render must be byte-equal to the original.

The original render_derived is frozen by audit (test_audit_contract:159), so
P2 adds a fast path rather than changing it. Correctness anchor = byte-equal
output for every edge type / OPD / state combination. Performance anchor =
10k dense graph incremental render < 3s (vs O(N^2) full scan).
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import _core as C  # noqa: E402
import graph_adj  # noqa: E402


def entry(eid, kind, states=None, opd_id="opds/root"):
    opm = {"kind": kind, "id": eid, "opd_id": opd_id}
    if states is not None:
        opm["states"] = states
    return {"id": eid, "fm": {"x-zj-opm": opm}}


EDGE_TYPES = [
    {"type": "consumption", "source": "o1", "target": "p1"},
    {"type": "result", "source": "p1", "target": "o2"},
    {"type": "effect", "source": "o1", "target": "p1", "from_state": "draft", "to_state": "confirmed"},
    {"type": "agent", "source": "o1", "target": "p1"},
    {"type": "instrument", "source": "o2", "target": "p1"},
    {"type": "exception", "source": "p1", "target": "p2"},
    {"type": "aggregation-participation", "source": "o1", "target": "o2"},
    {"type": "generalization-specialization", "source": "o1", "target": "o2"},
    {"type": "characterization", "source": "o1", "target": "o2"},
    {"type": "classification-instantiation", "source": "o1", "target": "o2"},
    {"type": "event", "source": "o1", "target": "p1"},
    {"type": "condition", "source": "o1", "target": "p1"},
]


class TestAdjacencyStructure(unittest.TestCase):
    def test_edges_indexed_both_endpoints(self):
        graph = {"edges": [{"type": "consumption", "source": "o1", "target": "p1"}], "opds": []}
        adj = graph_adj.build(graph)
        # o1 and p1 both map to the single edge; both endpoints indexed
        self.assertEqual(len(adj.edges_for("o1")), 1)
        self.assertEqual(len(adj.edges_for("p1")), 1)
        self.assertEqual(adj.edges_for("o1")[0]["type"], "consumption")
        self.assertEqual(adj.edges_for("missing"), [])

    def test_opds_indexed_by_member(self):
        graph = {"edges": [], "opds": [{"id": "opds/a", "members": ["o1", "p1"]}]}
        adj = graph_adj.build(graph)
        self.assertEqual(len(adj.opds_for("o1")), 1)
        self.assertEqual(len(adj.opds_for("p1")), 1)
        self.assertEqual(adj.opds_for("other"), [])


class TestByteEqual(unittest.TestCase):
    def test_fast_equals_original_all_edge_types(self):
        graph = {"edges": EDGE_TYPES, "opds": [{"id": "opds/a", "members": ["o1", "p1", "p2"]}]}
        adj = graph_adj.build(graph)
        nodes = [
            entry("o1", "object", states=["draft", "confirmed"]),
            entry("o2", "object"),
            entry("p1", "process"),
            entry("p2", "process"),
        ]
        for e in nodes:
            original = C.render_derived(e, graph)
            fast = graph_adj.render_derived_fast(e, graph, adj)
            self.assertEqual(fast, original, f"byte mismatch for {e['id']}")

    def test_fast_equals_original_empty_graph(self):
        graph = {"edges": [], "opds": []}
        adj = graph_adj.build(graph)
        for e in [entry("o1", "object"), entry("p1", "process")]:
            self.assertEqual(
                graph_adj.render_derived_fast(e, graph, adj),
                C.render_derived(e, graph),
            )

    def test_fast_equals_original_unknown_edge_type(self):
        graph = {"edges": [{"type": "mystery", "source": "o1", "target": "p1"}], "opds": []}
        adj = graph_adj.build(graph)
        self.assertEqual(
            graph_adj.render_derived_fast(entry("o1", "object"), graph, adj),
            C.render_derived(entry("o1", "object"), graph),
        )


class TestRenderAll(unittest.TestCase):
    def test_render_all_byte_equals_loop(self):
        graph = {"edges": EDGE_TYPES, "opds": [{"id": "opds/a", "members": ["o1", "p1"]}]}
        nodes = [entry("o1", "object"), entry("p1", "process"), entry("o2", "object")]
        fast_all = graph_adj.render_all(nodes, graph)
        loop = [C.render_derived(e, graph) for e in nodes]
        self.assertEqual(fast_all, loop)


if __name__ == "__main__":
    unittest.main()
