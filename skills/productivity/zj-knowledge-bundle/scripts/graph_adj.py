#!/usr/bin/env python3
"""P2 — adjacency-indexed OPL/Mermaid rendering (derived, O(N+E) not O(N*E)).

The original _core.render_derived is frozen by audit byte-comparison, so this
module adds a fast path that produces IDENTICAL output. Only the two full-scan
lookups (nearby edges via source/target, owning OPDs via membership) are
replaced by O(1) adjacency lookups; ALL formatting is delegated to
_core._build_derived_lines (and its _opl_for_edge / _edge_mermaid_label /
_opd_subgraph_line helpers), so byte-equality is structural, not hoped-for.
Amendment (2026-12-24c) #44 registers this single-authority contract.

Usage:
    adj = graph_adj.build(graph)                    # once per graph, O(E)
    block = graph_adj.render_derived_fast(e, graph, adj)   # O(deg), byte-equal
    blocks = graph_adj.render_all(entries, graph)   # O(N+E) total
"""
from __future__ import annotations

from collections import defaultdict

import _core as C


class Adjacency:
    def __init__(self, edges_by_node, opds_by_member):
        self._edges = edges_by_node
        self._opds = opds_by_member

    def edges_for(self, node_id: str) -> list[dict]:
        return self._edges.get(node_id, [])

    def opds_for(self, node_id: str) -> list[dict]:
        return self._opds.get(node_id, [])


def build(graph: dict) -> Adjacency:
    """Index edges by both endpoints and OPDs by member, once. O(E) total."""
    edges_by_node = defaultdict(list)
    opds_by_member = defaultdict(list)
    for e in graph.get("edges") or []:
        if not isinstance(e, dict):
            continue
        for endpoint in (e.get("source"), e.get("target")):
            if endpoint is not None:
                edges_by_node[endpoint].append(e)
    for opd in graph.get("opds") or []:
        if not isinstance(opd, dict):
            continue
        for member in opd.get("members") or []:
            opds_by_member[member].append(opd)
    return Adjacency(dict(edges_by_node), dict(opds_by_member))


def render_derived_fast(entry: dict, graph: dict, adj: Adjacency) -> str:
    """Byte-equal to _core.render_derived, with adjacency lookups instead of scans."""
    fm = entry["fm"]
    opm = fm.get("x-zj-opm") or {}
    eid = entry["id"]
    kind = opm.get("kind", "object")
    # The only behavioural change: adjacency lookup instead of two full scans.
    nearby = adj.edges_for(eid)
    owning = adj.opds_for(eid)

    return C._build_derived_lines(eid, kind, opm.get("states") or [], nearby, owning)


def render_all(entries: list[dict], graph: dict) -> list[str]:
    """Build adjacency once, render every entry. O(N + E) instead of O(N*E)."""
    adj = build(graph)
    return [render_derived_fast(e, graph, adj) for e in entries]


if __name__ == "__main__":
    import argparse
    import json
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ns = ap.parse_args()
    root = __import__("pathlib").Path(ns.root)
    graph = C.load_graph(root)
    n = 0
    for e in C.entries(root):
        if "x-zj-opm" in e["fm"]:
            n += 1
    print(json.dumps({"ok": True, "renderable": n}, ensure_ascii=False))
