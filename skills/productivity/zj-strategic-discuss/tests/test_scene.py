#!/usr/bin/env python3
"""Slice 5 canaries — resume three branches, clock source, config-driven, purity.

Run: python3 -m unittest discover -s tests -t .
Each invariant is red in its defect state, green when fixed.
"""
from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import cli_resume  # noqa: E402
import scene  # noqa: E402

CONFIG = scene.load_config()
ACTIVE = CONFIG["active_status_token"]
TERM = CONFIG["terminated_status_token"]
NOW = datetime(2026, 12, 15, 14, 0, tzinfo=timezone.utc)


def cp(topic, status=ACTIVE, resolved=None, log=None, agenda="G2", blocker="P1"):
    decisions = resolved if resolved is not None else {"P1-a": False, "P1-b": False}
    return {
        "topic": topic, "status": status, "decisions": decisions,
        "decisions_log": log if log is not None else [
            {"at": "2026-12-15T10:00:00+00:00", "key": "P1-a", "verdict": "accepted"}
        ],
        "current_agenda": agenda, "blocker": blocker,
    }


class ThreeBranchCanary(unittest.TestCase):
    def test_none_is_red_then_green(self):
        # defect: an accepted-only set must NOT fabricate a checkpoint
        r = scene.resolve_checkpoint([cp("x", status=TERM)], CONFIG)
        self.assertEqual(r["branch"], "none")
        self.assertIsNone(r["locked_topic"])
        payload = cli_resume.resume([cp("x", status=TERM)], NOW, None, CONFIG)
        self.assertFalse(payload["ok"])
        self.assertEqual(payload["reason"], "no_active_checkpoint")
        # fix: introduce one active checkpoint -> green
        payload2 = cli_resume.resume([cp("x", status=TERM), cp("y")], NOW, None, CONFIG)
        self.assertTrue(payload2["ok"])

    def test_single_locks_without_human(self):
        r = scene.resolve_checkpoint([cp("only")], CONFIG)
        self.assertEqual(r["branch"], "single")
        self.assertEqual(r["locked_topic"], "only")
        self.assertFalse(r["requires_human"])

    def test_ambiguous_enumerates_facts_and_never_guesses(self):
        cps = [cp("alpha", log=[{"at": "2026-12-14T09:00:00+00:00", "key": "k"}]),
               cp("beta", resolved={"P1-a": False},
                  log=[{"at": "2026-12-15T09:00:00+00:00", "key": "k"}])]
        r = scene.resolve_checkpoint(cps, CONFIG)
        self.assertEqual(r["branch"], "ambiguous")
        self.assertTrue(r["requires_human"])
        self.assertIsNone(r["locked_topic"])
        self.assertEqual(len(r["candidates"]), 2)
        self.assertEqual(
            set(r["candidates"][0]), set(CONFIG["candidate_facts"]))
        # defect: no designation -> red (must not auto-pick)
        payload = cli_resume.resume(cps, NOW, None, CONFIG)
        self.assertFalse(payload["ok"])
        self.assertEqual(payload["reason"], "requires_human_designation")
        # fix: Human designates -> green
        payload2 = cli_resume.resume(cps, NOW, "beta", CONFIG)
        self.assertTrue(payload2["ok"])
        self.assertEqual(payload2["scene"]["topic"], "beta")
        # wrong designation stays red (no silent fallback)
        with self.assertRaises(ValueError):
            cli_resume.resume(cps, NOW, "gamma", CONFIG)


