#!/usr/bin/env python3
"""T2 (tk5): the domain-term guard is an audit signal, never a gate.

A term defined in the glossary format (`**Term**: ... _Avoid_: ...`) outside
`ZJ-CONTEXT.md` is a vocabulary-drift signal: it must be surfaced for a Human
to register, not break a build. These tests pin the seam before implementation:
detection precision (no template / fence / process-zone false positives) and
the non-gating contract (exit 0 with findings, no CI wiring, no write side
effect). Run with anaconda3 python3 from this directory.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL_ROOT / "scripts"
CHECKER = SCRIPTS / "check_domain_terms.py"
REPO_ROOT = SKILL_ROOT.parents[2]  # skills/codebase-docs/zj-domain-modeling

SPEC = importlib.util.spec_from_file_location("check_domain_terms", CHECKER)
assert SPEC and SPEC.loader
TOOL = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = TOOL
SPEC.loader.exec_module(TOOL)

SIGNAL = "UNREGISTERED_DOMAIN_TERM"


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def glossary() -> str:
    return "# Glossary\n\n**Order**:\nA placed order.\n_Avoid_: purchase\n"


class DetectionTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        write(self.root, "ZJ-CONTEXT.md", glossary())

    def test_glossary_style_definition_outside_ssot_is_a_signal(self) -> None:
        write(
            self.root,
            "docs/designs/new-feature.md",
            "# New\n\n**Seam**:\nA point work passes between actors.\n_Avoid_: boundary\n",
        )
        result = TOOL.scan(self.root)
        hits = [s for s in result["signals"] if s["term"] == "Seam"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["code"], SIGNAL)
        self.assertEqual(hits[0]["file"], "docs/designs/new-feature.md")
        self.assertEqual(hits[0]["line"], 3)
        self.assertIn("boundary", hits[0]["avoid"])

    def test_registered_term_is_not_a_signal(self) -> None:
        write(
            self.root,
            "skills/engineering/zj-x/SKILL.md",
            "**Order**:\nSame canonical term.\n_Avoid_: purchase\n",
        )
        self.assertEqual(TOOL.scan(self.root)["signals"], [])

    def test_plain_bold_prose_is_not_a_term_definition(self) -> None:
        # "**Goal**: ..." is a structural label, not a glossary entry — the
        # _Avoid_ line is the discriminator that keeps the audit precise.
        write(self.root, "skills/engineering/zj-x/SKILL.md", "**Goal**: Give the agent info.\n")
        write(self.root, "AGENTS.md", "**Fix**: use the wrapper.\n")
        self.assertEqual(TOOL.scan(self.root)["signals"], [])

    def test_fenced_definition_is_ignored(self) -> None:
        write(
            self.root,
            "docs/designs/format.md",
            "```md\n**FencedOnly**:\nExample entry.\n_Avoid_: nope\n```\n",
        )
        self.assertEqual(TOOL.scan(self.root)["signals"], [])

    def test_format_template_is_not_project_vocabulary(self) -> None:
        write(
            self.root,
            "skills/productivity/zj-teach/GLOSSARY-FORMAT.md",
            "**ExampleOnly**:\nTemplate sample.\n_Avoid_: nope\n",
        )
        write(
            self.root,
            "skills/codebase-docs/zj-domain-modeling/CONTEXT-FORMAT.md",
            "**Invoice**:\nTemplate sample.\n_Avoid_: bill\n",
        )
        self.assertEqual(TOOL.scan(self.root)["signals"], [])

    def test_process_zone_is_out_of_scope(self) -> None:
        write(
            self.root,
            "docs/plans/scratch.md",
            "**TransientTerm**:\nProcess note.\n_Avoid_: nope\n",
        )
        self.assertEqual(TOOL.scan(self.root)["signals"], [])

    def test_snapshot_is_pure_read(self) -> None:
        write(
            self.root,
            "docs/designs/new-feature.md",
            "**Seam**:\nA boundary.\n_Avoid_: boundary\n",
        )
        before = {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        TOOL.scan(self.root)
        after = {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        self.assertEqual(before, after)


class AuditNotGateTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        write(self.root, "ZJ-CONTEXT.md", glossary())
        write(
            self.root,
            "docs/designs/new-feature.md",
            "**Seam**:\nA boundary.\n_Avoid_: boundary\n",
        )

    def run_cli(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(CHECKER), "--root", str(self.root), *args],
            capture_output=True,
            text=True,
        )

    def test_findings_do_not_change_exit_code(self) -> None:
        done = self.run_cli()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn(SIGNAL, done.stdout)

    def test_json_shape(self) -> None:
        done = self.run_cli("--json")
        self.assertEqual(done.returncode, 0, done.stderr)
        payload = json.loads(done.stdout)
        self.assertTrue(payload["signal_only"])
        self.assertEqual(payload["signals"][0]["code"], SIGNAL)
        self.assertGreater(payload["scanned_files"], 0)

    def test_missing_glossary_is_a_usage_error_not_a_signal(self) -> None:
        (self.root / "ZJ-CONTEXT.md").unlink()
        done = self.run_cli()
        self.assertEqual(done.returncode, 2)
        self.assertNotIn(SIGNAL, done.stdout)

    def test_not_wired_into_ci_gate(self) -> None:
        workflows = REPO_ROOT / ".github" / "workflows"
        refs = [
            p.name
            for p in workflows.glob("*.yml")
            if "check_domain_terms" in p.read_text(encoding="utf-8")
        ]
        self.assertEqual(refs, [], f"audit signal was promoted to a CI gate in {refs}")

    def test_skill_doc_declares_signal_only(self) -> None:
        text = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("check_domain_terms.py", text)
        self.assertIn("signal", text.lower())
        self.assertIn("never", text.lower())


if __name__ == "__main__":
    unittest.main()
