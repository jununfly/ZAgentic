#!/usr/bin/env python3
"""audit — the ONLY owner of ERROR: reports and exit 1 (validation failure).

exit 0 = success (checked > 0, no ERROR); exit 1 = validation failure with
ERROR: lines; exit 2 = runtime exception (no ERROR: line). Never auto-fixes,
never inspects the cache.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _core as C


def main():
    try:
        root = C.main_entry("audit")
        errors, warns, checked = C.audit_bundle(root)
    except Exception as exc:
        # Runtime exception -> exit 2, NO "ERROR:" token (contract #31/#20).
        print(f"audit runtime exception: {exc}", file=sys.stderr)
        return 2
    for w in warns:
        print(f"WARN: {w}")
    for e in errors:
        print(f"ERROR: {e}")
    print(f"checked: {checked}")
    if errors:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
