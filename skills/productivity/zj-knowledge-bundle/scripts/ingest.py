#!/usr/bin/env python3
"""ingest — register generic-tool-produced clean markdown (+assets) as a
first-class fulltext entry in a bundle.

2026-12-23 three-layer layout: source-raw/{slug}.raw.md + {slug}.assets/ are
the immutable upstream source; opm-finished-products/{topic}/{slug}.fulltext.md
is the recompiled product. Both hash the same canonical prose via
_core.normalize_prose() so verify can detect stale products without false alarms.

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
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _core as C  # noqa: E402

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
        # minimal YAML sources[].url scan (our own writer uses YAML; external may use JSON)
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


def _asset_uri(body: str, slug: str, *, for_fulltext: bool) -> str:
    """Rewrite asset URIs to the entry's own directory (source-raw vs product).

    Raw lives in source-raw/ -> `<slug>.assets/...`;
    fulltext lives in opm-finished-products/{topic}/ -> `../../source-raw/<slug>.assets/...`.
    """
    body = body.replace(f"]({slug}/assets/", f"]({slug}.assets/")
    body = re.sub(
        r"\]\((?:\.\./)*(?:source-raw/)?([^/()]+\.assets/)",
        r"](\1",
        body,
    )
    if for_fulltext:
        body = body.replace(f"]({slug}.assets/", f"](../../{C.SOURCE_DIR}/{slug}.assets/")
    return body


def _default_topic(root: Path) -> str:
    try:
        topics = C.load_config(root).get("topics") or []
    except Exception:
        topics = []
    if not topics:
        raise ValueError("no topic in .zj-knowledge-bundle.json -> pass --topic explicitly")
    return str(topics[0])


def main() -> int:
    try:
        ap = argparse.ArgumentParser(prog="ingest")
        ap.add_argument("--repo-root", required=True)
        ap.add_argument("--url")
        ap.add_argument("--fulltext")
        ap.add_argument("--assets")
        ap.add_argument("--slug")
        ap.add_argument("--topic", help="topic dir under opm-finished-products/ (default: first config topic)")
        ap.add_argument("--emit-raw", action="store_true",
                        help=f"also write {C.SOURCE_DIR}/<slug>.raw.md (source layer, decision #30)")
        ap.add_argument("--from-raw", metavar="RAW_ID",
                        help=f"rebuild fulltext from an existing {C.SOURCE_DIR}/ entry (decision #31)")
        ap.add_argument("--raw-ref", metavar="RAW_ID", help="bind fulltext to a raw source in its meta block")
        ns = ap.parse_args()

        root = Path(ns.repo_root).resolve()
        if not root.is_dir():
            print("--repo-root: not a directory -> pass an existing bundle root", file=sys.stderr)
            return 2
        topic = ns.topic or _default_topic(root)
        source_dir = root / C.SOURCE_DIR
        _mkdir(source_dir)

        # Mode: --from-raw — rebuild fulltext from the raw source entry.
        if ns.from_raw:
            raw_id = C.normalize_raw_id(ns.from_raw)
            raw_path = root / f"{raw_id}.md"
            if not raw_path.is_file():
                print(f"{raw_id}: raw entry not found -> check the raw_ref path", file=sys.stderr)
                return 2
            body = C.normalize_prose(raw_path.read_text(encoding="utf-8"))
            slug = ns.slug or Path(raw_id).name.replace(".raw", "")
            body = _asset_uri(body, slug, for_fulltext=True)
            url = ns.url or existing_source_url(raw_path) or ""
            raw_ref = ns.raw_ref or raw_id
        else:
            if not ns.fulltext or not ns.url:
                print("--url and --fulltext are required unless --from-raw is given", file=sys.stderr)
                return 2
            fulltext = Path(ns.fulltext).resolve()
            if not fulltext.is_file():
                print(f"{ns.fulltext}: fulltext file missing -> point --fulltext at the cleaned markdown", file=sys.stderr)
                return 2
            raw_body = fulltext.read_text(encoding="utf-8")
            if not raw_body.strip():
                print(f"{ns.fulltext}: fulltext empty -> re-run the fetch", file=sys.stderr)
                return 2
            slug = ns.slug or slug_from_url(ns.url)
            url = ns.url
            raw_ref = ns.raw_ref or f"{C.SOURCE_DIR}/{slug}.raw"
            raw_body = _asset_uri(raw_body, slug, for_fulltext=False)
            body = _asset_uri(C.normalize_prose(raw_body), slug, for_fulltext=True)
            now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
            src_head = {
                "type": "source-raw",
                "sources": [{"id": f"src-{slug}", "url": url}],
                "generated": {"at": now, "by": BY},
                "stale_after": "365d",
            }
            raw_text = (
                f"---\n{_fm(src_head)}\n---\n\n> 原始物料（源）\n"
                f"> url: {url}\n\n{raw_body}"
            )
            if ns.emit_raw:
                raw_entry = source_dir / f"{slug}.raw.md"
                raw_entry.write_text(raw_text, encoding="utf-8")
                print(f"emitted raw: {raw_entry.relative_to(root)}")

        product_dir = root / C.PRODUCT_DIR / topic
        _mkdir(product_dir, parents=True)
        entry = product_dir / f"{slug}.fulltext.md"
        if entry.is_file() and not ns.from_raw:
            prior = existing_source_url(entry)
            if prior and prior != url and not ns.slug:
                print(
                    f"{entry}: slug '{slug}' already used by a different URL ({prior}) -> pass --slug explicitly",
                    file=sys.stderr,
                )
                return 2

        if ns.assets:
            assets_src = Path(ns.assets).resolve()
            if not assets_src.is_dir():
                print(f"{ns.assets}: assets dir missing -> pass an existing directory", file=sys.stderr)
                return 2
            assets_dst = source_dir / f"{slug}.assets"
            _mkdir(assets_dst)
            for f in sorted(assets_src.rglob("*")):
                if f.is_file():
                    rel = f.relative_to(assets_src)
                    target = assets_dst / rel
                    _mkdir(target.parent, parents=True)
                    shutil.copyfile(f, target)

        now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        # sha256 binds the canonical source prose (design Amendment §B), never
        # fulltext-relative asset URIs — otherwise verify reports false STALE.
        sha = hashlib.sha256(C.normalize_prose(body).encode("utf-8")).hexdigest()
        head = {
            "type": "source-fulltext",
            "sources": [{"id": f"src-{slug}", "url": url}],
            "generated": {"at": now, "by": BY},
            "stale_after": "365d",
        }
        meta = f"> source ingest\n> url: {url}\n> fetched_at: {now}\n> sha256: {sha}\n"
        meta += f"> raw_ref: {raw_ref}\n\n"
        entry.write_text(f"---\n{_fm(head)}\n---\n\n{meta}{body}\n", encoding="utf-8")
        print(f"ingested: {entry.relative_to(root)}")
        return 0
    except Exception as exc:  # runtime exception -> exit 2, no ERROR: token
        print(f"ingest runtime exception: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
