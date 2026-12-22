#!/usr/bin/env python3
"""P1 contract: content-index + FTS5 + CSV row-level expansion + query CLI.

Index is a derived artifact — authority stays in the source tree. These tests
lock the P1 acceptance anchors: fields indexed, FTS search, CSV one-row-one-entity,
rebuild from authority, and query returns id/body without a full entries() scan.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import index_store  # noqa: E402
import query  # noqa: E402


class _Fixture(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.tmp = Path(tempfile.mkdtemp(prefix="kb-index-test-"))
        (self.tmp / ".git").mkdir()
        (self.tmp / "docs").mkdir()
        (self.tmp / ".zj-knowledge-bundle.json").write_text(
            '{"schema_version":"v1","topics":[]}', encoding="utf-8"
        )

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _entry(self, name, type_="object", status="verified", tags=("a", "b"), body="hello world"):
        tags_yaml = "[" + ", ".join(tags) + "]"
        fm = (
            "---\n"
            f"type: {type_}\n"
            f"status: {status}\n"
            f"tags: {tags_yaml}\n"
            "---\n"
        )
        (self.tmp / "docs" / name).write_text(fm + body, encoding="utf-8")


class TestContentIndex(_Fixture):
    def test_fields_indexed_and_query_by_type(self):
        self._entry("o1.md", type_="object", tags=("x", "y"))
        self._entry("p1.md", type_="process", tags=("y", "z"))
        store = index_store.build(self.tmp)
        ids = store.by_type("object")
        self.assertEqual(ids, ["docs/o1"])

    def test_query_by_tag(self):
        self._entry("o1.md", tags=("x", "y"))
        self._entry("p1.md", tags=("y", "z"))
        store = index_store.build(self.tmp)
        self.assertEqual(store.by_tag("z"), ["docs/p1"])
        self.assertEqual(set(store.by_tag("y")), {"docs/o1", "docs/p1"})

    def test_fts_search_finds_body_text(self):
        self._entry("o1.md", body="Kubernetes scheduler watches pods")
        self._entry("o2.md", body="unrelated content here")
        store = index_store.build(self.tmp)
        hits = store.search("Kubernetes")
        self.assertIn("docs/o1", hits)
        self.assertNotIn("docs/o2", hits)

    def test_content_hash_is_stable(self):
        self._entry("o1.md", body="stable text")
        store1 = index_store.build(self.tmp)
        store2 = index_store.build(self.tmp)
        self.assertEqual(store1.content_hash("docs/o1"), store2.content_hash("docs/o1"))

    def test_body_roundtrip(self):
        self._entry("o1.md", body="retrievable body")
        store = index_store.build(self.tmp)
        rec = store.get("docs/o1")
        self.assertIn("retrievable body", rec["body"])

    def test_unquoted_iso_timestamp_does_not_crash(self):
        """Real bundles have unquoted generated.at -> PyYAML datetime; index must not crash."""
        (self.tmp / "docs" / "real.md").write_text(
            "---\n"
            "type: entity\n"
            "generated:\n"
            "  at: 2026-12-12T09:00:00Z\n"
            "  by: test\n"
            "tags: [a]\n"
            "---\n\nreal body text\n",
            encoding="utf-8",
        )
        store = index_store.build(self.tmp)  # must not raise TypeError(datetime)
        self.assertIn("docs/real", store.ids())
        self.assertIn("real body text", store.get("docs/real")["body"])


class TestCsvRowExpansion(_Fixture):
    def test_csv_one_row_one_entity(self):
        csv = (
            "name,type,desc\n"
            "alpha,object,first row\n"
            "beta,process,second row\n"
        )
        (self.tmp / "docs" / "data.csv").write_text(csv, encoding="utf-8")
        store = index_store.build(self.tmp)
        ids = store.by_source("docs/data.csv")
        self.assertEqual(len(ids), 2)
        self.assertEqual(ids[0], "docs/data.csv#1")
        self.assertEqual(ids[1], "docs/data.csv#2")

    def test_csv_row_searchable(self):
        csv = "name,desc\nalpha,needlephrase\nbeta,other\n"
        (self.tmp / "docs" / "data.csv").write_text(csv, encoding="utf-8")
        store = index_store.build(self.tmp)
        hits = store.search("needlephrase")
        self.assertTrue(any("#" in h for h in hits))


class TestQueryCLI(_Fixture):
    def test_query_json_output(self):
        import json as _json
        self._entry("o1.md", type_="object", tags=("x",), body="alpha text")
        store = index_store.build(self.tmp)
        out = query.run(store, "type:object")
        self.assertIsInstance(out, list)
        self.assertEqual(out[0]["id"], "docs/o1")

    def test_query_empty_result(self):
        self._entry("o1.md", type_="object")
        store = index_store.build(self.tmp)
        out = query.run(store, "type:process")
        self.assertEqual(out, [])


class TestRebuildFromAuthority(_Fixture):
    def test_index_reflects_source_change(self):
        self._entry("o1.md", type_="object", body="before")
        store1 = index_store.build(self.tmp)
        self.assertIn("before", store1.get("docs/o1")["body"])
        self._entry("o1.md", type_="object", body="after change")
        store2 = index_store.build(self.tmp)
        self.assertIn("after change", store2.get("docs/o1")["body"])

    def test_deleted_source_not_in_index(self):
        self._entry("o1.md")
        store1 = index_store.build(self.tmp)
        self.assertIn("docs/o1", store1.ids())
        (self.tmp / "docs" / "o1.md").unlink()
        store2 = index_store.build(self.tmp)
        self.assertNotIn("docs/o1", store2.ids())


if __name__ == "__main__":
    unittest.main()
