#!/usr/bin/env python3
"""audit assets-link semantics (decision #27): a missing bundle-internal
assets reference is an ERROR (archive corrupted); an external http(s)/# broken
link stays non-ERROR (not under our control). Both share the markdown-link regex.

CLI seam via subprocess; existing audit.py already exists — these tests are
RED because the asset-specific rule is not implemented yet.
"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from _fixture import BundleFixture

SKILL_DIR = Path(__file__).resolve().parent.parent


def seed_with_image(b: BundleFixture, *, keep_asset: bool, external_bad_link: bool = False):
    b.standard()
    assets = b.root / "source-raw" / "post.assets"
    assets.mkdir(parents=True)
    if keep_asset:
        (assets / "fig.png").write_bytes(b"\x89PNG\r\n\x1a\n")
    body = "# 全文\n\n正文。\n\n![图](../../source-raw/post.assets/fig.png)\n"
    if external_bad_link:
        body += "\n[外链](https://not-exist.invalid/x)\n"
    b.write_entry("opm-finished-products/topic-a/post.fulltext.md", body=body,
                  okf={"type": "source-fulltext"})
    return b


class TestAssetsAudit(unittest.TestCase):
    def test_01_present_asset_no_error(self):
        # control group: asset exists -> no error (already green in current impl)
        with tempfile.TemporaryDirectory() as t:
            b = seed_with_image(BundleFixture(Path(t)), keep_asset=True)
            p = b.run("audit", expect_code=0)
            assert "ERROR:" not in p.stdout

    def test_02_missing_internal_asset_is_error(self):
        # target behavior (RED until decision #27 implemented)
        with tempfile.TemporaryDirectory() as t:
            b = seed_with_image(BundleFixture(Path(t)), keep_asset=False)
            p = b.run("audit")
            assert p.returncode == 1, p.stdout
            assert "ERROR:" in p.stdout
            assert "fig.png" in p.stdout

    def test_03_external_broken_link_is_not_error(self):
        # external link must stay non-ERROR even when unreachable
        with tempfile.TemporaryDirectory() as t:
            b = seed_with_image(BundleFixture(Path(t)), keep_asset=True, external_bad_link=True)
            p = b.run("audit", expect_code=0)
            assert "ERROR:" not in p.stdout

    def test_04_asset_file_not_counted_as_entry(self):
        # image under assets/ must not be scanned as an entry (text-tree caveat)
        with tempfile.TemporaryDirectory() as t:
            b = seed_with_image(BundleFixture(Path(t)), keep_asset=True)
            p = b.run("audit", expect_code=0)
            assert "checked: 3" in p.stdout, p.stdout  # 1 standard + 1 fulltext + edges/opds
