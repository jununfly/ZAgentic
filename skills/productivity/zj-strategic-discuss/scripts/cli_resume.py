#!/usr/bin/env python3
"""Slice 5 — `okr resume` CLI entry.

One fixed action -> the scene snapshot is projected into context. No static
"please run status" prompt; the payload is code-derived from the artifact.
Ambiguous checkpoints enumerate facts and require a Human designation; the CLI
never picks one on the AI's behalf.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime

from scene import load_config, resolve_checkpoint, lock_checkpoint, project_scene


def resume(checkpoints: list[dict], now: datetime, chosen: str | None,
           config: dict | None = None) -> dict:
    """Pure: (checkpoints, clock, human choice) -> projected resume payload."""
    config = config or load_config()
    resolution = resolve_checkpoint(checkpoints, config)

    if resolution["branch"] == "none":
        return {"ok": False, "reason": "no_active_checkpoint",
                "resolution": resolution, "scene": None}
    if resolution["branch"] == "ambiguous":
        if chosen is None:
            return {"ok": False, "reason": "requires_human_designation",
                    "resolution": resolution, "scene": None}
        resolution = lock_checkpoint(resolution, chosen, config)

    checkpoint = next(c for c in checkpoints if c["topic"] == resolution["locked_topic"])
    return {"ok": True, "reason": "scene_projected", "resolution": resolution,
            "scene": project_scene(checkpoint, now, config)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="okr resume — project the live scene into context")
    ap.add_argument("checkpoints", help="JSON file: list of checkpoint dicts (the artifacts)")
    ap.add_argument("--now", help="injected clock, ISO-8601 (default: wall clock UTC)")
    ap.add_argument("--chosen", help="Human designation of one topic when ambiguous")
    args = ap.parse_args(argv)

    with open(args.checkpoints, encoding="utf-8") as fh:
        checkpoints = json.loads(fh.read())
    now = datetime.fromisoformat(args.now.replace("Z", "+00:00")) if args.now else \
        datetime.now(__import__("datetime").timezone.utc)
    payload = resume(checkpoints, now, args.chosen)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
