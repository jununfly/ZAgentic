#!/usr/bin/env python3
"""S3 contract tests + slice #6 (decision #23): traceability against a
skill-internal provenance manifest.

Core invariant (V3): NO FABRICATED RULES — every seed rule anchors a real
Human-signed decision. Raw signed snapshots stay in the gitignored process zone;
a build-time-generated manifest ships inside the skill so the gate works in a
clean install. The manifest carries status + signed_by + signed_at + sha256 per
decision, so a rule with no Human basis (fabricated key, cleared signature, or
tampered decision) is rejected.
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
SKILL = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))

import harness_rules as hr  # noqa: E402

MANIFEST = SKILL / "references" / "provenance.json"


def load_manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def write_manifest(tmp: Path, data: dict) -> Path:
    p = tmp / "provenance.json"
    p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return p


class HarnessRulesContract(unittest.TestCase):
    def test_01_seed_rules_traceable_against_shipped_manifest(self):
        """V3 in a clean install: no snapshots needed, manifest resolves every rule."""
        self.assertTrue(MANIFEST.is_file(), "provenance manifest must ship inside the skill")
        report = hr.validate_traceability(hr.seed_rules(), manifest=MANIFEST)
        self.assertEqual(report["violations"], [], report)
        self.assertEqual(report["checked"], len(hr.seed_rules()))

    def test_02_strict_mode_passes_in_clean_install(self):
        """No skipTest: V3 gate must pass without the gitignored snapshots."""
        with tempfile.TemporaryDirectory() as t:
            report = hr.validate_traceability(hr.seed_rules(), manifest=MANIFEST, strict=True,
                                              snapshot_dir=Path(t))
            self.assertEqual(report["violations"], [])

    def test_03_fabricated_rule_rejected(self):
        bad = [{"id": "H-fake", "rule": "凭空规则",
                "source": {"file": "p1_signed.json", "decision": "NO-SUCH-KEY"}}]
        with self.assertRaises(hr.HarnessError) as cm:
            hr.validate_traceability(bad, manifest=MANIFEST, strict=True)
        self.assertEqual(cm.exception.code, hr.E_UNTRACEABLE)

    def test_04_missing_source_file_rejected(self):
        bad = [{"id": "H-x", "rule": "x", "source": {"file": "missing.json", "decision": "K"}}]
        with self.assertRaises(hr.HarnessError) as cm:
            hr.validate_traceability(bad, manifest=MANIFEST, strict=True)
        self.assertEqual(cm.exception.code, hr.E_UNTRACEABLE)

    def test_05_cleared_signed_by_rejected(self):
        """Human-basis boundary: a decision with no signed_by is not a rule basis."""
        m = load_manifest()
        m["entries"][0]["signed_by"] = ""
        with tempfile.TemporaryDirectory() as t:
            bad = write_manifest(Path(t), m)
            with self.assertRaises(hr.HarnessError) as cm:
                hr.validate_traceability(hr.seed_rules(), manifest=bad, strict=True)
            self.assertEqual(cm.exception.code, hr.E_UNTRACEABLE)

    def test_06_malformed_sha256_rejected(self):
        """A decision with no well-formed content hash cannot attest provenance.

        True content-tamper detection is the generator's byte-equal canary
        (rebuild changes sha256); validate checks the hash claim is well-formed.
        """
        m = load_manifest()
        m["entries"][0]["sha256"] = "not-a-sha256"
        with tempfile.TemporaryDirectory() as t:
            bad = write_manifest(Path(t), m)
            with self.assertRaises(hr.HarnessError) as cm:
                hr.validate_traceability(hr.seed_rules(), manifest=bad, strict=True)
            self.assertEqual(cm.exception.code, hr.E_UNTRACEABLE)

    def test_07_non_resolved_status_rejected(self):
        m = load_manifest()
        m["entries"][0]["status"] = "draft"
        with tempfile.TemporaryDirectory() as t:
            bad = write_manifest(Path(t), m)
            with self.assertRaises(hr.HarnessError) as cm:
                hr.validate_traceability(hr.seed_rules(), manifest=bad, strict=True)
            self.assertEqual(cm.exception.code, hr.E_UNTRACEABLE)

    def test_08_seed_rules_are_reference_style(self):
        for r in hr.seed_rules():
            self.assertIn("id", r)
            self.assertIn("rule", r)
            self.assertIn("source", r)
            self.assertIn("file", r["source"])
            self.assertIn("decision", r["source"])
            self.assertTrue(r["id"].startswith("H-"))

    def test_09_each_rule_maps_to_distinct_decision(self):
        rules = hr.seed_rules()
        keys = [(r["source"]["file"], r["source"]["decision"]) for r in rules]
        self.assertEqual(len(keys), len(set(keys)), "duplicate baseline decision anchored")

    def test_10_rules_compatible_with_provider_input(self):
        import provider as prov
        rules = hr.seed_rules()
        inp = prov.ProviderInput(raw_entries=[], experiment={}, harness_rules=rules)
        self.assertEqual(inp.harness_rules[0]["id"], rules[0]["id"])


if __name__ == "__main__":
    unittest.main()
