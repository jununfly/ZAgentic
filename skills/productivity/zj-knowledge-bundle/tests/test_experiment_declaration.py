#!/usr/bin/env python3
"""S1 contract tests (revised by slice #5): experiment declaration is a B-route
input, NOT a gate on the public `verify` action.

The declaration is a BUNDLE-ROOT file `experiment.yaml` (meta layer), NOT an
entry frontmatter field — so it never touches the frozen persisted_fields
whitelist (drift between whitelist and §1.4 is itself an ERROR).

Slice #5 (decision #21): `verify` operates on any OKF bundle and must NOT
require experiment.yaml; the declaration is enforced only by the B-route
provider/e2e library surface (`provider.load_provider_input`). This test file
locks both halves of that boundary.

Authority: bundle-contract.md §Experiment declaration (B-route S1 / V1);
design §2.3 four-action table (verify input = entries + confirm events).
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(SKILL / "scripts"))
from _fixture import new_fixture  # noqa: E402

DECL = "experiment.yaml"


class ExperimentDeclarationContract(unittest.TestCase):
    # #21 / V4: verify must NOT be gated by the B-route experiment declaration.
    def test_01_missing_declaration_does_not_fail_verify(self):
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            (b.root / DECL).unlink()  # remove the declaration standard() writes
            proc = b.run("verify", expect_code=0)
            self.assertNotIn("experiment: missing", proc.stdout)

    # #21 / V4: provider/e2e STILL require it — the boundary moved, not removed.
    def test_02_provider_still_requires_declaration(self):
        import provider as prov
        tmp, b = new_fixture()
        with tmp:
            b.standard()
            (b.root / DECL).unlink()
            with self.assertRaises(prov.ProviderError) as cm:
                prov.load_provider_input(b.root, harness_rules=[])
            self.assertEqual(cm.exception.code, prov.E_PROVIDER_INPUT)

    def test_03_valid_declaration_not_required_but_accepted(self):
        """A bundle WITH a declaration still verifies cleanly (no regression)."""
        tmp, b = new_fixture()
        with tmp:
            b.standard()  # standard() writes a valid experiment.yaml
            proc = b.run("verify", expect_code=0)
            self.assertIn("entry:", proc.stdout)

    def test_04_declaration_is_not_a_persisted_field(self):
        """Guard: experiment.yaml must not leak into the persisted_fields whitelist."""
        opm = (SKILL / "references" / "opm-contract.md").read_text(encoding="utf-8")
        block = opm.split("persisted_fields:")[1].split("```")[0]
        self.assertNotIn("experiment", block,
                         "experiment is meta-layer, must NOT be a persisted field (F-13/§1.4 drift rule)")


if __name__ == "__main__":
    unittest.main()
