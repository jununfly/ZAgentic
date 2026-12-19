#!/usr/bin/env python3
"""curate idempotence: running it twice must leave the bundle byte-identical.

A derived-block renderer is a pure projection — repeating it cannot add blank
lines or drift any prose. Regression: the write-back format prepended a fixed
`---\\n\\n` while split_derived kept the body's leading blank lines, so each
curate run added one blank line before the title.
"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from _fixture import BundleFixture


class TestCurateIdempotent(unittest.TestCase):
    def test_01_two_curate_runs_are_byte_identical(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            entry = b.root / "topic-a/entities/foo.md"
            before_first = entry.read_bytes()
            b.run("curate", expect_code=0)
            after_first = entry.read_bytes()
            b.run("curate", expect_code=0)
            after_second = entry.read_bytes()
            assert after_first == after_second, (
                "curate is not idempotent: second run changed the file",
                len(before_first), len(after_first), len(after_second),
            )

    def test_02_curate_does_not_grow_leading_blank_lines(self):
        with tempfile.TemporaryDirectory() as t:
            b = BundleFixture(Path(t))
            b.standard()
            entry = b.root / "topic-a/entities/foo.md"
            b.run("curate", expect_code=0)
            one = entry.read_text(encoding="utf-8")
            b.run("curate", expect_code=0)
            two = entry.read_text(encoding="utf-8")
            # count blank lines between frontmatter close and first heading
            def leading_blanks(text: str) -> int:
                body = text.split("---\n", 2)[-1]
                n = 0
                for ln in body.split("\n"):
                    if ln.strip() == "":
                        n += 1
                    else:
                        break
                return n
            assert leading_blanks(one) == leading_blanks(two), (
                "blank lines grew between curate runs",
                leading_blanks(one), leading_blanks(two),
            )
