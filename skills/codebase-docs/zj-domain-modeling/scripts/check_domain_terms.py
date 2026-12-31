#!/usr/bin/env python3
"""Audit signal: domain terms defined in glossary format but absent from the SSOT.

`ZJ-CONTEXT.md` is the project glossary. When a doc defines a term using the
canonical shape from CONTEXT-FORMAT.md — a bold `**Term**:` heading followed by
an `_Avoid_:` line — but never registers it in the glossary, the vocabulary has
drifted. This checker surfaces that drift as an audit signal.

Signal-only by design: a finding never changes the exit code, never emits an
ERROR code, writes no files, and is not wired into any CI gate. A Human decides
whether to register the term (or retire the local definition). Run from a
target repo root, or pass `--root`; the checker reads only markdown under that
root — it never reaches back into the skill install or the source repo.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SIGNAL = "UNREGISTERED_DOMAIN_TERM"
GLOSSARY_NAME = "ZJ-CONTEXT.md"
CONTEXT_MAP_NAME = "ZJ-CONTEXT-MAP.md"

# A definition is a bold heading terminated by ':' (the CONTEXT-FORMAT shape)
# followed, within a short lookahead, by an `_Avoid_:` line. Plain bold prose
# ("**Goal**: Give your agent ...") is deliberately not enough: requiring the
# _Avoid_ line keeps this an audit signal instead of a bombardment of labels.
TERM_RE = re.compile(r"^\*\*([^*\n]+?)\*\*\s*(?::|—|-)", re.M)
AVOID_RE = re.compile(r"^\s*_Avoid_:\s*(.*)$")
FENCE_RE = re.compile(r"^\s*(```|~~~)")

SKIP_DIRS = {".git", ".workbuddy", ".claude", ".codex", "node_modules", "tmp", "__pycache__"}
# Format/template pages contain illustrative terms (e.g. `Order` in the
# domain-modeling format page). They teach the shape, they do not assert the
# target project's vocabulary.
FORMAT_NAMES = {"context-format.md", "glossary-format.md"}
TEMPLATE_SUFFIXES = ("-format.md", "-template.md")
# Process material is transient by contract (ADR 0010, one-directional
# coupling): a term conceived in a plan is not yet a durable domain term.
PROCESS_PREFIXES = ("docs/plans/", "docs/specs/", "docs/debriefs/", "docs/burn/")

LOOKAHEAD = 6


def _rel(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def _iter_markdown(root: Path):
    for path in sorted(root.rglob("*.md")):
        rel = _rel(path, root)
        parts = path.relative_to(root).parts
        if any(part in SKIP_DIRS or part in {"tests", "fixtures"} for part in parts[:-1]):
            continue
        if rel.startswith(PROCESS_PREFIXES):
            continue
        lower = path.name.lower()
        if lower in FORMAT_NAMES or lower.endswith(TEMPLATE_SUFFIXES):
            continue
        yield path, rel


def _glossary_terms(text: str) -> set[str]:
    return {
        match.group(1).strip().casefold()
        for match in TERM_RE.finditer(text)
        if match.group(1).strip()
    }


def _mask_fences(lines: list[str]) -> list[bool]:
    """True for lines inside a fenced code block (fence lines included)."""
    masked = []
    fence = None
    for line in lines:
        mark = FENCE_RE.match(line)
        if mark:
            token = mark.group(1)
            if fence is None:
                fence = token
            elif token == fence:
                fence = None
            masked.append(True)
            continue
        masked.append(fence is not None)
    return masked


def _definitions(lines: list[str], masked: list[bool]):
    """Yield (index, term, avoid_text) for canonical glossary entries."""
    for idx, line in enumerate(lines):
        if masked[idx]:
            continue
        match = TERM_RE.match(line)
        if not match:
            continue
        term = match.group(1).strip()
        for nxt in range(idx + 1, min(idx + 1 + LOOKAHEAD, len(lines))):
            if masked[nxt] or lines[nxt].lstrip().startswith("#"):
                break
            avoid = AVOID_RE.match(lines[nxt])
            if avoid:
                yield idx + 1, term, avoid.group(1).strip()
                break
            # A second term heading closes the previous definition's window;
            # its _Avoid_ line must not be credited to the first term.
            if TERM_RE.match(lines[nxt]):
                break


def scan(root: Path) -> dict:
    """Read-only scan; returns a JSON-serializable report.

    Raises FileNotFoundError when the glossary SSOT is absent — a usage error,
    not a signal (callers must not mistake a missing input for a clean run).
    """
    root = Path(root).resolve()
    glossary_path = root / GLOSSARY_NAME
    if not glossary_path.is_file():
        raise FileNotFoundError(f"missing glossary SSOT: {GLOSSARY_NAME} in {root}")

    known = _glossary_terms(glossary_path.read_text(encoding="utf-8"))
    signals: list[dict] = []
    scanned = 0
    for path, rel in _iter_markdown(root):
        if path.name == GLOSSARY_NAME or path.name == CONTEXT_MAP_NAME:
            continue
        scanned += 1
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        masked = _mask_fences(lines)
        for line_no, term, avoid in _definitions(lines, masked):
            if term.casefold() in known:
                continue
            signals.append(
                {
                    "code": SIGNAL,
                    "term": term,
                    "file": rel,
                    "line": line_no,
                    "avoid": avoid,
                }
            )
    return {
        "signal_only": True,
        "root": str(root),
        "glossary_terms": len(known),
        "scanned_files": scanned,
        "signals": signals,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=".", help="target project root (default: cwd)")
    parser.add_argument("--json", action="store_true", help="emit JSON instead of text")
    args = parser.parse_args(argv)

    try:
        report = scan(Path(args.root))
    except FileNotFoundError as exc:
        print(f"usage error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for item in report["signals"]:
            print(f"{SIGNAL} {item['file']}:{item['line']} {item['term']} (avoid: {item['avoid']})")
        print(
            f"scanned={report['scanned_files']} glossary_terms={report['glossary_terms']} "
            f"signals={len(report['signals'])} — audit signal only (exit 0)"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
