#!/usr/bin/env python3
"""S4 contract tests: 固定 raw 的 AB test 评估（节点级召准 + 事实级抽检）。

Authority: b-deterministic-bundle Plan §S4 / V2 / V4 / V5.
Hard invariants:
  - The evaluator COMPUTES recall/precision and reports them; it NEVER judges
    pass/fail and NEVER writes a threshold (V4 is a Human judgment point).
  - Determinism: same (decisions, baseline, raw) -> byte-identical report (S4 test).
  - AB: two provider envelopes can both be evaluated against the same baseline.
  - No ground truth is fabricated: baseline is an explicit Human-supplied input.
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import evaluate as ev  # noqa: E402


def envelope(decisions: list[dict], condition: str = "deterministic-replay") -> dict:
    return {
        "schema_version": "decisions/v1",
        "experiment": {"target": "test-bundle", "condition": condition},
        "harness_refs": ["H1"],
        "decisions": decisions,
    }


def baseline(labels: dict) -> dict:
    return {"schema_version": "baseline-decisions/v1", "decisions": labels}


KEEP = lambda i, v="keep": {"id": i, "verdict": v, "basis": "b", "harness_ref": None}  # noqa: E731


class EvaluateContract(unittest.TestCase):
    def test_01_node_recall_computed_not_judged(self):
        """Node-level recall against baseline; report has NO verdict/pass field."""
        env = envelope([KEEP("n1", "keep"), KEEP("n2", "review"), KEEP("n3", "keep")])
        base = baseline({"n1": {"verdict": "keep"}, "n2": {"verdict": "keep"},
                         "n3": {"verdict": "review"}})
        rep = ev.evaluate(env, base)
        m = rep["node_level"]
        # baseline keep = {n1,n2}; provider keep = {n1,n3}; true positive = {n1}
        self.assertEqual(m["true_positive"], 1)
        self.assertEqual(m["baseline_positive"], 2)
        self.assertEqual(m["recall_pct"], 50.0)
        self.assertNotIn("pass", repr(rep).lower().replace("passed", "x"))  # no pass/fail field
        self.assertIsNone(rep["threshold"])
        self.assertFalse(rep["calibrated"])

    def test_02_determinism_byte_equal(self):
        env = envelope([KEEP("n1"), KEEP("n2", "review")])
        base = baseline({"n1": {"verdict": "keep"}, "n2": {"verdict": "review"}})
        r1 = ev.evaluate(env, base)
        r2 = ev.evaluate(env, base)
        self.assertEqual(json.dumps(r1, sort_keys=True), json.dumps(r2, sort_keys=True))

    def test_03_ab_two_providers_same_baseline(self):
        """AB: provider A and B evaluated independently, results side by side."""
        a = envelope([KEEP("n1", "keep"), KEEP("n2", "review")])
        b = envelope([KEEP("n1", "review"), KEEP("n2", "review")])
        base = baseline({"n1": {"verdict": "keep"}, "n2": {"verdict": "review"}})
        rep = ev.evaluate_ab({"A": a, "B": b}, base)
        self.assertEqual(set(rep["providers"]), {"A", "B"})
        self.assertNotEqual(
            rep["providers"]["A"]["node_level"]["recall_pct"],
            rep["providers"]["B"]["node_level"]["recall_pct"],
        )

    def test_04_fact_sampling(self):
        """Fact-level sampling: only sampled ids counted, coverage + agreement reported."""
        env = envelope([KEEP("n1", "keep"), KEEP("n2", "keep"), KEEP("n3", "review")])
        base = baseline({"n1": {"verdict": "keep"}, "n2": {"verdict": "review"},
                         "n3": {"verdict": "review"}})
        rep = ev.evaluate(env, base, sample_ids=["n1", "n2"])
        f = rep["fact_level"]
        self.assertEqual(f["sampled"], 2)
        self.assertEqual(f["agreed"], 1)  # n1 agrees, n2 disagrees

    def test_05_missing_datum_is_null_not_zero(self):
        """No baseline positives -> recall null, never 0 (missing != score)."""
        env = envelope([KEEP("n1", "keep")])
        base = baseline({"n1": {"verdict": "review"}})
        rep = ev.evaluate(env, base)
        self.assertIsNone(rep["node_level"]["recall_pct"])

    def test_06_no_baseline_fabrication(self):
        """Baseline is required input; missing/invalid -> loud error, never invented."""
        with self.assertRaises(ev.EvaluateError) as cm:
            ev.evaluate(envelope([]), {})
        self.assertEqual(cm.exception.code, ev.E_BASELINE)

    def test_07_bad_envelope_rejected(self):
        with self.assertRaises(ev.EvaluateError) as cm:
            ev.evaluate({"schema_version": "wrong"}, baseline({}))
        self.assertEqual(cm.exception.code, ev.E_ENVELOPE)

    def test_08_replay_is_deterministic_source(self):
        """V5: evaluator consumes the persisted envelope; no provider involved."""
        env = envelope([KEEP("n1", "keep")])
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "decisions.json"
            p.write_text(json.dumps(env), encoding="utf-8")
            loaded = ev.load_envelope(p)
            self.assertEqual(loaded, env)
            self.assertEqual(
                json.dumps(ev.evaluate(loaded, baseline({"n1": {"verdict": "keep"}})), sort_keys=True),
                json.dumps(ev.evaluate(env, baseline({"n1": {"verdict": "keep"}})), sort_keys=True),
            )

    def test_09_no_threshold_in_ab_report(self):
        a = envelope([KEEP("n1")]); b = envelope([KEEP("n1", "review")])
        base = baseline({"n1": {"verdict": "keep"}})
        rep = ev.evaluate_ab({"A": a, "B": b}, base)
        self.assertIsNone(rep["threshold"])
        self.assertFalse(rep["calibrated"])


if __name__ == "__main__":
    unittest.main()
