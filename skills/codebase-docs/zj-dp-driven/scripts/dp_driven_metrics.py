"""zj-dp-driven §9 实跑观察指标（metrics 采集，Phase-4c）。

Design baseline: docs/designs/zj-dp-driven-skill-design.md §9（5 metric 种子）/ §8 exit condition。

**本模块只交付「可重复测量方法」**：§9 的 exit condition 是「5 个 metric 均有可重复测量方法 +
首份实跑数据落地」。首份实跑数据只能来自真实 destination 的推进（经 §9.1 intake 汇集），因此在
Human 批准 ratified 值（§9.1 ⑤⑥）之前，本报告里所有阈值一律标 `calibrated: false`
（token / 轮次 连先验都不设，§9 明令），绝不声称已达基线；`calibrated: true` 的唯一来源是
`CALIBRATION_RATIFIED` 构建期拷贝（与 `references/dp_driven-calibration.md` 由
`ratified_drift` 锁死一致）。

架构（Phase-4c 拍板：全 A 方案）
--------------------------------
* **事件通道 = sidecar JSONL**（`<db-stem>.events.jsonl`，与 carrier 同过程区，§5.4）。
  日志是**观察历史**，不是状态：§3.1 状态单一源要求任何派生
  （`node_view / task_view / pool / is_complete / render / suggest`）**永不读它**——
  由 `test_dp_driven_metrics.py::test_events_inert_to_state` 机械锁死（注入任意事件后
  `render()`/`suggest()` 输出字节相等）。物理分文件正是为了让这条红线可测。
* **写入方 = CLI 层**（决策 2）：`dp_driven_model.py` 保持纯状态机，事件由 `dp_driven_cli.py`
  的各写命令在单写者锁内追加。直接用库的调用方不产事件，属刻意留白而非遗漏。
* **内聚命中率 = 事件证据 + Human annotate**（决策 3）：`orchestrate --execute` 落 optimizer
  产出 plan 的 id 集合，`metrics annotate` 记 Human 的 `kept|split|regrouped` 判定；
  未标注的 plan **不进分母**、单列 `unannotated_plans`，不把缺数据冒充成绩。
* **回灌正确性 = 双记账审计**（决策 4）：§9 原式（blocked 重算调用次数）在本实现里恒无意义——
  blocked 从不缓存、每次现推（§3.2）。等价的可测形式是**独立重实现** §3.2 项级规则，
  与 `node_view` 输出比对，计不一致数（`reflow_check`）。审计范围限于 §3.2 项级；
  §3.6 F2 商图（plan 级）由既有锁测试覆盖，此处不二次实现以免边界细节造成假阳。

Metric 一览（键名与设计页 §9 表逐项对齐）
----------------------------------------
| key | §9 行 | 来源 |
|---|---|---|
| `token_per_effort` | 单 effort token 消耗 | `metrics record --type token`（外部事实，CLI 视野外） |
| `orchestration_rounds` | 编排轮次 | 自动：`orchestrate --execute` 事件数 |
| `cohesion_hit_rate` | 内聚命中率 | annotate verdicts over optimizer-applied plans |
| `reflow_correctness` | 回灌正确性 | `reflow_check(model)` 双记账 |
| `settlement_trigger_rate` | 结算轮触发率 | settlement 事件 / (orchestrate + settlement) |
"""

from __future__ import annotations

import hashlib
import json
import os
import time

from dp_driven_model import (
    DpDriven, DpDrivenError, EDGE_BLOCKS, KIND_FINDING, KIND_TICKET,
    S_ABANDONED, S_DONE, S_OPEN, TERMINAL_STATUSES,
)

EVENT_TYPES = ("orchestrate", "settlement", "plan_terminal", "reassign", "membership",
               "token", "verdict", "ticket_terminal", "claim", "release")

VERDICTS = ("kept", "split", "regrouped")

