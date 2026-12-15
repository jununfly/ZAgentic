#!/usr/bin/env python3
"""Slice 6 canaries — okr calibrate CLI（record / report / export / rollup / ready）。

Run: python3 -m unittest discover -s tests -t .
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
PY = sys.executable
CLI = SCRIPTS / "cli_calibration.py"


def run(*args, expect=0):
    p = subprocess.run([PY, str(CLI), *args], capture_output=True, text=True)
    assert p.returncode == expect, f"args={args} rc={p.returncode} stderr={p.stderr}"
    return p


class CliCalibration(unittest.TestCase):
    def test_record_then_report(self):
        with tempfile.TemporaryDirectory() as d:
            log = os.path.join(d, "run.events.jsonl")
            run("record", log, "--type", "prediction", "--topic", "demo",
                "--verdict", "kept", "--now", "2026-12-15T00:00:00Z")
            run("record", log, "--type", "verdict", "--topic", "demo",
                "--verdict", "kept", "--now", "2026-12-15T00:01:00Z")
            run("record", log, "--type", "verdict", "--topic", "demo",
                "--verdict", "split", "--now", "2026-12-15T00:02:00Z")
            p = run("report", log)
            rep = json.loads(p.stdout)
            self.assertEqual(rep["metrics"]["accuracy"]["value"], 50.0)
            self.assertFalse(rep["metrics"]["accuracy"]["calibrated"])

    def test_export_is_anonymous_and_writes_only_to_out(self):
        with tempfile.TemporaryDirectory() as d:
            log = os.path.join(d, "run.events.jsonl")
            run("record", log, "--type", "verdict", "--topic", "secret", "--verdict", "kept")
            out = os.path.join(d, "export.json")
            run("report", log, "--export-out", out)
            ex = json.loads(Path(out).read_text(encoding="utf-8"))
            self.assertNotIn("secret", json.dumps(ex, ensure_ascii=False))
            self.assertIn("fingerprint", ex)

    def test_rollup_dedup_and_readiness(self):
        with tempfile.TemporaryDirectory() as d:
            e = {"schema_version": "1", "tool": "zj-strategic-discuss",
                 "fingerprint": "fp-" + "c" * 40,
                 "metrics": {"accuracy": {"value": 80.0, "unit": "%", "calibrated": False,
                                          "denominator": {"annotated": 4, "kept": 3}}},
                 "events": {"total": 4, "by_type": {"verdict": 4}}, "graph": {}}
            a = os.path.join(d, "a.json")
            Path(a).write_text(json.dumps(e), encoding="utf-8")
            p = run("rollup", a, a)
            roll = json.loads(p.stdout)
            self.assertEqual(roll["input"]["received"], 2)
            self.assertEqual(roll["input"]["distinct_fingerprints"], 1)

    def test_unknown_event_type_exit2(self):
        with tempfile.TemporaryDirectory() as d:
            p = run("record", os.path.join(d, "x.jsonl"), "--type", "bogus", expect=2)
            self.assertIn("E_SD_CAL_LOG", p.stderr)

    def test_report_no_events_yields_null_not_zero(self):
        with tempfile.TemporaryDirectory() as d:
            p = run("report", os.path.join(d, "none.jsonl"))
            rep = json.loads(p.stdout)
            self.assertIsNone(rep["metrics"]["accuracy"]["value"])


if __name__ == "__main__":
    unittest.main()
