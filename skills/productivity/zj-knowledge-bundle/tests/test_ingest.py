#!/usr/bin/env python3
"""ingest (decision #25/#29): turn a generic-tool-produced clean markdown +
assets into a first-class fulltext entry at a default bundle-internal relative
path (opm-finished-products/{topic}/<slug>.fulltext.md + source-raw/<slug>.assets/). Never fetches the
web, never judges semantics, never writes absolute paths into tracked files.

CLI seam via subprocess; red before ingest.py exists.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from _fixture import BundleFixture, git

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPT = SKILL_DIR / "scripts" / "ingest.py"


def run_ingest(root: Path, *args: str):
    assert SCRIPT.is_file(), "CLI seam ingest.py not implemented yet — red state"
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--repo-root", str(root), *args],
        capture_output=True, text=True,
    )


class TestIngest(unittest.TestCase):
    def test_01_default_fulltext_path(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            src = Path(t) / "clean.md"
            src.write_text("# 全文\n\n正文。\n", encoding="utf-8")
            proc = run_ingest(b.root, "--url", "https://x.example/post", "--fulltext", str(src))
            assert proc.returncode == 0, proc.stderr
            assert (b.root / "opm-finished-products" / "topic-a" / "post.fulltext.md").is_file()

    def test_02_fulltext_is_counted_entry(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            src = Path(t) / "clean.md"
            src.write_text("# 全文\n\n正文。\n", encoding="utf-8")
            run_ingest(b.root, "--url", "https://x.example/post", "--fulltext", str(src))
            fm = (b.root / "opm-finished-products" / "topic-a" / "post.fulltext.md").read_text(encoding="utf-8")
            assert "type:" in fm
            assert "generated:" in fm

    def test_03_idempotent_rerun_no_duplicate(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            src = Path(t) / "clean.md"
            src.write_text("# 全文\n\n正文。\n", encoding="utf-8")
            run_ingest(b.root, "--url", "https://x.example/post", "--fulltext", str(src))
            run_ingest(b.root, "--url", "https://x.example/post", "--fulltext", str(src))
            files = list((b.root / "opm-finished-products" / "topic-a").glob("post.fulltext*.md"))
            assert len(files) == 1

    def test_04_slug_collision_different_url_errors(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            src = Path(t) / "clean.md"
            src.write_text("# 全文\n\n正文。\n", encoding="utf-8")
            run_ingest(b.root, "--url", "https://x.example/post", "--fulltext", str(src))
            proc = run_ingest(b.root, "--url", "https://y.example/post", "--fulltext", str(src))
            assert proc.returncode == 2, "same slug + different source must require explicit --slug"

    def test_05_assets_registered_under_bundle_relative(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            src = Path(t) / "clean.md"
            src.write_text("# 全文\n\n正文。\n", encoding="utf-8")
            assets = Path(t) / "imgs"
            assets.mkdir()
            (assets / "fig.png").write_bytes(b"\x89PNG\r\n\x1a\n")
            proc = run_ingest(b.root, "--url", "https://x.example/post",
                              "--fulltext", str(src), "--assets", str(assets))
            assert proc.returncode == 0, proc.stderr
            assert (b.root / "source-raw" / "post.assets" / "fig.png").is_file()
