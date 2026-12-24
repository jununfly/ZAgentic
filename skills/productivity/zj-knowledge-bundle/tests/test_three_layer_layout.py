#!/usr/bin/env python3
"""Three-layer layout contract (2026-12-23 Amendment): [制品] / [源] / [过程/临时].

RED-state tests for S1..S5. Each assertion targets one observable seam:
  - graph path (`opm-finished-products/graph.opm.yaml`)
  - single authority `is_entry_path`, shared by all five *.md scanners
  - full-tree digests invariant to `inprogress/` churn
  - `source-raw/` + `opm-finished-products/{topic}/{slug}.fulltext.md` paths
  - shared `normalize_prose()` sha256 contract between ingest and verify
"""
from __future__ import annotations

import hashlib
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import _core as C  # noqa: E402
import fastpath  # noqa: E402
import index_store  # noqa: E402
import orchestrate  # noqa: E402
import parse_cache  # noqa: E402
import provider  # noqa: E402
import reproducible  # noqa: E402
from _fixture import GRAPH_NAME, BundleFixture  # noqa: E402


def _run(script: str, root: Path, *args: str):
    return subprocess.run(
        [sys.executable, str(SCRIPTS / f"{script}.py"), "--repo-root", str(root), *args],
        capture_output=True, text=True,
    )


def _seed_inprogress(root: Path, *, marker: str = "scratch") -> Path:
    p = root / "inprogress" / "post" / "material" / "fulltext.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(f"# {marker}\n\n过程文件不进 entry 扫描。\n", encoding="utf-8")
    return p


class TestGraphPath(unittest.TestCase):
    def test_graph_path_constant_and_load(self):
        self.assertEqual(C.GRAPH_PATH, "opm-finished-products/graph.opm.yaml")
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            b.write_graph({"edges": [
                {"type": "consumption", "source": "topic-a/entities/foo",
                 "target": "topic-a/processes/bar"},
            ], "opds": []})
            g = C.load_graph(b.root)
            self.assertEqual(len(g.get("edges") or []), 1)
            self.assertEqual(g["edges"][0]["source"], "topic-a/entities/foo")


