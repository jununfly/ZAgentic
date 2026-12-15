#!/usr/bin/env python3
"""S4 — 固定 raw 的 AB test 评估（节点级召准 + 事实级抽检）。

Authority: b-deterministic-bundle Plan §S4 / V2 / V4 / V5.

The evaluator COMPUTES and REPORTS; it never judges pass/fail and never writes a
threshold. V4 (recall threshold) is explicitly a Human judgment point — Plan
does not pre-fill it, so this module emits `threshold: null` / `calibrated: false`
always. A missing baseline is an error (no fabricated ground truth). Determinism:
a pure function of (envelope, baseline, sample_ids) — no clock, no provider call.
Replay consumes the persisted decisions envelope (V5), never a live provider.
"""
from __future__ import annotations

import json
from pathlib import Path

E_BASELINE = "E_EVAL_BASELINE"
E_ENVELOPE = "E_EVAL_ENVELOPE"

DECISIONS_SCHEMA = "decisions/v1"
BASELINE_SCHEMA = "baseline-decisions/v1"


class EvaluateError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


def load_envelope(path: Path) -> dict:
    """Read a persisted decisions envelope (provider-free, V5 replay source)."""
    p = Path(path)
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise EvaluateError(E_ENVELOPE, f"envelope unreadable: {exc}") from exc
    _check_envelope(data)
    return data


def _check_envelope(env: dict) -> None:
    if not isinstance(env, dict) or env.get("schema_version") != DECISIONS_SCHEMA:
        raise EvaluateError(E_ENVELOPE, "envelope schema_version mismatch")
    if not isinstance(env.get("decisions"), list):
        raise EvaluateError(E_ENVELOPE, "envelope.decisions must be a list")


def _check_baseline(base: dict) -> dict:
    if not isinstance(base, dict) or base.get("schema_version") != BASELINE_SCHEMA:
        raise EvaluateError(E_BASELINE, "baseline schema_version mismatch (no fabricated ground truth)")
    labels = base.get("decisions")
    if not isinstance(labels, dict):
        raise EvaluateError(E_BASELINE, "baseline.decisions must be a mapping")
    return labels


def _verdict_of(env: dict, node_id: str):
    for d in env["decisions"]:
        if d.get("id") == node_id:
            return d.get("verdict")
    return None


def evaluate(env: dict, baseline: dict, *, sample_ids: list[str] | None = None) -> dict:
    """Compute node-level recall + optional fact-level sampling. Pure, no threshold."""
    _check_envelope(env)
    labels = _check_baseline(baseline)

    # node-level: positive = verdict 'keep' in baseline vs in generated decisions
    base_keep = {nid for nid, lab in labels.items()
                 if isinstance(lab, dict) and lab.get("verdict") == "keep"}
    gen_keep = {d.get("id") for d in env["decisions"] if d.get("verdict") == "keep"}
    tp = len(base_keep & gen_keep)
    recall = round(100.0 * tp / len(base_keep), 2) if base_keep else None

    node_level = {
        "true_positive": tp,
        "baseline_positive": len(base_keep),
        "generated_positive": len(gen_keep),
        "recall_pct": recall,
    }

    fact_level = None
    if sample_ids is not None:
        agreed = 0
        for nid in sample_ids:
            lab = labels.get(nid)
            exp = lab.get("verdict") if isinstance(lab, dict) else None
            if exp is not None and _verdict_of(env, nid) == exp:
                agreed += 1
        fact_level = {"sampled": len(sample_ids), "agreed": agreed}

    return {
        "schema_version": "evaluation/v1",
        "experiment": dict(env.get("experiment") or {}),
        "node_level": node_level,
        "fact_level": fact_level,
        # V4: threshold is Human's call; machine never fills it.
        "threshold": None,
        "calibrated": False,
        "threshold_note": "V4 召准率阈值由 Human 在执行期裁定，本评估只报数值不做判定",
    }


def evaluate_ab(envelopes: dict[str, dict], baseline: dict,
                *, sample_ids: list[str] | None = None) -> dict:
    """AB: evaluate each provider envelope against the SAME baseline, side by side."""
    results = {}
    for name, env in sorted(envelopes.items()):
        results[name] = evaluate(env, baseline, sample_ids=sample_ids)
    return {
        "schema_version": "evaluation-ab/v1",
        "providers": results,
        "threshold": None,
        "calibrated": False,
    }