class ClockSourceCanary(unittest.TestCase):
    """Clock = append-only decision log LAST entry; never mtime / snapshot."""

    def test_old_log_is_cross_day_and_requests_diff(self):
        c = cp("old", log=[{"at": "2026-12-01T00:00:00+00:00", "key": "k"}])
        rk = scene.resume_kind(c, NOW, CONFIG)
        self.assertEqual(rk["kind"], "cross_day")
        self.assertTrue(rk["needs_diff_since"])

    def test_recent_log_is_interrupted_no_diff(self):
        c = cp("fresh", log=[{"at": "2026-12-15T13:00:00+00:00", "key": "k"}])
        rk = scene.resume_kind(c, NOW, CONFIG)
        self.assertEqual(rk["kind"], "interrupted")
        self.assertFalse(rk["needs_diff_since"])

    def test_last_entry_not_first_is_the_clock(self):
        # log has an old first entry and a recent last entry: must use the LAST
        c = cp("ordered", log=[
            {"at": "2026-12-01T00:00:00+00:00", "key": "old"},
            {"at": "2026-12-15T13:30:00+00:00", "key": "new"},
        ])
        self.assertEqual(scene.resume_kind(c, NOW, CONFIG)["kind"], "interrupted")
        self.assertEqual(scene.project_scene(c, NOW, CONFIG)["last_active"],
                         "2026-12-15T13:30:00+00:00")

    def test_resolved_or_terminal_are_not_resumable(self):
        self.assertEqual(scene.resume_kind(
            cp("r", resolved={"P1-a": True}), NOW, CONFIG)["kind"], "not_resumable")
        self.assertEqual(scene.resume_kind(
            cp("t", status=TERM), NOW, CONFIG)["kind"], "not_resumable")
        self.assertEqual(scene.resume_kind(
            cp("n", log=[]), NOW, CONFIG)["kind"], "no_decision_record")

    def test_mtime_is_never_a_clock(self):
        # touch the file mtime to "now"; the log still says 2026-12-01 -> cross_day
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            f = p / "checkpoints.json"
            f.write_text(json.dumps([cp("old", log=[
                {"at": "2026-12-01T00:00:00+00:00", "key": "k"}])], ensure_ascii=False),
                encoding="utf-8")
            import os
            os.utime(f, (NOW.timestamp(), NOW.timestamp()))
            cps = json.loads(f.read_text(encoding="utf-8"))
            self.assertEqual(
                cli_resume.resume(cps, NOW, None, CONFIG)["scene"]["resume_kind"]["kind"],
                "cross_day")


class ConfigDrivenCanary(unittest.TestCase):
    def test_threshold_injection_flips_kind(self):
        c = cp("border", log=[{"at": "2026-12-14T00:00:00+00:00", "key": "k"}])
        self.assertEqual(scene.resume_kind(c, NOW, CONFIG)["kind"], "cross_day")
        cfg2 = copy.deepcopy(CONFIG)
        cfg2["default_threshold_hours"] = 1000                         # inject
        self.assertEqual(scene.resume_kind(c, NOW, cfg2)["kind"], "interrupted")

    def test_status_token_injection_flips_active(self):
        c = cp("s", status="LIVE")
        self.assertEqual(scene.resolve_checkpoint([c], CONFIG)["branch"], "none")
        cfg2 = copy.deepcopy(CONFIG)
        cfg2["active_status_token"] = "LIVE"                            # inject
        self.assertEqual(scene.resolve_checkpoint([c], cfg2)["branch"], "single")

    def test_next_action_reads_from_config(self):
        c = cp("old", log=[{"at": "2026-12-01T00:00:00+00:00", "key": "k"}])
        self.assertIn("diff --since", scene.project_scene(c, NOW, CONFIG)["next_action"])
        cfg2 = copy.deepcopy(CONFIG)
        cfg2["next_action"]["cross_day"] = "custom-action"              # inject
        self.assertEqual(
            scene.project_scene(c, NOW, cfg2)["next_action"], "custom-action")


class PurityAndCLICanary(unittest.TestCase):
    def test_project_is_pure(self):
        c = cp("x")
        snap = copy.deepcopy(c)
        scene.project_scene(c, NOW, CONFIG)
        scene.resume_kind(c, NOW, CONFIG)
        scene.resolve_checkpoint([c], CONFIG)
        self.assertEqual(c, snap)

    def test_cli_projects_scene_single(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "cps.json"
            p.write_text(json.dumps([cp("solo")], ensure_ascii=False), encoding="utf-8")
            rc, out = self._run_cli(p, NOW)
            self.assertEqual(rc, 0)
            self.assertEqual(out["scene"]["topic"], "solo")
            self.assertIn("current_agenda", out["scene"])

    def test_cli_ambiguous_requires_human(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "cps.json"
            p.write_text(json.dumps([cp("a"), cp("b")], ensure_ascii=False), encoding="utf-8")
            rc, out = self._run_cli(p, NOW)
            self.assertEqual(rc, 2)
            self.assertIsNone(out["scene"])
            rc2, out2 = self._run_cli(p, NOW, chosen="b")
            self.assertEqual(rc2, 0)
            self.assertEqual(out2["scene"]["topic"], "b")

    def _run_cli(self, path: Path, now: datetime, chosen: str | None = None):
        argv = [str(path), "--now", now.isoformat()]
        if chosen:
            argv += ["--chosen", chosen]
        # capture the JSON that main printed (single invocation)
        import io
        import contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = cli_resume.main(argv)
        return rc, json.loads(buf.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=2)
