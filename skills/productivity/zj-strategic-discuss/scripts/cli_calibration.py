#!/usr/bin/env python3
"""okr calibrate — 算胜校准回路的固定命令面（ADR 0017 / F-5）。

子命令：
  record  追加一条观察事件到过程区 sidecar（逐 run 原始，gitignored）
  report  只读投影：metrics / readiness / calibrated 态；--export-out 产匿名 export
  rollup  汇集匿名 export：pooled 计数 + 逐档 readiness，绝不写阈值

Exit 0 成功；输入/门禁错误 exit 2 + stderr 错误码。Runtime 只读自身目录配置 + 调用方显式传入的文件。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import calibration as cal


def _die(exc: cal.CalibrationError) -> int:
    sys.stderr.write(f"{exc.code}: {exc.message}\n")
    return 2


def cmd_record(args, cfg) -> int:
    payload = None
    if args.verdict is not None:
        payload = {"verdict": args.verdict}
    try:
        cal.append_event(args.log, args.type, topic=args.topic, ref_id=args.ref,
                         agent=args.agent, value=args.value, payload=payload,
                         now=args.now, cfg=cfg)
    except cal.CalibrationError as exc:
        return _die(exc)
    print(json.dumps({"ok": True, "type": args.type, "log": str(args.log)}, ensure_ascii=False))
    return 0


def cmd_report(args, cfg) -> int:
    try:
        events = cal.read_events(args.log, cfg=cfg)
    except cal.CalibrationError as exc:
        return _die(exc)
    rep = cal.report_from_events(events, cfg)
    if args.export_out:
        ex = cal.build_anonymous_export(rep, cfg)
        Path(args.export_out).write_text(
            json.dumps(ex, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 0


def cmd_rollup(args, cfg) -> int:
    exports = []
    for p in args.exports:
        try:
            exports.append(json.loads(Path(p).read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError) as exc:
            return _die(cal.CalibrationError(cal.E_ROLLUP_INPUT, f"{p}: {exc}"))
    try:
        roll = cal.build_rollup(exports, cfg)
    except cal.CalibrationError as exc:
        return _die(exc)
    print(json.dumps(roll, ensure_ascii=False, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="okr calibrate — 算胜校准回路")
    sub = ap.add_subparsers(dest="cmd", required=True)

    rec = sub.add_parser("record", help="追加一条观察事件")
    rec.add_argument("log", help="过程区 sidecar 路径（gitignored）")
    rec.add_argument("--type", required=True, help="事件类型（见 calibration-config.json）")
    rec.add_argument("--topic", default=None)
    rec.add_argument("--ref", default=None)
    rec.add_argument("--agent", default=None)
    rec.add_argument("--value", type=float, default=None)
    rec.add_argument("--verdict", default=None, help="kept|split|regrouped（写入 payload）")
    rec.add_argument("--now", default=None, help="注入时钟（ISO-8601），省略用当前 UTC")

    rep = sub.add_parser("report", help="只读投影报告")
    rep.add_argument("log", help="过程区 sidecar 路径")
    rep.add_argument("--export-out", default=None, help="同时写匿名 export 到该文件")

    roll = sub.add_parser("rollup", help="汇集匿名 export")
    roll.add_argument("exports", nargs="+", help="一个或多个匿名 export JSON 文件")

    args = ap.parse_args(argv)
    try:
        cfg = cal.load_config()
    except cal.CalibrationError as exc:
        return _die(exc)

    return {"record": cmd_record, "report": cmd_report, "rollup": cmd_rollup}[args.cmd](args, cfg)


if __name__ == "__main__":
    raise SystemExit(main())
