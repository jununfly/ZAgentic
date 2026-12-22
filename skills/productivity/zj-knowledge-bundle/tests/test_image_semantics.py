#!/usr/bin/env python3
"""P5 contract: AI-drafted image semantics land in source only after Human review.

Decision layer (A/B/C) stays Human-only — this module never touches A/B/C.
Description layer: AI writes a draft to scratch; Human confirms; only confirmed
semantics (with mandatory reviewed_by) land in the source entry frontmatter.
Acceptance: unconfirmed draft never in authority; confirmed is searchable + editable.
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
import image_semantics as IS  # noqa: E402
import index_store  # noqa: E402
from _fixture import BundleFixture  # noqa: E402


class TestDraftLifecycle(unittest.TestCase):
    def test_draft_written_to_scratch_not_source(self):
        with tempfile.TemporaryDirectory() as t:
            scratch = Path(t) / "material"
            IS.write_draft(scratch, 2, {"caption": "CPU 水位", "description": "双11压测"})
            p = IS.draft_path(scratch, 2)
            self.assertTrue(p.is_file())
            self.assertIn("CPU 水位", p.read_text(encoding="utf-8"))
            self.assertNotIn("x-zj-image-semantics", p.read_text(encoding="utf-8"))

    def test_unconfirmed_draft_never_lands(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            root = b.root
            scratch = Path(t) / "material"
            IS.write_draft(scratch, 2, {"caption": "draft caption"})
            # attempt to apply without review -> refuse
            with self.assertRaises(IS.UnconfirmedDraft):
                IS.confirm_into_source(root, scratch, 2, {})
            entries = {e["id"]: e for e in C.entries(root)}
            for e in entries.values():
                self.assertNotIn("x-zj-image-semantics", e["fm"])

    def test_confirmed_lands_in_frontmatter(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            root = b.root
            scratch = Path(t) / "material"
            IS.write_draft(scratch, 2, {"caption": "draft"})
            # Human confirms with reviewed_by
            target = next(e for e in C.entries(root) if e["id"].startswith("topic-a"))
            IS.confirm_into_source(
                root, scratch, 2,
                {"caption": "CPU 水位分布", "description": "双11压测期", "category": "content",
                 "reviewed_by": "human:zj", "target_id": target["id"]},
            )
            entries = {e["id"]: e for e in C.entries(root)}
            sem = entries[target["id"]]["fm"]["x-zj-image-semantics"]
            self.assertEqual(sem["caption"], "CPU 水位分布")
            self.assertEqual(sem["reviewed_by"], "human:zj")

    def test_draft_kept_when_unconfirmed(self):
        with tempfile.TemporaryDirectory() as t:
            scratch = Path(t) / "material"
            IS.write_draft(scratch, 2, {"caption": "draft"})
            with self.assertRaises(IS.UnconfirmedDraft):
                IS.confirm_into_source(scratch.parent / "bundle", scratch, 2, {})
            self.assertTrue(IS.draft_path(scratch, 2).is_file())


class TestHumanEditableAndSearchable(unittest.TestCase):
    def test_confirmed_semantic_survives_audit(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            root = b.root
            scratch = Path(t) / "material"
            IS.write_draft(scratch, 2, {"caption": "draft"})
            target = next(e for e in C.entries(root) if e["id"].startswith("topic-a"))
            IS.confirm_into_source(root, scratch, 2, {
                "caption": "水位图", "reviewed_by": "human:zj", "target_id": target["id"],
            })
            errs, warns, checked = C.audit_bundle(root)
            self.assertEqual(errs, [], f"confirmed semantic field must pass audit: {errs}")

    def test_confirmed_semantic_searchable_via_index(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            root = b.root
            scratch = Path(t) / "material"
            IS.write_draft(scratch, 2, {"caption": "draft"})
            target = next(e for e in C.entries(root) if e["id"].startswith("topic-a"))
            IS.confirm_into_source(root, scratch, 2, {
                "caption": "needlephrase caption", "reviewed_by": "human:zj",
                "target_id": target["id"],
            })
            store = index_store.build(root)
            hits = store.search("needlephrase")
            self.assertIn(target["id"], hits)


if __name__ == "__main__":
    unittest.main()
