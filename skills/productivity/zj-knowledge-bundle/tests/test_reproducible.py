#!/usr/bin/env python3
"""P7 contract: byte-equal rebuild + reproducible-from-authority canary.

Two guards (Plan P7 / ADR reproducible-regeneration):
1. byte-equal rebuild: derived artifacts (index/cache/parse-cache) are rebuildable
   from authority; rebuilding yields byte-identical content, and running the
   derived chain never mutates the authority source files.
2. reproducibility canary: authority source carries NO OPD/edge semantics — all
   OPD edges live in graph.opm.yaml (compiled). Injecting OPD edges into an
   authority entry must be detected (defect-state red), never silently accepted.
"""
from __future__ import annotations

import hashlib
import re
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import _core as C  # noqa: E402
import index_store  # noqa: E402
import parse_cache  # noqa: E402
import reproducible as R  # noqa: E402
from _fixture import GRAPH_NAME, BundleFixture  # noqa: E402


def _authority_digest(root: Path) -> str:
    """Hash of authority source files only (excl derived caches/graph-derived)."""
    return R.authority_digest(root)


class TestByteEqualRebuild(unittest.TestCase):
    def test_index_rebuild_is_byte_equal(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            root = b.root
            s1 = index_store.build(root)
            ids1 = s1.ids()
            hashes1 = {i: s1.content_hash(i) for i in ids1}
            s1.close()
            # rebuild from scratch
            s2 = index_store.build(root)
            self.assertEqual(s2.ids(), ids1)
            self.assertEqual({i: s2.content_hash(i) for i in s2.ids()}, hashes1)
            s2.close()

    def test_derived_chain_does_not_mutate_authority(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            root = b.root
            before = _authority_digest(root)
            s = index_store.build(root)
            _core_audit = C.audit_bundle(root)
            s.close()
            cache = parse_cache.EntryCache(root)
            cache.entries(root)
            cache.close()
            after = _authority_digest(root)
            self.assertEqual(after, before, "derived chain must not mutate authority source")

    def test_rebuild_guard_passes_on_clean_bundle(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            report = R.rebuild_guard(b.root)
            self.assertTrue(report["ok"], report)
            self.assertEqual(report["index_error"], 0)
            self.assertEqual(report["authority_unchanged"], True)


class TestReproducibilityCanary(unittest.TestCase):
    def test_clean_authority_has_no_opd_edges(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            self.assertTrue(R.assert_no_opd_in_authority(b.root))

    def test_injected_opd_edge_detected(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            root = b.root
            # inject an OPD edge into an authority entry (defect state)
            import json as _json
            import yaml
            target = next(e for e in C.entries(root) if "x-zj-opm" in e["fm"])
            text = target["path"].read_text(encoding="utf-8")
            m = re.match(r"^---\n(.*?)\n---(?:\n|$)", text, re.DOTALL)
            fm = _json.loads(m.group(1)) if m.group(1).strip().startswith("{") else (yaml.safe_load(m.group(1)) or {})
            fm["edges"] = [{"source": "a", "target": "b"}]
            rest = text[m.end():]
            new_fm = yaml.safe_dump(fm, allow_unicode=True, sort_keys=False).rstrip("\n")
            target["path"].write_text(f"---\n{new_fm}\n---\n{rest}", encoding="utf-8")
            with self.assertRaises(R.OpdInAuthority) as ctx:
                R.assert_no_opd_in_authority(root)
            self.assertIn("E_OPD_IN_AUTHORITY", str(ctx.exception))

    def test_graph_opm_edges_are_allowed(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            # graph.opm.yaml legitimately holds edges — not a defect
            g = b.root / GRAPH_NAME
            g.parent.mkdir(parents=True, exist_ok=True)
            text = g.read_text(encoding="utf-8") if g.exists() else "edges: []\nopds: []\n"
            g.write_text(text, encoding="utf-8")
            self.assertTrue(R.assert_no_opd_in_authority(b.root))


if __name__ == "__main__":
    unittest.main()
