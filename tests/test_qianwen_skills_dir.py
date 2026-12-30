#!/usr/bin/env python3
"""Fixture tests for scripts/qianwen-skills-dir.sh (handoff §5.2).

Fake product trees are built in a temp dir and injected via
ZAGENTIC_QIANWEN_BASE, so nothing touches a real 千问办公 profile. The
platform is always passed explicitly so the outcome does not depend on the
machine running the suite. Paths are compared in forward-slash form because
the resolver runs under Git Bash on Windows, where bash reports `/` paths.
"""

from __future__ import annotations

import os
import pathlib
import platform
import shutil
import subprocess
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "qianwen-skills-dir.sh"


def find_bash() -> str:
    # On Windows the PATH stub ~/AppData/Local/Microsoft/WindowsApps/bash
    # exists but is an unrunnable app-execution alias; $BASH is the truth when
    # launched from any bash. Fall back to which() for PowerShell-launched CI.
    for cand in (os.environ.get("BASH"), shutil.which("bash"), "/usr/bin/bash"):
        if cand and pathlib.Path(cand).is_file() and "WindowsApps" not in cand:
            return cand
    return "bash"


BASH = find_bash()


def posix(p) -> str:
    """Path as the forward-slash string bash reports, even on Windows."""
    return pathlib.Path(str(p)).as_posix()


class Resolver(unittest.TestCase):
    def setUp(self):
        sandbox = tempfile.TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.base = pathlib.Path(sandbox.name) / "home with space" / ".qwenworkcn"
        self.base.mkdir(parents=True)

    def identity(self, name, *, state=True):
        d = self.base / "v2" / "1" / "identities" / name
        (d / "skills").mkdir(parents=True)
        if state:
            (d / ".plugins-state.json").write_text(
                '{"identityKey":"v2:[\\"qwenwork\\",\\"personal\\",\\"%s\\",null]}' % name,
                encoding="utf-8",
            )
        return d / "skills"

    def resolve(self, platform_name, *args):
        proc = subprocess.run(
            [BASH, str(SCRIPT), "--platform", platform_name, *args],
            env=dict(os.environ, ZAGENTIC_QIANWEN_BASE=posix(self.base),
                     HOME=posix(self.base.parent)),
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=30,
        )
        return proc

    # ---- macOS: flat layout keeps priority ----

    def test_macos_flat_only(self):
        (self.base / "skills").mkdir()
        proc = self.resolve("macos")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.strip(), posix(self.base / "skills"))

    def test_macos_both_exists_prefers_flat_with_note(self):
        (self.base / "skills").mkdir()
        id_skills = self.identity("a" * 16)
        proc = self.resolve("macos")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.strip(), posix(self.base / "skills"))
        self.assertIn(posix(id_skills.parent), proc.stderr)

    def test_macos_flat_absent_one_identity(self):
        id_skills = self.identity("b" * 16)
        proc = self.resolve("macos")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.strip(), posix(id_skills))

    # ---- Windows: identity-scoped, no flat fallback ----

    def test_windows_single_identity_wins(self):
        (self.base / "skills").mkdir()  # present but invisible — must NOT be picked
        id_skills = self.identity("c" * 16)
        proc = self.resolve("windows")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.strip(), posix(id_skills))

    def test_windows_no_identity_is_fatal_not_flat(self):
        (self.base / "skills").mkdir()
        proc = self.resolve("windows")
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(proc.stdout.strip(), "")
        self.assertIn("Start 千问办公", proc.stderr)

    def test_windows_multiple_identities_refuses_and_lists_candidates(self):
        first = self.identity("d" * 16)
        second = self.identity("e" * 16)
        proc = self.resolve("windows")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("refusing to guess", proc.stderr)
        for d in (first.parent, second.parent):
            self.assertIn(posix(d), proc.stderr)
        self.assertIn("identityKey", proc.stderr)

    # ---- --identity overrides on both platforms ----

    def test_identity_by_name(self):
        self.identity("f" * 16)
        chosen = self.identity("1" * 16)
        proc = self.resolve("windows", "--identity", "1" * 16)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.strip(), posix(chosen))

    def test_identity_by_path(self):
        d = self.identity("2" * 16)
        proc = self.resolve("macos", "--identity", posix(d.parent))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.strip(), posix(d))

    def test_identity_skills_suffix_path(self):
        d = self.identity("3" * 16)
        proc = self.resolve("windows", "--identity", posix(d))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.strip(), posix(d))

    def test_identity_miss(self):
        self.identity("4" * 16)
        proc = self.resolve("windows", "--identity", "nonexistent")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("does not resolve", proc.stderr)

    # ---- installer wiring ----

    @unittest.skipUnless(platform.system() == "Windows",
                         "on non-Windows auto-detect always resolves to the flat dir")
    def test_link_skills_windows_without_identity_fails_loudly(self):
        # --platform qianwen + unresolvable dir must exit 1, never silently skip
        # (handoff §4: this silence is how invisible flat installs happened).
        proc = subprocess.run(
            [BASH, str(REPO / "scripts" / "link-skills.sh"),
             "--platform", "qianwen", "--dry-run"],
            env=dict(os.environ, ZAGENTIC_QIANWEN_BASE=posix(self.base),
                     HOME=posix(self.base.parent)),
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=60,
        )
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("could not be resolved", proc.stderr)


if __name__ == "__main__":
    unittest.main()
