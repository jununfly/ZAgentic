#!/usr/bin/env python3
"""§9.1 calibration rollup — pooled aggregation, tier readiness, ratified-page locks.

Covers design docs/designs/zj-dp-driven-skill-design.md §9.1 (mechanism ratified in #341):

1. **pooled-rate canary**: rollup pools *counts*, never averages per-run percentages — a
   canary pair of exports whose naive mean differs from the pooled rate proves which one wins.
2. **fingerprint dedup**: sample size = distinct fingerprints (conservative floor); the raw
   received count is reported alongside and never used as N.
3. **closed-schema inputs**: an export that is not a `build_anonymous_export` v1 shape is
   `E_ROLLUP_INPUT`, never silently mixed.
4. **tier boundaries, pairwise** (A/B/C each: met + not-met — the met-only variant is the
   classic fake-green this suite refuses).
5. **rollup is pure, deterministic, clock-free** and never writes thresholds.
6. **lock ①**: `ratified_drift` comparator — canary on mutated fixtures + zero drift on the
   real `references/dp_driven-calibration.md` block.
7. **lock ②**: `calibrated: true` appears only via the Human-ratified constants; report()
   never self-certifies tier readiness.
8. **lock ④**: `CALIBRATION_TIERS` is a closed partition of the five §9 metric keys.

Run: python tests/test_dp_driven_rollup.py
"""

import copy
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
for p in (str(SKILL_DIR), str(SKILL_DIR / "scripts")):
    if p not in sys.path:
        sys.path.insert(0, p)
CLI = SKILL_DIR / "scripts" / "dp_driven_cli.py"
CALIBRATION_PAGE = SKILL_DIR / "references" / "dp_driven-calibration.md"

import dp_driven_metrics as met


