#!/usr/bin/env python3
"""The `--help` text must not leak the runtime-resolved absolute preset path.

Issue #366 follow-up: a reader who saw the absolute path in `--help` mistook it
for a hardcoded source-tree path and concluded the installed skill was broken.
The default is correctly resolved from `__file__` at runtime; the help text
should say so in install-relative terms, matching the SKILL.md handoff
(`<ontology_skill_root>/...`), not print a machine-specific absolute path.
"""

from __future__ import annotations

import importlib.util
import subprocess
import sys
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("docs_governance", SKILL_ROOT / "scripts" / "docs_governance.py")
assert SPEC and SPEC.loader
TOOL = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = TOOL
SPEC.loader.exec_module(TOOL)


class HelpPortabilityTest(unittest.TestCase):
    def test_help_does_not_print_absolute_preset_path(self) -> None:
        out = subprocess.run(
            [sys.executable, str(SKILL_ROOT / "scripts" / "docs_governance.py"), "--help"],
            capture_output=True, text=True, check=True,
        ).stdout
        self.assertNotIn(
            str(TOOL.DEFAULT_PRESET), out,
            "--help must not expose the runtime-resolved absolute preset path",
        )

    def test_help_uses_install_relative_placeholder(self) -> None:
        out = subprocess.run(
            [sys.executable, str(SKILL_ROOT / "scripts" / "docs_governance.py"), "--help"],
            capture_output=True, text=True, check=True,
        ).stdout
        self.assertIn("<ontology_skill_root>", out)


if __name__ == "__main__":
    unittest.main()
