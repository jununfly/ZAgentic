#!/usr/bin/env python3
"""S4 (decision #34): local HTML -> images/v1 manifest builder.

Deterministic, offline, reads only a local HTML file on argv. No network, no
sips, no new schema fields (images/v1 already carries thumb). Red before the
script exists; each test drives the CLI seam via subprocess.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPT = SKILL_DIR / "scripts" / "build_images_manifest.py"


def run_builder(html: Path, out: Path, *args: str):
    assert SCRIPT.is_file(), "CLI seam build_images_manifest.py not implemented — red state"
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(html), "--out", str(out), *args],
        capture_output=True, text=True,
    )


def parse_manifest(out: Path) -> dict:
    return json.loads(out.read_text(encoding="utf-8"))


class TestImagesManifestBuilder(unittest.TestCase):
    def test_01_fifty_four_data_src_yield_fifty_four_records(self):
        with tempfile.TemporaryDirectory() as t:
            html = Path(t) / "source.html"
            out = Path(t) / "images.json"
            imgs = "".join(
                f'<p>before {i}</p><img style="width:100px" data-src="https://x/{i}.png" alt="a{i}"><p>after {i}</p>'
                for i in range(1, 55)
            )
            html.write_text(f"<html><body>{imgs}</body></html>", encoding="utf-8")
            proc = run_builder(html, out)
            assert proc.returncode == 0, proc.stderr
            data = parse_manifest(out)
            assert data["schema"] == "images/v1"
            imgs_out = data["images"]
            assert len(imgs_out) == 54, len(imgs_out)
            assert [x["imgIndex"] for x in imgs_out] == list(range(1, 55))
            assert all(x["url"].startswith("https://x/") for x in imgs_out)
            assert all(x["context"] and x["thumb"] for x in imgs_out)

    def test_02_text_only_yields_empty_manifest(self):
        with tempfile.TemporaryDirectory() as t:
            html = Path(t) / "source.html"
            out = Path(t) / "images.json"
            html.write_text("<html><body><p>纯文本，含图字但没有图片</p></body></html>", encoding="utf-8")
            proc = run_builder(html, out)
            assert proc.returncode == 0, proc.stderr
            data = parse_manifest(out)
            assert data["schema"] == "images/v1"
            assert data["images"] == []

    def test_03_plain_img_src_without_data_src_not_counted(self):
        with tempfile.TemporaryDirectory() as t:
            html = Path(t) / "source.html"
            out = Path(t) / "images.json"
            # style attribute before data-src must not pollute context; no data-src = skip
            html.write_text(
                '<img src="https://x/plain.png" style="margin:0"><p>text</p>',
                encoding="utf-8",
            )
            proc = run_builder(html, out)
            assert proc.returncode == 0, proc.stderr
            assert parse_manifest(out)["images"] == []

    def test_04_style_attribute_does_not_pollute_context(self):
        with tempfile.TemporaryDirectory() as t:
            html = Path(t) / "source.html"
            out = Path(t) / "images.json"
            html.write_text(
                '<p>ANCHOR_ALPHA</p><img style="width:1px;height:2px" data-src="https://x/a.png"><p>ANCHOR_OMEGA</p>',
                encoding="utf-8",
            )
            proc = run_builder(html, out, "--context-chars", "24")
            assert proc.returncode == 0, proc.stderr
            img = parse_manifest(out)["images"][0]
            # context is derived from surrounding visible text, never the style attribute
            assert "ANCHOR_ALPHA" in img["context"] or "ANCHOR_OMEGA" in img["context"]
            assert "width" not in img["context"] and "height" not in img["context"]

    def test_05_missing_html_exit2_with_fix_hint(self):
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "images.json"
            proc = run_builder(Path(t) / "nope.html", out)
            assert proc.returncode == 2, (proc.stdout, proc.stderr)
            assert "->" in (proc.stderr + proc.stdout), "must carry a fix hint"

    def test_06_no_network_no_sips_in_code(self):
        # Check real code (AST imports/calls), not docstring prose that may name
        # the forbidden tools while declaring they are absent.
        import ast
        tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
        banned_roots = {"urllib", "requests", "subprocess", "socket", "http", "sips"}
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name.split(".")[0] not in banned_roots, f"offline import: {alias.name}"
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert node.module.split(".")[0] not in banned_roots, f"offline import: {node.module}"
