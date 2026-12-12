#!/usr/bin/env python3
"""§5.4 契约层 #1–10 + 治理层 #30–31 — red tests (no implementation yet).

Each test owns one assertion theme so a failure localizes. All drive the CLI seam
(curate/verify/audit/rebuild_index) against a temporary external git bundle.
"""

import unittest

from _fixture import new_fixture


class ContractLayer(unittest.TestCase):
    # 1. missing `type` -> audit ERROR + non-zero
    def test_01_missing_type_is_audit_error(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            p = b.root / "topic-a/entities/foo.md"
            txt = p.read_text(encoding="utf-8")
            p.write_text(txt.replace('"type": "entity", ', ""), encoding="utf-8")
            b.run("audit", expect_code=1)

    # 2. human: verify then agent rewrite (new generated.at) -> tier demoted
    def test_02_agent_rewrite_after_human_verify_demotes_tier(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            b.write_entry(
                "topic-a/entities/foo.md", generated_at="2026-12-13T09:00:00Z",
                verified=[{"scheme": "human:", "at": "2026-12-12T10:00:00Z"}],
            )
            out = b.run("verify").stdout
            self.assertNotIn("human-reviewed", out)

    # 3. bad stale_after -> not fresh
    def test_03_unparseable_stale_after_not_fresh(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            b.write_entry("topic-a/entities/foo.md", okf={"stale_after": "nonsense"})
            out = b.run("verify").stdout
            self.assertIn("not-fresh", out)

    # 4. attested claim without attester -> not shown attested
    def test_04_attested_without_attester_flagged(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            b.write_entry("topic-a/entities/foo.md", okf={
                "verified": [{"scheme": "process:", "runtime": "x", "at": "2026-12-12T11:00:00Z"}]
            })
            out = b.run("audit").stdout
            self.assertNotIn("attested", out)

    # 5. bad x-zj-opm.kind -> ERROR; no x-zj-opm -> plain OKF accepted
    def test_05_bad_opm_kind_errors_and_absence_is_accepted(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            b.write_entry("topic-a/entities/foo.md", opm={
                "kind": "relation", "id": "topic-a/entities/foo",
                "opd_id": "topic-a/opds/root", "states": [],
            })
            b.run("audit", expect_code=1)
            b.write_entry("topic-a/entities/foo.md")  # no x-zj-opm at all
            b.run("audit", expect_code=0)

    # 6. edge references a missing node -> ERROR (distinct from #10)
    def test_06_edge_to_missing_node_is_error(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            b.write_graph({"edges": [
                {"type": "consumption", "source": "topic-a/entities/foo",
                 "target": "topic-a/processes/ghost"}
            ], "opds": []})
            b.run("audit", expect_code=1)

    # 7. deprecated excluded, superseded_by followed, unknown status not stable
    def test_07_lifecycle_statuses(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            b.write_entry("topic-a/entities/foo.md", okf={"status": "deprecated"})
            out = b.run("verify").stdout
            self.assertNotIn("topic-a/entities/foo", out)

    # 8. verification event earlier than generated.at -> not counted in tier
    def test_08_stale_verification_event_not_counted(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            b.write_entry(
                "topic-a/entities/foo.md", generated_at="2026-12-12T12:00:00Z",
                verified=[{"scheme": "human:", "at": "2026-12-12T10:00:00Z"}],
            )
            self.assertNotIn("human-reviewed", b.run("verify").stdout)

    # 9. attribution by sources[].id, not array position -> position is ERROR
    def test_09_attribution_by_id_not_position(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            b.write_entry("topic-a/entities/foo.md", okf={
                "sources": [{"id": "src-1"}, {"id": "src-2"}],
                "attribution": [0],
            })
            b.run("audit", expect_code=1)

    # 10. broken markdown link -> WARN, bundle NOT rejected
    def test_10_broken_link_warns_not_reject(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            b.write_entry("topic-a/entities/foo.md", body="See [missing](./ghost.md)\n")
            proc = b.run("audit", expect_code=0)
            self.assertIn("WARN", proc.stdout)


class GovernanceLayer(unittest.TestCase):
    # 30. graph.opm.yaml has a `nodes` field -> ERROR (unregistered field)
    def test_30_nodes_field_is_error(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            b.write_graph({"nodes": ["topic-a/entities/foo"], "edges": [], "opds": []})
            b.run("audit", expect_code=1)

    # 31. exit codes: audit fail=1+ERROR; curate/verify runtime fail=2 no ERROR; rebuild ok=0
    def test_31_exit_code_contract(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            # Manufacture a real validation failure: an unregistered field.
            b.write_entry("topic-a/entities/foo.md", extra_top_field="rogue_field")
            bad = b.run("audit", expect_code=1)
            self.assertIn("ERROR:", bad.stdout)
            # rebuild_index succeeds regardless of validation state (cache only).
            ok = b.run("rebuild_index", expect_code=0)
            self.assertNotIn("ERROR:", ok.stdout)
            # #31: curate/verify business failure -> exit 2, no ERROR: on stdout.
            (b.root / ".zj-knowledge-bundle.json").unlink()
            vf = b.run("verify", expect_code=2)
            self.assertNotIn("ERROR:", vf.stdout)
            import subprocess, sys
            from _fixture import SCRIPTS
            cf = subprocess.run(
                [sys.executable, str(SCRIPTS / "curate.py"), "--repo-root", "/nonexistent-zj-kb-root"],
                capture_output=True, text=True,
            )
            self.assertEqual(cf.returncode, 2)
            self.assertNotIn("ERROR:", cf.stdout)


if __name__ == "__main__":
    unittest.main()
