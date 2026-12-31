"""Canary (ADR 0018 D-018-9a): check_domain_terms.PROCESS_PREFIXES must equal the
process-set prefixes derived from the canonical preset — single source of truth.

Written red-on-purpose in S-C1 of the burn-zone-convention plan: the constant still
lags the preset (missing docs/specs/ and docs/burn/). S-C2 fixes the constant; this
test then turns green and keeps the two in lockstep forever.
"""
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))

import check_domain_terms

PRESET = (
    HERE.parent.parent / "zj-docs-ontology" / "references" / "canonical-preset.json"
)
# Cross-skill preset read is an AUTHORIZED test-time binding, not a runtime
# dependency: ADR 0018 D-018-9(b) prescribes exactly this shape for this
# consumer ("补 docs/specs/ 与 docs/burn/ 与 preset 对齐, 并在 skill 测试加 canary
# 断言与 preset 一致"). Production code still carries no preset reference at
# runtime; the AGENTS four-layer ban applies to skill runtime, not canary tests.
# Wired into CI (.github/workflows docs job) so the lockstep is mechanically held.


class ProcessPrefixesCanary(unittest.TestCase):
    def test_prefixes_derive_from_preset(self):
        process = json.loads(PRESET.read_text(encoding="utf-8"))["categories"]["process"]
        expected = {f"docs/{name}/" for name in process}
        # set equality: category ORDER in the preset is not a contract (tuple
        # comparison would fire false-red on a harmless reorder); length is
        # covered by the set itself.
        self.assertEqual(set(check_domain_terms.PROCESS_PREFIXES), expected)


if __name__ == "__main__":
    unittest.main()