class TestSingleEntryAuthority(unittest.TestCase):
    def test_is_entry_path_excludes_inprogress_and_dot_paths(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            scratch = _seed_inprogress(b.root)
            self.assertTrue(C.is_entry_path(b.root, b.root / GRAPH_NAME))
            self.assertFalse(C.is_entry_path(b.root, scratch))
            self.assertFalse(C.is_entry_path(b.root, b.root / "index.md"))
            self.assertFalse(C.is_entry_path(b.root, b.root / ".hidden" / "x.md"))

    def test_five_md_scanners_agree_on_inprogress_exclusion(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            _seed_inprogress(b.root)
            core_ids = {e["id"] for e in C.entries(b.root)}
            cache = parse_cache.EntryCache(b.root)
            try:
                cache_ids = {e["id"] for e in cache.entries(b.root)}
            finally:
                cache.close()
            index_ids = {r[0] for r in index_store._iter_records(b.root)}
            prov_ids = {e["id"] for e in provider.load_provider_input(b.root).raw_entries}
            self.assertEqual(core_ids, cache_ids)
            self.assertEqual(core_ids, index_ids)
            self.assertEqual(core_ids, prov_ids)
            self.assertNotIn("inprogress/post/material/fulltext", core_ids)

            # orchestrate._model_gate must not see an x-zj-opm entry under inprogress/
            gate_entry = b.root / "inprogress" / "gate.md"
            gate_entry.write_text(
                "---\ntype: entity\nx-zj-opm:\n  kind: object\n"
                "sources:\n  - id: src-ghost\n---\n\n# scratch\n",
                encoding="utf-8",
            )
            self.assertIsNotNone(orchestrate._model_gate(b.root, "src-ghost"))

    def test_full_tree_digests_ignore_inprogress(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            d1 = C.tree_digest(b.root)
            a1 = reproducible.authority_digest(b.root)
            s1 = fastpath.stat_signature(b.root)
            scratch = _seed_inprogress(b.root)
            scratch.write_text("# changed\n", encoding="utf-8")
            self.assertEqual(C.tree_digest(b.root), d1)
            self.assertEqual(reproducible.authority_digest(b.root), a1)
            self.assertEqual(fastpath.stat_signature(b.root), s1)


class TestSourceAndProductPaths(unittest.TestCase):
    def test_ingest_lands_raw_assets_and_topic_fulltext(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            m = Path(t) / "material"
            m.mkdir()
            (m / "fulltext.md").write_text("# 标题\n\n> 引用行\n\n正文。\n", encoding="utf-8")
            assets = m / "imgs"
            assets.mkdir()
            (assets / "fig.png").write_bytes(b"\x89PNG\r\n\x1a\n")
            proc = _run("ingest", b.root, "--emit-raw", "--url", "https://x.example/post",
                        "--fulltext", str(m / "fulltext.md"), "--assets", str(assets),
                        "--topic", "topic-a")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue((b.root / "source-raw" / "post.raw.md").is_file())
            self.assertTrue((b.root / "source-raw" / "post.assets" / "fig.png").is_file())
            ft = b.root / "opm-finished-products" / "topic-a" / "post.fulltext.md"
            self.assertTrue(ft.is_file())
            self.assertIn("> raw_ref: source-raw/post.raw", ft.read_text(encoding="utf-8"))

    def test_normalize_prose_sha256_equal_and_verify_clean(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            m = Path(t) / "material"
            m.mkdir()
            (m / "fulltext.md").write_text("# 标题\n\n> 引用行\n\n正文。\n", encoding="utf-8")
            r1 = _run("ingest", b.root, "--emit-raw", "--url", "https://x.example/post",
                      "--fulltext", str(m / "fulltext.md"), "--topic", "topic-a")
            self.assertEqual(r1.returncode, 0, r1.stderr)
            r2 = _run("ingest", b.root, "--from-raw", "source-raw/post.raw", "--topic", "topic-a")
            self.assertEqual(r2.returncode, 0, r2.stderr)
            raw = (b.root / "source-raw" / "post.raw.md").read_text(encoding="utf-8")
            ft = (b.root / "opm-finished-products" / "topic-a" / "post.fulltext.md").read_text(encoding="utf-8")
            self.assertEqual(
                hashlib.sha256(C.normalize_prose(raw).encode("utf-8")).hexdigest(),
                hashlib.sha256(C.normalize_prose(ft).encode("utf-8")).hexdigest(),
            )
            p = _run("verify", b.root)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertNotIn("STALE:", p.stdout)

    def test_asset_ingest_has_no_false_stale(self):
        """ingest writes sha256 over canonical prose, not fulltext-relative URIs."""
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            m = Path(t) / "material"
            m.mkdir()
            (m / "fulltext.md").write_text(
                "# 标题\n\n正文。\n\n![图](post/assets/fig.png)\n", encoding="utf-8"
            )
            assets = m / "imgs"
            assets.mkdir()
            (assets / "fig.png").write_bytes(b"\x89PNG\r\n\x1a\n")
            r = _run("ingest", b.root, "--emit-raw", "--url", "https://x.example/post",
                     "--fulltext", str(m / "fulltext.md"), "--assets", str(assets),
                     "--topic", "topic-a")
            self.assertEqual(r.returncode, 0, r.stderr)
            raw = (b.root / "source-raw" / "post.raw.md").read_text(encoding="utf-8")
            ft = (b.root / "opm-finished-products" / "topic-a" / "post.fulltext.md").read_text(encoding="utf-8")
            recorded = re.search(r"^>\s*sha256:\s*([0-9a-f]{64})", ft, re.M)
            self.assertIsNotNone(recorded)
            canonical = hashlib.sha256(C.normalize_prose(raw).encode("utf-8")).hexdigest()
            self.assertEqual(recorded.group(1), canonical)
            p = _run("verify", b.root)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertNotIn("STALE:", p.stdout)

    def test_normalize_prose_has_no_hardcoded_heading_strip(self):
        """Spec: strip frontmatter + `>` lines + asset URI canonicalization only."""
        self.assertEqual(
            C.normalize_prose("# 原始物料（源）\n\n> url: https://x\n\n# 标题\n\n正文\n"),
            "# 原始物料（源）\n\n\n# 标题\n\n正文",
        )
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            m = Path(t) / "material"
            m.mkdir()
            (m / "fulltext.md").write_text("# 标题\n\n正文\n", encoding="utf-8")
            r = _run("ingest", b.root, "--emit-raw", "--url", "https://x.example/post",
                     "--fulltext", str(m / "fulltext.md"), "--topic", "topic-a")
            self.assertEqual(r.returncode, 0, r.stderr)
            raw = (b.root / "source-raw" / "post.raw.md").read_text(encoding="utf-8")
            self.assertIn("> 原始物料（源）", raw)
            p = _run("verify", b.root)
            self.assertNotIn("STALE:", p.stdout)

    def test_load_graph_missing_fails_loud(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            (b.root / GRAPH_NAME).unlink()
            with self.assertRaises(ValueError):
                C.load_graph(b.root)


class TestSharedExclusions(unittest.TestCase):
    def test_five_md_scanners_agree_on_decisions_md(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            (b.root / "decisions.md").write_text(
                "---\ntype: decision\n---\n\n# decisions\n", encoding="utf-8"
            )
            core_ids = {e["id"] for e in C.entries(b.root)}
            cache = parse_cache.EntryCache(b.root)
            try:
                cache_ids = {e["id"] for e in cache.entries(b.root)}
            finally:
                cache.close()
            index_ids = {r[0] for r in index_store._iter_records(b.root)}
            prov_ids = {e["id"] for e in provider.load_provider_input(b.root).raw_entries}
            self.assertNotIn("decisions", core_ids)
            self.assertEqual(core_ids, cache_ids)
            self.assertEqual(core_ids, index_ids)
            self.assertEqual(core_ids, prov_ids)

    def test_cache_gitignore_always_excludes_inprogress(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            C.cache_path(b.root)
            self.assertIn("inprogress/", (b.root / ".gitignore").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
