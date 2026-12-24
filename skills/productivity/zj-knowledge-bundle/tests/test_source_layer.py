#!/usr/bin/env python3
"""Source-layer (decision #30/#31, F-A1): raw entry is a first-class OKF entry
(type: source-raw, legal frontmatter); ingest --emit-raw / --from-raw give a
repeatable raw->fulltext recompile; verify flags stale制品 by sha256 mismatch.

CLI seam via subprocess; RED until ingest/verify gain these modes.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from _fixture import BundleFixture

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPTS = SKILL_DIR / "scripts"


def run(script: str, *args: str):
    p = SCRIPTS / f"{script}.py"
    assert p.is_file(), f"CLI seam {script}.py must exist"
    return subprocess.run([sys.executable, str(p), *args], capture_output=True, text=True)


def ingest(root: Path, *args: str):
    return run("ingest", "--repo-root", str(root), *args)


def seed_material(root: Path) -> Path:
    # Decision #30: source material lives OUTSIDE the bundle root; only the
    # source-raw entry (source-raw/<slug>.raw.md) lands inside the bundle.
    m = Path(tempfile.mkdtemp(prefix="zjkb-material-")) / "material"
    m.mkdir(parents=True, exist_ok=True)
    (m / "fulltext.md").write_text("# 标题\n\n" + "正文内容。" * 40 + "\n", encoding="utf-8")
    return m


class TestSourceLayer(unittest.TestCase):
    def test_01_emit_raw_creates_source_raw_entry(self):
        # F-A1 fix: raw material becomes a legal source-raw entry in bundle
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t)); b.standard()
            m = seed_material(Path(t))
            proc = ingest(b.root, "--emit-raw", "--url", "https://x.example/post",
                          "--fulltext", str(m / "fulltext.md"))
            assert proc.returncode == 0, proc.stderr
            raw = b.root / "source-raw" / "post.raw.md"
            assert raw.is_file()
            head = raw.read_text(encoding="utf-8")
            assert "type: source-raw" in head

    def test_02_raw_entry_passes_audit(self):
        # unknown type must be accepted; no `missing type` ERROR (F-A1)
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t)); b.standard()
            m = seed_material(Path(t))
            ingest(b.root, "--emit-raw", "--url", "https://x.example/post",
                   "--fulltext", str(m / "fulltext.md"))
            p = b.run("audit", expect_code=0)
            assert "ERROR:" not in p.stdout, p.stdout

    def test_03_from_raw_regenerates_fulltext(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t)); b.standard()
            m = seed_material(Path(t))
            ingest(b.root, "--emit-raw", "--url", "https://x.example/post",
                   "--fulltext", str(m / "fulltext.md"))
            ft = b.root / "opm-finished-products" / "topic-a" / "post.fulltext.md"
            if ft.is_file():
                ft.unlink()
            proc = ingest(b.root, "--from-raw", "source-raw/post.raw")
            assert proc.returncode == 0, proc.stderr
            assert ft.is_file()

    def test_04_fulltext_binds_raw_ref(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t)); b.standard()
            m = seed_material(Path(t))
            ingest(b.root, "--url", "https://x.example/post",
                   "--fulltext", str(m / "fulltext.md"),
                   "--raw-ref", "source-raw/post.raw")
            ft = (b.root / "opm-finished-products" / "topic-a" / "post.fulltext.md").read_text(encoding="utf-8")
            assert "raw_ref:" in ft

    def test_05_verify_flags_stale_artifact(self):
        # editing raw after fulltext was built -> verify prints advisory stale hint
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t)); b.standard()
            m = seed_material(Path(t))
            ingest(b.root, "--emit-raw", "--url", "https://x.example/post",
                   "--fulltext", str(m / "fulltext.md"))
            ingest(b.root, "--from-raw", "source-raw/post.raw")
            raw = b.root / "source-raw" / "post.raw.md"
            raw.write_text(raw.read_text(encoding="utf-8") + "\n\n改动。\n", encoding="utf-8")
            p = b.run("verify", expect_code=0)
            assert "过期" in p.stdout or "stale" in p.stdout.lower(), p.stdout
