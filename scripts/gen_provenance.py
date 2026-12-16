#!/usr/bin/env python3
"""Build-time generator: signed snapshots -> skill-internal provenance manifest.

Repo-side dev tool, NOT shipped with the skill (decision #23 / Plan R3). It reads
the gitignored signed snapshots from the strategic-discuss process zone and
writes a canonical manifest into the skill's own references/ dir so the manifest
travels with the install while the raw snapshots do not.

Each manifest entry carries {file, decision, status, signed_by, signed_at,
sha256}. signed_by/signed_at are inherited from the snapshot top level (the
decisions themselves carry only status/verdict/value). sha256 is computed over
the canonical JSON of the decision object — tampering with any decision value
invalidates the manifest.

Usage: python3 scripts/gen_provenance.py [--repo-root PATH]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

MANIFEST_SCHEMA = "provenance/v1"
DEFAULT_SNAPSHOT_DIR = Path("tmp/skills-outputs/zj-strategic-discuss/slice3")
MANIFEST_REL = Path("skills/productivity/zj-knowledge-bundle/references/provenance.json")


def canonical_sha256(obj) -> str:
    blob = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def build(repo_root: Path) -> dict:
    scripts = repo_root / "skills/productivity/zj-knowledge-bundle/scripts"
    sys.path.insert(0, str(scripts))
    import harness_rules as hr  # noqa: E402

    snap_dir = repo_root / DEFAULT_SNAPSHOT_DIR
    cache: dict[str, dict] = {}
    entries = []
    for rule in hr.seed_rules():
        src = rule["source"]
        filename, key = src["file"], src["decision"]
        if filename not in cache:
            path = snap_dir / filename
            if not path.is_file():
                raise SystemExit(f"missing signed snapshot: {path}")
            cache[filename] = json.loads(path.read_text(encoding="utf-8"))
        snap = cache[filename]
        dec = (snap.get("decisions") or {}).get(key)
        if not isinstance(dec, dict):
            raise SystemExit(f"decision {filename}:{key} not found in snapshot")
        entries.append({
            "file": filename,
            "decision": key,
            "status": dec.get("status"),
            "signed_by": snap.get("signed_by"),
            "signed_at": snap.get("signed_at"),
            "sha256": canonical_sha256(dec),
        })
    return {"schema_version": MANIFEST_SCHEMA, "entries": entries}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", default=str(Path(__file__).resolve().parent.parent))
    args = ap.parse_args()
    repo = Path(args.repo_root).resolve()
    manifest = build(repo)
    out = repo / MANIFEST_REL
    out.write_text(
        json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"wrote {out} ({len(manifest['entries'])} entries)")


if __name__ == "__main__":
    main()
