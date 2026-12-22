#!/usr/bin/env python3
"""P3 contract: mtime+size fastpath skips full scans when nothing changed.

Acceptance anchors from Plan P3:
- unchanged tree -> audit does NOT call entries() (count assertion)
- changed tree -> audit runs and refreshes the signature
- signature uses mtime_ns+size (not content hash): cheap stat-only scan
- fastpath state is a derived artifact (gitignored), never authority
- single-doc ingest at 10k < 5s (perf anchor, measured separately)
"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(TESTS))

import _core as C  # noqa: E402
import fastpath  # noqa: E402
from _fixture import BundleFixture  # noqa: E402


class TestStatSignature(unittest.TestCase):
    def test_signature_stable_when_unchanged(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            (root / "a.md").write_text("x" * 100, encoding="utf-8")
            s1 = fastpath.stat_signature(root)
            s2 = fastpath.stat_signature(root)
            self.assertEqual(s1, s2)

    def test_signature_flips_on_content_change(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            f = root / "a.md"
            f.write_text("x" * 100, encoding="utf-8")
            s1 = fastpath.stat_signature(root)
            f.write_text("y" * 100, encoding="utf-8")  # same size, different content
            s2 = fastpath.stat_signature(root)
            self.assertNotEqual(s1, s2)

    def test_signature_flips_on_new_file(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            (root / "a.md").write_text("x", encoding="utf-8")
            s1 = fastpath.stat_signature(root)
            (root / "b.md").write_text("y", encoding="utf-8")
            self.assertNotEqual(fastpath.stat_signature(root), s1)

    def test_fastpath_state_gitignored(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            fastpath.save_signature(root, "abc123")
            gi = (root / ".gitignore").read_text(encoding="utf-8")
            self.assertIn(fastpath.STATE_NAME, gi)


class TestAuditCached(unittest.TestCase):
    def test_unchanged_skips_entries(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            root = b.root
            # prime: first audit populates signature
            r1 = fastpath.audit_cached(root)
            self.assertIsNotNone(r1, "first audit must run")
            # patch entries() to count calls; unchanged tree must not call it
            called = []
            orig = C.entries
            try:
                C.entries = lambda *a, **k: called.append(1) or orig(*a, **k)
                r2 = fastpath.audit_cached(root)
            finally:
                C.entries = orig
            self.assertIsNone(r2, "unchanged audit should be skipped")
            self.assertEqual(called, [], "audit must not call entries() when unchanged")

    def test_changed_runs_audit(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            root = b.root
            fastpath.audit_cached(root)  # prime
            # change a source file
            target = next(root.rglob("*.md"))
            target.write_text(target.read_text(encoding="utf-8") + "\nchange\n", encoding="utf-8")
            r = fastpath.audit_cached(root)
            self.assertIsNotNone(r, "changed audit must run")
            errs, warns, checked = r
            self.assertIsInstance(checked, int)


class TestRebuildCached(unittest.TestCase):
    def test_unchanged_skips_rebuild(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            root = b.root
            fastpath.rebuild_cached(root)  # prime
            called = []
            orig = C.rebuild_cache
            try:
                C.rebuild_cache = lambda *a, **k: called.append(1) or orig(*a, **k)
                fastpath.rebuild_cached(root)
            finally:
                C.rebuild_cache = orig
            self.assertEqual(called, [], "rebuild must be skipped when unchanged")


if __name__ == "__main__":
    unittest.main()
