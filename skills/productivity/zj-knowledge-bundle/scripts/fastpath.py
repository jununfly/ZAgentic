#!/usr/bin/env python3
"""P3 — mtime+size fastpath: skip full scans when the authority tree is unchanged.

This is a DERIVED optimization layer. It never changes what audit/rebuild DO —
it only decides whether to call them at all. When the tree differs, the original
_core.audit_bundle / _core.rebuild_cache run unchanged (audit still byte-compares
via render_derived, locked by test_audit_contract). The signature is a gitignored
artifact — never authority, never audited.

Signature inputs: (relative path, mtime_ns, size) for every non-dot file.
Cheap stat-only scan — no read, no YAML parse. A content write updates mtime_ns
even at equal size, so same-size edits still flip the signature.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import _core as C

STATE_NAME = ".zj-kb-fastpath.json"


def stat_signature(root: Path) -> str:
    """Hash of (relpath, mtime_ns, size) over non-dot files. Stat-only."""
    root = Path(root).resolve()
    files = []
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if any(part.startswith(".") for part in rel.parts):
            continue
        if not p.is_file():
            continue
        st = p.stat()
        files.append((str(rel), st.st_mtime_ns, st.st_size))
    payload = json.dumps(files, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _state_path(root: Path) -> Path:
    return Path(root).resolve() / STATE_NAME


def save_signature(root: Path, signature: str) -> None:
    root = Path(root).resolve()
    gi = root / ".gitignore"
    lines = gi.read_text(encoding="utf-8").splitlines() if gi.is_file() else []
    if STATE_NAME not in lines:
        lines.append(STATE_NAME)
        gi.write_text("\n".join(lines) + "\n", encoding="utf-8")
    _state_path(root).write_text(
        json.dumps({"signature": signature}, ensure_ascii=False), encoding="utf-8"
    )


def _load_signature(root: Path) -> str | None:
    p = _state_path(root)
    if not p.is_file():
        return None
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data.get("signature") if isinstance(data, dict) else None


def _unchanged(root: Path) -> bool:
    return _load_signature(root) == stat_signature(root)


def audit_cached(root: Path):
    """Run audit only when the tree changed; return its tuple or None if skipped."""
    root = Path(root).resolve()
    if _unchanged(root):
        return None
    result = C.audit_bundle(root)  # unchanged function — byte-compare intact
    save_signature(root, stat_signature(root))
    return result


def rebuild_cached(root: Path) -> bool:
    """Run rebuild only when the tree changed; return True if it ran."""
    root = Path(root).resolve()
    if _unchanged(root):
        return False
    C.rebuild_cache(root)
    save_signature(root, stat_signature(root))
    return True


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--action", choices=("audit", "rebuild"), default="audit")
    ns = ap.parse_args()
    fn = audit_cached if ns.action == "audit" else rebuild_cached
    result = fn(Path(ns.root))
    print(json.dumps({"ok": True, "ran": result is not None}, ensure_ascii=False))
