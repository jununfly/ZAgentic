#!/usr/bin/env python3
"""check_input — preflight a generic-tool-produced material dir before ingest.

Mechanical failures (missing/empty/unreadable input, invalid frontmatter-ready
shape) => exit 2 with a per-item `<path>: <problem> -> <fix>` hint on stderr,
NEVER the `ERROR:` token (that is audit's sole ownership, decision #13/#20).
Semantic items (which images are meaningful, whether text was truncated) are
advisory only: printed to stdout as a 待确认 checklist, never a failure.

exit 0 = no mechanical failure; exit 2 = mechanical failure or runtime error.
No network, no writes, no material mutation. Runtime-closure safe: reads only
the material path given on argv.
"""
from __future__ import annotations

import sys
from pathlib import Path


SELF = "check-input"
IMAGES_SCHEMA = "images/v1"
IMG_REQUIRED = ("imgIndex", "url", "context", "thumb")


def _images_hints(material: Path) -> list[str]:
    """Mechanical validation of the optional images.json manifest (#32)."""
    import json
    p = material / "images.json"
    if not p.exists():
        return []  # text-only article: no images to annotate
    hints: list[str] = []
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        return [f"{p}: images.json unreadable ({exc}) -> regenerate a valid images/v1 manifest"]
    if not isinstance(data, dict) or data.get("schema") != IMAGES_SCHEMA:
        return [f"{p}: schema must be '{IMAGES_SCHEMA}' -> set schema field to images/v1"]
    images = data.get("images")
    if not isinstance(images, list):
        return [f"{p}: images must be a list -> provide an images array (empty ok for text-only)"]
    seen: set = set()
    for i, img in enumerate(images):
        if not isinstance(img, dict):
            hints.append(f"{p}: images[{i}] not an object -> provide an image record")
            continue
        for key in IMG_REQUIRED:
            if key not in img or img[key] in (None, ""):
                hints.append(
                    f"{p}: images[{i}].{key} missing -> add {key} from the fetched image metadata"
                )
        idx = img.get("imgIndex")
        if idx in seen:
            hints.append(f"{p}: duplicate imgIndex {idx} -> assign a unique #imgIndex per image")
        seen.add(idx)
    return hints


def _mechanical(material: Path) -> list[str]:
    """Return list of `<path>: <problem> -> <fix>` hints (empty = clean)."""
    hints: list[str] = []
    if not material.exists() or not material.is_dir():
        return [f"{material}: material dir missing -> create it and place clean markdown + assets"]
    fulltext = material / "fulltext.md"
    if not fulltext.is_file():
        hints.append(
            f"{fulltext}: required fulltext.md missing -> have the generic tool write cleaned markdown to fulltext.md"
        )
    elif fulltext.stat().st_size == 0 or not fulltext.read_text(encoding="utf-8", errors="replace").strip():
        hints.append(
            f"{fulltext}: fulltext is empty -> re-run the fetch; empty output means the tool failed"
        )
    hints.extend(_images_hints(material))
    return hints


def _semantic(material: Path) -> list[str]:
    """Advisory prompts; never fails the run."""
    notes: list[str] = []
    manifest = material / "images.json"
    if manifest.is_file():
        try:
            import json
            n = len(json.loads(manifest.read_text(encoding="utf-8")).get("images") or [])
            notes.append(f"images.json 含 {n} 张图：请 Human 逐张勾选 A 丢弃 / B 保留 / C 转表格（#32）")
        except Exception:
            pass  # malformed manifest is a mechanical failure, handled above
    fulltext = material / "fulltext.md"
    text = fulltext.read_text(encoding="utf-8", errors="replace") if fulltext.is_file() else ""
    if "图" in text or "image" in text.lower() or "![" in text:
        notes.append("材料含图片引用：请人工确认哪些图有意义、alt 文案是否准确")
    if len(text) < 200:
        notes.append("正文偏短：请人工确认抓取是否被截断")
    return notes


def main(argv: list[str]) -> int:
    if not argv:
        print(f"{SELF}: missing material path -> usage: check-input <material-dir>", file=sys.stderr)
        return 2
    material = Path(argv[0]).resolve()
    hints = _mechanical(material)
    if hints:
        for h in hints:
            print(h, file=sys.stderr)
        return 2
    notes = _semantic(material)
    if notes:
        print(f"{SELF}: 待确认清单（不阻塞，语义判断留 Human/Agent）：")
        for n in notes:
            print(f"  - {n}")
    else:
        print(f"{SELF}: mechanical OK; no pending semantic checks")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
