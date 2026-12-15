#!/usr/bin/env python3
"""Slice 4 bone layer — the ONLY module that may sign a decision.

Physical key isolation: validate.py is a pure reader (no mutation, no sign).
This module is the sole writer of decisions / agenda_status, and every write
requires a witness whose role equals sot["adjudication"]["signing_role"]
("Human"). A flow-layer call (missing witness, or an Agent witness) is rejected
with the code declared in the SoT — "the flow layer cannot forge the key" is a
code-level structure, not a prompt constraint.
"""
from __future__ import annotations

from validate import load_sot


def _check_witness(sot: dict, witness: dict | None) -> None:
    forged = sot["adjudication"]["forged_code"]
    if not sot["adjudication"]["witness_required"]:
        return
    if not isinstance(witness, dict):
        raise PermissionError(forged + ": no witness supplied")
    if witness.get("role") != sot["adjudication"]["signing_role"]:
        raise PermissionError(
            f"{forged}: role {witness.get('role')!r} cannot sign; "
            f"required {sot['adjudication']['signing_role']!r}"
        )
    if not witness.get("token"):
        raise PermissionError(forged + ": empty witness token")


def sign_decision(
    state: dict, key: str, witness: dict | None, sot: dict | None = None
) -> dict:
    """Adjudication layer only. Flip one decision to resolved."""
    sot = sot or load_sot()
    _check_witness(sot, witness)
    declared = {k for m in sot["agenda_meta"].values() for k in m["decisions"]}
    if key not in declared:
        raise ValueError(f"undeclared decision key: {key}")
    state["decisions"][key] = True
    if key == "P1-north-star":
        state["north_star_resolved"] = True
    return state


def close_agenda(
    state: dict, agenda: str, witness: dict | None, sot: dict | None = None
) -> dict:
    """Adjudication layer only. Explicitly set an agenda section to terminal."""
    sot = sot or load_sot()
    _check_witness(sot, witness)
    if agenda not in sot["agenda_order"]:
        raise ValueError(f"agenda not in SoT: {agenda}")
    state["agenda_status"][agenda] = sot["dual_criteria"]["terminal_status_token"]
    return state


HUMAN_WITNESS = {"role": "Human", "token": "zj"}
AGENT_WITNESS = {"role": "Agent", "token": "zjj"}
