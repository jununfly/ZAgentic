#!/usr/bin/env python3
"""P6 contract: html/csv source adapters produce canonical markdown for ingest.

Scope (Q6): html and csv are AUTHORED formats; the bundle's entry/node layer stays
markdown-only. These adapters convert html/csv -> markdown fulltext, which then
feeds the existing ingest --fulltext seam. No entry type / core rule changes.
- html: extract body text + inline images (base64/data-src -> assets dir)
- csv: one row = one entity (Q6), rendered as a canonical markdown table
The adapter output must be accepted by check_input (non-empty markdown).
"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import multiformat as MF  # noqa: E402


class TestHtmlAdapter(unittest.TestCase):
    def test_html_body_extracted(self):
        html = "<html><head><title>T</title></head><body><h1>标题</h1><p>正文段落</p></body></html>"
        md = MF.html_to_markdown(html)
        self.assertIn("# 标题", md)
        self.assertIn("正文段落", md)
        self.assertNotIn("<html>", md)

    def test_inline_base64_image_extracted_to_assets(self):
        import base64
        png = base64.b64encode(b"\x89PNG\r\n\x1a\nfake").decode()
        html = f'<body><p>before</p><img src="data:image/png;base64,{png}" alt="图1"><p>after</p></body>'
        with tempfile.TemporaryDirectory() as t:
            assets = Path(t) / "assets"
            md = MF.html_to_markdown(html, assets_dir=assets)
            imgs = list(assets.glob("img-*.*")) if assets.exists() else []
            self.assertTrue(imgs, "base64 image must be extracted to assets")
            self.assertIn("img-1", md)
            self.assertIn("![", md)

    def test_remote_data_src_image_referenced(self):
        html = '<body><img data-src="https://example.com/pic.png" alt="远程图"></body>'
        md = MF.html_to_markdown(html)
        self.assertIn("https://example.com/pic.png", md)


class TestCsvAdapter(unittest.TestCase):
    def test_csv_one_row_one_entity(self):
        csv = "name,type,desc\nalpha,object,first entity\nbeta,process,second entity\n"
        md = MF.csv_to_markdown(csv)
        self.assertIn("alpha", md)
        self.assertIn("beta", md)
        # one row = one entity: render as a markdown table (2 data rows)
        lines = [l for l in md.splitlines() if l.strip().startswith("|")]
        self.assertGreaterEqual(len(lines), 4)  # header + sep + 2 rows

    def test_csv_header_used_as_columns(self):
        csv = "id,label\n1,one\n2,two\n"
        md = MF.csv_to_markdown(csv)
        self.assertIn("id", md)
        self.assertIn("label", md)

    def test_csv_empty_is_empty(self):
        self.assertEqual(MF.csv_to_markdown("").strip(), "")


class TestAdapterOutputIsMarkdown(unittest.TestCase):
    def test_html_output_has_no_raw_tags(self):
        md = MF.html_to_markdown("<body><div><span>x</span></div></body>")
        self.assertNotIn("<div>", md)
        self.assertNotIn("<span>", md)

    def test_csv_output_nonempty_for_valid_input(self):
        md = MF.csv_to_markdown("a,b\n1,2\n")
        self.assertTrue(md.strip())
