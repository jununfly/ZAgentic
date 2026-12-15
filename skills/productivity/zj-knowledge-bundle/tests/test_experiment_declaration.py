#!/usr/bin/env python3
"""S1 contract tests: raw/ quantitative input + experiment-condition declaration.

The declaration is a BUNDLE-ROOT file `experiment.yaml` (meta layer), NOT an
entry frontmatter field — so it never touches the frozen persisted_fields
whitelist (drift between whitelist and §1.4 is itself an ERROR).

Authority: references/bundle-contract.md §Experiment declaration (B-route S1 /
V1), derived from strategic-discuss P1 framing (raw/ = quantitative; decisions =
variable; experiment condition = meta layer, distinct from object layer).
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _fixture import new_fixture  # noqa: E402

DECL = "experiment.yaml"


class ExperimentDeclarationContract(unittest.TestCase):
    def test_01_missing_declaration_is_a_verify_failure(self):
        """RED: a bundle with no experiment.yaml must fail verify with a machine signal."""
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            (b.root / DECL).unlink()  # remove the declaration standard() writes
            proc = b.run("verify", expect_code=2)  # business failure = 2, no ERROR: (test #31)
            self.assertIn("experiment: missing", proc.stdout)

    def test_02_valid_declaration_passes_verify(self):
        """A well-formed experiment.yaml lets verify pass and prints a summary."""
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            (b.root / DECL).write_text(
                "target: raw-to-bundle\ncondition: deterministic-replay\n"
                "raw_ref: topic-a/entities/foo\n",
                encoding="utf-8",
            )
            proc = b.run("verify", expect_code=0)
            self.assertIn("experiment: ok", proc.stdout)

    def test_03_declaration_is_not_a_persisted_field(self):
        """Guard: experiment.yaml must not leak into the persisted_fields whitelist."""
        opm = (Path(__file__).resolve().parent.parent / "references" / "opm-contract.md").read_text(encoding="utf-8")
        block = opm.split("persisted_fields:")[1].split("```")[0]
        self.assertNotIn("experiment", block,
                         "experiment is meta-layer, must NOT be a persisted field (F-13/§1.4 drift rule)")


if __name__ == "__main__":
    unittest.main()
