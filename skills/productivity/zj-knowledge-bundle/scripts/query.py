#!/usr/bin/env python3
"""P1 — query CLI over the derived content-index.

Reads ONLY the derived index (never scans the authority tree). Expressions:
    type:<value>   tag:<value>   id:<value>   text:<terms>   * (all)
Returns a JSON list of {id, path, type, status, body_snippet}.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import index_store


def run(store: "index_store.IndexStore", expr: str) -> list[dict]:
    expr = (expr or "*").strip()
    if ":" in expr:
        kind, _, value = expr.partition(":")
        kind, value = kind.strip().lower(), value.strip()
    else:
        kind, value = "text", expr

    if kind == "type":
        ids = store.by_type(value)
    elif kind == "tag":
        ids = store.by_tag(value)
    elif kind == "id":
        ids = [value] if value in store.ids() else []
    elif kind == "text":
        ids = store.search(value)
    elif kind == "*":
        ids = store.ids()
    else:
        ids = []

    out = []
    for id_ in ids:
        rec = store.get(id_)
        body = rec.get("body", "")
        out.append({
            "id": id_,
            "path": rec.get("path", ""),
            "type": rec.get("type", ""),
            "status": rec.get("status", ""),
            "body_snippet": body[:160],
        })
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True, help="bundle root (authority tree)")
    ap.add_argument("expr", nargs="?", default="*", help="type:X | tag:X | id:X | text:X | *")
    ap.add_argument("--rebuild", action="store_true", help="rebuild the index before querying")
    ns = ap.parse_args()

    root = Path(ns.root)
    if ns.rebuild or not (root / index_store.INDEX_NAME).exists():
        store = index_store.build(root)
    else:
        store = index_store.IndexStore(root / index_store.INDEX_NAME)
    try:
        print(json.dumps(run(store, ns.expr), ensure_ascii=False, indent=2))
    finally:
        store.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
