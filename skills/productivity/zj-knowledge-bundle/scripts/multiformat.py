#!/usr/bin/env python3
"""P6 — html/csv authored-format adapters -> canonical markdown for ingest.

Scope (grilling Q6): html and csv are AUTHORED source formats (Human may author
or edit them). The bundle's entry/node layer stays markdown-only — these adapters
convert to markdown fulltext that feeds the existing `ingest --fulltext` seam.
No new entry type, no change to entries()/nodes() core rules.

- html: strip head/nav/script, extract body text into markdown, pull inline
  base64 images out to an assets dir and remote data-src images into references.
- csv: one row = one entity (Q6), rendered as a canonical markdown table.

Standard library only — no new runtime dependency (skill closure discipline).
"""
from __future__ import annotations

import argparse
import base64
import csv
import io
import json
import re
from html.parser import HTMLParser
from pathlib import Path


class _HtmlToMd(HTMLParser):
    SKIP = {"script", "style", "head", "nav", "footer"}

    def __init__(self, assets_dir: Path | None):
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.assets_dir = assets_dir
        self.img_counter = 0
        self._skip_depth = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in self.SKIP:
            self._skip_depth += 1
            return
        if self._skip_depth:
            return
        if tag in ("h1", "h2", "h3", "h4"):
            level = int(tag[1])
            self.parts.append("\n" + "#" * level + " ")
        elif tag == "p":
            self.parts.append("\n")
        elif tag == "li":
            self.parts.append("\n- ")
        elif tag == "br":
            self.parts.append("\n")
        elif tag == "img":
            self._image(a)

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self._skip_depth = max(0, self._skip_depth - 1)
            return
        if self._skip_depth:
            return
        if tag in ("h1", "h2", "h3", "h4", "p", "li"):
            self.parts.append("\n")

    def handle_data(self, data):
        if not self._skip_depth and data.strip():
            self.parts.append(data)

    def _image(self, attrs):
        src = attrs.get("src") or attrs.get("data-src") or ""
        alt = attrs.get("alt") or "图"
        if not src:
            return
        self.img_counter += 1
        if src.startswith("data:") and ";base64," in src:
            if self.assets_dir is None:
                return
            self.assets_dir.mkdir(parents=True, exist_ok=True)
            header, b64 = src.split(";base64,", 1)
            ext = header.split("/", 1)[-1].split(";", 1)[0] or "png"
            try:
                data = base64.b64decode(b64)
            except Exception:
                return
            name = f"img-{self.img_counter}.{ext}"
            (self.assets_dir / name).write_bytes(data)
            self.parts.append(f"\n![{alt}](assets/{name})\n")
        else:
            self.parts.append(f"\n![{alt}]({src})\n")

    def result(self) -> str:
        text = "".join(self.parts)
        # collapse excessive blank lines
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip() + "\n"


def html_to_markdown(html: str, assets_dir: Path | None = None) -> str:
    p = _HtmlToMd(assets_dir)
    p.feed(html)
    return p.result()


def csv_to_markdown(text: str) -> str:
    if not text.strip():
        return ""
    reader = csv.reader(io.StringIO(text))
    rows = [r for r in reader if any(c.strip() for c in r)]
    if not rows:
        return ""
    header, body = rows[0], rows[1:]
    lines = ["| " + " | ".join(header) + " |",
             "| " + " | ".join("---" for _ in header) + " |"]
    for row in body:
        cells = row + [""] * (len(header) - len(row))
        lines.append("| " + " | ".join(cells[:len(header)]) + " |")
    return "\n".join(lines) + "\n"


def convert(input_path: Path, assets_dir: Path | None = None) -> str:
    input_path = Path(input_path)
    text = input_path.read_text(encoding="utf-8", errors="replace")
    suffix = input_path.suffix.lower()
    if suffix in (".html", ".htm"):
        return html_to_markdown(text, assets_dir=assets_dir)
    if suffix == ".csv":
        return csv_to_markdown(text)
    if suffix == ".md":
        return text
    raise ValueError(f"unsupported authored format: {suffix} (use .html/.htm/.csv/.md)")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True, help="authored source (.html/.htm/.csv/.md)")
    ap.add_argument("--out", required=True, help="output markdown fulltext path")
    ap.add_argument("--assets", help="dir to extract inline images into (html only)")
    ns = ap.parse_args()
    assets = Path(ns.assets) if ns.assets else None
    md = convert(Path(ns.input), assets_dir=assets)
    out = Path(ns.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(md, encoding="utf-8")
    print(json.dumps({"ok": True, "out": str(out), "chars": len(md)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
