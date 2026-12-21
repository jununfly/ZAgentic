#!/usr/bin/env python3
"""check-input preflight (decision #28): mechanical failures exit 2 with a
`<path>: <problem> -> <fix>` hint; semantic items go to a stdout checklist;
never emits ERROR: (that is audit's sole ownership, decision #13).

Each test drives the CLI seam via subprocess and asserts observable behavior.
Red before check_input.py exists (fixture-style seam guard).
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPT = SKILL_DIR / "scripts" / "check_input.py"


def run_input(material: Path, *args: str):
    assert SCRIPT.is_file(), "CLI seam check_input.py not implemented yet — red state"
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(material), *args],
        capture_output=True, text=True,
    )


def seed_material(root: Path, *, fulltext: str | None = None) -> Path:
    d = root / "material"
    d.mkdir(parents=True, exist_ok=True)
    if fulltext is not None:
        (d / "fulltext.md").write_text(fulltext, encoding="utf-8")
    return d


class TestCheckInput(unittest.TestCase):
    def test_01_missing_script_is_red_state(self):
        # Documents the red-state guard itself; passes only when seam absent.
        if SCRIPT.is_file():
            return  # implementation present -> this sentinel is inert
        proc = run_input(Path("/nonexistent"))
        assert proc.returncode == 2

    def test_02_missing_fulltext_exit2_with_fix_hint(self):
        with tempfile.TemporaryDirectory() as t:
            material = seed_material(Path(t))  # no fulltext.md
            proc = run_input(material)
            assert proc.returncode == 2, proc.stderr
            assert "fulltext" in (proc.stderr + proc.stdout).lower()
            assert "->" in proc.stderr, "must carry a fix hint"

    def test_03_empty_fulltext_exit2(self):
        with tempfile.TemporaryDirectory() as t:
            material = seed_material(Path(t), fulltext="")
            proc = run_input(material)
            assert proc.returncode == 2, proc.stderr
            assert "empty" in (proc.stderr + proc.stdout).lower()

    def test_04_never_emits_ERROR_token(self):
        with tempfile.TemporaryDirectory() as t:
            material = seed_material(Path(t))  # missing input
            proc = run_input(material)
            assert "ERROR:" not in proc.stdout and "ERROR:" not in proc.stderr

    def test_05_semantic_checklist_on_stdout_not_failure(self):
        with tempfile.TemporaryDirectory() as t:
            material = seed_material(Path(t), fulltext="# ok\n\n正文，含一张图。\n")
            proc = run_input(material)
            # semantic prompt is advisory: no mechanical failure -> exit 0
            assert proc.returncode == 0, (proc.stdout, proc.stderr)
            assert "待确认" in proc.stdout

    def test_06_image_gate_points_to_template_not_chat_typing(self):
        """When images.json has images, the advisory must route the Human to
        the canonical annotation template and forbid typing decisions in chat
        (decision #35: editable HTML + exported string is the sole path)."""
        import json
        with tempfile.TemporaryDirectory() as t:
            material = seed_material(Path(t), fulltext="# ok\n\n正文足够长。" * 30)
            (material / "images.json").write_text(json.dumps({
                "schema": "images/v1",
                "images": [{"imgIndex": 1, "url": "https://x/1.png",
                            "context": "ctx", "thumb": "assets/thumb1.png"}],
            }), encoding="utf-8")
            proc = run_input(material)
            assert proc.returncode == 0, (proc.stdout, proc.stderr)
            out = proc.stdout
            assert "annotation-template.html" in out, out  # canonical template
            assert "导出" in out and "决策串" in out, out  # export decision string
            assert "禁止" in out and ("打字" in out or "直接回" in out), out  # forbid chat typing
