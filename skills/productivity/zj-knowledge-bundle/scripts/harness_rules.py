#!/usr/bin/env python3
"""S3 — 首批 Harness 规则库（从 Human 基线 decisions 提取，每条可追溯）。

Authority: b-deterministic-bundle Plan §S3 / V3.

A Harness rule is Human knowledge distilled into a reusable judgment rule. The
machine NEVER invents a rule: every seed rule anchors a real decision in a real
signed snapshot (`source = {file, decision}`), and `validate_traceability`
mechanically rejects a rule whose source cannot be resolved to a `resolved`
decision. This is the "no fabricated rules" invariant (V3): rules are
reference-style projections of Human judgments, not model output.

Shape is S2-compatible: each rule carries `id` + `rule` (plus provenance fields),
so it can be passed straight into ProviderInput.harness_rules.
"""
from __future__ import annotations

import json
from pathlib import Path

E_UNTRACEABLE = "E_HARNESS_UNTRACEABLE"
E_SCHEMA = "E_HARNESS_SCHEMA"


class HarnessError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


# Seed rules: each anchors ONE real decision from the slice3 signed snapshots.
# `rule` distills the Human judgment; `source` is the mechanical trace anchor.
# Sourced from: p1_signed.json / p2_route_signed.json / g5_g6_signed.json
# (gitignored process zone, strategic-discuss slice3 — Human-signed 2026-12-14).
SEED_RULES = [
    {
        "id": "H-abandon-fulltext",
        "rule": "离线全文检索不在本路线范围；检索需求用 graph.opm.yaml 的结构化边/OPD 表达，不引入全文索引。",
        "source": {"file": "p1_signed.json", "decision": "P1-abandon"},
    },
    {
        "id": "H-abandon-immutable-raw",
        "rule": "原文不可变前提已放弃；raw/ 可读写、持续更新，结果须可从它 e2e 复算（可追责靠版本与重放，不靠只读）。",
        "source": {"file": "p1_signed.json", "decision": "P1-north-star"},
    },
    {
        "id": "H-priority-compass",
        "rule": "优先级不用固定公式：短期兼顾能做+可做稳住，中期提升能做靠近想做，长期扩大三者交集；决策前自问三问（不做会否后悔/能力是否支撑/环境是否适合）。",
        "source": {"file": "p1_signed.json", "decision": "P1-priority"},
    },
    {
        "id": "H-dri-human-only",
        "rule": "所有 Objective / KeyAction / Project 的 DRI 必须是 Human；Agent 只作 KeyActor 成员，不担任 DRI、不签发 decisions。",
        "source": {"file": "p2_route_signed.json", "decision": "P2-dri-owner"},
    },
    {
        "id": "H-route-poc-gate",
        "rule": "重大路线选择先拆最小可行性 POC 作算胜前置门槛；实测『地』的真实代价可承受才全力投入，不可承受则转备选路线，不并行跑两套完整 planning。",
        "source": {"file": "p2_route_signed.json", "decision": "P2-route"},
    },
    {
        "id": "H-poc-verdict-basis",
        "rule": "POC 判据看真实资源代价（ML 栈/数据/内存）；地不可承受时按既定第三条路约定转 B（确定性代码 + 可替换 Provider），不凭乐观假设坚持。",
        "source": {"file": "g5_g6_signed.json", "decision": "G5-poc-verdict"},
    },
    {
        "id": "H-suan-sheng-tolerance",
        "rule": "算胜看红线全过 + 五事存疑≤1；存疑项须有对冲手段（如大模型不 specific 优化→Harness 对冲），不能无对冲地接受存疑。",
        "source": {"file": "g5_g6_signed.json", "decision": "G5-suan-sheng"},
    },
    {
        "id": "H-handoff-freeze-downstream",
        "rule": "讨论期产物定稿后移交下游生成七段 Plan；冻结权在下游 Human 确认后，讨论期不预填执行细节、不自行冻结。",
        "source": {"file": "g5_g6_signed.json", "decision": "G6-handoff"},
    },
]


def seed_rules() -> list[dict]:
    """Return a fresh copy of the seed rule library."""
    import copy
    return copy.deepcopy(SEED_RULES)


def _load_decisions(base: Path, filename: str) -> dict:
    p = base / filename
    if not p.is_file():
        raise HarnessError(E_UNTRACEABLE, f"source file not found: {filename}")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise HarnessError(E_UNTRACEABLE, f"source unreadable: {filename} ({exc})") from exc
    return data.get("decisions") or {}


def validate_traceability(rules: list[dict], baseline_dir: Path, *, strict: bool = False) -> dict:
    """Check every rule resolves to a `resolved` decision in a signed snapshot.

    Non-strict: return a report with violations (audit surface).
    Strict: raise E_UNTRACEABLE on the first violation (generation gate).
    """
    baseline_dir = Path(baseline_dir)
    violations: list[dict] = []
    cache: dict[str, dict] = {}
    for r in rules:
        src = r.get("source") or {}
        filename, key = src.get("file"), src.get("decision")
        if not filename or not key:
            violations.append({"rule": r.get("id"), "reason": "missing source file/decision"})
            continue
        if filename not in cache:
            cache[filename] = _load_decisions(baseline_dir, filename)
        decisions = cache[filename]
        dec = decisions.get(key)
        if not isinstance(dec, dict) or dec.get("status") != "resolved":
            violations.append({"rule": r.get("id"), "reason": f"decision {filename}:{key} not resolved"})
    report = {"checked": len(rules), "violations": violations}
    if strict and violations:
        raise HarnessError(E_UNTRACEABLE, json.dumps(violations, ensure_ascii=False))
    return report