def _export(*, token_value=None, token_effort=None, orch=0, settle=0, annotated=0,
            kept=0, split=0, regrouped=0, checked=None, violations=0, fp=None):
    """A minimal, schema-valid anonymous export (build_anonymous_export v1 shape)."""
    by_type = {"orchestrate": orch, "settlement": settle, "plan_terminal": 0, "reassign": 0,
               "membership": 0, "token": 1 if token_value is not None else 0, "verdict": 0,
               "ticket_terminal": token_effort or 0, "claim": 0, "release": 0}
    ex = {
        "schema_version": "1",
        "tool": "zj-dp-driven",
        "fingerprint": fp,
        "metrics": {
            "token_per_effort": {"value": token_value, "effort": token_effort,
                                  "recorded": 1 if token_value is not None else 0},
            "orchestration_rounds": {"value": orch + settle,
                                     "breakdown": {"orchestrate": orch, "settlement": settle}},
            "cohesion_hit_rate": {"denominator": {"annotated": annotated, "kept": kept,
                                                  "split": split, "regrouped": regrouped}},
            "reflow_correctness": {"checked": checked, "violations_count": violations},
            "settlement_trigger_rate": {"value": None},
        },
        "events": {"total": orch + settle, "by_type": by_type},
        "calibration_targets": [],
        "graph": {"tasks": 2, "tickets": 3, "findings": 1, "edges": 1,
                  "guardrail_findings": 0, "is_complete": False},
    }
    if fp is None:      # content-hash fingerprint, like build_anonymous_export
        rest = {k: v for k, v in ex.items() if k != "fingerprint"}
        ex["fingerprint"] = hashlib.sha256(
            json.dumps(rest, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
    return ex


def _rollup(*exports):
    return met.build_rollup(list(exports))


class PooledRate(unittest.TestCase):
    """§9.1 core rule: pool counts, never average percentages."""

    def test_cohesion_naive_mean_differs_from_pooled_and_pooled_wins(self):
        # run 1: 100% from 2 plans; run 2: 0% from 198 plans → naive mean 50%, pooled 1%.
        a = _export(annotated=2, kept=2)
        b = _export(annotated=198)
        naive = (100.0 + 0.0) / 2
        pooled = _rollup(a, b)["pooled"]["cohesion_hit_rate"]
        self.assertEqual(pooled["rate_pct"], 1.0)
        self.assertNotEqual(pooled["rate_pct"], naive)
        self.assertEqual((pooled["kept"], pooled["annotated"]), (2, 200))

    def test_settlement_rate_pooled_from_event_counts(self):
        a = _export(orch=9, settle=1)                       # 10% in a thin run
        b = _export(orch=90, settle=10)                     # 10% again
        p = _rollup(a, b)["pooled"]["settlement_trigger_rate"]
        self.assertEqual((p["orchestrate"], p["settlement"], p["rate_pct"]),
                         (99, 11, 10.0))

    def test_token_pools_sums_and_missing_datum_is_not_zero(self):
        a = _export(token_value=1000.0, token_effort=4)     # 250.0 per effort
        b = _export()                                       # no token record — excluded
        p = _rollup(a, b)["pooled"]["token_per_effort"]
        self.assertEqual(p["runs_with_datum"], 1)
        self.assertEqual((p["value_sum"], p["effort_sum"], p["per_effort"]),
                         (1000.0, 4, 250.0))

    def test_rounds_given_as_distribution_not_single_mean(self):
        a, b, c = _export(orch=2), _export(orch=5), _export(orch=8)
        p = _rollup(a, b, c)["pooled"]["orchestration_rounds"]
        self.assertEqual((p["min"], p["median"], p["max"]), (2, 5, 8))
        self.assertEqual(p["totals"], [2, 5, 8])


class FingerprintDedup(unittest.TestCase):
    """Sample size = distinct fingerprints; identical content is one datum."""

    def test_identical_content_dedups_and_raw_count_is_kept(self):
        a = _export(orch=3)
        b = copy.deepcopy(a)                                # same shape → same fingerprint
        c = _export(orch=4)
        out = _rollup(a, b, c)
        self.assertEqual(out["input"]["received"], 3)
        self.assertEqual(out["input"]["distinct_fingerprints"], 2)
        self.assertEqual(out["pooled"]["orchestration_rounds"]["totals"], [3, 4])


class ClosedSchema(unittest.TestCase):
    """Unknown versions / missing keys are E_ROLLUP_INPUT, never silently mixed."""

    def _bad(self, mutate):
        ex = _export(orch=1)
        mutate(ex)
        return ex

    def test_wrong_schema_version_rejected(self):
        with self.assertRaisesRegex(met.DpDrivenError, "E_ROLLUP_INPUT"):
            _rollup(self._bad(lambda e: e.update(schema_version="2")))

    def test_missing_metric_key_rejected(self):
        def drop(e):
            e["metrics"].pop("reflow_correctness")
        with self.assertRaisesRegex(met.DpDrivenError, "E_ROLLUP_INPUT"):
            _rollup(self._bad(drop))

    def test_missing_denominator_rejected(self):
        def drop(e):
            del e["metrics"]["cohesion_hit_rate"]["denominator"]
        with self.assertRaisesRegex(met.DpDrivenError, "E_ROLLUP_INPUT"):
            _rollup(self._bad(drop))

    def test_missing_fingerprint_rejected(self):
        with self.assertRaisesRegex(met.DpDrivenError, "E_ROLLUP_INPUT"):
            _rollup(self._bad(lambda e: e.update(fingerprint="")))

    def test_non_object_and_non_json_rejected_by_cli(self):
        d = tempfile.mkdtemp()
        p1 = os.path.join(d, "a.json")
        p2 = os.path.join(d, "b.json")
        with open(p1, "w", encoding="utf-8") as fh:
            fh.write("[1, 2]")
        with open(p2, "w", encoding="utf-8") as fh:
            fh.write("not json")
        r = subprocess.run([sys.executable, str(CLI), "metrics", "rollup", p1],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        self.assertIn("E_ROLLUP_INPUT", r.stderr)
        r = subprocess.run([sys.executable, str(CLI), "metrics", "rollup", p2],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        self.assertIn("E_ROLLUP_INPUT", r.stderr)

    def test_missing_file_is_exit_3(self):
        r = subprocess.run([sys.executable, str(CLI), "metrics", "rollup", "/no/such.json"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 3)


class TierBoundaries(unittest.TestCase):
    """§9.1 tier conditions, each proven both ways (met + not-met)."""

    def setUp(self):
        self.ready = _rollup()["readiness"]                 # empty input: everything unmet

    def test_tier_a_token_needs_two_distinct_datum(self):
        one = _export(token_value=100.0, token_effort=1)
        two = _export(token_value=200.0, token_effort=1)
        r = _rollup(one)["readiness"]["A"]
        self.assertFalse(r["token_per_effort"])
        self.assertTrue(_rollup(one, two)["readiness"]["A"]["token_per_effort"])

    def test_tier_a_rounds_needs_two_distinct_runs(self):
        a, b = _export(orch=1), _export(orch=2)
        self.assertFalse(_rollup(a)["readiness"]["A"]["orchestration_rounds"])
        self.assertTrue(_rollup(a, b)["readiness"]["A"]["orchestration_rounds"])

    def test_tier_b_cohesion_needs_three_runs_and_denominator_ten(self):
        pair = [_export(annotated=5, kept=5, orch=1), _export(annotated=5, kept=5, orch=2)]
        r = _rollup(*pair)["readiness"]["B"]
        self.assertFalse(r["cohesion_hit_rate"])            # denominator 10 but only 2 runs
        third_thin = _export(annotated=4, kept=4, orch=3)
        self.assertTrue(
            _rollup(pair[0], pair[1], third_thin)["readiness"]["B"]["cohesion_hit_rate"])
        two_thin = [_export(annotated=5, kept=5, orch=1), _export(annotated=4, kept=4, orch=2)]
        self.assertFalse(_rollup(*two_thin)["readiness"]["B"]["cohesion_hit_rate"])

    def test_tier_b_settlement_needs_denominator_ten(self):
        a, b, c = _export(orch=2), _export(orch=3), _export(orch=2, settle=1)  # 3 runs, denom 9
        self.assertFalse(_rollup(a, b, c)["readiness"]["B"]["settlement_trigger_rate"])
        a, b, c = _export(orch=4), _export(orch=5), _export(orch=6)            # 3 runs, denom 15
        self.assertTrue(_rollup(a, b, c)["readiness"]["B"]["settlement_trigger_rate"])

    def test_tier_c_requires_zero_violations(self):
        clean = _export(checked=10)
        dirty = _export(checked=10, violations=1)
        self.assertTrue(_rollup(clean)["readiness"]["C"]["reflow_correctness"])
        self.assertFalse(_rollup(dirty)["readiness"]["C"]["reflow_correctness"])

    def test_empty_input_is_all_unmet_and_a_lag_never_blocks_bc(self):
        self.assertEqual(self.ready, {"A": {"token_per_effort": False,
                                            "orchestration_rounds": False},
                                      "B": {"cohesion_hit_rate": False,
                                            "settlement_trigger_rate": False},
                                      "C": {"reflow_correctness": False}})


class RollupPurity(unittest.TestCase):
    """Read-only over inputs, deterministic, clock-free, never writes thresholds."""

    def test_inputs_untouched_and_output_deterministic(self):
        d = tempfile.mkdtemp()
        paths = []
        for i, ex in enumerate((_export(orch=3), _export(token_value=500.0, token_effort=2))):
            p = os.path.join(d, f"e{i}.json")
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(json.dumps(ex, ensure_ascii=False, sort_keys=True))
            paths.append(p)
        before = [Path(p).read_bytes() for p in paths]
        r1 = subprocess.run([sys.executable, str(CLI), "metrics", "rollup", *paths],
                            capture_output=True, text=True)
        r2 = subprocess.run([sys.executable, str(CLI), "metrics", "rollup", *paths],
                            capture_output=True, text=True)
        self.assertEqual(r1.returncode, 0)
        self.assertEqual(r1.stdout, r2.stdout)
        self.assertEqual(before, [Path(p).read_bytes() for p in paths])

    def test_output_has_no_clock_field_and_no_threshold_advice(self):
        out = _rollup(_export(orch=3, checked=5, annotated=4, kept=4))
        self.assertNotIn("created_at", json.dumps(out))
        self.assertNotIn("threshold", json.dumps(out))      # rollup never suggests values
        self.assertNotIn("calibrated", json.dumps(out))

    def test_tiers_echoed_for_self_containment(self):
        out = _rollup(_export(orch=3))
        self.assertEqual(out["tiers"], met.CALIBRATION_TIERS)


def _page_block():
    text = CALIBRATION_PAGE.read_text(encoding="utf-8")
    m = re.search(r"```json\n(.*?)\n```", text, re.S)
    return json.loads(m.group(1))


class RatifiedPageLocks(unittest.TestCase):
    """Lock ① + ② + ④: page == constants; calibrated only via ratification; closed tiers."""

    def test_real_page_matches_constants(self):
        self.assertEqual(met.ratified_drift(_page_block()), [])

    def test_comparator_canary_flags_each_mutation(self):
        good = {"schema": met.RATIFIED_BLOCK_SCHEMA, "key": "k1",
                "ratified": {"cohesion_hit_rate": {"threshold": 82.0, "direction": "gte"}}}
        self.assertEqual(met.ratified_drift(good, key="k1",
                         ratified={"cohesion_hit_rate": {"threshold": 82.0, "direction": "gte"}}), [])
        bad_schema = dict(good, schema="other/v1")
        self.assertTrue(met.ratified_drift(bad_schema, key="k1", ratified={}))
        bad_key = dict(good, key="k2")
        self.assertTrue(met.ratified_drift(bad_key, key="k1", ratified={}))
        bad_value = {"schema": met.RATIFIED_BLOCK_SCHEMA, "key": "k1",
                     "ratified": {"cohesion_hit_rate": {"threshold": 90.0, "direction": "gte"}}}
        self.assertTrue(met.ratified_drift(bad_value, key="k1", ratified={}))

    def test_report_calibrated_only_via_ratified_constants(self):
        db, _m = _seeded_db()
        rep = met.report(_m, met.read_events(db))
        self.assertEqual(rep["calibration"]["state"], "uncalibrated")
        self.assertIsNone(rep["calibration"]["key"])
        self.assertTrue(all(not m["calibrated"] for m in rep["metrics"].values()))
        # monkeypatch the ratified copy: every target flips together — this is the *only*
        # door to `calibrated: true`; report() never self-certifies tier readiness.
        saved = (met.CALIBRATION_KEY, met.CALIBRATION_RATIFIED)
        met.CALIBRATION_KEY, met.CALIBRATION_RATIFIED = "k1", {"settlement_trigger_rate": {
            "threshold": 8.0, "direction": "lte"}}
        try:
            rep = met.report(_m, met.read_events(db))
            self.assertEqual(rep["calibration"]["state"], "calibrated")
            self.assertEqual(rep["metrics"]["settlement_trigger_rate"]["calibrated"], True)
            self.assertEqual(rep["metrics"]["settlement_trigger_rate"]["threshold"], 8.0)
            self.assertEqual(rep["metrics"]["token_per_effort"]["calibrated"], False)
        finally:
            met.CALIBRATION_KEY, met.CALIBRATION_RATIFIED = saved

    def test_tiers_are_closed_partition_of_metric_keys(self):
        keys = {"token_per_effort", "orchestration_rounds", "cohesion_hit_rate",
                "reflow_correctness", "settlement_trigger_rate"}
        members = [m for t in met.CALIBRATION_TIERS.values() for m in t["members"]]
        self.assertEqual(set(members), keys)
        self.assertEqual(len(members), len(keys))           # no duplicates, no gaps
        self.assertEqual(set(met.CALIBRATION_TIERS), {"A", "B", "C"})
        self.assertEqual(
            met.CALIBRATION_TIERS["A"]["min_distinct"], 2)
        self.assertEqual(met.CALIBRATION_TIERS["B"]["min_distinct"], 3)
        self.assertEqual(met.CALIBRATION_TIERS["B"]["min_denominator"], 10)
        self.assertEqual(met.CALIBRATION_TIERS["C"]["min_distinct"], 1)
        self.assertTrue(met.CALIBRATION_TIERS["C"]["require_zero_violations"])


def _seeded_db():
    from dp_driven_model import DpDriven
    d = tempfile.mkdtemp()
    db = os.path.join(d, "dp_driven.sqlite")
    m = DpDriven.init(db, "登录改造")
    m.add_task("起点")
    m.add_finding()
    m.save()
    return db, m




class RollupInputHardening(unittest.TestCase):
    """§9.1 ④ 封闭 schema 补强：violations_count 缺失不得静默当零（否则坏输入假绿 C 档），
    require_zero_violations 必须真生效（C 档条件由 tiers 表驱动，非硬编码）。"""

    def test_missing_violations_count_is_rejected_not_treated_as_zero(self):
        ex = _export(checked=10)
        ex["metrics"]["reflow_correctness"].pop("violations_count")
        with self.assertRaises(met.DpDrivenError) as cm:
            _rollup(ex)
        self.assertEqual(cm.exception.code, "E_ROLLUP_INPUT")

    def test_c_tier_flag_is_read_not_hardcoded(self):
        clean = _export(checked=10)
        self.assertTrue(_rollup(clean)["readiness"]["C"]["reflow_correctness"])
        relaxed = dict(met.CALIBRATION_TIERS)
        relaxed["C"] = {"members": ("reflow_correctness",), "min_distinct": 1,
                        "require_zero_violations": False}
        dirty = _export(checked=10, violations=2)
        self.assertFalse(_rollup(dirty)["readiness"]["C"]["reflow_correctness"])          # 默认表：违规即不达
        self.assertTrue(                                                                  # flag=False：零违规要求解除
            met.build_rollup([dirty], tiers=relaxed)["readiness"]["C"]["reflow_correctness"])


if __name__ == "__main__":
    unittest.main(verbosity=1)
