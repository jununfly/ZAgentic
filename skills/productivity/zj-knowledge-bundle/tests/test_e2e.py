#!/usr/bin/env python3
"""S5 contract tests: 端到端 Provider 生成 → e2e 重放 byte-equal.

Authority: b-deterministic-bundle Plan §S5 / V5.
Invariants:
  - generate() runs with zero Human input (no prompt/interactive param).
  - replay() NEVER calls a provider — it reads the persisted envelope only.
  - replay output is byte-identical to the generated artifact.
  - re-running generate on fixed raw yields byte-identical artifact (determinism).
"""
from __future__ import annotations

import inspect
import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import e2e as ez  # noqa: E402
from _fixture import new_fixture  # noqa: E402


class DeterministicProvider:
    def generate(self, inputs):
        return [{"id": e["id"], "verdict": "keep", "basis": "e2e", "harness_ref": None}
                for e in inputs.raw_entries]


class E2EContract(unittest.TestCase):
    def test_01_generate_then_replay_byte_equal(self):
        tmp, b = new_fixture()
        with tmp, tempfile.TemporaryDirectory(prefix="zj-kb-out-") as out:
            b.standard()
            gen, rep = Path(out) / "generated.json", Path(out) / "replayed.json"
            ez.generate(b.root, DeterministicProvider(), [], out=gen)
            ez.replay(b.root, gen, out=rep)
            self.assertEqual(gen.read_bytes(), rep.read_bytes(), "replay must be byte-equal")

    def test_02_replay_never_calls_provider(self):
        sig = inspect.signature(ez.replay)
        self.assertNotIn("provider", sig.parameters, "replay has no provider param (V5 structural guarantee)")
        tmp, b = new_fixture()
        with tmp, tempfile.TemporaryDirectory(prefix="zj-kb-out-") as out:
            b.standard()
            gen, rep = Path(out) / "g.json", Path(out) / "r.json"
            ez.generate(b.root, DeterministicProvider(), [], out=gen)
            ez.replay(b.root, gen, out=rep)
            self.assertEqual(gen.read_bytes(), rep.read_bytes())

    def test_03_generate_deterministic_on_fixed_raw(self):
        tmp, b = new_fixture()
        with tmp, tempfile.TemporaryDirectory(prefix="zj-kb-out-") as out:
            b.standard()
            g1, g2 = Path(out) / "g1.json", Path(out) / "g2.json"
            ez.generate(b.root, DeterministicProvider(), [], out=g1)
            ez.generate(b.root, DeterministicProvider(), [], out=g2)
            self.assertEqual(g1.read_bytes(), g2.read_bytes())

    def test_04_human_zero_intervention(self):
        """generate takes no human-input/prompt param; only bundle+provider+rules+out."""
        params = set(inspect.signature(ez.generate).parameters)
        for banned in ("prompt", "human", "input_fn", "interactive", "feedback"):
            self.assertNotIn(banned, params)

    def test_05_generated_artifact_is_valid_envelope(self):
        import provider as prov
        tmp, b = new_fixture()
        with tmp, tempfile.TemporaryDirectory(prefix="zj-kb-out-") as out:
            b.standard()
            gen = Path(out) / "g.json"
            ez.generate(b.root, DeterministicProvider(), [], out=gen)
            env = prov.load_decisions(gen)
            self.assertEqual(env["schema_version"], prov.DECISIONS_SCHEMA_VERSION)
            self.assertGreater(len(env["decisions"]), 0)

    def test_06_replay_of_tampered_envelope_loud(self):
        tmp, b = new_fixture()
        with tmp, tempfile.TemporaryDirectory(prefix="zj-kb-out-") as out:
            b.standard()
            bad = Path(out) / "bad.json"
            bad.write_text('{"schema_version": "wrong"}', encoding="utf-8")
            with self.assertRaises(ez.E2EError) as cm:
                ez.replay(b.root, bad, out=Path(out) / "r.json")
            self.assertEqual(cm.exception.code, ez.E_REPLAY_INPUT)

    def test_07_no_provider_artifact_leak_into_bundle(self):
        """Generation writes only to the explicit out path, not into the bundle tree."""
        tmp, b = new_fixture()
        with tmp, tempfile.TemporaryDirectory(prefix="zj-kb-out-") as out:
            b.standard()
            before = {str(p.relative_to(b.root)) for p in b.root.rglob("*") if p.is_file()}
            ez.generate(b.root, DeterministicProvider(), [], out=Path(out) / "g.json")
            after = {str(p.relative_to(b.root)) for p in b.root.rglob("*") if p.is_file()}
            self.assertEqual(after, before, "generation must not mutate the bundle tree")


if __name__ == "__main__":
    unittest.main()
