#!/usr/bin/env python3
"""P5 — image semantics: AI drafts in scratch, Human confirms into source.

Two-layer boundary (zj grilling 2026-12-22 Q2=B):
- DECISION layer (A/B/C — how an image is treated) stays Human-only. This module
  NEVER touches A/B/C or the decision string.
- DESCRIPTION layer (caption/description/category — what an image shows) may be
  AI-drafted in scratch, but lands in the authority source ONLY after a Human
  confirmation carrying a mandatory `reviewed_by`.

An unconfirmed draft never appears in the source frontmatter. Drafts live in the
bundle-external material dir and are discarded with it.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

_DRAFT_RE = re.compile(r"^image-semantics-draft-(\d+)\.json$")
_FM_RE = re.compile(r"^---\n(.*?)\n---(?:\n|$)", re.DOTALL)
SEM_FIELD = "x-zj-image-semantics"
SEM_KEYS = ("caption", "description", "category", "reviewed_by")


class UnconfirmedDraft(Exception):
    """Raised when confirmation lacks reviewed_by or the draft is missing."""


def draft_path(scratch: Path, img_index: int) -> Path:
    return Path(scratch) / f"image-semantics-draft-{img_index}.json"


def write_draft(scratch: Path, img_index: int, semantics: dict) -> Path:
    """AI writes a description draft to scratch. No reviewed_by, no source write."""
    scratch = Path(scratch)
    scratch.mkdir(parents=True, exist_ok=True)
    p = draft_path(scratch, img_index)
    draft = {k: semantics.get(k, "") for k in ("caption", "description", "category")}
    draft["imgIndex"] = img_index
    draft["reviewed_by"] = None  # AI never confirms
    p.write_text(json.dumps(draft, ensure_ascii=False, indent=2), encoding="utf-8")
    return p


def read_draft(scratch: Path, img_index: int) -> dict:
    p = draft_path(scratch, img_index)
    if not p.is_file():
        raise UnconfirmedDraft(f"no draft for imgIndex {img_index} at {p}")
    return json.loads(p.read_text(encoding="utf-8"))


def confirm_into_source(root: Path, scratch: Path, img_index: int, confirmation: dict) -> Path:
    """Land a Human-confirmed semantic into the target source entry frontmatter.

    `confirmation` must carry a non-empty `reviewed_by` and a `target_id` (the
    entry id to annotate, normally the B-class source entry). Missing either ->
    UnconfirmedDraft, source untouched, draft preserved.
    """
    root = Path(root).resolve()
    read_draft(scratch, img_index)  # a draft must exist
    reviewed_by = confirmation.get("reviewed_by")
    if not reviewed_by:
        raise UnconfirmedDraft("reviewed_by is mandatory — an AI draft cannot self-confirm")
    target_id = confirmation.get("target_id")
    if not target_id:
        raise UnconfirmedDraft("target_id is mandatory — which source entry to annotate")
    # resolve target entry by id
    targets = [e for e in C_entries(root) if e["id"] == target_id]
    if not targets:
        raise UnconfirmedDraft(f"target_id {target_id} not found in bundle")
    entry_path = targets[0]["path"]
    text = entry_path.read_text(encoding="utf-8")
    m = _FM_RE.match(text)
    if not m:
        raise UnconfirmedDraft(f"target {target_id} has no frontmatter")
    fm_text, rest = m.group(1), text[m.end():]
    # Frontmatter may be single-line JSON or multi-line YAML. Parse + re-dump as
    # one mapping (never append a YAML block after a JSON object — that breaks
    # YAML parsing). Field order is not authority; the parsed mapping is.
    import json as _json
    import yaml
    stripped = fm_text.strip()
    if stripped.startswith("{"):
        fm = _json.loads(stripped)
    else:
        fm = yaml.safe_load(stripped) or {}
    if not isinstance(fm, dict):
        raise UnconfirmedDraft(f"target {target_id} frontmatter is not a mapping")
    fm[SEM_FIELD] = {k: str(confirmation.get(k, "")) for k in SEM_KEYS}
    new_fm = yaml.safe_dump(fm, allow_unicode=True, sort_keys=False).rstrip("\n")
    entry_path.write_text(f"---\n{new_fm}\n---\n{rest}", encoding="utf-8")
    return entry_path


def C_entries(root: Path):
    """Local import to avoid a module-level cycle in some load orders."""
    import _core
    return _core.entries(root)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--img", type=int, required=True)
    ap.add_argument("--draft-scratch", required=True)
    ap.add_argument("--confirm", action="store_true", help="land confirmed semantics")
    ap.add_argument("--reviewed-by")
    ap.add_argument("--target-id")
    ap.add_argument("--caption", default="")
    ap.add_argument("--description", default="")
    ap.add_argument("--category", default="")
    ns = ap.parse_args()
    if ns.confirm:
        p = confirm_into_source(Path(ns.root), Path(ns.draft_scratch), ns.img, {
            "caption": ns.caption, "description": ns.description, "category": ns.category,
            "reviewed_by": ns.reviewed_by, "target_id": ns.target_id,
        })
        print(json.dumps({"ok": True, "landed": str(p)}, ensure_ascii=False))
    else:
        p = write_draft(Path(ns.draft_scratch), ns.img, {
            "caption": ns.caption, "description": ns.description, "category": ns.category,
        })
        print(json.dumps({"ok": True, "draft": str(p)}, ensure_ascii=False))
