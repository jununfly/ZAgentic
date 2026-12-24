#!/usr/bin/env python3
"""§5.4 cache #17–18 + boundary/governance #19–26 — red tests (no implementation).

Includes #19 (external non-git -> audit ERROR) restored via the frozen Plan's
.mod.jsonl correction (source_why_what: US-git-gate). One assertion theme per test.
"""

import unittest
from pathlib import Path

from _fixture import new_fixture, SCRIPTS


class CacheLayer(unittest.TestCase):
    # 17. cache missing / tree_digest mismatch -> rebuild_index silently rebuilds, "rebuilt", no ERROR
    def test_17_stale_cache_rebuilt_silently(self):
        import subprocess
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            proc = b.run("rebuild_index", expect_code=0)
            self.assertIn("rebuilt", proc.stdout)
            self.assertNotIn("ERROR:", proc.stdout)
            # cache is a pure derived artifact: must not enter git (design #9)
            status = subprocess.run(
                ["git", "status", "--porcelain", "-uall"],
                cwd=str(b.root), capture_output=True, text=True,
            ).stdout
            self.assertNotIn("zj-kb-cache.sqlite3", status)

    # 18. cached and uncached query results identical
    def test_18_cache_equivalence(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            before = b.run("verify").stdout
            b.run("rebuild_index", expect_code=0)
            after = b.run("verify").stdout
            self.assertEqual(before, after)


class BoundaryAndGovernance(unittest.TestCase):
    # 19. external dir not a git repo -> audit ERROR (require Human init, no silent downgrade)
    def test_19_non_git_target_is_error(self):
        tmp, b = new_fixture(init_git=False)
        with tmp:
            b.standard()
            b.run("audit", expect_code=1)

    # 20. config missing or schema invalid -> ERROR (never fall back to ZAgentic paths)
    def test_20_missing_or_invalid_config_is_error(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            (b.root / ".zj-knowledge-bundle.json").unlink()
            b.run("audit", expect_code=1)

    # 21. okf_version read from root index.md native field, independent of config
    def test_21_okf_version_from_root_index(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            b.write_index(okf_version="9.9")
            out = b.run("verify").stdout
            self.assertIn("9.9", out)

    # 22. schema_version bump -> derived rebuilt, cache meta synced (R2/R7)
    def test_22_schema_bump_regenerates_derived(self):
        import sqlite3
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            p = b.root / "topic-a/entities/foo.md"
            b.write_config(schema_version=4)
            b.run("curate", expect_code=0)
            b.run("rebuild_index", expect_code=0)
            self.assertIn("schema_version: 4", b.run("verify").stdout)
            # cache meta must reflect the bumped config value (R7)
            con = sqlite3.connect(str(b.root / "inprogress/cache/.zj-kb-cache.sqlite3"))
            try:
                meta = dict(con.execute("SELECT key, value FROM meta"))
            finally:
                con.close()
            self.assertEqual(meta.get("schema_version"), "4")

    # 23. canary: inject a human: event -> behavior/tier changes (not a hardcoded enum)
    def test_23_human_event_canary_flips_tier(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            before = b.run("verify").stdout
            b.write_entry("topic-a/entities/foo.md", verified=[
                {"scheme": "human:", "at": "2026-12-12T12:00:00Z"}
            ])
            after = b.run("verify").stdout
            self.assertNotEqual(before, after)

    # 24. anti-export canary: no export action / client adapter call in SKILL.md or scripts
    def test_24_no_export_adapter_in_source(self):
        # Red-state guard: the four CLI seams must exist before this canary is
        # meaningful — otherwise "no export code" passes trivially (fake green).
        for name in ("curate", "verify", "audit", "rebuild_index"):
            self.assertTrue((SCRIPTS / f"{name}.py").is_file(),
                            f"CLI seam {name}.py not implemented yet — red state")
        sources = [SCRIPTS.parent / "SKILL.md"]
        sources += list(SCRIPTS.glob("*.py"))
        for path in sources:
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("def export", text)
            self.assertNotIn("workbuddy_library", text)

    # 25. field-registry canary: unregistered persisted field -> audit ERROR
    def test_25_unregistered_field_is_error(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            b.write_entry("topic-a/entities/foo.md", extra_top_field="rogue_field")
            b.run("audit", expect_code=1)

    # 26. whitelist consistency: persisted_fields vs §1.4 table drift -> audit ERROR
    def test_26_whitelist_drift_is_error(self):
        import json
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            # corrupt the config with a field not in the frozen whitelist
            (b.root / ".zj-knowledge-bundle.json").write_text(
                json.dumps({"schema_version": 1, "topics": ["topic-a"], "rogue_cfg": 1}),
                encoding="utf-8",
            )
            b.run("audit", expect_code=1)


class CacheAuthority(unittest.TestCase):
    # red-team #2: tier/freshness are computed at read time, never persisted to a cache column.
    def test_cache_does_not_persist_tier_or_freshness(self):
        import sqlite3
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            b.run("rebuild_index", expect_code=0)
            cache = b.root / "inprogress/cache/.zj-kb-cache.sqlite3"
            self.assertTrue(cache.is_file())
            con = sqlite3.connect(str(cache))
            try:
                cols = {row[1] for row in con.execute("PRAGMA table_info(entry)")}
            finally:
                con.close()
            self.assertNotIn("tier", cols, "tier must be computed at read time, not cached")
            self.assertNotIn("freshness", cols, "freshness must be computed at read time, not cached")


class AuditDerivationGuard(unittest.TestCase):
    # decision #24 / S4.6: derived-block validation has ONE authority — byte
    # comparison against render_derived. No second regex parser may creep in.
    def test_audit_uses_render_derived_not_second_parser(self):
        core = (Path(__file__).resolve().parent.parent / "scripts" / "_core.py").read_text(encoding="utf-8")
        audit_fn = core.split("def audit_bundle")[1].split("def tree_digest")[0]
        self.assertIn("render_derived(e, graph)", audit_fn, "audit must byte-compare against render_derived")
        self.assertNotIn("mermaid_re", audit_fn, "no second mermaid parser in audit body")
        self.assertNotIn("opl_re", audit_fn, "no second OPL parser in audit body")


if __name__ == "__main__":
    unittest.main()
