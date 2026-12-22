#!/usr/bin/env python3
"""P4 — parse cache: served parsed entries to audit without re-reading YAML.

Derived artifact only. The authority tree stays markdown/csv; this cache stores
parsed (fm, body) keyed by (path, mtime_ns, size) so a full audit of an unchanged
tree skips YAML parsing entirely. Changed entries are re-parsed on demand.

Injected into _core.audit_bundle(root, entries_fn=cache.entries) — the audit
logic and its render_derived byte-compare are untouched.

Cache file is gitignored, never audited, never an authority.
"""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

import _core as C

STATE_NAME = ".zj-kb-parsecache.sqlite3"
_FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---(?:\n|$)(.*)$", re.DOTALL)


class EntryCache:
    """Parse-once entry provider with (mtime_ns, size) invalidation."""

    def __init__(self, root: Path):
        self.root = Path(root).resolve()
        self.path = self.root / STATE_NAME
        gi = self.root / ".gitignore"
        lines = gi.read_text(encoding="utf-8").splitlines() if gi.is_file() else []
        if STATE_NAME not in lines:
            lines.append(STATE_NAME)
            gi.write_text("\n".join(lines) + "\n", encoding="utf-8")
        self._init_db()

    def _init_db(self):
        con = sqlite3.connect(str(self.path))
        try:
            con.execute(
                "CREATE TABLE IF NOT EXISTS parsed (path TEXT PRIMARY KEY, "
                "mtime_ns INTEGER, size INTEGER, has_fm INTEGER, fm TEXT, body TEXT)"
            )
            con.commit()
        finally:
            con.close()

    def close(self):
        """No persistent connection (each entries() opens/closes its own).
        Provided so callers can use a uniform try/finally lifecycle."""
        return None

    def _parse(self, p: Path):
        text = p.read_text(encoding="utf-8")
        m = _FRONTMATTER_RE.match(text)
        if not m:
            return False, {}, text
        try:
            import yaml
            fm = yaml.safe_load(m.group(1)) or {}
        except Exception:
            fm = {}
        return True, (fm if isinstance(fm, dict) else {}), m.group(2)

    def entries(self, root: Path) -> list[dict]:
        """Return entries in the same order/shape as _core.entries, from cache."""
        root = Path(root).resolve()
        con = sqlite3.connect(str(self.path))
        con.row_factory = sqlite3.Row
        out = []
        try:
            seen = set()
            for p in sorted(root.rglob("*.md")):
                rel = str(p.relative_to(root))
                if p.name in ("index.md", "log.md"):
                    continue
                if any(part.startswith(".") for part in p.relative_to(root).parts):
                    continue
                seen.add(rel)
                st = p.stat()
                row = con.execute(
                    "SELECT mtime_ns,size,has_fm,fm,body FROM parsed WHERE path=?", (rel,)
                ).fetchone()
                if row and row["mtime_ns"] == st.st_mtime_ns and row["size"] == st.st_size:
                    has_fm, fm, body = bool(row["has_fm"]), json.loads(row["fm"]), row["body"]
                else:
                    has_fm, fm, body = self._parse(p)
                    con.execute(
                        "INSERT OR REPLACE INTO parsed VALUES (?,?,?,?,?,?)",
                        (rel, st.st_mtime_ns, st.st_size, int(has_fm),
                         json.dumps(fm, ensure_ascii=False, default=str), body),
                    )
                out.append({
                    "path": p,
                    "id": str(p.relative_to(root).with_suffix("")),
                    "fm": fm, "body": body, "has_fm": has_fm,
                })
            # drop stale rows for deleted files
            for row in con.execute("SELECT path FROM parsed").fetchall():
                if row["path"] not in seen:
                    con.execute("DELETE FROM parsed WHERE path=?", (row["path"],))
            con.commit()
        finally:
            con.close()
        return out


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ns = ap.parse_args()
    cache = EntryCache(Path(ns.root))
    print(json.dumps({"ok": True, "entries": len(cache.entries(Path(ns.root)))}, ensure_ascii=False))
