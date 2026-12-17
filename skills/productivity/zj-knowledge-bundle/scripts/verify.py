#!/usr/bin/env python3
"""verify — compute trust tier from CURRENT verification events at read time.

Emits a per-entry report: id, tier, freshness. Never persists tier to a field
or cache column. okf_version comes from root index.md; schema_version from the
config. deprecated entries are excluded from current knowledge.

exit 0 = success; exit 2 = runtime exception (business failures go to 2, no ERROR:).
"""

import hashlib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _core as C


def _prose(path: Path) -> str:
    """Prose body of an entry: drop frontmatter and leading > meta lines."""
    text = path.read_text(encoding="utf-8", errors="replace")
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end >= 0:
            text = text[end + 4:].lstrip("\n")
    lines = text.splitlines()
    while lines and (lines[0].startswith(">") or not lines[0].strip()):
        lines.pop(0)
    return "\n".join(lines).rstrip() + "\n"


def _stale_hint(root: Path, entry) -> str | None:
    """Decision #31: advisory stale hint if raw source drifted from artifact."""
    body = entry["body"]
    raw_ref = re.search(r"^>\s*raw_ref:\s*(\S+)", body, re.M)
    recorded = re.search(r"^>\s*sha256:\s*([0-9a-f]{64})", body, re.M)
    if not raw_ref or not recorded:
        return None
    raw_path = root / (raw_ref.group(1) + ".md")
    if not raw_path.is_file():
        return None  # broken raw_ref is an audit concern, not a stale signal
    actual = hashlib.sha256(_prose(raw_path).encode("utf-8")).hexdigest()
    if actual != recorded.group(1):
        return f"{entry['id']}: 制品过期（raw sha256 不符）-> 运行 ingest --from-raw {raw_ref.group(1)} 重编"
    return None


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
            hint = _stale_hint(root, e)
            if hint:
                print(f"STALE: {hint}")  # advisory; never a field/cache column, never ERROR:
        return 0
    except Exception as exc:
        print(f"verify runtime exception: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
