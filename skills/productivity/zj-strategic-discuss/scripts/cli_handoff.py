#!/usr/bin/env python3
"""Slice 6a — `okr handoff`: materialize a draft Plan skeleton from a signed snapshot.

One fixed action turns a 算胜-passed, G6-signed handoff JSON into three files in
the zj-to-plan process zone: <topic>.md (seven sections, status: draft) plus two
empty append-only logs. The Plan is NOT frozen here — the Human confirms and
freezes it in zj-to-plan. Idempotent: existing files are never overwritten
unless --force.

Exit 0 on success; exit 2 on a failed closure gate / bad topic (stderr carries
the error code). Runtime: reads only the input JSON and this skill's own config.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from handoff import HandoffError, build_plan_skeleton, load_config


def materialize(skeleton: dict, out_dir: Path, force: bool = False) -> dict:
    """Write the three files; idempotent unless force. Pure w.r.t. skeleton."""
    out_dir.mkdir(parents=True, exist_ok=True)
    written, skipped = [], []
    md_path = out_dir / f"{skeleton['topic']}.md"
    targets = {p.name: p for p in [md_path] + [out_dir / f for f in skeleton["files"][1:]]}

    for name in skeleton["files"]:
        path = targets[name]
        if path.exists() and not force:
            skipped.append(str(path))
            continue
        content = skeleton["md"] if name.endswith(".md") else ""
        path.write_text(content, encoding="utf-8")
        written.append(str(path))
    return {"written": written, "skipped": skipped}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="okr handoff — draft Plan skeleton from a signed snapshot")
    ap.add_argument("signed", help="G6-signed handoff JSON (e.g. g5_g6_signed.json)")
    ap.add_argument("--topic", required=True, help="plan topic dir/slug (lowercase hyphen)")
    ap.add_argument("--out", required=True, help="target dir, e.g. docs/plans/zj-to-plan/<topic>/")
    ap.add_argument("--created", default="", help="created date (default: from snapshot or blank)")
    ap.add_argument("--force", action="store_true", help="overwrite existing files")
    args = ap.parse_args(argv)

    config = load_config()
    signed = json.loads(Path(args.signed).read_text(encoding="utf-8"))
    created = args.created or str(signed.get("signed_at", ""))[:10]
    try:
        skeleton = build_plan_skeleton(signed, args.topic, created, config)
    except HandoffError as exc:
        sys.stderr.write(f"{exc.code}: {exc.args[0].split(': ', 1)[-1]}\n")
        return 2

    result = materialize(skeleton, Path(args.out), force=args.force)
    print(json.dumps({"ok": True, "status": skeleton["status"],
                      "topic": skeleton["topic"], "sections": skeleton["sections"],
                      **result}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
