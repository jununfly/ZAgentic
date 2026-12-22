#!/usr/bin/env python3
"""P4 contract: parse cache makes audit O(changed) not O(N) in YAML parsing.

Acceptance anchors:
- audit with cached entries provider is byte-equal to full audit (same errors/warns/checked)
- unchanged entries are served from cache (no read/parse) via call counting
- changed entry is re-parsed and reflected in the result
- cache is a derived artifact (gitignored), never authority
- 10k single-doc ingest < 5s with cached provider (perf, measured separately)
"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import _core as C  # noqa: E402
import parse_cache  # noqa: E402
from _fixture import BundleFixture  # noqa: E402


class TestParseCache(unittest.TestCase):
    def test_cached_entries_equal_full_entries(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            root = b.root
            full = C.entries(root)
            cache = parse_cache.EntryCache(root)
            cached = cache.entries(root)
            self.assertEqual([e["id"] for e in cached], [e["id"] for e in full])
            self.assertEqual([e["fm"] for e in cached], [e["fm"] for e in full])
            self.assertEqual([e["body"] for e in cached], [e["body"] for e in full])

    def test_unquoted_iso_timestamp_does_not_crash(self):
        """Real bundles have unquoted generated.at -> PyYAML datetime; cache must serialize it."""
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            (b.root / "docs").mkdir(exist_ok=True)
            (b.root / "docs" / "real.md").write_text(
                "---\ntype: entity\ngenerated:\n  at: 2026-12-12T09:00:00Z\n---\n\nbody\n",
                encoding="utf-8",
            )
            cache = parse_cache.EntryCache(b.root)
            cached = cache.entries(b.root)  # must not raise TypeError(datetime)
            self.assertIn("docs/real", [e["id"] for e in cached])

    def test_audit_byte_equal_with_cached_provider(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            root = b.root
            full_result = C.audit_bundle(root)
            cache = parse_cache.EntryCache(root)
            cached_result = C.audit_bundle(root, entries_fn=cache.entries)
            self.assertEqual(cached_result, full_result)

    def test_unchanged_not_reparsed(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            root = b.root
            cache = parse_cache.EntryCache(root)
            cache.entries(root)  # prime
            # after priming, reading again must not touch disk for unchanged files
            reads = []
            orig_read = Path.read_text
            try:
                def counted(self, *a, **k):
                    if str(self).endswith(".md") and "docs" in str(self):
                        reads.append(str(self))
                    return orig_read(self, *a, **k)
                Path.read_text = counted
                cache.entries(root)
            finally:
                Path.read_text = orig_read
            self.assertEqual(reads, [], "unchanged entries must come from cache, not disk")

    def test_changed_entry_reflected(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            root = b.root
            cache = parse_cache.EntryCache(root)
            primed = cache.entries(root)  # prime
            eid = primed[0]["id"]
            target = primed[0]["path"]  # a real entry (excludes index.md/log.md)
            text = target.read_text(encoding="utf-8")
            target.write_text(text + "\nnew content line\n", encoding="utf-8")
            cached = {e["id"]: e for e in cache.entries(root)}
            self.assertIn("new content line", cached[eid]["body"])

    def test_cache_is_gitignored(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            root = b.root
            cache = parse_cache.EntryCache(root)
            cache.entries(root)
            gi = (root / ".gitignore").read_text(encoding="utf-8")
            self.assertIn(parse_cache.STATE_NAME, gi)


if __name__ == "__main__":
    unittest.main()