# §9 表初估目标；`calibrated` 恒 False，直到 Human 经 §9.1 intake/rollup 批准 ratified 值（calibration 页）。
_SEED_TARGETS = {
    "token_per_effort": {"threshold": None, "direction": None},      # §9 [未决]：不设先验
    "orchestration_rounds": {"threshold": None, "direction": None},  # §9 [未决]：不设先验
    "cohesion_hit_rate": {"threshold": 80.0, "direction": "gte"},
    "reflow_correctness": {"threshold": 100.0, "direction": "eq"},
    "settlement_trigger_rate": {"threshold": 10.0, "direction": "lte"},
}

_NOT_CALIBRATED = ("阈值未批准：等待经常驻 intake issue（#340）汇集的现场 export 达 §9.1 档位条件——"
                   "汇集用 `metrics rollup`，已批准值随 `references/dp_driven-calibration.md` 分发")

# ── §9.1 calibration rollup（机制定稿：docs/designs/zj-dp-driven-skill-design.md §9.1）──────
# 已批准值 = Human 经 intake 汇集现场 export 后**独任批准**的结果；本模块只持有其**构建期拷贝**
# （AGENTS.md cross-boundary 纪律：copy at build-time, never reference at runtime），运行时从不
# 回指 docs/。v1（批准表为空）下 report() 行为与 Phase-4c 完全一致：五项全 uncalibrated。
# 翻档动作 = Human 改 calibration 页 + 改本文件常量，同一个 PR，由 test_dp_driven_rollup.py 的
# ratified_drift 比较器锁「页 == 常量」。
CALIBRATION_TIERS = {
    "A": {"members": ("token_per_effort", "orchestration_rounds"), "min_distinct": 2},
    "B": {"members": ("cohesion_hit_rate", "settlement_trigger_rate"),
          "min_distinct": 3, "min_denominator": 10},
    "C": {"members": ("reflow_correctness",), "min_distinct": 1,
          "require_zero_violations": True},
}
CALIBRATION_KEY: str | None = None   # Human 批准后置非空，须与 calibration 页逐字一致
CALIBRATION_RATIFIED: dict = {}      # metric key -> {"threshold": ..., "direction": ...}

# §9.1 ④：rollup 输入是消费方的匿名 export（build_anonymous_export 产物），schema 封闭世界。
_ROLLUP_EXPORT_SCHEMA = "1"


def _ratified_target(key: str) -> tuple:
    """(threshold, direction, calibrated) — ratified 覆盖 seed，否则沿用 §9 初估。"""
    r = CALIBRATION_RATIFIED.get(key)
    if r:
        return r["threshold"], r["direction"], True
    seed = _SEED_TARGETS[key]
    return seed["threshold"], seed["direction"], False


def _calibration_note() -> str:
    if CALIBRATION_KEY and CALIBRATION_RATIFIED:
        return (f"阈值已批准（key: {CALIBRATION_KEY}）；证据与决策日志见 "
                "references/dp_driven-calibration.md")
    return _NOT_CALIBRATED


RATIFIED_BLOCK_SCHEMA = "dp-driven-calibration-ratified/v1"


def ratified_drift(page: dict, key: str | None = None, ratified: dict | None = None) -> list[str]:
    """§9.1 lock ①: compare the calibration page's JSON block against the build-time copy.

    `page` is the parsed `dp-driven-calibration-ratified/v1` block from
    references/dp_driven-calibration.md. Returns drift descriptions; empty = in sync.
    The block and the module constants move in the same PR — this comparator is what makes
    that discipline fail loud instead of rotting silently.
    """
    key = CALIBRATION_KEY if key is None else key
    ratified = CALIBRATION_RATIFIED if ratified is None else ratified
    drift: list[str] = []
    if page.get("schema") != RATIFIED_BLOCK_SCHEMA:
        drift.append(f"page schema {page.get('schema')!r} != {RATIFIED_BLOCK_SCHEMA!r}")
    if page.get("key") != key:
        drift.append(f"page key {page.get('key')!r} != CALIBRATION_KEY {key!r}")
    pr = page.get("ratified") or {}
    for k in sorted(set(pr) | set(ratified)):
        if pr.get(k) != ratified.get(k):
            drift.append(f"ratified[{k!r}] page={pr.get(k)!r} != code={ratified.get(k)!r}")
    return drift


