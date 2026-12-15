#!/usr/bin/env python3
"""S5 — 端到端 Provider 生成 → e2e 重放 byte-equal。

Authority: b-deterministic-bundle Plan §S5 / V5.

Two structurally separate phases:
  generate(bundle, provider, harness_rules, out) — reads raw + experiment + rules,
    calls the provider ONCE, writes a canonically-serialized decisions envelope
    to `out`. No Human-input parameter exists: generation is zero-intervention
    by construction. The bundle tree is never mutated (out is explicit).
  replay(bundle, decisions_path, out) — has NO provider parameter at all. It reads
    the persisted envelope and re-serializes it canonically to `out`. Because the
    serialization is identical, replay output is byte-equal to generation output.
    Replay NEVER calls a provider (V5 determinism boundary) — enforced
    structurally by the absence of a provider parameter, not by a prompt.

Runtime closure: reads only the bundle root + explicit paths passed by the caller.
No network, no credentials, no absolute path written into tracked files.
"""
from __future__ import annotations

import json
from pathlib import Path

import provider as prov

E_REPLAY_INPUT = "E_E2E_REPLAY_INPUT"


class E2EError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


def _canonical_bytes(envelope: dict) -> bytes:
    """One canonical serialization — the sole source of byte-equality."""
    return (json.dumps(envelope, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def generate(root: Path, provider: prov.Provider, harness_rules: list[dict], *, out: Path) -> Path:
    """Generate decisions from a fixed bundle with zero Human intervention."""
    inputs = prov.load_provider_input(Path(root), harness_rules=harness_rules)
    envelope = prov.render(inputs, provider)
    out = Path(out)
    out.write_bytes(_canonical_bytes(envelope))
    return out


def replay(root: Path, decisions_path: Path, *, out: Path) -> Path:
    """Replay from the persisted envelope ONLY — no provider parameter, by design."""
    try:
        data = json.loads(Path(decisions_path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise E2EError(E_REPLAY_INPUT, f"decisions unreadable: {exc}") from exc
    if not isinstance(data, dict) or data.get("schema_version") != prov.DECISIONS_SCHEMA_VERSION:
        raise E2EError(E_REPLAY_INPUT, "decisions schema_version mismatch")
    out = Path(out)
    out.write_bytes(_canonical_bytes(data))
    return out
