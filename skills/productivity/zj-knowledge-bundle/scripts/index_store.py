#!/usr/bin/env python3
"""P1 — derived content-index + FTS5 over the authority source tree.

Authority invariant (Plan D-granularity): the source tree (markdown/csv + assets)
is authoritative and human-editable. This index is a DERIVED artifact — it lives
in a gitignored sqlite file, is rebuilt from authority, and never holds a fact
that cannot be reproduced from the source. No OPD edges are stored here.

Public API (also used by query.py):
    store = index_store.build(root)   # full rebuild from authority
    store.by_type(t) / by_tag(t) / by_source(p) / search(q) / get(id) /
    store.content_hash(id) / store.ids()
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import sqlite3
from pathlib import Path

INDEX_NAME = ".zj-kb-index.sqlite3"
_FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---(?:\n|$)(.*)$", re.DOTALL)


def _parse_fm(text: str) -> tuple[dict, str]:
    m = _FRONTMATTER_RE.match(text)
    if not m:
        return {}, text
    try:
        import yaml
        fm = yaml.safe_load(m.group(1)) or {}
    except Exception:
        fm = {}
    return (fm if isinstance(fm, dict) else {}), m.group(2)


def _content_hash(body: str, fm: dict) -> str:
    # PyYAML parses unquoted ISO timestamps into datetime objects; default=str
    # serializes them deterministically (real bundles hit this, fixtures don't).
    payload = json.dumps({"fm": fm, "body": body}, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class IndexStore:
    """Thin read handle over the derived sqlite index."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self._con = sqlite3.connect(str(self.path))
        self._con.row_factory = sqlite3.Row

    def _rows(self, where: str = "", params: tuple = ()) -> list[dict]:
        sql = "SELECT * FROM entry" + (f" WHERE {where}" if where else "") + " ORDER BY id"
        return [dict(r) for r in self._con.execute(sql, params).fetchall()]

    def ids(self) -> list[str]:
        return [r["id"] for r in self._rows()]

    def by_type(self, type_: str) -> list[str]:
        return [r["id"] for r in self._rows("type=?", (type_,))]

    def by_tag(self, tag: str) -> list[str]:
        return [r["id"] for r in self._rows("tags LIKE ?", (f"%{tag}%",))]

    def by_source(self, source: str) -> list[str]:
        return [r["id"] for r in self._rows("source=?", (source,))]

    def get(self, id_: str) -> dict:
        rows = self._rows("id=?", (id_,))
        return rows[0] if rows else {}

    def content_hash(self, id_: str) -> str:
        return self.get(id_).get("content_hash", "")

    def search(self, query: str) -> list[str]:
        """FTS5 tokenized MATCH when available; substring fallback otherwise."""
        try:
            rows = self._con.execute(
                "SELECT e.id FROM fts f JOIN entry e ON e.id=f.id WHERE f MATCH ? ORDER BY e.id",
                (query,),
            ).fetchall()
            return [r[0] for r in rows]
        except sqlite3.OperationalError:
            return [r["id"] for r in self._rows("body LIKE ?", (f"%{query}%",))]

    def close(self):
        self._con.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def _iter_records(root: Path):
    """Yield (id, path, type, status, tags, content_hash, body, source)."""
    for p in sorted(root.rglob("*.md")):
        rel = p.relative_to(root)
        if p.name in ("index.md", "log.md", "decisions.md"):
            continue
        if any(part.startswith(".") for part in rel.parts):
            continue
        fm, body = _parse_fm(p.read_text(encoding="utf-8"))
        id_ = str(rel.with_suffix(""))
        tags = fm.get("tags") or []
        if isinstance(tags, str):
            tags = [tags]
        # P5: fold confirmed image semantics into the SEARCH text only (never
        # into the authority body). The field is already parseable via fm; this
        # makes caption/description/category FTS-searchable without a second source.
        search_body = body
        sem = fm.get("x-zj-image-semantics")
        if isinstance(sem, dict):
            search_body += "\n" + " ".join(
                str(sem.get(k, "")) for k in ("caption", "description", "category")
            )
        yield (
            id_, str(rel), str(fm.get("type", "")), str(fm.get("status", "")),
            json.dumps(tags, ensure_ascii=False), _content_hash(body, fm), search_body,
            str(rel),
        )

    for p in sorted(root.rglob("*.csv")):
        rel = p.relative_to(root)
        if any(part.startswith(".") for part in rel.parts):
            continue
        with p.open(newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            for rowno, row in enumerate(reader, start=1):
                id_ = f"{rel}#{rowno}"
                body = " ".join(f"{k}: {v}" for k, v in row.items() if v is not None)
                yield (
                    id_, str(rel), str(row.get("type", "")), "",
                    "[]", _content_hash(body, row), body, str(rel),
                )


def build(root: Path) -> IndexStore:
    """Full rebuild from authority. Derived index is never the source of truth."""
    root = Path(root).resolve()
    path = root / INDEX_NAME
    # keep derived index out of git, same discipline as _core.CACHE_NAME
    gi = root / ".gitignore"
    lines = gi.read_text(encoding="utf-8").splitlines() if gi.is_file() else []
    if INDEX_NAME not in lines:
        lines.append(INDEX_NAME)
        gi.write_text("\n".join(lines) + "\n", encoding="utf-8")

    if path.exists():
        path.unlink()
    con = sqlite3.connect(str(path))
    try:
        con.execute(
            "CREATE TABLE entry (id TEXT PRIMARY KEY, path TEXT, type TEXT, "
            "status TEXT, tags TEXT, content_hash TEXT, body TEXT, source TEXT)"
        )
        con.executemany(
            "INSERT OR REPLACE INTO entry VALUES (?,?,?,?,?,?,?,?)",
            list(_iter_records(root)),
        )
        try:
            con.execute("CREATE VIRTUAL TABLE fts USING fts5(id UNINDEXED, body)")
            con.execute(
                "INSERT INTO fts(id,body) SELECT id,body FROM entry"
            )
        except sqlite3.OperationalError:
            pass  # FTS5 unavailable -> search() falls back to LIKE
        con.commit()
    finally:
        con.close()
    return IndexStore(path)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ns = ap.parse_args()
    s = build(Path(ns.root))
    print(json.dumps({"ok": True, "indexed": len(s.ids())}, ensure_ascii=False))
    s.close()
