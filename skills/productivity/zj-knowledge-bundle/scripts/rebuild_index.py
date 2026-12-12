#!/usr/bin/env python3
"""rebuild_index — rebuild the optional sqlite cache from the directory tree.

A cache is a pure derived artifact: it is never an authority, never audited,
and a digest mismatch simply rebuilds it. On success emit a status line and
exit 0; a runtime exception exits 2 with NO "ERROR:" line. Never outputs ERROR:
on any path.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _core as C


def main():
    try:
        root = C.main_entry("rebuild_index")
        C.rebuild_cache(root)
        print("rebuilt")
        return 0
    except Exception as exc:
        print(f"rebuild_index runtime exception: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
