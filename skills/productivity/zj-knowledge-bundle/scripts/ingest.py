#!/usr/bin/env python3
"""ingest — register generic-tool-produced clean markdown (+assets) as a
first-class fulltext entry in a bundle.

Decision #25/#29: fulltext is durable (one fact one home); #14: --repo-root is
Human-supplied and never guessed; default derivation is bundle-internal
relative paths only. Never fetches the web, never judges semantics, never
writes absolute paths into tracked files (ADR 0010).

exit 0 = registered; exit 2 = runtime/input failure (no ERROR: token).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

BY = "zj-knowledge-bundle/ingest"


def slug_from_url(url: str) -> str:
    """Derive a slug from the URL last path segment, stripping query/fragment."""
    clean = url.split("?", 1)[0].split("#", 1)[0].rstrip("/")
    seg = clean.rsplit("/", 1)[-1] if "/" in clean else clean
    slug = "".join(c if (c.isalnum() or c in "-_") else "-" for c in seg).strip("-")
    return slug or "article"


def existing_source_url(entry: Path) -> str | None:
    """Read the URL from an existing fulltext entry's frontmatter (JSON/YAML)."""
    text = entry.read_text(encoding="utf-8", errors="replace")
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---", 4)
    if end < 0:
        return None
    fm = text[4:end]
    try:
        data = json.loads(fm)
    except json.JSONDecodeError:
        # minimal YAML sources[].url scan (our own writer uses JSON; external may use YAML)
        for line in fm.splitlines():
            s = line.strip()
            if s.startswith("url:"):
                return s.split(":", 1)[1].strip().strip('"').strip("'")
        return None
    for s in data.get("sources") or []:
        if isinstance(s, dict) and s.get("url"):
            return s["url"]
    return None


def _mkdir(path: Path, *, parents: bool = False) -> None:
    """mkdir that tolerates an existing dir on hosts whose os.mkdir is wrapped
    (sitecustomize raises PermissionError/EEXIST even with exist_ok=True)."""
    if path.is_dir():
        return
    if parents:
        path.mkdir(parents=True)
    else:
        path.mkdir()


def _fm(obj: dict) -> str:
    try:
        import yaml
        return yaml.safe_dump(obj, allow_unicode=True, sort_keys=False).rstrip("\n")
    except ModuleNotFoundError:
        return json.dumps(obj, ensure_ascii=False)


def _body_from_entry(path: Path) -> str:
    """Return the prose body (after frontmatter and > meta block)."""
    text = path.read_text(encoding="utf-8")
    body = text
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end >= 0:
            body = text[end + 4:].lstrip("\n")
    lines = body.splitlines()
    while lines and (lines[0].startswith(">") or not lines[0].strip()):
        lines.pop(0)
    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    try:
        ap = argparse.ArgumentParser(prog="ingest")
        ap.add_argument("--repo-root", required=True)
        ap.add_argument("--url")
        ap.add_argument("--fulltext")
        ap.add_argument("--assets")
        ap.add_argument("--slug")
        ap.add_argument("--emit-raw", action="store_true", help="also write sources/<slug>.raw.md (source layer, decision #30)")
        ap.add_argument("--from-raw", metavar="RAW_ID", help="rebuild fulltext from an existing source-raw entry (decision #31)")
        ap.add_argument("--raw-ref", metavar="RAW_ID", help="bind fulltext to a raw source in its meta block")
        ns = ap.parse_args()

        root = Path(ns.repo_root).resolve()
        if not root.is_dir():
            print("--repo-root: not a directory -> pass an existing bundle root", file=sys.stderr)
            return 2
        sources = root / "sources"
        _mkdir(sources)

        # Mode: --from-raw — rebuild fulltext from the raw source entry.
        if ns.from_raw:
            raw_path = root / f"{ns.from_raw}.md"
            if not raw_path.is_file():
                print(f"{ns.from_raw}: raw entry not found -> check the raw_ref path", file=sys.stderr)
                return 2
            body = _body_from_entry(raw_path)
            slug = ns.slug or Path(ns.from_raw).name.replace(".raw", "")
            url = ns.url or existing_source_url(raw_path) or ""
            raw_ref = ns.raw_ref or ns.from_raw
        else:
            if not ns.fulltext or not ns.url:
                print("--url and --fulltext are required unless --from-raw is given", file=sys.stderr)
                return 2
            fulltext = Path(ns.fulltext).resolve()
            if not fulltext.is_file():
                print(f"{ns.fulltext}: fulltext file missing -> point --fulltext at the cleaned markdown", file=sys.stderr)
                return 2
            body = fulltext.read_text(encoding="utf-8")
            if not body.strip():
                print(f"{ns.fulltext}: fulltext empty -> re-run the fetch", file=sys.stderr)
                return 2
            slug = ns.slug or slug_from_url(ns.url)
            url = ns.url
            raw_ref = ns.raw_ref

        entry = sources / f"{slug}.fulltext.md"
        if entry.is_file() and not ns.from_raw:
            prior = existing_source_url(entry)
            if prior and prior != url and not ns.slug:
                print(
                    f"{entry}: slug '{slug}' already used by a different URL ({prior}) -> pass --slug explicitly",
                    file=sys.stderr,
                )
                return 2

        # Source layer: write the lightly-cleaned material as a legal source-raw entry.
        if ns.emit_raw and not ns.from_raw:
            src_head = {
                "type": "source-raw",
                "sources": [{"id": f"src-{slug}", "url": url}],
                "generated": {"at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(), "by": BY},
                "stale_after": "365d",
            }
            raw_entry = sources / f"{slug}.raw.md"
            raw_entry.write_text(
                f"---\n{_fm(src_head)}\n---\n\n# 原始物料（源）\n\n> url: {url}\n\n{body}",
                encoding="utf-8",
            )
            print(f"emitted raw: {raw_entry.relative_to(root)}")

        if ns.assets:
            assets_src = Path(ns.assets).resolve()
            if not assets_src.is_dir():
                print(f"{ns.assets}: assets dir missing -> pass an existing directory", file=sys.stderr)
                return 2
            assets_dst = sources / slug / "assets"
            _mkdir(assets_dst, parents=True)
            for f in sorted(assets_src.rglob("*")):
                if f.is_file():
                    rel = f.relative_to(assets_src)
                    target = assets_dst / rel
                    _mkdir(target.parent, parents=True)
                    shutil.copyfile(f, target)

        now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        sha = hashlib.sha256(body.encode("utf-8")).hexdigest()
        head = {
            "type": "source-fulltext",
            "sources": [{"id": f"src-{slug}", "url": url}],
            "generated": {"at": now, "by": BY},
            "stale_after": "365d",
        }
        meta = f"> source ingest\n> url: {url}\n> fetched_at: {now}\n> sha256: {sha}\n"
        if raw_ref:
            meta += f"> raw_ref: {raw_ref}\n"
        meta += "\n"
        entry.write_text(f"---\n{_fm(head)}\n---\n\n{meta}{body}", encoding="utf-8")
        print(f"ingested: {entry.relative_to(root)}")
        return 0
    except Exception as exc:  # runtime exception -> exit 2, no ERROR: token
        print(f"ingest runtime exception: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
