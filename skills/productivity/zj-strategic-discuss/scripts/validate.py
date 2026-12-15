#!/usr/bin/env python3
"""Slice 4 bone layer — read-only validator for the strategic-discuss method.

Everything the validator acts on is read from method-sot.json: agenda order,
decision keys, thresholds, status tokens, diagnostic codes. Nothing is
hardcoded. Every public function is a pure read over (state, sot): it never
mutates its inputs and never writes a decision or a status (the signing key
lives in adjudication.py, a different module, guarded by a Human witness).

The five state variables are *derived* from the artifact state; no second
source of truth is stored. Mirrors the design doc's "产物即状态机".
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOT_PATH = HERE / "method-sot.json"


def load_sot(path: Path | str = SOT_PATH) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


# --- five state variables: derived from the artifact state, never stored --------
def read_state_variables(state: dict, sot: dict) -> dict:
    decisions = state["decisions"]
    alignment = f"{sum(bool(v) for v in decisions.values())}/{len(decisions)}"
    ns_token = "resolved" if state["north_star_resolved"] else "unresolved"
    suan = state["suan_sheng"]
    suan_health = (
        f"red={suan['red_lines']} doubts={suan['doubts']} rounds={suan['rounds']}"
    )
    return {
        "alignment": alignment,
        "north_star": ns_token,
        "dri_coverage": state["dri_coverage"],
        "suan_sheng_health": suan_health,
        "tension": state["tension"],
    }


def _decisions_signed_for(state: dict, sot: dict, agenda: str) -> bool:
    keys = sot["agenda_meta"][agenda]["decisions"]
    decisions = state["decisions"]
    return all(decisions.get(k, False) for k in keys)


# --- dual criteria: BOTH conditions, read from SoT -------------------------------
def dual_criteria(state: dict, sot: dict) -> tuple[bool, bool, bool]:
    dc = sot["dual_criteria"]
    closed_token = dc["terminal_status_token"]
    agenda = state["current_agenda"]
    key_signed = _decisions_signed_for(state, sot, agenda)
    agenda_closed = state["agenda_status"].get(agenda) == closed_token
    return (key_signed and agenda_closed, key_signed, agenda_closed)


# --- Thought: deterministic routing table, never free inference -----------------
_TRIGGER = {
    "participants_not_declared": lambda s, so: not s["participants_declared"],
    "upstream_decisions_unresolved": lambda s, so: (
        not s["north_star_resolved"]
        or not _decisions_signed_for(s, so, s["current_agenda"])
    ),
    "dri_coverage_incomplete": lambda s, so: (
        s["dri_coverage"] < so["route_thresholds"]["dri_coverage_min"]
    ),
    "suan_sheng_redline_fail": lambda s, so: (
        s["suan_sheng"]["red_lines"] != "pass"
    ),
    "doubts_exceed_limit": lambda s, so: (
        s["suan_sheng"]["doubts"] > so["route_thresholds"]["doubts_max"]
    ),
    # F-12: ADVANCE is only legal when BOTH dual-criteria conditions hold, so the
    # route can never contradict the convergence gate.
    # F-12: once the five gates are clear but the dual criteria is unmet
    # (e.g. decisions signed but agenda not explicitly closed), HOLD rather
    # than fall through with no route or advance past a closed gate.
    "gate_not_satisfied": lambda s, so: not dual_criteria(s, so)[0],
    "all_pass_and_agenda_closed": lambda s, so: dual_criteria(s, so)[0],
}


def thought(state: dict, sot: dict) -> dict:
    """Deterministic: first matching route in SoT order. Pure read."""
    variables = read_state_variables(state, sot)
    for rule in sot["routes"]:
        trigger = rule["trigger"]
        if trigger not in _TRIGGER:
            raise ValueError(f"unknown trigger in SoT: {trigger}")
        if _TRIGGER[trigger](state, sot):
            return {
                "route": rule["id"],
                "action": rule["action"],
                "variables": variables,
            }
    raise ValueError("no route matched; SoT route table is not exhaustive")


# --- validate: emit diagnostics from the SoT's closed code set -------------------
def validate(state: dict, sot: dict | None = None) -> list[dict]:
    sot = sot or load_sot()
    codes = set(sot["diagnostic_codes"])
    out: list[dict] = []

    def emit(code: str, detail: str) -> None:
        if code not in codes:
            raise ValueError(f"diagnostic code not declared in SoT: {code}")
        out.append({"code": code, "detail": detail})

    # schema presence (fields and suan_sheng sub-fields all come from SoT)
    for field in sot["schema_fields"]["required_top_level"]:
        if field not in state:
            emit("E_SCHEMA_FIELD_MISSING", f"missing top-level field: {field}")
    suan = state.get("suan_sheng", {})
    for field in sot["schema_fields"]["required_suan_sheng"]:
        if field not in suan:
            emit("E_SCHEMA_FIELD_MISSING", f"missing suan_sheng field: {field}")
    if out:
        return out  # cannot safely derive further

    agenda = state["current_agenda"]
    if agenda not in sot["agenda_order"]:
        emit("E_AGENDA_NOT_IN_SOT", f"current_agenda not in SoT: {agenda}")
        return out

    # no undeclared decision keys / downstream section names (id closure)
    declared_decisions = {
        k for meta in sot["agenda_meta"].values() for k in meta["decisions"]
    }
    for k in state["decisions"]:
        if k not in declared_decisions:
            emit("E_DECISION_KEY_UNDECLARED", f"undeclared decision key: {k}")
    declared_sections = {
        sec for meta in sot["agenda_meta"].values()
        for sec in meta["downstream_sections"]
    }
    for sec in state["downstream_sections"]:
        if sec not in declared_sections:
            emit("E_DOWNSTREAM_SECTION_UNKNOWN", f"unknown downstream section: {sec}")

    # dual criteria — both conditions, reported separately
    ok, key_ok, agenda_ok = dual_criteria(state, sot)
    if not key_ok:
        emit("E_DUAL_DECISIONS_UNSIGNED", f"{agenda}: decisions not all signed")
    if not agenda_ok:
        emit(
            "E_DUAL_AGENDA_NOT_TERMINAL",
            f"{agenda}: section status not explicitly "
            f"{sot['dual_criteria']['terminal_status_token']}",
        )

    # upstream-not-aligned forbids pushing downstream
    if not _decisions_signed_for(state, sot, agenda):
        for sec in sot["agenda_meta"][agenda]["downstream_sections"]:
            content = state["downstream_sections"].get(sec, "")
            if content not in ("", None):
                emit(
                    "E_UPSTREAM_NOT_ALIGNED",
                    f"{agenda} unresolved but downstream section {sec} is non-empty",
                )

    # F-12: Thought route must not contradict the gate
    route = thought(state, sot)
    if route["route"] == "ADVANCE" and not ok:
        emit("E_ROUTE_GATE_CONTRADICTION", "Thought said ADVANCE while gate is closed")

    # suan-sheng hard limits
    if suan["doubts"] > sot["route_thresholds"]["doubts_max"]:
        emit(
            "E_DOUBTS_EXCEEDED",
            f"doubts={suan['doubts']} > {sot['route_thresholds']['doubts_max']}",
        )
    if suan["rounds"] > sot["route_thresholds"]["rounds_max"]:
        emit(
            "E_ROUNDS_EXCEEDED",
            f"rounds={suan['rounds']} > {sot['route_thresholds']['rounds_max']} "
            "(must go to Human, never auto-relax)",
        )
    return out


def is_admissible(state: dict, sot: dict | None = None) -> bool:
    """A state may advance only when there are zero blocking diagnostics."""
    return not validate(state, sot)


# --- purity self-guard (used by the canary test) ---------------------------------
def snapshot(state: dict, sot: dict) -> tuple[dict, dict]:
    return copy.deepcopy(state), copy.deepcopy(sot)
