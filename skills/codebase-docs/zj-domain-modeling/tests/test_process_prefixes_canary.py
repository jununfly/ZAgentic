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


class ProcessPrefixesCanary(unittest.TestCase):
    def test_prefixes_derive_from_preset(self):
        process = json.loads(PRESET.read_text(encoding="utf-8"))["categories"]["process"]
        expected = tuple(f"docs/{name}/" for name in process)
        self.assertEqual(tuple(check_domain_terms.PROCESS_PREFIXES), expected)


if __name__ == "__main__":
    unittest.main()
