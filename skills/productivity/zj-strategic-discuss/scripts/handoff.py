#!/usr/bin/env python3
"""Slice 6a — execution handoff: plan-skeleton builder (pure reads).

Turns a 算胜-passed, G6-signed handoff snapshot into a zj-to-plan draft Plan
skeleton. This skill's job ends at 算胜通过 (G6 is only a handoff action); the
Plan is frozen by the Human in zj-to-plan, never here — the skeleton is always
`status: draft`.

Every value acted on comes from handoff-config.json: section order/headings,
which sections map from handoff_contract vs placeholder, placeholder text,
frontmatter fields, closure gate keys/tokens/error codes, log suffixes, topic
naming. Canaries inject values to prove the code reads config, not a hardcoded
copy. No network, no writes, no carrier — pure functions only.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONFIG_PATH = HERE / "handoff-config.json"


class HandoffError(ValueError):
    def __init__(self, code: str, detail: str):
        self.code = code
        super().__init__(f"{code}: {detail}")


def load_config(path: Path | str = CONFIG_PATH) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


# --- closure gate: prove the snapshot is a signed, 算胜-passed handoff ------------
def verify_handoff(signed: dict, config: dict | None = None) -> dict:
    config = config or load_config()
    gate = config["closure_gate"]
    fail = lambda detail: HandoffError(gate["error_code"], detail)
    closure = signed.get("closure")
    if not isinstance(closure, dict):
        raise fail("missing closure block")

    agendas = str(closure.get(gate["all_agendas_key"], ""))
    if gate["required_agenda_marker"] not in agendas:
        raise fail(f"{gate['all_agendas_key']} lacks {gate['required_agenda_marker']!r}")

    # decisions_signed_total is the CUMULATIVE count across the whole discussion,
    # NOT the size of this snapshot's decision map (g5_g6 snapshot carries only
    # G5/G6 decisions but reports the run-total 10). Require a positive cumulative
    # count; require every decision PRESENT in this snapshot to be resolved.
    count = closure.get(gate["decisions_signed_key"])
    dmap = signed.get(gate["decisions_map_key"], {})
    if not isinstance(count, int) or count <= 0:
        raise fail(f"{gate['decisions_signed_key']} missing or non-positive")
    resolved = _all_decisions_resolved(dmap, config)
    if not resolved:
        raise fail("decisions in snapshot not all resolved")

    return {"ok": True, "decisions_in_snapshot": len(dmap), "decisions_signed_total": count}


def _all_decisions_resolved(dmap: dict, config: dict) -> bool:
    """Handoff decisions are {key: {status: 'resolved'}} (slice3 snapshot shape)."""
    status = config["closure_gate"]["all_resolved_status"]
    if not isinstance(dmap, dict) or not dmap:
        return False
    for value in dmap.values():
        if isinstance(value, dict):
            if value.get("status") != status:
                return False
        elif value is not True:
            return False
    return True


# --- topic naming ---------------------------------------------------------------
def validate_topic(topic: str, config: dict | None = None) -> bool:
    config = config or load_config()
    pattern = config["topic_naming"]["pattern"]
    if not re.fullmatch(pattern, topic):
        raise HandoffError(config["topic_naming"]["error_code"],
                           f"topic {topic!r} violates {pattern}")
    return True


# --- skeleton builder: pure, returns text + file layout -------------------------
def build_plan_skeleton(
    signed: dict, topic: str, created: str, config: dict | None = None
) -> dict:
    config = config or load_config()
    verify_handoff(signed, config)
    validate_topic(topic, config)

    contract = signed.get("handoff_contract", {})
    sections = config["sections"]
    for sec in sections:
        if sec.get("required") and sec["source"] == "handoff_contract":
            value = contract.get(sec["key"])
            if not isinstance(value, str) or not value.strip():
                raise HandoffError(config["closure_gate"]["error_code"],
                                   f"handoff_contract missing required section: {sec['key']}")

    title = signed.get("topic", topic)
    fm = config["frontmatter"]
    lines = ["---", f"{fm_key(fm, 'doc-kind')}: {fm.get('doc-kind', 'plan')}",
             f"authority-id: {fm.get('authority-id-prefix', 'plan.')}{topic}",
             f"status: {config['plan_status']}",
             f"created: {created}", "---", "", f"# {title} · Plan", ""]
    lines.append(config["source_approach_note"])
    lines.append("")

    for sec in sections:
        lines.append(f"## {sec['heading']}")
        lines.append("")
        if sec["source"] == "handoff_contract":
            lines.append(contract[sec["key"]].strip())
        else:
            lines.append(config["placeholder"])
        lines.append("")

    body = "\n".join(lines).rstrip() + "\n"
    files = [f"{topic}.md"] + [f"{topic}{suffix}" for suffix in config["log_files"]]
    return {"topic": topic, "md": body, "files": files,
            "status": config["plan_status"], "frozen": False,
            "sections": [s["key"] for s in sections]}


def fm_key(fm: dict, field: str) -> str:
    """Frontmatter field label (identity here, overridable via config future)."""
    return field