def _require_export(ex, ordinal: int) -> None:
    """Closed-schema validation of one anonymous export; E_ROLLUP_INPUT on any gap."""
    if not isinstance(ex, dict):
        raise DpDrivenError("E_ROLLUP_INPUT", f"export #{ordinal} 不是 JSON 对象")
    if ex.get("schema_version") != _ROLLUP_EXPORT_SCHEMA:
        raise DpDrivenError(
            "E_ROLLUP_INPUT",
            f"export #{ordinal} schema_version={ex.get('schema_version')!r}，"
            f"本 rollup 只认 {_ROLLUP_EXPORT_SCHEMA!r}（封闭世界，不混版本）")
    if not isinstance(ex.get("fingerprint"), str) or not ex["fingerprint"]:
        raise DpDrivenError("E_ROLLUP_INPUT", f"export #{ordinal} 缺 fingerprint")
    m = ex.get("metrics")
    need_metrics = ("token_per_effort", "orchestration_rounds", "cohesion_hit_rate",
                    "reflow_correctness", "settlement_trigger_rate")
    if not isinstance(m, dict) or any(k not in m for k in need_metrics):
        raise DpDrivenError("E_ROLLUP_INPUT",
                            f"export #{ordinal} metrics 缺键（需全五项）")
    if not isinstance(m["cohesion_hit_rate"].get("denominator"), dict):
        raise DpDrivenError("E_ROLLUP_INPUT",
                            f"export #{ordinal} cohesion_hit_rate.denominator 缺失（pooled 分母的来源）")
    if not isinstance(m["orchestration_rounds"].get("breakdown"), dict):
        raise DpDrivenError("E_ROLLUP_INPUT", f"export #{ordinal} orchestration_rounds.breakdown 缺失")
    if not isinstance(ex.get("events", {}).get("by_type"), dict):
        raise DpDrivenError("E_ROLLUP_INPUT", f"export #{ordinal} events.by_type 缺失")
    rf = m["reflow_correctness"]
    if not isinstance(rf.get("violations_count"), int) or isinstance(rf["violations_count"], bool):
        raise DpDrivenError("E_ROLLUP_INPUT",
                            f"export #{ordinal} reflow_correctness.violations_count 缺失或非整数"
                            "（缺失不得静默当零——否则坏输入假绿 C 档）")


