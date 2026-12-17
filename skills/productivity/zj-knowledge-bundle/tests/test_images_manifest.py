#!/usr/bin/env python3
"""images.json manifest (decision #32): mechanical schema validation via
check-input. The manifest lists images fetched by the generic tool
(url / imgIndex / context / thumb) for Human A/B/C annotation. Validation is
mechanical (fields present, indices unique, no dup url); the A/B/C judgment
stays Human (no suggested_label, decision #32/Q3).

RED until check_input.py validates images.json.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPT = SKILL_DIR / "scripts" / "check_input.py"


def run_input(material: Path, *args: str):
    assert SCRIPT.is_file()
    return subprocess.run([sys.executable, str(SCRIPT), str(material), *args],
                          capture_output=True, text=True)


def seed(root: Path, images: dict | None) -> Path:
    m = root / "material"
    m.mkdir(parents=True, exist_ok=True)
    (m / "fulltext.md").write_text("# 标题\n\n正文内容。" * 30 + "\n", encoding="utf-8")
    if images is not None:
        (m / "images.json").write_text(json.dumps(images), encoding="utf-8")
    return m


def manifest(entries: list[dict]) -> dict:
    return {"schema": "images/v1", "images": entries}


class TestImagesManifest(unittest.TestCase):
    def test_01_valid_manifest_exit0(self):
        with tempfile.TemporaryDirectory() as t:
            m = seed(Path(t), manifest([
                {"imgIndex": 2, "url": "https://x/q.png", "context": "装饰", "thumb": "x.png"},
                {"imgIndex": 4, "url": "https://x/r.png", "context": "关系图", "thumb": "y.png"},
            ]))
            p = run_input(m)
            assert p.returncode == 0, p.stderr

    def test_02_missing_required_field_exit2_with_fix(self):
        with tempfile.TemporaryDirectory() as t:
            m = seed(Path(t), manifest([
                {"imgIndex": 2, "url": "https://x/q.png"},  # missing context/thumb
            ]))
            p = run_input(m)
            assert p.returncode == 2, p.stdout
            assert "images" in (p.stderr + p.stdout).lower()
            assert "->" in p.stderr

    def test_03_duplicate_imgindex_exit2(self):
        with tempfile.TemporaryDirectory() as t:
            m = seed(Path(t), manifest([
                {"imgIndex": 2, "url": "https://x/q.png", "context": "a", "thumb": "q.png"},
                {"imgIndex": 2, "url": "https://x/r.png", "context": "b", "thumb": "r.png"},
            ]))
            p = run_input(m)
            assert p.returncode == 2, p.stdout
            assert "imgIndex" in p.stderr

    def test_04_bad_schema_version_exit2(self):
        with tempfile.TemporaryDirectory() as t:
            m = seed(Path(t), {"schema": "images/v0", "images": []})
            p = run_input(m)
            assert p.returncode == 2, p.stdout
            assert "schema" in p.stderr.lower()

    def test_05_no_manifest_is_allowed(self):
        # images.json optional: a text-only article has no images to annotate
        with tempfile.TemporaryDirectory() as t:
            m = seed(Path(t), None)
            p = run_input(m)
            assert p.returncode == 0, p.stderr
