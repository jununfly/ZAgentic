#!/usr/bin/env python3
"""Slice 6 canaries — clean-room 算胜校准回路（ADR 0017 / F-5）。

借鉴 zj-dp-driven §9.1 的**机制形状**，运行时零耦合：本测试禁止 calibration.py
import 任何 dp_driven_* 模块，禁止共用 schema 串，禁止出现"机器自写阈值"。

Run: python3 -m unittest discover -s tests -t .
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import calibration as cal  # noqa: E402

CFG = cal.load_config()


def fresh_export(**overrides):
    """A minimal well-formed anonymous export for one metric `accuracy`."""
    base = {
        "schema_version": cal.EXPORT_SCHEMA,
        "tool": cal.TOOL_NAME,
        "fingerprint": "fp-" + "a" * 40,
        "metrics": {
            "accuracy": {
                "value": 80.0, "unit": "%", "calibrated": False,
                "denominator": {"annotated": 4, "kept": 3, "by_verdict": {"kept": 3, "split": 1}},
            },
        },
        "events": {"total": 4, "by_type": {"prediction": 4}},
        "graph": {"agendas": 6, "decisions": 10},
        "calibration_targets": [{"key": "accuracy", "observed": 80.0, "threshold": None}],
    }
    base.update(overrides)
    return base


class CleanRoom(unittest.TestCase):
    def test_no_dpdriven_import(self):
        src = (SCRIPTS / "calibration.py").read_text(encoding="utf-8")
        for banned in ("dp_driven_metrics", "dp_driven_model", "from zj_dp", "import zj_dp"):
            self.assertNotIn(banned, src, f"clean-room 违例：{banned}")

    def test_proprietary_schema_strings(self):
        self.assertTrue(cal.EXPORT_SCHEMA)
        self.assertNotIn("dp-driven", cal.ROLLUP_SCHEMA)
        self.assertNotIn("dp-driven", cal.RATIFIED_SCHEMA)
        self.assertEqual(cal.TOOL_NAME, "zj-strategic-discuss")

    def test_error_type_is_own(self):
        err = cal.CalibrationError("E_TEST", "x")
        self.assertEqual(err.code, "E_TEST")
        self.assertNotIn("DpDriven", type(err).__name__)


class SidecarLog(unittest.TestCase):
    def test_append_read_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "run.events.jsonl")
            cal.append_event(p, "prediction", topic="demo", value=1.0,
                             payload={"gate": "pass"}, now="2026-12-15T00:00:00Z")
            cal.append_event(p, "outcome", topic="demo", value=0.0,
                             payload={"actual": "fail"}, now="2026-12-15T01:00:00Z")
            ev = cal.read_events(p)
            self.assertEqual([e["type"] for e in ev], ["prediction", "outcome"])
            self.assertEqual(ev[0]["payload"]["gate"], "pass")

    def test_unknown_event_type_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(cal.CalibrationError) as cm:
                cal.append_event(os.path.join(d, "x.jsonl"), "bogus")
            self.assertEqual(cm.exception.code, cal.E_LOG)

    def test_missing_log_is_empty_not_error(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(cal.read_events(os.path.join(d, "none.jsonl")), [])

    def test_malformed_line_loud(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "bad.jsonl")
            Path(p).write_text("{not json}\n", encoding="utf-8")
            with self.assertRaises(cal.CalibrationError) as cm:
                cal.read_events(p)
            self.assertEqual(cm.exception.code, cal.E_LOG)

    def test_machine_never_writes_threshold(self):
        # append_event has no threshold parameter at all — the mechanism cannot
        # ratify a value even if a caller tries to smuggle one in via payload.
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.jsonl")
            cal.append_event(p, "prediction", payload={"threshold": 999}, now="t")
            self.assertIn("threshold", cal.read_events(p)[0]["payload"])  # payload is inert data
            # but report/rollup never promote the smuggled 999 to a Target.
            # Seed 初估值（80%）允许存在，但必须校准态为 false、且绝不取 payload 值。
            rep = cal.report_from_events(cal.read_events(p), CFG)
            self.assertNotEqual(rep["metrics"]["accuracy"]["threshold"], 999)
            self.assertFalse(rep["metrics"]["accuracy"]["calibrated"])
            self.assertEqual(rep["metrics"]["accuracy"]["threshold"],
                             CFG["metrics"]["accuracy"]["seed_threshold"])


class AnonymousExport(unittest.TestCase):
    def test_strips_identity_and_fingerprint_is_deterministic(self):
        rep = {
            "metrics": {"accuracy": {"value": 80.0, "unit": "%", "calibrated": False,
                                     "denominator": {"annotated": 4, "kept": 3},
                                     "optimizer_plans": [1, 2, 3]}},
            "events": {"total": 4, "by_type": {"prediction": 4}},
            "graph": {"topic": "secret-project", "agendas": 6},
        }
        ex = cal.build_anonymous_export(rep)
        self.assertNotIn("topic", json.dumps(ex["graph"], ensure_ascii=False))
        self.assertNotIn("secret-project", json.dumps(ex, ensure_ascii=False))
        self.assertIsInstance(ex["fingerprint"], str)
        self.assertEqual(ex["fingerprint"], cal.build_anonymous_export(rep)["fingerprint"])
        self.assertNotIn("fingerprint", ex["fingerprint"])  # fingerprint is a hash, not embedded text

    def test_export_schema_closed(self):
        ex = fresh_export()
        ex["schema_version"] = "999"
        with self.assertRaises(cal.CalibrationError) as cm:
            cal.build_rollup([ex], CFG)
        self.assertEqual(cm.exception.code, cal.E_ROLLUP_INPUT)


class Rollup(unittest.TestCase):
    def test_dedup_by_fingerprint_and_distinct_is_sample_size(self):
        ex = fresh_export()
        roll = cal.build_rollup([ex, copy.deepcopy(ex)], CFG)
        self.assertEqual(roll["input"]["received"], 2)
        self.assertEqual(roll["input"]["distinct_fingerprints"], 1)

    def test_pooled_counts_never_average_percentages(self):
        a = fresh_export(fingerprint="fp-a", metrics={"accuracy": {
            "value": 100.0, "unit": "%", "calibrated": False,
            "denominator": {"annotated": 1, "kept": 1}}})
        b = fresh_export(fingerprint="fp-b", metrics={"accuracy": {
            "value": 50.0, "unit": "%", "calibrated": False,
            "denominator": {"annotated": 9, "kept": 3}}})
        roll = cal.build_rollup([a, b], CFG)
        # pooled 4/10 = 40%, NOT the mean of 100% and 50% (= 75%)
        self.assertEqual(roll["pooled"]["accuracy"]["rate_pct"], 40.0)

    def test_missing_datum_is_not_zero(self):
        ex = fresh_export(metrics={"accuracy": {
            "value": None, "unit": "%", "calibrated": False,
            "denominator": {"annotated": 0, "kept": 0}}})
        roll = cal.build_rollup([ex], CFG)
        self.assertIsNone(roll["pooled"]["accuracy"]["rate_pct"])

    def test_readiness_tier_b_needs_distinct_and_denominator(self):
        # 2 distinct (<3) with denominator 12 → B still not ready
        exs = [fresh_export(fingerprint="fp-a"), fresh_export(fingerprint="fp-b")]
        roll = cal.build_rollup(exs, CFG)
        self.assertFalse(roll["readiness"]["B"]["accuracy"])
        # 3 distinct but denominator 6 (<10) → still not ready
        exs = [fresh_export(fingerprint=f"fp-{i}", metrics={"accuracy": {
            "value": 80.0, "unit": "%", "calibrated": False,
            "denominator": {"annotated": 2, "kept": 2}}}) for i in range(3)]
        roll = cal.build_rollup(exs, CFG)
        self.assertFalse(roll["readiness"]["B"]["accuracy"])
        # 3 distinct, denominator 12 → ready
        exs = [fresh_export(fingerprint=f"fp-{i}", metrics={"accuracy": {
            "value": 80.0, "unit": "%", "calibrated": False,
            "denominator": {"annotated": 4, "kept": 3}}}) for i in range(3)]
        roll = cal.build_rollup(exs, CFG)
        self.assertTrue(roll["readiness"]["B"]["accuracy"])

    def test_rollup_never_writes_threshold(self):
        roll = cal.build_rollup([fresh_export()], CFG)
        self.assertNotIn("threshold", json.dumps(roll, ensure_ascii=False))
        self.assertNotIn("direction", json.dumps(roll, ensure_ascii=False))

    def test_bad_input_loud(self):
        with self.assertRaises(cal.CalibrationError) as cm:
            cal.build_rollup(["not a dict"], CFG)
        self.assertEqual(cm.exception.code, cal.E_ROLLUP_INPUT)


class RatificationGate(unittest.TestCase):
    def test_uncalibrated_until_ratified(self):
        rep = cal.report_from_events([], CFG)
        self.assertFalse(rep["metrics"]["accuracy"]["calibrated"])
        rep2 = cal.report_from_events([], CFG, key="sdc-v1",
                                      ratified={"accuracy": {"threshold": 90.0, "direction": "gte"}})
        self.assertTrue(rep2["metrics"]["accuracy"]["calibrated"])
        self.assertEqual(rep2["metrics"]["accuracy"]["threshold"], 90.0)

    def test_ratified_drift_detects_mismatch(self):
        page = {"schema": cal.RATIFIED_SCHEMA, "key": None, "ratified": {}}
        self.assertEqual(cal.ratified_drift(page), [])
        page["key"] = "sdc-v1"
        self.assertTrue(cal.ratified_drift(page))  # key mismatch vs code constant

    def test_events_inert_to_config(self):
        before = json.dumps(CFG, sort_keys=True)
        with tempfile.TemporaryDirectory() as d:
            cal.append_event(os.path.join(d, "x.jsonl"), "prediction", now="t")
        self.assertEqual(json.dumps(CFG, sort_keys=True), before)


class TwoLayerStorage(unittest.TestCase):
    def test_raw_export_path_is_gitignored_process_zone(self):
        p = cal.raw_export_path("demo-topic", root="/proj")
        self.assertTrue(p.startswith("/proj/"))
        self.assertIn("tmp/skills-outputs/zj-strategic-discuss/calibration", p)
        self.assertIn("demo-topic", p)

    def test_ratified_page_ships_with_skill(self):
        page = SCRIPTS.parent / "references" / "suan-sheng-calibration.md"
        self.assertTrue(page.exists(), "ratified 参考页必须随 skill 发布（git-tracked）")
        text = page.read_text(encoding="utf-8")
        self.assertIn(cal.RATIFIED_SCHEMA, text)


if __name__ == "__main__":
    unittest.main()
