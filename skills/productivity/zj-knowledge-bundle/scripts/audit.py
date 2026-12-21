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
import parse_cache
import argparse


def main():
    try:
        root = C.main_entry("audit", allow_extra=True)
        # P4: parse cache is a derived provider — audit logic and its byte-compare
        # are identical (locked by test_parse_cache). checked/warns/errors output
        # semantics are unchanged. --no-cache forces the authority direct scan.
        ap = argparse.ArgumentParser(add_help=False)
        ap.add_argument("--no-cache", action="store_true")
        ns, _ = ap.parse_known_args()
        if ns.no_cache:
            errors, warns, checked = C.audit_bundle(root)
        else:
            cache = parse_cache.EntryCache(root)
            try:
                errors, warns, checked = C.audit_bundle(root, entries_fn=cache.entries)
            finally:
                cache.close()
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
