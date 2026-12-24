#!/usr/bin/env python3
"""P7 — reproducibility guards (derived artifacts never become authority).

Two guards:
1. authority_digest / rebuild_guard: hash authority source files (entries .md/.csv,
   config, opm-finished-products/graph.opm.yaml) while excluding derived caches
   and the inprogress/ process zone. Running the derived chain
   (index/parse-cache/audit) must leave this digest unchanged, and a full
   rebuild must be byte-equal to a prior build.
2. assert_no_opd_in_authority: OPD/edge semantics live ONLY in opm-finished-products/graph.opm.yaml
   (compiled). If any entry frontmatter carries `edges`/`opds` (OPD semantics
   leaked into authority), raise OpdInAuthority with E_OPD_IN_AUTHORITY. This is
   the defect-state-red canary: swapping the compile target (e.g. OPM -> SysML)
   regenerates from authority precisely because authority holds no OPD edges.

Standard library only. Read-only against the authority tree.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

import _core as C

OPD_FIELDS_IN_AUTHORITY = ("edges", "opds")
DERIVED_NAMES = {
    C.CACHE_NAME,
    ".zj-kb-index.sqlite3",
    ".zj-kb-parsecache.sqlite3",
    ".zj-kb-fastpath.json",
}
_E_OPD = "E_OPD_IN_AUTHORITY"
_FM_RE = re.compile(r"^---\n(.*?)\n---(?:\n|$)", re.DOTALL)


class OpdInAuthority(Exception):
    def __init__(self, entry_id: str, fields: list[str]):
        self.entry_id = entry_id
        self.fields = fields
        super().__init__(f"{_E_OPD}: {entry_id} carries OPD fields {fields} in authority source")


def authority_digest(root: Path) -> str:
    """Hash authority source files only; derived caches excluded."""
    root = Path(root).resolve()
    h = hashlib.sha256()
    files = []
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if not p.is_file() or C.is_process_path(root, p):
            continue
        if p.name in DERIVED_NAMES:
            continue
        if any(part.startswith(".") for part in rel.parts) and p.name != C.CONFIG_NAME:
            continue
        files.append(str(rel))
    for rel in files:
        p = root / rel
        h.update(rel.encode("utf-8"))
        h.update(p.read_bytes())
    return h.hexdigest()


def assert_no_opd_in_authority(root: Path) -> bool:
    """Return True if clean; raise OpdInAuthority if any entry holds OPD fields."""
    root = Path(root).resolve()
    for e in C.entries(root):
        fm = e["fm"]
        leaked = [k for k in OPD_FIELDS_IN_AUTHORITY if k in fm]
        if leaked:
            raise OpdInAuthority(e["id"], leaked)
    return True


def rebuild_guard(root: Path) -> dict:
    """Run a derived rebuild and confirm authority is untouched + index stable."""
    import index_store
    root = Path(root).resolve()
    before = authority_digest(root)
    s1 = index_store.build(root)
    ids1 = s1.ids()
    hashes1 = {i: s1.content_hash(i) for i in ids1}
    s1.close()
    s2 = index_store.build(root)
    byte_equal = (s2.ids() == ids1 and {i: s2.content_hash(i) for i in s2.ids()} == hashes1)
    s2.close()
    after = authority_digest(root)
    errs, warns, checked = C.audit_bundle(root)
    return {
        "ok": byte_equal and after == before and not errs,
        "index_error": len(errs),
        "authority_unchanged": after == before,
        "byte_equal": byte_equal,
        "checked": checked,
    }


if __name__ == "__main__":
    import argparse
    import json
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--check", choices=("canary", "rebuild", "all"), default="all")
    ns = ap.parse_args()
    root = Path(ns.root)
    if ns.check in ("canary", "all"):
        assert_no_opd_in_authority(root)
    result = {"ok": True, "canary": True}
    if ns.check in ("rebuild", "all"):
        result["rebuild"] = rebuild_guard(root)
        result["ok"] = result["rebuild"]["ok"]
    print(json.dumps(result, ensure_ascii=False))
