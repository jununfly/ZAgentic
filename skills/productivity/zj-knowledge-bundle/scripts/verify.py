#!/usr/bin/env python3
"""verify — compute trust tier from CURRENT verification events at read time.

Emits a per-entry report: id, tier, freshness. Never persists tier to a field
or cache column. okf_version comes from root index.md; schema_version from the
config. deprecated entries are excluded from current knowledge.

exit 0 = success; exit 2 = runtime exception (business failures go to 2, no ERROR:).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _core as C


def main():
    try:
        root = C.main_entry("verify")
        cfg = C.load_config(root)
        okf = C.index_okf_version(root)
        print(f"okf_version: {okf if okf is not None else 'unknown'}")
        print(f"schema_version: {cfg.get('schema_version', 'unknown')}")
        # Slice #5 (decision #21): experiment.yaml is a B-route input, NOT a
        # gate on this public action. provider/e2e enforce it independently
        # (provider.load_provider_input). verify reads any OKF bundle.
        for e in C.entries(root):
            fm = e["fm"]
            status = fm.get("status")
            if status == "deprecated" or "superseded_by" in fm:
                continue  # #7: retired knowledge excluded / followed
            print(f"entry: {e['id']} | tier: {C.trust_tier(fm)} | freshness: {C.freshness(fm)}")
        return 0
    except Exception as exc:
        print(f"verify runtime exception: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