def build_rollup(exports: list, tiers: dict | None = None) -> dict:
    """§9.1 ④ 汇集：owner 侧纯函数，把若干匿名 export 变成「Human 可批准的阈值证据」。

    只吃**计数**、不吃比率（pooled-rate 判据：跨 run 聚合禁止平均百分比）；样本量按
    **distinct fingerprint** 计（保守下限），原始接收数并报。**从不写阈值**——输出只有
    pooled 观测与逐档 readiness，是否采纳/修订是 §9.1 ⑤ 的 Human 决策。只读、无时钟、
    确定性；缺 datum 的 run 不进该项分子/分母（缺数据 ≠ 0）。
    """
    tiers = tiers or CALIBRATION_TIERS
    by_fp: dict = {}
    for i, ex in enumerate(exports, start=1):
        _require_export(ex, i)
        by_fp.setdefault(ex["fingerprint"], ex)      # dedup: identical content → one datum
    runs = list(by_fp.values())
    distinct = len(runs)

    def by_type(ex):
        return ex["events"]["by_type"]

    # ── pooled（计数相加，禁止对每 run 的比率取均值）──
    tok = [ex["metrics"]["token_per_effort"] for ex in runs
           if ex["metrics"]["token_per_effort"].get("value") is not None]
    tok_sum = round(sum(e["value"] for e in tok), 4)
    tok_effort = sum(e.get("effort") or 0 for e in tok)

    orch = sum(by_type(ex).get("orchestrate", 0) for ex in runs)
    settle = sum(by_type(ex).get("settlement", 0) for ex in runs)
    totals = sorted(e["metrics"]["orchestration_rounds"]["breakdown"]["orchestrate"]
                    + e["metrics"]["orchestration_rounds"]["breakdown"]["settlement"]
                    for e in runs)

    den = [ex["metrics"]["cohesion_hit_rate"]["denominator"] for ex in runs
           if ex["metrics"]["cohesion_hit_rate"]["denominator"].get("annotated")]
    kept = sum(d.get("kept", 0) for d in den)
    annotated = sum(d["annotated"] for d in den)

    checked = sum(ex["metrics"]["reflow_correctness"].get("checked") or 0
                  for ex in runs if ex["metrics"]["reflow_correctness"].get("checked") is not None)
    reflow_runs = sum(1 for ex in runs
                      if ex["metrics"]["reflow_correctness"].get("checked") is not None)
    violations = sum(ex["metrics"]["reflow_correctness"].get("violations_count") or 0 for ex in runs)

    pooled = {
        "token_per_effort": {
            "runs_with_datum": len(tok), "value_sum": tok_sum, "effort_sum": tok_effort,
            "per_effort": round(tok_sum / tok_effort, 2) if tok_effort else None,
        },
        "orchestration_rounds": {
            "runs": distinct, "totals": totals,
            "min": totals[0] if totals else None,
            "median": (round((totals[(len(totals) - 1) // 2] + totals[len(totals) // 2]) / 2, 2)
                       if totals else None),
            "max": totals[-1] if totals else None,
            "breakdown": {"orchestrate": orch, "settlement": settle},
        },
        "cohesion_hit_rate": {
            "runs_with_datum": len(den), "annotated": annotated,
            "kept": kept,
            "rate_pct": round(100.0 * kept / annotated, 2) if annotated else None,
        },
        "reflow_correctness": {
            "runs_with_datum": reflow_runs, "checked": checked, "violations": violations,
            "rate_pct": (round(100.0 * (checked - violations) / checked, 2) if checked else None),
        },
        "settlement_trigger_rate": {
            "runs": distinct, "orchestrate": orch, "settlement": settle,
            "rate_pct": round(100.0 * settle / (orch + settle), 2) if orch + settle else None,
        },
    }

    # ── 逐档 readiness（三档条件封闭；档位集合由 test_dp_driven_rollup.py 锁死）──
    ready = {
        "A": {
            "token_per_effort": len(tok) >= tiers["A"]["min_distinct"],
            "orchestration_rounds": distinct >= tiers["A"]["min_distinct"],
        },
        "B": {
            "cohesion_hit_rate": (len(den) >= tiers["B"]["min_distinct"]
                                  and annotated >= tiers["B"]["min_denominator"]),
            "settlement_trigger_rate": (distinct >= tiers["B"]["min_distinct"]
                                        and (orch + settle) >= tiers["B"]["min_denominator"]),
        },
        "C": {
            "reflow_correctness": (
                reflow_runs >= tiers["C"]["min_distinct"]
                and (not tiers["C"].get("require_zero_violations", True) or violations == 0)
            ) if checked else False,
        },
    }
    return {
        "schema": "dp-driven-calibration-rollup/v1",
        "input": {"received": len(exports), "distinct_fingerprints": distinct},
        "pooled": pooled,
        "readiness": ready,
        "tiers": tiers,     # echo the closed condition set so the output is self-contained
    }


def _iso_now() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S")


def default_events_path(db_path: str) -> str:
    """`<db-stem>.events.jsonl` beside the carrier (process zone; §5.4)."""
    stem = db_path
    for ext in (".sqlite", ".sqlite3", ".db"):
        if stem.endswith(ext):
            stem = stem[: -len(ext)]
            break
    return stem + ".events.jsonl"


def append_event(db_path: str, etype: str, *, kind: str | None = None,
                 ref_id: int | None = None, agent: str | None = None,
                 value: float | None = None, payload: dict | list | None = None,
                 now: str | None = None) -> dict:
    """Append one observation line to the sidecar log (callers hold the single-writer lock).

    `value` carries a numeric observation (e.g. token count); `payload` carries structure
    (e.g. the optimizer's applied steps). `now` is caller-supplied so tests stay
    deterministic; when omitted the CLI/session clock is used.
    Raises E_METRICS_LOG on an unknown event type — the log must not silently accept
    anything the reader cannot interpret.
    """
    if etype not in EVENT_TYPES:
        raise DpDrivenError("E_METRICS_LOG", f"未知事件类型 {etype!r}，可用 {EVENT_TYPES}")
    if kind is not None and kind not in (KIND_FINDING, KIND_TICKET, "plan"):
        raise DpDrivenError("E_METRICS_LOG", f"未知事件 kind {kind!r}")
    event = {
        "type": etype, "at": now or _iso_now(), "kind": kind, "ref_id": ref_id,
        "agent": agent, "value": value, "payload": payload,
    }
    path = default_events_path(db_path)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n")
    return event


def read_events(db_path: str) -> list[dict]:
    """Read the sidecar log. No file ⇒ no events (fresh carrier). Malformed line ⇒
    E_METRICS_LOG with the offending line number (never silently skipped)."""
    path = default_events_path(db_path)
    if not os.path.exists(path):
        return []
    out: list[dict] = []
    with open(path, "r", encoding="utf-8") as fh:
        for lineno, raw in enumerate(fh, start=1):
            if not raw.strip():
                continue
            try:
                row = json.loads(raw)
            except json.JSONDecodeError as e:
                raise DpDrivenError("E_METRICS_LOG", f"{path}:{lineno} 不是合法 JSON 行（{e}）")
            if not isinstance(row, dict) or row.get("type") not in EVENT_TYPES:
                raise DpDrivenError("E_METRICS_LOG", f"{path}:{lineno} 事件结构非法")
            out.append(row)
    return out


def count_by_type(events: list[dict]) -> dict[str, int]:
    counts = {t: 0 for t in EVENT_TYPES}
    for e in events:
        counts[e["type"]] += 1
    return counts


def reflow_check(model: DpDriven) -> dict:
    """§9 metric-4 as a double-entry audit (decision 4).

    Independently re-derives §3.2 item-level `blocked` straight from the edge set, then
    compares against `node_view`'s derived view. Any disagreement is a violation
    (structural staleness would be the failure mode if blocked were ever cached).
    """
    def status_of(kind: str, rid: int) -> str:
        table = model.data["tickets"] if kind == KIND_TICKET else model.data["findings"]
        return table[str(rid)]["status"]

    violations = []
    checked = 0
    nodes = ([(KIND_TICKET, t["id"]) for t in model.data["tickets"].values()]
             + [(KIND_FINDING, f["id"]) for f in model.data["findings"].values()])
    for kind, nid in sorted(nodes):
        checked += 1
        st = status_of(kind, nid)
        # ── independent recomputation (§3.2 literal rule) ──
        expect_reasons = [
            e["id"] for e in sorted(model.data["edges"], key=lambda x: x["id"])
            if e["type"] == EDGE_BLOCKS and (e["to_kind"], e["to_id"]) == (kind, nid)
            and st == S_OPEN and status_of(e["from_kind"], e["from_id"]) != S_DONE
        ]
        hold = (model.data["tickets"] if kind == KIND_TICKET else model.data["findings"]
                )[str(nid)].get("external_hold")
        # §3.2.1 refined: shown_blocked only counts a hold while the item is 未完成 (lockstep
        # with node_view — the double-entry's whole point is to catch these two drifting).
        expect_shown = (st == S_OPEN) and (bool(expect_reasons) or (hold is not None))
        # ── the system under audit ──
        got = model.node_view(kind, nid)
        got_reasons = got.get("blocked_reason") or []
        if bool(sorted(got_reasons)) != bool(sorted(expect_reasons)):
            violations.append({"kind": kind, "ref_id": nid, "field": "blocked",
                               "expected": sorted(expect_reasons), "got": sorted(got_reasons)})
        if bool(got.get("shown_blocked")) is not expect_shown:
            violations.append({"kind": kind, "ref_id": nid, "field": "shown_blocked",
                               "expected": expect_shown, "got": bool(got.get("shown_blocked"))})
    correct = (checked - len({(v["kind"], v["ref_id"]) for v in violations})) if checked else 0
    return {
        "checked": checked,
        "violations": violations,
        "correct": checked > 0 and not violations,
        "rate_pct": round(100.0 * correct / checked, 2) if checked else None,
    }


def optimizer_applied_plans(events: list[dict]) -> list[int]:
    """Plan ids created by `orchestrate --execute` (evidence for cohesion hit rate)."""
    ids: list[int] = []
    for e in events:
        if e["type"] != "orchestrate" or not isinstance(e.get("payload"), list):
            continue
        for step in e["payload"]:
            if isinstance(step, dict) and step.get("action") == "new_plan" and step.get("task_id") is not None:
                ids.append(int(step["task_id"]))
    return sorted(set(ids))


def verdicts(events: list[dict]) -> dict[int, str]:
    out: dict[int, str] = {}
    for e in events:
        if e["type"] == "verdict" and e.get("kind") == "plan" and e.get("ref_id") is not None:
            v = (e.get("payload") or {}).get("verdict")
            if v in VERDICTS:
                out[int(e["ref_id"])] = v        # last annotation wins
    return out


def report(model: DpDriven, events: list[dict], *, audit: bool = True) -> dict:
    """Assemble the 5 §9 metrics. Pure read over model + log; deterministic."""
    counts = count_by_type(events)
    orch = counts["orchestrate"]
    settle = counts["settlement"]
    rounds = orch + settle

    tokens = round(sum(float(e["value"] or 0) for e in events if e["type"] == "token"), 4)
    token_events = counts["token"]

    applied = optimizer_applied_plans(events)
    marks = verdicts(events)
    marked = [p for p in applied if p in marks]
    dist = {v: sum(1 for p in marked if marks[p] == v) for v in VERDICTS}
    kept = dist["kept"]
    hit = round(100.0 * kept / len(marked), 2) if marked else None

    settle_rate = round(100.0 * settle / rounds, 2) if rounds else None

    audit_out = reflow_check(model) if audit else None
    reflow_rate = audit_out["rate_pct"] if audit_out else None

    # §9.1 ⑥: target/calibrated come from the build-time ratified copy, seed as fallback.
    tgt = {k: _ratified_target(k) for k in _SEED_TARGETS}

    metrics = {
        "token_per_effort": {
            "value": tokens if token_events else None, "unit": "tokens/session",
            "recorded": token_events, "threshold": tgt["token_per_effort"][0],
            "direction": tgt["token_per_effort"][1], "calibrated": tgt["token_per_effort"][2],
            # B-6: effort = 本 run 到终态的 ticket 数（ticket_terminal 事件计数），per_effort = 票均 token
            "effort": counts["ticket_terminal"],
            "per_effort": (round(tokens / counts["ticket_terminal"], 2)
                           if counts["ticket_terminal"] else None),
            "note": "外部事实，需 `metrics record --type token`；§9 明令不设先验阈值；"
                    "effort=ticket_terminal 计数（B-6）",
        },
        "orchestration_rounds": {
            "value": rounds, "unit": "count",
            "threshold": tgt["orchestration_rounds"][0],
            "direction": tgt["orchestration_rounds"][1],
            "calibrated": tgt["orchestration_rounds"][2],
            "breakdown": {"orchestrate": orch, "settlement": settle},
        },
        "cohesion_hit_rate": {
            "value": hit, "unit": "%",
            "threshold": tgt["cohesion_hit_rate"][0],
            "direction": tgt["cohesion_hit_rate"][1],
            "calibrated": tgt["cohesion_hit_rate"][2],
            "denominator": {"annotated": len(marked), **dist},
            "unannotated_plans": [p for p in applied if p not in marks],
            "optimizer_plans": applied,
        },
        "reflow_correctness": {
            "value": reflow_rate, "unit": "%",
            "threshold": tgt["reflow_correctness"][0],
            "direction": tgt["reflow_correctness"][1],
            "calibrated": tgt["reflow_correctness"][2],
            "audit": audit_out,
        },
        "settlement_trigger_rate": {
            "value": settle_rate, "unit": "%",
            "threshold": tgt["settlement_trigger_rate"][0],
            "direction": tgt["settlement_trigger_rate"][1],
            "calibrated": tgt["settlement_trigger_rate"][2],
        },
    }
    return {
        "metrics": metrics,
        # §9.1 ⑥: calibrated only when the Human-ratified copy is non-empty. The state says
        # "a Human ratified this", never "the data met the tier" — tier readiness is the
        # rollup's job (§9.1 ④), the evidence trail lives in dp_driven-calibration.md.
        "calibration": {"state": "calibrated" if (CALIBRATION_KEY and CALIBRATION_RATIFIED)
                        else "uncalibrated",
                        "key": CALIBRATION_KEY,
                        "note": _calibration_note()},
        "events": {"total": len(events), "by_type": counts,
                   "path": default_events_path(model.db_path)},
        "graph": {
            "destination": model.data["meta"].get("destination", ""),
            "tasks": len(model.data["tasks"]), "tickets": len(model.data["tickets"]),
            "findings": len(model.data["findings"]), "edges": len(model.data["edges"]),
            # §3.5 双型：常驻护栏与待处置观察分列，待处置观察 = findings - guardrail_findings
            "guardrail_findings": sum(1 for f in model.data["findings"].values()
                                      if f.get("kind") == DpDriven.FINDING_GUARDRAIL),
            "is_complete": model.is_complete(),
        },
    }


def render_report_md(model: DpDriven, rep: dict) -> str:
    """Markdown rendering of `report()` for the §5.2 governance corpus (deterministic)."""
    g, m, ev = rep["graph"], rep["metrics"], rep["events"]
    lines = ["# Metrics report (§9)", ""]
    lines.append(f"- destination: {g['destination']}")
    lines.append(f"- is_complete: {g['is_complete']}")
    _gr = g.get("guardrail_findings", 0)
    lines.append(f"- findings: total {g['findings']} | guardrail(常驻) {_gr} | pending-observation {g['findings'] - _gr}")
    lines.append(f"- events: {ev['total']} 行 @ {ev['path']}")
    lines.append(f"- calibration: **{rep['calibration']['state']}** — {rep['calibration']['note']}")
    lines.append("")
    lines.append("| Metric | Value | Unit | Seed target | Calibrated |")
    lines.append("| --- | --- | --- | --- | --- |")
    order = ("token_per_effort", "orchestration_rounds", "cohesion_hit_rate",
             "reflow_correctness", "settlement_trigger_rate")
    for key in order:
        e = m[key]
        val = "-" if e["value"] is None else e["value"]
        th = e.get("threshold")
        arrow = {"gte": "≥", "lte": "≤", "eq": "="}.get(e.get("direction"), "—")
        tgt = f"{arrow}{th}" if th is not None else "—（§9 未决）"
        lines.append(f"| {key} | {val} | {e['unit']} | {tgt} | {str(e['calibrated']).lower()} |")
    lines.append("")
    coh = m["cohesion_hit_rate"]
    lines.append("## Cohesion evidence (§3.6 F3 / §4.2)")
    lines.append("")
    lines.append(f"- optimizer-applied plans: {coh['optimizer_plans'] or '—'}")
    lines.append(f"- annotated: {coh['denominator']}")
    lines.append(f"- unannotated (excluded from denominator): {coh['unannotated_plans'] or '—'}")
    lines.append("")
    aud = m["reflow_correctness"]["audit"]
    lines.append("## Reflow audit (§3.2 double-entry)")
    lines.append("")
    if aud is None:
        lines.append("- not run")
    else:
        lines.append(f"- items checked: {aud['checked']}")
        lines.append(f"- correct: {aud['correct']}")
        if aud["violations"]:
            lines.append("")
            lines.append("| kind | ref_id | field | expected | got |")
            lines.append("| --- | --- | --- | --- | --- |")
            for v in aud["violations"]:
                lines.append(f"| {v['kind']} | {v['ref_id']} | {v['field']} | {v['expected']} | {v['got']} |")
    lines.append("")
    return "\n".join(lines)


def write_report_md(model: DpDriven, out_path: str, *, events: list[dict] | None = None,
                    audit: bool = True) -> str:
    """Write the report to out_path only (§5.4 placement discipline). Returns path."""
    rep = report(model, events if events is not None else read_events(model.db_path),
                 audit=audit)
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(render_report_md(model, rep))
    return out_path


def build_anonymous_export(report: dict) -> dict:
    """§9 calibration reflow: a PURE, leak-safe aggregate over `report()` output.

    Strips `graph.destination` + `events.path` (free-text / fs path → identity leakage),
    reduces id-lists and violation contents to counts (cohesion plans, reflow violations),
    and keeps every metric value / verdict distribution / round count — i.e. exactly the
    signal the skill owner needs to calibrate §9 thresholds + the optimizer weights + the
    claim-lease default. Deterministic: no clock, sorted keys; the added `fingerprint` is a
    sha256 over the canonicalized aggregate (minus the fingerprint itself) so an owner can
    DE-DUP identical exports without any identifying seed.

    EXPORT ONLY — §5.4 forbids network. The consumer ships this artifact out-of-band;
    nothing here transmits or persists beyond what the CLI `--out` writes.
    """
    m = report["metrics"]
    tpe = m["token_per_effort"]
    orch = m["orchestration_rounds"]
    coh = m["cohesion_hit_rate"]
    refl = m["reflow_correctness"]
    settle = m["settlement_trigger_rate"]
    aud = refl.get("audit") or {}
    anon = {
        "schema_version": "1",
        "tool": "zj-dp-driven",
        "metrics": {
            "token_per_effort": {k: tpe[k] for k in
                                 ("value", "unit", "recorded", "effort", "per_effort",
                                  "threshold", "direction", "calibrated")},
            "orchestration_rounds": {k: orch[k] for k in
                                     ("value", "unit", "breakdown", "threshold",
                                      "direction", "calibrated")},
            "cohesion_hit_rate": {
                "value": coh["value"], "unit": coh["unit"], "calibrated": coh["calibrated"],
                "denominator": coh["denominator"],
                "optimizer_plans_total": len(coh["optimizer_plans"]),
                "unannotated_plans_total": len(coh["unannotated_plans"]),
            },
            "reflow_correctness": {
                "value": refl["value"], "unit": "%", "calibrated": refl["calibrated"],
                "checked": aud.get("checked"), "correct": aud.get("correct"),
                "violations_count": len(aud.get("violations", [])),
            },
            "settlement_trigger_rate": {k: settle[k] for k in
                                        ("value", "unit", "threshold", "direction", "calibrated")},
        },
        "events": {"total": report["events"]["total"], "by_type": report["events"]["by_type"]},
        "graph": {k: report["graph"][k] for k in
                  ("tasks", "tickets", "findings", "edges", "guardrail_findings", "is_complete")},
        "calibration_targets": [
            {"key": key, "observed": m[key]["value"], "threshold": m[key]["threshold"],
             "needs": "first anonymous run datum (§9 exit-condition second half)"}
            for key in sorted(m) if not m[key]["calibrated"]
        ],
    }
    canon = json.dumps(anon, ensure_ascii=False, sort_keys=True)
    anon["fingerprint"] = hashlib.sha256(canon.encode("utf-8")).hexdigest()
    return anon


__all__ = ["EVENT_TYPES", "VERDICTS", "CALIBRATION_TIERS", "CALIBRATION_KEY",
           "CALIBRATION_RATIFIED", "append_event", "read_events", "count_by_type",
           "default_events_path", "optimizer_applied_plans", "verdicts", "reflow_check",
           "report", "render_report_md", "write_report_md", "build_anonymous_export",
           "build_rollup", "ratified_drift"]
