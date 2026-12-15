#!/usr/bin/env python3
"""S2 — Provider 可替换适配层（raw + 条件声明 + Harness 规则 → decisions）。

Authority: b-deterministic-bundle Plan §S2 / V2 / V5.

Design invariant: the DECISIONS SCHEMA IS FRAMEWORK-OWNED. A provider supplies
only the VALUES for a fixed set of fields; `generate()` validates every record
against that schema and rejects drift. Therefore two different providers on the
same input yield byte-identical schema (V2) — the shape can never be defined by
a provider, which is exactly what makes providers swappable without changing
the generation logic.

Determinism boundary (V5): `load_decisions()` reads the persisted envelope and
NEVER calls a provider. Replay is provider-free by construction. Runtime closure:
reads only the bundle root passed by the caller plus the experiment.yaml there;
no network, no credentials, no absolute path written into tracked files.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

DECISIONS_SCHEMA_VERSION = "decisions/v1"

# Fixed, ordered field set — the schema a provider may fill, no more (V2).
DECISION_FIELDS = ("id", "verdict", "basis", "harness_ref")

E_PROVIDER_INPUT = "E_PROVIDER_INPUT"
E_PROVIDER_SCHEMA = "E_PROVIDER_SCHEMA"
E_PROVIDER_RUNTIME = "E_PROVIDER_RUNTIME"


class ProviderError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


@dataclass
class ProviderInput:
    """The three inputs the Plan contract requires a provider to consume."""

    raw_entries: list[dict]      # raw/ quantitative input (scanned entries)
    experiment: dict             # meta-layer experiment.yaml declaration
    harness_rules: list[dict]    # S3 rule library (empty is legal at S2)


class Provider(Protocol):
    """Structural interface: any object with generate(inputs) -> list[dict] qualifies."""

    def generate(self, inputs: ProviderInput) -> list[dict]: ...


def load_provider_input(root: Path, *, harness_rules: list[dict] | None = None) -> ProviderInput:
    """Assemble ProviderInput from a bundle root. experiment.yaml is required (S1)."""
    root = Path(root).resolve()
    exp_path = root / "experiment.yaml"
    if not exp_path.is_file():
        raise ProviderError(E_PROVIDER_INPUT, "experiment.yaml missing (S1 meta layer)")
    try:
        import yaml
        experiment = yaml.safe_load(exp_path.read_text(encoding="utf-8")) or {}
    except Exception as exc:
        raise ProviderError(E_PROVIDER_INPUT, f"experiment.yaml invalid: {exc}") from exc
    if not isinstance(experiment, dict) or not experiment.get("target") or not experiment.get("condition"):
        raise ProviderError(E_PROVIDER_INPUT, "experiment.yaml needs target + condition")

    # raw entries: reuse the same scan rule as _core.entries (raw/ = quantitative input)
    import re
    raw = []
    for p in sorted(root.rglob("*.md")):
        if p.name in ("index.md", "log.md", "decisions.md"):
            continue
        if any(part.startswith(".") for part in p.relative_to(root).parts):
            continue
        text = p.read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---(?:\n|$)(.*)$", text, re.DOTALL)
        fm = {}
        body = m.group(2) if m else text
        if m:
            try:
                import yaml
                fm = yaml.safe_load(m.group(1)) or {}
            except Exception:
                fm = {}
        raw.append({
            "id": str(p.relative_to(root).with_suffix("")),
            "fm": fm if isinstance(fm, dict) else {},
            "body": body,
        })
    return ProviderInput(raw_entries=raw, experiment=experiment,
                         harness_rules=list(harness_rules or []))


def _validate_records(records: Any) -> list[dict]:
    """Schema gate: every record must have EXACTLY DECISION_FIELDS, no more/no less."""
    if not isinstance(records, list):
        raise ProviderError(E_PROVIDER_SCHEMA, "decisions must be a list")
    out = []
    for i, rec in enumerate(records):
        if not isinstance(rec, dict):
            raise ProviderError(E_PROVIDER_SCHEMA, f"decisions[{i}] not a mapping")
        if tuple(rec.keys()) != DECISION_FIELDS:
            raise ProviderError(E_PROVIDER_SCHEMA,
                                f"decisions[{i}] fields {tuple(rec.keys())} != {DECISION_FIELDS}")
        if not isinstance(rec["id"], str) or not isinstance(rec["verdict"], str):
            raise ProviderError(E_PROVIDER_SCHEMA, f"decisions[{i}] id/verdict must be str")
        out.append({k: rec[k] for k in DECISION_FIELDS})  # re-project in fixed order
    return out


def generate(inputs: ProviderInput, provider: Provider) -> list[dict]:
    """Invoke a provider and gate its output through the fixed schema."""
    try:
        raw = provider.generate(inputs)
    except ProviderError:
        raise
    except Exception as exc:
        raise ProviderError(E_PROVIDER_RUNTIME, f"provider raised {type(exc).__name__}: {exc}") from exc
    return _validate_records(raw)


def render(inputs: ProviderInput, provider: Provider) -> dict:
    """Return the versioned, persistable decisions envelope (deterministic)."""
    return {
        "schema_version": DECISIONS_SCHEMA_VERSION,
        "experiment": dict(inputs.experiment),
        "harness_refs": [r.get("id") for r in inputs.harness_rules if isinstance(r, dict)],
        "decisions": generate(inputs, provider),
    }


def load_decisions(path: Path) -> dict:
    """Provider-free replay read: parse the persisted envelope verbatim."""
    p = Path(path)
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ProviderError(E_PROVIDER_INPUT, f"decisions unreadable: {exc}") from exc
    if not isinstance(data, dict) or data.get("schema_version") != DECISIONS_SCHEMA_VERSION:
        raise ProviderError(E_PROVIDER_INPUT, "decisions schema_version mismatch")
    return data
