#!/usr/bin/env python3
"""P2 — adjacency-indexed OPL/Mermaid rendering (derived, O(N+E) not O(N*E)).

The original _core.render_derived is frozen by audit byte-comparison, so this
module adds a fast path that produces IDENTICAL output. Only the two full-scan
lookups (nearby edges via source/target, owning OPDs via membership) are
replaced by O(1) adjacency lookups; every formatting line is copied verbatim
from _core.render_derived so byte-equality is structural, not hoped-for.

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

    lines = ["<!-- zj-opm:derived:start -->"]
    if kind == "object":
        lines.append(f"An object named {eid} exists.")
        for s in (opm.get("states") or []):
            lines.append(f"{eid} is in state {s}.")
    else:
        lines.append(f"A process named {eid} occurs.")
    for edge in nearby:
        sentence = C._opl_for_edge(edge)
        if sentence:
            lines.append(sentence)
    lines.append("")
    lines.append("```mermaid")
    lines.append("flowchart TD")
    indent = "  "
    if owning:
        lines.append(f'  subgraph {owning[0].get("id", "opd")}["{owning[0].get("id", "opd")}"]')
        indent = "    "
    shape = f'("{eid}")' if kind == "process" else f'["{eid}"]'
    lines.append(f"{indent}N_{eid.replace('/', '_')}{shape}")
    states = opm.get("states") or []
    if states:
        lines.append(f'{indent}note for N_{eid.replace("/", "_")} "states: {", ".join(states)}"')
    for edge in nearby:
        src, tgt, typ = edge.get("source"), edge.get("target"), edge.get("type")
        if typ == "effect":
            label = f"{edge.get('from_state')} -> {edge.get('to_state')}"
        else:
            label = C._MERMAID_LABEL.get(typ)
        if label is None:
            continue
        other = tgt if src == eid else src
        lines.append(f"{indent}N_{eid.replace('/', '_')} -->|{label}| N_{other.replace('/', '_')}")
    if owning:
        lines.append("  end")
    lines.append("```")
    lines.append("<!-- zj-opm:derived:end -->")
    return "\n".join(lines) + "\n"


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
