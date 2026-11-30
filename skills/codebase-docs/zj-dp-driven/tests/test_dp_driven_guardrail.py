#!/usr/bin/env python3
"""§3.5 发现分两型 observation / guardrail — failing-lock suite (B-5, #327 P1).

Encodes the [定稿] lifecycle divergence between an **observation** finding (memo path:
dispositioned once, removed from every plan, never re-run) and a **guardrail** finding
(standing boundary fact: opposite lifecycle). Every test below fails the moment the
implementation starts treating the two alike — which is exactly the friction the trial
run (#327) reported.

Boundary locked here (all design-page [定稿] clauses):
  * default kind = observation (existing findings/calls untouched);
  * guardrail never enters `pool` → never absorbed by settlement;
  * `dispose_finding` rejects a guardrail unless `force` → E_GUARDRAIL_NOT_DISPOSABLE;
  * `validate` flags a guardrail used as a `blocks` prereq → E_GUARDRAIL_NOT_PREREQ;
  * `add_finding` rejects an unknown kind → E_INVALID_FINDING_KIND;
  * viz: guardrail gets the `guardrail` class + a ⟐ badge; unattached guardrails land in
    a CONSTRAINTS subgraph, never the R4 orphan bucket;
  * metrics: report.graph splits `guardrail_findings` from the total.

Note on P-0 (CREATE-only, no ALTER): this suite only round-trips carriers it creates itself.
We do NOT claim support for pre-existing carriers written before the `kind` column — the
carrier is process fuel deleted at closeout (§5.3), so no migration lock is written here.
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPTS = SKILL_DIR / "scripts"
CLI = SCRIPTS / "dp_driven_cli.py"
for p in (str(SKILL_DIR), str(SCRIPTS)):
    if p not in sys.path:
        sys.path.insert(0, p)

import dp_driven_metrics as met          # noqa: E402
import dp_driven_viz as viz              # noqa: E402
from dp_driven_model import (            # noqa: E402
    DpDriven, DpDrivenError, S_DONE, S_ABANDONED,
)


class GuardrailLibrary(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = str(Path(self.tmp.name) / "dp_driven.sqlite")
        self.m = DpDriven.init(self.db, "d")
        self.t = self.m.add_task("P")

    def test_default_kind_is_observation(self):
        f = self.m.add_finding()
        self.assertEqual(self.m.data["findings"][str(f)]["kind"], DpDriven.FINDING_OBSERVATION)

    def test_guardrail_kind_recorded(self):
        f = self.m.add_finding(kind="guardrail")
        self.assertEqual(self.m.data["findings"][str(f)]["kind"], DpDriven.FINDING_GUARDRAIL)

    def test_unknown_kind_rejected(self):
        with self.assertRaises(DpDrivenError) as ctx:
            self.m.add_finding(kind="nonsense")
        self.assertEqual(ctx.exception.code, "E_INVALID_FINDING_KIND")

    def test_guardrail_excluded_from_pool_observation_not(self):
        # both open + unmembered: observation pools, guardrail must not (§3.5 常驻≠待收纳)
        obs = self.m.add_finding()
        gr = self.m.add_finding(kind="guardrail")
        pool_ids = {(x["kind"], x["id"]) for x in self.m.pool()}
        self.assertIn(("finding", obs), pool_ids)
        self.assertNotIn(("finding", gr), pool_ids)

    def test_dispose_guardrail_requires_force(self):
        gr = self.m.add_finding(kind="guardrail")
        with self.assertRaises(DpDrivenError) as ctx:
            self.m.dispose_finding(gr, to=S_DONE)
        self.assertEqual(ctx.exception.code, "E_GUARDRAIL_NOT_DISPOSABLE")

    def test_dispose_guardrail_with_force_retires(self):
        gr = self.m.add_finding(kind="guardrail")
        self.m.add_finding_membership(gr, self.t)
        self.m.dispose_finding(gr, to=S_DONE, force=True)
        row = self.m.data["findings"][str(gr)]
        self.assertEqual(row["status"], S_DONE)                    # marked terminal
        self.assertEqual(self.m.find_memberships(gr), [])          # retired = removed from plans

    def test_dispose_observation_unaffected_by_force_gate(self):
        # regression: observation still disposes without force (§3.5 memo path intact)
        obs = self.m.add_finding()
        self.m.dispose_finding(obs, to=S_ABANDONED)                # no force, no raise
        self.assertEqual(self.m.data["findings"][str(obs)]["status"], S_ABANDONED)

    def test_validate_flags_guardrail_as_blocks_prereq(self):
        tk = self.m.add_ticket()
        gr = self.m.add_finding(kind="guardrail")
        self.m.add_blocks("finding", gr, "ticket", tk)             # guardrail never completes → 永久阻塞
        errs = self.m.validate()
        self.assertTrue(any("E_GUARDRAIL_NOT_PREREQ" in e for e in errs), errs)

    def test_validate_does_not_flag_guardrail_as_dependent(self):
        # guardrail on the *dependent* (to) side is legal — only prereq (from) is banned
        tk = self.m.add_ticket()
        gr = self.m.add_finding(kind="guardrail")
        self.m.add_blocks("ticket", tk, "finding", gr)
        errs = self.m.validate()
        self.assertFalse(any("E_GUARDRAIL_NOT_PREREQ" in e for e in errs), errs)

    def test_carrier_roundtrip_preserves_kind(self):
        gr = self.m.add_finding(kind="guardrail")
        self.m.save()
        reopened = DpDriven.open(self.db)
        self.assertEqual(reopened.data["findings"][str(gr)]["kind"], DpDriven.FINDING_GUARDRAIL)

    def test_carrier_save_defaults_missing_kind_to_observation(self):
        # a hand-built finding dict (legacy shape, no `kind`) saves as observation (§3.5 default)
        self.m.data["findings"]["900"] = {
            "id": 900, "status": S_DONE, "md_path": None, "external_hold": None,
            "derived_from_finding": None, "created_at": "t0", "completed_at": None,
        }
        self.m.save()
        reopened = DpDriven.open(self.db)
        self.assertEqual(reopened.data["findings"]["900"]["kind"], DpDriven.FINDING_OBSERVATION)


class GuardrailViz(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.m = DpDriven.init(str(Path(self.tmp.name) / "d.sqlite"), "d")
        self.t = self.m.add_task("P")

    def test_attached_guardrail_badged_and_classed(self):
        gr = self.m.add_finding(kind="guardrail")
        self.m.add_finding_membership(gr, self.t)
        out = viz.render(self.m)
        self.assertIn(":::guardrail", out)
        self.assertIn("⟐", out)
        self.assertNotIn(f'{viz._ORPHAN_SUBGRAPH}', out)          # attached → in plan subgraph

    def test_standalone_guardrail_goes_to_constraints_not_orphans(self):
        gr = self.m.add_finding(kind="guardrail")                 # no membership
        obs = self.m.add_finding()                                # no membership → orphan
        out = viz.render(self.m)
        self.assertIn(f'subgraph {viz._CONSTRAINTS_SUBGRAPH}', out)
        self.assertIn(f'subgraph {viz._ORPHAN_SUBGRAPH}', out)
        # the orphan bucket must hold the observation, NOT the guardrail
        orphan_block = out.split(f'subgraph {viz._ORPHAN_SUBGRAPH}')[1].split("end")[0]
        self.assertIn(viz._short_id("finding", obs), orphan_block)
        self.assertNotIn(viz._short_id("finding", gr), orphan_block)

    def test_retired_guardrail_loses_guardrail_color(self):
        gr = self.m.add_finding(kind="guardrail")
        self.m.add_finding_membership(gr, self.t)
        self.m.dispose_finding(gr, to=S_DONE, force=True)
        out = viz.render(self.m)
        self.assertIn(":::done", out)                             # terminal → done class, still badged


class GuardrailMetrics(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.m = DpDriven.init(str(Path(self.tmp.name) / "d.sqlite"), "d")

    def test_report_splits_guardrail_findings(self):
        for _ in range(2):
            self.m.add_finding()                                  # observations
        self.m.add_finding(kind="guardrail")                      # 1 guardrail
        rep = met.report(self.m, [])
        self.assertEqual(rep["graph"]["findings"], 3)
        self.assertEqual(rep["graph"]["guardrail_findings"], 1)

    def test_md_report_shows_pending_observation_denominator(self):
        self.m.add_finding()
        self.m.add_finding(kind="guardrail")
        rep = met.report(self.m, [])
        md = met.render_report_md(self.m, rep)
        self.assertIn("guardrail(常驻) 1", md)
        self.assertIn("pending-observation 1", md)                # total 2 - guardrail 1


class GuardrailCli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = str(Path(self.tmp.name) / "dp_driven.sqlite")
        self.cli("init", self.db, "--destination", "x")

    def cli(self, *args, expect_code=0):
        proc = subprocess.run([sys.executable, str(CLI), *args], capture_output=True, text=True)
        self.assertEqual(proc.returncode, expect_code,
                         f"cmd={args}\nstdout={proc.stdout}\nstderr={proc.stderr}")
        return proc

    def test_cli_add_kind_guardrail(self):
        p = self.cli("finding", "add", self.db, "--kind", "guardrail")
        self.assertEqual(json.loads(p.stdout)["kind"], "guardrail")

    def test_cli_add_rejects_unknown_kind(self):
        self.cli("finding", "add", self.db, "--kind", "bogus", expect_code=1)   # argparse choices → exit 1

    def test_cli_dispose_guardrail_without_force_exits_business_error(self):
        fid = json.loads(self.cli("finding", "add", self.db, "--kind", "guardrail").stdout)["finding_id"]
        p = self.cli("finding", "dispose", self.db, str(fid), "--to", S_DONE, expect_code=2)
        self.assertIn("E_GUARDRAIL_NOT_DISPOSABLE", p.stderr)

    def test_cli_dispose_guardrail_with_force_succeeds(self):
        fid = json.loads(self.cli("finding", "add", self.db, "--kind", "guardrail").stdout)["finding_id"]
        p = self.cli("finding", "dispose", self.db, str(fid), "--to", S_DONE, "--force")
        self.assertEqual(json.loads(p.stdout)["status"], S_DONE)


class GuardrailCloseout(unittest.TestCase):
    """§3.5 durable 归宿 (C1): closeout snapshot gains a guardrail-promotion section so the
    standing guardrail graduates out of the deleted carrier into the durable md corpus."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = self.tmp.name
        self.m = DpDriven.init(os.path.join(self.d, "d.sqlite"), "d")
        self.t = self.m.add_task("P")
        self.gr = self.m.add_finding(kind="guardrail", md_path="guard.md")
        self.obs = self.m.add_finding(md_path="obs.md")
        self.m.add_finding_membership(self.gr, self.t)
        self.m.add_finding_membership(self.obs, self.t)
        self.m.set_plan_status(self.t, S_DONE)            # terminal so is_complete passes

    def test_summary_lists_guardrail_for_promotion(self):
        out = os.path.join(self.d, "process-summary.md")
        self.m.closeout_export_summary(out)
        text = open(out, encoding="utf-8").read()
        self.assertIn("Guardrail findings", text)
        self.assertIn("guard.md", text)                    # guardrail listed
        self.assertNotIn("obs.md", text.split("Guardrail findings")[1])  # observation NOT in the section

    def test_summary_deterministic_with_guardrail(self):
        a = os.path.join(self.d, "s1.md"); b = os.path.join(self.d, "s2.md")
        self.m.closeout_export_summary(a); self.m.closeout_export_summary(b)
        self.assertEqual(open(a).read(), open(b).read())   # byte-equal despite new section


if __name__ == "__main__":
    unittest.main(verbosity=2)
