#!/usr/bin/env python3
"""Scale benchmark for zj-knowledge-bundle (Plan P0 red-light baseline).

Generates a synthetic bundle of N entries (~1 KB body, ~1.2 edges/node) and
times the four real cold-start full-scan hotspots that dominate orchestrated
ingest. Read-only against the skill; writes only to the throwaway --out dir.

Usage (from any cwd):
    python3 bench_scale.py --n 10000 --out /tmp/kb-bench-10000

Exit 0 always (it is a measurement, not a gate). A P0 "red light" is present
when the projected single ingested-doc write-chain cost exceeds 5 s at N=10000.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import _core  # noqa: E402  (same-directory runtime, skill closure)


def _synth_bundle(out: Path, n: int) -> Path:
    """Create a throwaway bundle with n OPM entries + one edge per ~1.2 nodes."""
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / ".git").mkdir()  # audit_bundle requires git marker
    (out / "docs").mkdir()
    edges = []
    body = ("Knowledge bundle scale benchmark entry. " * 28)  # ~1 KB
    for i in range(n):
        eid = f"docs/obj-{i:06d}"
        fm = (
            "---\n"
            "type: object\n"
            "status: verified\n"
            "sources:\n"
            f"  - id: src-bench-{i // 10}\n"
            "x-zj-opm:\n"
            "  kind: object\n"
            f"  id: {eid}\n"
            "---\n"
        )
        (out / "docs" / f"obj-{i:06d}.md").write_text(fm + body, encoding="utf-8")
        if i > 0 and i % 5 == 0:  # ~0.2 edge/node -> ~1.2 with structural
            prev = f"docs/obj-{i - 5:06d}"
            edges.append(
                f"  - source: {prev}\n    target: {eid}\n"
                "    type: aggregation-participation\n"
            )
    graph = "edges:\n" + ("".join(edges) if edges else "  []\n") + "opds: []\n"
    graph_dir = out / "opm-finished-products"
    graph_dir.mkdir()
    (graph_dir / "graph.opm.yaml").write_text(graph, encoding="utf-8")
    (out / "index.md").write_text("---\nokf_version: v1\n---\n# bench\n", encoding="utf-8")
    (out / ".zj-knowledge-bundle.json").write_text(
        json.dumps({"schema_version": "v1", "topics": []}), encoding="utf-8"
    )
    return out


def _timed(fn, *args, **kwargs):
    t0 = time.perf_counter()
    result = fn(*args, **kwargs)
    return (time.perf_counter() - t0) * 1000.0, result


def run(n: int, out: Path) -> dict:
    root = _synth_bundle(out, n)

    ms_entries, entries = _timed(_core.entries, root)
    ms_nodes, _ = _timed(_core.nodes, root)
    ms_audit, (errs, warns, checked) = _timed(_core.audit_bundle, root)
    ms_digest, _ = _timed(_core.tree_digest, root)
    ms_rebuild, _ = _timed(_core.rebuild_cache, root)

    # Orchestrated ingest re-scans the tree several times per call. Using the
    # measured primitive hotspots, project the dominant write-chain cost:
    #   model gate (rglob+parse) + audit (3x entries) + rebuild (entries+digest).
    # 3x entries is conservative: _core.audit_bundle calls entries() at
    # :381, :384 and nodes() at :380 (which itself calls entries()).
    projected_write_chain_ms = ms_entries * 3 + ms_digest + ms_rebuild

    return {
        "n": n,
        "entries_ms": round(ms_entries, 1),
        "nodes_ms": round(ms_nodes, 1),
        "audit_ms": round(ms_audit, 1),
        "tree_digest_ms": round(ms_digest, 1),
        "rebuild_cache_ms": round(ms_rebuild, 1),
        "projected_write_chain_ms": round(projected_write_chain_ms, 1),
        "audit_checked": checked,
        "audit_errors": len(errs),
        "audit_warns": len(warns),
        "red_light_10k": n == 10000 and projected_write_chain_ms > 5000,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, required=True, help="number of synthetic entries")
    ap.add_argument("--out", type=Path, required=True, help="throwaway bundle dir (gitignored)")
    ap.add_argument("--keep", action="store_true", help="keep the synthetic bundle after timing")
    ns = ap.parse_args()
    report = run(ns.n, ns.out)
    if not ns.keep:
        shutil.rmtree(ns.out, ignore_errors=True)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
