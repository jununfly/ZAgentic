#!/usr/bin/env python3
"""S2 contract tests: Provider 可替换适配层（raw + 条件声明 + Harness 规则 → decisions）。

Authority: b-deterministic-bundle Plan §S2 / V2 / V5.
Core invariant: the DECISIONS SCHEMA is framework-owned and fixed; a provider only
fills values. Therefore swapping two providers on identical inputs yields
byte-identical schema (V2) — never a provider-defined shape.
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import provider as prov  # noqa: E402
from _fixture import new_fixture  # noqa: E402


class MockProviderA:
    """Deterministic provider: verdict from whether id contains 'foo'."""

    def generate(self, inputs: prov.ProviderInput) -> list[dict]:
        out = []
        for e in inputs.raw_entries:
            out.append({
                "id": e["id"],
                "verdict": "keep" if "foo" in e["id"] else "review",
                "basis": f"rule-hit:{len(inputs.harness_rules)}",
                "harness_ref": inputs.harness_rules[0]["id"] if inputs.harness_rules else None,
            })
        return out


class MockProviderB:
    """A different provider implementation; same schema, different verdicts."""

    def generate(self, inputs: prov.ProviderInput) -> list[dict]:
        return [{
            "id": e["id"],
            "verdict": "keep",
            "basis": "provider-b",
            "harness_ref": inputs.harness_rules[0]["id"] if inputs.harness_rules else None,
        } for e in inputs.raw_entries]


class BadSchemaProvider:
    """Returns an extra field — must be rejected by the framework schema gate."""

    def generate(self, inputs):
        return [{"id": "x", "verdict": "keep", "basis": "b", "harness_ref": None, "rogue": 1}]


class ProviderContract(unittest.TestCase):
    def test_01_schema_is_framework_owned(self):
        self.assertEqual(
            tuple(prov.DECISION_FIELDS),
            ("id", "verdict", "basis", "harness_ref"),
        )
        self.assertTrue(prov.DECISIONS_SCHEMA_VERSION)

    def test_02_two_providers_same_input_schema_identical(self):
        """V2: swapping providers keeps decisions schema byte-identical."""
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            inp = prov.load_provider_input(b.root, harness_rules=[{"id": "H1", "rule": "keep-foo"}])
            a = prov.generate(inp, MockProviderA())
            c = prov.generate(inp, MockProviderB())
            # Same number of decisions, each record has identical key order + value types.
            self.assertEqual(len(a), len(c))
            for da, dc in zip(a, c):
                self.assertEqual(tuple(da.keys()), tuple(dc.keys()))
                self.assertEqual(tuple(da.keys()), prov.DECISION_FIELDS)
                for k in prov.DECISION_FIELDS:
                    self.assertIs(type(da[k]), type(dc[k]), f"type drift at {k}")

    def test_03_input_carries_raw_and_experiment(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            inp = prov.load_provider_input(b.root, harness_rules=[{"id": "H1", "rule": "keep-foo"}])
            self.assertIn("topic-a/entities/foo", [e["id"] for e in inp.raw_entries])
            self.assertEqual(inp.experiment["target"], "test-bundle")
            self.assertEqual(inp.harness_rules[0]["id"], "H1")

    def test_04_bad_schema_rejected(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            inp = prov.load_provider_input(b.root, harness_rules=[])
            with self.assertRaises(prov.ProviderError) as cm:
                prov.generate(inp, BadSchemaProvider())
            self.assertEqual(cm.exception.code, prov.E_PROVIDER_SCHEMA)

    def test_05_no_harness_rules_is_allowed_empty(self):
        """S2 does not implement rules (S3); empty rules is a legal input."""
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            inp = prov.load_provider_input(b.root, harness_rules=[])
            out = prov.generate(inp, MockProviderA())
            self.assertTrue(all(d["harness_ref"] is None for d in out))

    def test_06_missing_experiment_is_loud(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            (b.root / "experiment.yaml").unlink()
            with self.assertRaises(prov.ProviderError) as cm:
                prov.load_provider_input(b.root, harness_rules=[])
            self.assertEqual(cm.exception.code, prov.E_PROVIDER_INPUT)

    def test_07_generate_writes_versioned_decisions(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            inp = prov.load_provider_input(b.root, harness_rules=[{"id": "H1", "rule": "x"}])
            out = prov.render(inp, MockProviderA())  # returns the persistable envelope
            self.assertEqual(out["schema_version"], prov.DECISIONS_SCHEMA_VERSION)
            self.assertEqual(out["experiment"], inp.experiment)
            self.assertIn("decisions", out)
            # deterministic: same input -> byte-equal envelope
            out2 = prov.render(inp, MockProviderA())
            self.assertEqual(json.dumps(out, sort_keys=True), json.dumps(out2, sort_keys=True))

    def test_08_replay_never_calls_provider(self):
        """V5 boundary: replay reads persisted decisions only, never invokes provider."""
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            inp = prov.load_provider_input(b.root, harness_rules=[])
            envelope = prov.render(inp, MockProviderA())
            p = b.root / "decisions.json"
            p.write_text(json.dumps(envelope, sort_keys=True), encoding="utf-8")
            replayed = prov.load_decisions(p)
            self.assertEqual(replayed, envelope)  # no provider involved

    def test_09_provider_failure_is_loud(self):
        class ExplodingProvider:
            def generate(self, inputs):
                raise RuntimeError("boom")
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            inp = prov.load_provider_input(b.root, harness_rules=[])
            with self.assertRaises(prov.ProviderError) as cm:
                prov.generate(inp, ExplodingProvider())
            self.assertEqual(cm.exception.code, prov.E_PROVIDER_RUNTIME)


if __name__ == "__main__":
    unittest.main()
