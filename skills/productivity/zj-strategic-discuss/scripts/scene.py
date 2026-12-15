#!/usr/bin/env python3
"""Slice 5 — checkpoint resolution + scene projection (pure reads).

All thresholds/tokens come from resume-config.json; nothing hardcoded. The
scene is a derived read of the artifact (two docs) — never a second source of
truth. The resume clock is the append-only decision log's LAST entry time,
never a file mtime and never a deletable snapshot; this is canary-locked.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONFIG_PATH = HERE / "resume-config.json"


def load_config(path: Path | str = CONFIG_PATH) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _parse_at(value: str) -> datetime:
    """Parse the append-only decision-log timestamp (ISO-8601, with offset)."""
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


# --- checkpoint resolution: three branches, no AI guessing ----------------------
def resolve_checkpoint(checkpoints: list[dict], config: dict | None = None) -> dict:
    """Three branches: exactly one active -> lock; many -> enumerate facts only;
    zero -> report none. Never auto-picks among multiple candidates."""
    config = config or load_config()
    active_token = config["active_status_token"]
    active = [c for c in checkpoints if c.get("status") == active_token]
    codes = config["branch_codes"]

    if not active:
        return {"branch": "none", "code": codes["none"], "count": 0,
                "candidates": [], "locked_topic": None}

    if len(active) > 1:
        facts = config["candidate_facts"]
        candidates = [
            {k: _fact(c, k, config) for k in facts} for c in active
        ]
        return {"branch": "ambiguous", "code": codes["ambiguous"],
                "count": len(active), "candidates": candidates,
                "locked_topic": None, "requires_human": True}

    only = active[0]
    return {"branch": "single", "code": codes["single"], "count": 1,
            "candidates": [], "locked_topic": only["topic"],
            "requires_human": False}


def _fact(c: dict, key: str, config: dict):
    if key == "last_active":
        log = c.get("decisions_log", [])
        return log[-1]["at"] if log else None
    if key == "open_decisions":
        return sum(1 for v in c.get("decisions", {}).values() if not v)
    return c.get(key)


def lock_checkpoint(resolution: dict, chosen_topic: str, config: dict | None = None) -> dict:
    """Human designation locks one candidate — the only way out of ambiguous."""
    config = config or load_config()
    if resolution["branch"] != "ambiguous":
        raise ValueError("lock only applies to an ambiguous resolution")
    topics = [c["topic"] for c in resolution["candidates"]]
    if chosen_topic not in topics:
        raise ValueError(f"chosen topic not among candidates: {chosen_topic}")
    out = dict(resolution)
    out.update({"branch": "human_choice", "code": config["branch_codes"]["human_choice"],
                "locked_topic": chosen_topic, "requires_human": False})
    return out


# --- resume recognition: deterministic, clock injected by caller ---------------
def resume_kind(checkpoint: dict, now: datetime, config: dict | None = None) -> dict:
    config = config or load_config()
    active = checkpoint.get("status") == config["active_status_token"]
    decisions = checkpoint.get("decisions", {})
    all_resolved = bool(decisions) and all(decisions.values())
    kinds = config["resume_kinds"]
    if not active or all_resolved:
        return {"kind": "not_resumable", "meaning": kinds["not_resumable"]}

    log = checkpoint.get("decisions_log", [])
    if not log:
        return {"kind": "no_decision_record", "meaning": kinds["no_decision_record"]}

    last_at = _parse_at(log[-1]["at"])              # the ONLY clock source
    hours = (now - last_at).total_seconds() / 3600.0
    threshold = config["default_threshold_hours"]
    if hours > threshold:
        return {"kind": "cross_day", "hours": round(hours, 2),
                "threshold_hours": threshold, "meaning": kinds["cross_day"],
                "needs_diff_since": True}
    return {"kind": "interrupted", "hours": round(hours, 2),
            "threshold_hours": threshold, "meaning": kinds["interrupted"],
            "needs_diff_since": False}


# --- scene projection: derived read, no writes, snapshot deletable -------------
def project_scene(checkpoint: dict, now: datetime, config: dict | None = None) -> dict:
    config = config or load_config()
    rk = resume_kind(checkpoint, now, config)
    next_action = config["next_action"].get(rk["kind"], config["next_action"]["other"])
    return {
        "topic": checkpoint["topic"],
        "status": checkpoint.get("status"),
        "current_agenda": checkpoint.get("current_agenda"),
        "open_decisions": _fact(checkpoint, "open_decisions", config),
        "blocker": checkpoint.get("blocker"),
        "resume_kind": rk,
        "next_action": next_action,
        # last_active is read live from the append-only log, not cached.
        "last_active": _fact(checkpoint, "last_active", config),
    }
