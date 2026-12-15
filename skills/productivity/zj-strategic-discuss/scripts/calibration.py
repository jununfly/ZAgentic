#!/usr/bin/env python3
"""Clean-room 算胜校准回路核心（ADR 0017 / 设计页 F-5 Amendment）。

借鉴 zj-dp-driven §9.1 的**机制形状**，运行时零耦合：本模块不 import、不调用、
不共用任何 dp-driven 模块/schema/carrier/optimizer。错误类型、schema 串、工具名全部自研。

机制骨架（固定，由 tests/test_calibration.py 钉死）：
* sidecar JSONL 事件通道 —— 观察历史，永不回写配置/判据。
* 匿名 export + fingerprint 去重 —— 剥身份、计数化、无网络。
* pooled/readiness 汇总 —— 只加计数、不平均百分比；样本 = distinct fingerprint；
  档位条件固定（A≥2 / B≥3 且分母≥10 / C≥1 且零违规）。
* Human ratified 门禁 —— calibrated=true 仅当 Human 签过 Target；机制永不写阈值。

『度量什么』由 calibration-config.json 声明（读配置不硬编码），ratified 值构建期拷贝
与 references/suan-sheng-calibration.md 由 ratified_drift 锁死同 PR 移动。
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

# ── 自研身份串（clean-room：不得与 dp-driven 共享）─────────────────────────
TOOL_NAME = "zj-strategic-discuss"
EXPORT_SCHEMA = "1"
ROLLUP_SCHEMA = "zjsd-calibration-rollup/v1"
RATIFIED_SCHEMA = "zjsd-calibration-ratified/v1"
CONFIG_SCHEMA = "zjsd-calibration-config/v1"

E_LOG = "E_SD_CAL_LOG"
E_ROLLUP_INPUT = "E_SD_CAL_ROLLUP_INPUT"
E_CONFIG = "E_SD_CAL_CONFIG"
E_RATIFIED = "E_SD_CAL_RATIFIED"

_HERE = Path(__file__).resolve().parent
_CONFIG_PATH = _HERE / "calibration-config.json"


class CalibrationError(Exception):
    """自研错误类型；绝不复用 DpDrivenError。"""

    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


def load_config(path: str | os.PathLike | None = None) -> dict:
    """读 skill 自带的机读契约（runtime closure：只读自身目录）。"""
    p = Path(path) if path else _CONFIG_PATH
    with open(p, "r", encoding="utf-8") as fh:
        cfg = json.load(fh)
    if cfg.get("schema") != CONFIG_SCHEMA:
        raise CalibrationError(E_CONFIG, f"配置 schema {cfg.get('schema')!r} != {CONFIG_SCHEMA!r}")
    if not isinstance(cfg.get("metrics"), dict) or not cfg["metrics"]:
        raise CalibrationError(E_CONFIG, "配置缺 metrics")
    if not isinstance(cfg.get("tiers"), dict):
        raise CalibrationError(E_CONFIG, "配置缺 tiers")
    return cfg


def _iso_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


# ── sidecar 事件通道 ───────────────────────────────────────────────────────
def _event_types(cfg: dict) -> tuple:
    return tuple(cfg.get("event_types", ()))


def append_event(path: str | os.PathLike, etype: str, *, topic: str | None = None,
                 ref_id: str | int | None = None, agent: str | None = None,
                 value: float | None = None, payload: dict | list | None = None,
                 now: str | None = None, cfg: dict | None = None) -> dict:
    """追加一条观察事件。事件永远不带 threshold/direction —— 机制不能签阈值。"""
    cfg = cfg or load_config()
    allowed = _event_types(cfg)
    if etype not in allowed:
        raise CalibrationError(E_LOG, f"未知事件类型 {etype!r}，可用 {allowed}")
    event = {
        "type": etype, "at": now or _iso_now(), "topic": topic, "ref_id": ref_id,
        "agent": agent, "value": value, "payload": payload,
    }
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n")
    return event


def read_events(path: str | os.PathLike, cfg: dict | None = None) -> list[dict]:
    """读观察日志。无文件 ⇒ 空；坏行 ⇒ E_LOG（绝不静默跳过）。"""
    cfg = cfg or load_config()
    if not os.path.exists(path):
        return []
    out: list[dict] = []
    allowed = _event_types(cfg)
    with open(path, "r", encoding="utf-8") as fh:
        for lineno, raw in enumerate(fh, start=1):
            if not raw.strip():
                continue
            try:
                row = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise CalibrationError(E_LOG, f"{path}:{lineno} 非法 JSON 行（{exc}）") from exc
            if not isinstance(row, dict) or row.get("type") not in allowed:
                raise CalibrationError(E_LOG, f"{path}:{lineno} 事件结构非法")
            out.append(row)
    return out


def count_by_type(events: list[dict]) -> dict[str, int]:
    out: dict[str, int] = {}
    for e in events:
        out[e["type"]] = out.get(e["type"], 0) + 1
    return out


# ── 报告（机制算 readiness，不写阈值）───────────────────────────────────────
# 批准表构建期拷贝：Human 签字后与 references/suan-sheng-calibration.md 同 PR 更新。
CALIBRATION_KEY: str | None = None
CALIBRATION_RATIFIED: dict = {}


def _target(key: str, cfg: dict, *, key_override, ratified_override) -> dict:
    ratified = CALIBRATION_RATIFIED if ratified_override is None else ratified_override
    if key in ratified:
        r = ratified[key]
        return {"threshold": r["threshold"], "direction": r.get("direction"),
                "calibrated": True, "source": "human-ratified"}
    m = cfg["metrics"][key]
    return {"threshold": m.get("seed_threshold"), "direction": m.get("direction"),
            "calibrated": False, "source": "seed (unratified)"}


def report_from_events(events: list[dict], cfg: dict, *, key: str | None = None,
                       ratified: dict | None = None) -> dict:
    """把事件通道投影成报告。threshold 只能来自 ratified / seed，payload 里的阈值是惰性数据。"""
    active_key = CALIBRATION_KEY if key is None else key
    metrics: dict = {}
    for mkey, mspec in cfg["metrics"].items():
        # 证据计数：verdict 事件按判定分布（机制只计数，不解释语义松紧）
        verdicts = [e for e in events if e["type"] == "verdict"]
        annotated = len(verdicts)
        kept = sum(1 for e in verdicts if (e.get("payload") or {}).get("verdict") == "kept")
        by_verdict: dict[str, int] = {}
        for e in verdicts:
            v = (e.get("payload") or {}).get("verdict")
            if v:
                by_verdict[v] = by_verdict.get(v, 0) + 1
        t = _target(mkey, cfg, key_override=active_key, ratified_override=ratified)
        metrics[mkey] = {
            "value": round(100.0 * kept / annotated, 2) if annotated else None,
            "unit": mspec["unit"],
            "threshold": t["threshold"], "direction": t["direction"],
            "calibrated": t["calibrated"], "source": t["source"],
            "denominator": {"annotated": annotated, "kept": kept, "by_verdict": by_verdict},
        }
    return {
        "metrics": metrics,
        "events": {"total": len(events), "by_type": count_by_type(events)},
        "calibration": {"state": "calibrated" if (active_key and ratified is not None and ratified)
                        else "uncalibrated", "key": active_key},
    }


# ── 匿名 export ────────────────────────────────────────────────────────────
def build_anonymous_export(rep: dict, cfg: dict | None = None) -> dict:
    """剥身份（topic/fs path）、id-list 计数化、fingerprint = canonical sha256。"""
    cfg = cfg or load_config()
    metrics: dict = {}
    for key, m in rep["metrics"].items():
        entry = {k: m[k] for k in ("value", "unit", "threshold", "direction", "calibrated")
                 if k in m}
        den = m.get("denominator") or {}
        entry["denominator"] = {k: v for k, v in den.items() if k != "by_verdict"}
        entry["by_verdict_count"] = len(den.get("by_verdict") or {})
        for list_key in ("optimizer_plans", "unannotated_plans"):
            if list_key in m:
                entry[list_key + "_total"] = len(m[list_key])
        metrics[key] = entry
    anon = {
        "schema_version": EXPORT_SCHEMA,
        "tool": TOOL_NAME,
        "metrics": metrics,
        "events": {"total": rep["events"]["total"], "by_type": rep["events"]["by_type"]},
        "graph": {k: v for k, v in (rep.get("graph") or {}).items()
                  if isinstance(v, (int, bool)) and not isinstance(v, bool) or isinstance(v, bool)},
        "calibration_targets": [
            {"key": k, "observed": m.get("value"), "threshold": m.get("threshold")}
            for k, m in sorted(metrics.items()) if not m.get("calibrated")
        ],
    }
    canon = json.dumps(anon, ensure_ascii=False, sort_keys=True)
    anon["fingerprint"] = hashlib.sha256(canon.encode("utf-8")).hexdigest()
    return anon


def _require_export(ex, ordinal: int, cfg: dict) -> None:
    if not isinstance(ex, dict):
        raise CalibrationError(E_ROLLUP_INPUT, f"export #{ordinal} 不是 JSON 对象")
    if ex.get("schema_version") != EXPORT_SCHEMA:
        raise CalibrationError(E_ROLLUP_INPUT,
                               f"export #{ordinal} schema_version={ex.get('schema_version')!r}，"
                               f"本 rollup 只认 {EXPORT_SCHEMA!r}")
    if not isinstance(ex.get("fingerprint"), str) or not ex["fingerprint"]:
        raise CalibrationError(E_ROLLUP_INPUT, f"export #{ordinal} 缺 fingerprint")
    m = ex.get("metrics")
    if not isinstance(m, dict) or any(k not in m for k in cfg["metrics"]):
        raise CalibrationError(E_ROLLUP_INPUT, f"export #{ordinal} metrics 缺键")
    if not isinstance(ex.get("events", {}).get("by_type"), dict):
        raise CalibrationError(E_ROLLUP_INPUT, f"export #{ordinal} events.by_type 缺失")


def build_rollup(exports: list, cfg: dict | None = None) -> dict:
    """§9.1 ④ 汇集：只吃计数、样本 = distinct fingerprint、从不写阈值。"""
    cfg = cfg or load_config()
    tiers = cfg["tiers"]
    by_fp: dict = {}
    for i, ex in enumerate(exports, start=1):
        _require_export(ex, i, cfg)
        by_fp.setdefault(ex["fingerprint"], ex)   # dedup
    runs = list(by_fp.values())
    distinct = len(runs)

    pooled: dict = {}
    readiness: dict[str, dict[str, bool]] = {t: {} for t in ("A", "B", "C")}
    for key, spec in cfg["metrics"].items():
        tier = spec["tier"]
        den = [ex["metrics"][key].get("denominator") or {} for ex in runs]
        with_datum = [d for d in den if isinstance(d.get("annotated"), int) and d["annotated"] > 0]
        kept = sum(d.get("kept", 0) for d in with_datum)
        annotated = sum(d["annotated"] for d in with_datum)
        rate = round(100.0 * kept / annotated, 2) if annotated else None
        pooled[key] = {"runs_with_datum": len(with_datum), "annotated": annotated,
                       "kept": kept, "rate_pct": rate}
        cond = tiers[tier]
        min_distinct = cond["min_distinct"]
        if tier == "B":
            ready = len(with_datum) >= min_distinct and annotated >= cond["min_denominator"]
        elif tier == "C":
            violations = sum(ex["metrics"][key].get("violations_count", 0) for ex in runs)
            ready = (len(with_datum) >= min_distinct
                     and (not cond.get("require_zero_violations", True) or violations == 0))
        else:
            ready = len(with_datum) >= min_distinct
        readiness[tier][key] = ready

    return {
        "schema": ROLLUP_SCHEMA,
        "input": {"received": len(exports), "distinct_fingerprints": distinct},
        "pooled": pooled, "readiness": readiness, "tiers": tiers,
    }


# ── Human ratified 门禁 ────────────────────────────────────────────────────
def ratified_drift(page: dict, key: str | None = None, ratified: dict | None = None) -> list[str]:
    """比较参考页 JSON 块与构建期常量；有差异即红，逼两者同 PR 移动。"""
    key = CALIBRATION_KEY if key is None else key
    ratified = CALIBRATION_RATIFIED if ratified is None else ratified
    drift: list[str] = []
    if page.get("schema") != RATIFIED_SCHEMA:
        drift.append(f"page schema {page.get('schema')!r} != {RATIFIED_SCHEMA!r}")
    if page.get("key") != key:
        drift.append(f"page key {page.get('key')!r} != CALIBRATION_KEY {key!r}")
    pr = page.get("ratified") or {}
    for k in sorted(set(pr) | set(ratified)):
        if pr.get(k) != ratified.get(k):
            drift.append(f"ratified[{k!r}] page={pr.get(k)!r} != code={ratified.get(k)!r}")
    return drift


# ── 两层存储路径（过程区 gitignored / durable git-tracked）──────────────────
def raw_export_path(topic: str, root: str | os.PathLike = ".") -> str:
    """逐 run 原始对账落 <root>/tmp/skills-outputs/zj-strategic-discuss/calibration/<topic>/。"""
    safe = "".join(c if c.isalnum() or c in ("-", "_") else "-" for c in topic)
    return str(Path(root) / "tmp" / "skills-outputs" / TOOL_NAME / "calibration" / safe)
