#!/usr/bin/env python3
"""build_images_manifest — deterministic images/v1 builder from a LOCAL html file.

Decision #34 (plan.knowledge-bundle-ingest/v2.md D-5): the fetch side silently
drops images, so `images.json` had no producer. This script parses an already
fetched local HTML file and emits an ordered images/v1 manifest. It reads only
the path given on argv: NO network, NO sips, NO Pillow. Parsing a local file is
not "fetching" — the platform-neutral / no-network boundary (decision #26)
stays intact. Schema is unchanged (images/v1 already carries `thumb`).

Usage: build_images_manifest.py <source.html> --out <images.json>
                                [--context-chars N] [--thumb-prefix P]

Exit 0 = manifest written; exit 2 = bad input with `<path>: <problem> -> <fix>`.
Never emits `ERROR:` (audit's sole ownership, decisions #13/#20).
"""
from __future__ import annotations

import argparse
import html as html_mod
import json
import re
import sys
from pathlib import Path

SELF = "build-images-manifest"
SCHEMA = "images/v1"
DEFAULT_CONTEXT = 120
DEFAULT_THUMB_PREFIX = "assets/thumb"

# Tokenizer: tags and text. data-src is extracted per <img ...>; visible text is
# accumulated from non-tag tokens outside <script>/<style> so style attributes
# and inline CSS never pollute the context string.
_TOKEN = re.compile(r"(<!--.*?-->)|(<[^>]+>)|([^<]+)", re.DOTALL)
_ATTR = re.compile(r"""([A-Za-z_:][\w:.-]*)\s*=\s*("([^"]*)"|'([^']*)'|([^\s"'>]+))""", re.DOTALL)
_SKIP_TAGS = {"script", "style"}


def _attrs(tag: str) -> dict[str, str]:
    """Parse attributes from an opening tag, lowercased keys."""
    out: dict[str, str] = {}
    for m in _ATTR.finditer(tag):
        val = m.group(3) if m.group(3) is not None else (
            m.group(4) if m.group(4) is not None else (m.group(5) or "")
        )
        out[m.group(1).lower()] = html_mod.unescape(val)
    return out


def _visible_text(html_text: str) -> list[tuple[int, str]]:
    """Return (position, cleaned visible text) spans, skipping script/style."""
    spans: list[tuple[int, str]] = []
    pos = 0
    skip_depth = 0
    for m in _TOKEN.finditer(html_text):
        raw = m.group(0)
        if m.group(1):  # comment
            pos = m.end()
            continue
        if m.group(2):  # tag
            name_m = re.match(r"<\s*(/?)\s*([A-Za-z][\w-]*)", raw)
            if name_m:
                name = name_m.group(2).lower()
                if name in _SKIP_TAGS:
                    if name_m.group(1) == "/":
                        skip_depth = max(0, skip_depth - 1)
                    elif not raw.rstrip().endswith("/>"):
                        skip_depth += 1
            pos = m.end()
            continue
        if skip_depth == 0 and m.group(3):
            text = re.sub(r"\s+", " ", html_mod.unescape(m.group(3))).strip()
            if text:
                spans.append((pos, text))
        pos = m.end()
    return spans


def _context_for(pos: int, spans: list[tuple[int, str]], limit: int) -> str:
    """Nearest visible text around an image position (never attributes)."""
    before = "".join(t for p, t in spans if p < pos)[-limit:]
    after = "".join(t for p, t in spans if p >= pos)[:limit]
    return (before + " | " + after).strip(" |")[: limit * 2]


def build(html_text: str, *, context_chars: int, thumb_prefix: str) -> dict:
    """Pure function: local html text -> images/v1 dict (no I/O, no clock)."""
    spans = _visible_text(html_text)
    images: list[dict] = []
    for m in _TOKEN.finditer(html_text):
        raw = m.group(0)
        if not m.group(2):
            continue
        if not re.match(r"<\s*img\b", raw, re.IGNORECASE):
            continue
        attrs = _attrs(raw)
        url = attrs.get("data-src") or ""
        if not url:
            continue  # plain src without data-src is out of scope (#34)
        idx = len(images) + 1
        images.append({
            "imgIndex": idx,
            "url": url,
            "context": _context_for(m.start(), spans, context_chars),
            "thumb": f"{thumb_prefix}/img-{idx}.png",
        })
    return {"schema": SCHEMA, "images": images}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog=SELF)
    ap.add_argument("html", help="local HTML file (already fetched; never fetched here)")
    ap.add_argument("--out", required=True, help="output images.json path")
    ap.add_argument("--context-chars", type=int, default=DEFAULT_CONTEXT)
    ap.add_argument("--thumb-prefix", default=DEFAULT_THUMB_PREFIX)
    args = ap.parse_args(argv)

    src = Path(args.html)
    if not src.is_file():
        print(f"{src}: html file missing -> fetch the page first and pass its saved HTML path", file=sys.stderr)
        return 2
    if args.context_chars <= 0:
        print(f"--context-chars: must be positive -> pass N > 0", file=sys.stderr)
        return 2
    try:
        data = build(src.read_text(encoding="utf-8", errors="replace"),
                     context_chars=args.context_chars, thumb_prefix=args.thumb_prefix)
    except OSError as exc:
        print(f"{src}: unreadable ({exc}) -> check file permissions", file=sys.stderr)
        return 2

    out = Path(args.out)
    try:
        if out.parent and not out.parent.exists():
            out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except OSError as exc:
        print(f"{out}: unwritable ({exc}) -> pass a writable --out path", file=sys.stderr)
        return 2
    print(f"{SELF}: wrote {len(data['images'])} image(s) to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
