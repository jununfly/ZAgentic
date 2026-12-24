#!/usr/bin/env python3
"""Shared core for the four CLI actions.

Runtime-closure safe: reads only the bundle root passed via --repo-root plus the
contract files shipped inside this skill directory. The bundle root is a runtime
parameter — never hardcoded, never a path in this file's tracked content.

One fact, one home (design §1.4): nodes live in entry frontmatter, edges/OPDs in
the single root graph file, OPL/Mermaid are derived renderings. sqlite is a pure
cache. No authority lives in the cache.
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:
    import yaml
except ModuleNotFoundError as exc:  # pragma: no cover - environment-dependent
    sys.stderr.write("error: PyYAML is required by zj-knowledge-bundle\n")
    raise SystemExit(2) from exc

CONFIG_NAME = ".zj-knowledge-bundle.json"
GRAPH_PATH = "opm-finished-products/graph.opm.yaml"
PRODUCT_DIR = "opm-finished-products"
SOURCE_DIR = "source-raw"
PROCESS_DIR = "inprogress"
CACHE_DIR = PROCESS_DIR + "/cache"
INDEX_NAME = "index.md"
CACHE_NAME = ".zj-kb-cache.sqlite3"

# §1.4 / Amendment (2026-12-24c) §C field registry (25 fields; mirror of opm-contract.md).
PERSISTED_FIELDS = frozenset({
    "kind", "id", "opd_id", "states",               # entry x-zj-opm
    "edges", "opds",                                # graph top
    "type", "source", "target", "from_state", "to_state",  # edges core
    "control_modifier", "state_spec", "cardinality", "path_label",
    "logical_operator", "source_role", "target_role",       # edges extensions
    "parent_id", "members", "context_type", "context_of",  # opds
    "schema_version", "topics", "okf_version",      # config + index
})
OPM_FIELDS = {"kind", "id", "opd_id", "states"}
GRAPH_TOP_FIELDS = {"edges", "opds"}
EDGE_FIELDS = {"type", "source", "target", "from_state", "to_state",
               "control_modifier", "state_spec", "cardinality", "path_label",
               "logical_operator", "source_role", "target_role"}
OPD_FIELDS = {"id", "parent_id", "members", "context_type", "context_of"}
CONFIG_FIELDS = {"schema_version", "topics"}
OKF_TOP_FIELDS = {
    "type", "status", "superseded_by", "tags", "sources", "generated",
    "verified", "stale_after", "x-zj-opm", "x-zj-image-semantics",
}

# ISO 19450:2024 procedural directions (Amendment 2026-12-24b §E).
# `event`/`condition` are control_modifier values (§3.14), not edge types.
EDGE_DIRECTION = {
    "consumption": ("object", "process"),
    "result": ("process", "object"),
    "effect": ("object", "process"),
    "agent": ("object", "process"),
    "instrument": ("object", "process"),
    "invocation": ("process", "process"),
    "exception": ("process", "process"),
}
STATEFUL_TYPES = {"effect"}
CONTROL_MODIFIERS = {"event", "condition"}
LOGICAL_OPERATORS = {"AND", "XOR", "OR"}
OPD_CONTEXT_TYPES = {"in-zooming", "unfolding"}
# §11 / opm-contract.md: closed symbolic cardinality set (no arbitrary ranges).
CARDINALITY_RE = re.compile(r"^(?:0\.\.1|1|1\.\.\*|N|N\.\.\*|\*)$")
# ISO 19450:2024 structural links: four full standard names (Amendment 2026-12-24b §C #37).
# Both ends may be object or process (§10.1, public equivalent source);
# direction follows OPL semantic order (§10.3, public equivalent source).
STRUCTURAL_TYPES = {
    "aggregation-participation", "exhibition-characterization",
    "generalization-specialization", "classification-instantiation",
}
# Amendment (2026-12-24c) #43: §10.3 role direction, single authority for
# (source_role, target_role) per structural link type (public equivalent source).
STRUCTURAL_ROLES = {
    "aggregation-participation": ("part", "whole"),
    "exhibition-characterization": ("object", "feature"),
    "generalization-specialization": ("specific", "general"),
    "classification-instantiation": ("instance", "class"),
}
DERIVED_START = "<!-- zj-opm:derived:start -->"
DERIVED_END = "<!-- zj-opm:derived:end -->"
# Protects every derived OPL sentence form (opm-contract.md "OPL sentence
# templates"). Node ids are relative paths (contain '/'), so requiring a
# path-shaped subject prevents ordinary prose ("Users requires training.")
# from being flagged as a hand-edited OPL line.
_OPL_PREDICATE = (
    r"is in state|consumes|yields|changes|handles|requires|triggers|invokes|"
    r"is interrupted by|occurs if|is a part of|is characterized by|is a|"
    r"is an instance of"
)
OPL_LINE_RE = re.compile(
    r"^\s*(?:"
    r"(?:An?\s+)?(?:object|process)\s+named\s+\S+\s+(?:exists|occurs)\."
    r"|[^\s/]+/[^\s]+\s+(?:" + _OPL_PREDICATE + r")\b.*\.$"
    r")",
    re.I,
)


class BundleError(Exception):
    """Runtime/validation error; `code` drives the CLI exit code."""


def parse_fm(text: str) -> tuple[dict, str]:
    """Split YAML/JSON frontmatter from body."""
    m = re.match(r"^---\n(.*?)\n---(?:\n|$)", text, re.DOTALL)
    if not m:
        return {}, text
    import yaml
    fm = yaml.safe_load(m.group(1))
    body = text[m.end():]
    return (fm if isinstance(fm, dict) else {}), body


def normalize_prose(text: str) -> str:
    """Canonical prose for raw/fulltext sha256 comparison (2026-12-23 Amendment).

    Strip frontmatter, drop every `> ` quote/meta line (raw keeps citation lines
    in place; fulltext hoists them into the top meta block), canonicalize
    bundle-relative `{slug}.assets/` URI prefixes (raw uses `<slug>.assets/`,
    fulltext uses `../../source-raw/<slug>.assets/`), then trim leading and
    trailing blank lines. Shared by ingest (writes sha256) and verify
    (compares sha256) so the two never drift.
    """
    _, body = parse_fm(text)
    lines = [ln for ln in body.splitlines() if not ln.startswith(">")]
    canonical = re.sub(
        r"\]\((?:\.\./)*(?:source-raw/)?([^/()]+)(?:\.assets|/assets)/",
        r"](\1.assets/",
        "\n".join(lines),
    )
    return canonical.strip("\n")


def normalize_raw_id(raw_ref: str) -> str:
    """Normalize a raw_ref (with or without .md) to a bundle-relative id without .md."""
    ref = raw_ref.removesuffix(".md")
    if ref.startswith(SOURCE_DIR + "/"):
        return ref
    if "/" not in ref:
        return f"{SOURCE_DIR}/{ref}"
    return ref


def is_process_path(root, p) -> bool:
    """Single authority for the `inprogress/` process zone in full-tree scans."""
    parts = Path(p).relative_to(Path(root)).parts
    return bool(parts) and parts[0] == PROCESS_DIR


def is_entry_path(root, p) -> bool:
    """Single authority for entry identity (2026-12-23 Amendment / Q8=B).

    Excludes root index.md/log.md, decisions.md, any dot-leading path segment,
    and the `inprogress/` process zone (physically inside the bundle root,
    gitignored). All five `*.md` scanners must call this instead of
    copy-pasting rules.
    """
    rel = Path(p).relative_to(Path(root))
    parts = rel.parts
    if not parts:
        return False
    if is_process_path(root, p):
        return False
    if rel.name in (INDEX_NAME, "log.md", "decisions.md"):
        return False
    return not any(part.startswith(".") for part in parts)


# --- loaders ---------------------------------------------------------------
def load_config(root):
    p = root / ".zj-knowledge-bundle.json"
    if not p.is_file():
        raise ValueError("config .zj-knowledge-bundle.json missing")
    import json
    data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("config schema invalid")
    return data


def load_graph(root):
    """Load the single product graph; missing or malformed graph fails loud.

    Q7′=B: a silent empty-graph fallback masks a broken layout as an empty
    model (checked==0 / false green), so callers must see the failure.
    """
    import yaml
    p = root / GRAPH_PATH
    if not p.is_file():
        raise ValueError(f"graph {GRAPH_PATH} missing")
    data = yaml.safe_load(p.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"graph {GRAPH_PATH} invalid: expected a mapping")
    return data


def index_okf_version(root):
    import yaml
    p = root / "index.md"
    if not p.is_file():
        return None
    text = p.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    if not m:
        return None
    data = yaml.safe_load(m.group(1)) or {}
    return data.get("okf_version") if isinstance(data, dict) else None


def entries(root):
    out = []
    for p in sorted(root.rglob("*.md")):
        if not is_entry_path(root, p):
            continue
        text = p.read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---(?:\n|$)(.*)$", text, re.DOTALL)
        if not m:
            out.append({"path": p, "id": str(p.relative_to(root).with_suffix("")),
                        "fm": {}, "body": text, "has_fm": False})
            continue
        import yaml
        fm = yaml.safe_load(m.group(1)) or {}
        out.append({"path": p, "id": str(p.relative_to(root).with_suffix("")),
                    "fm": fm if isinstance(fm, dict) else {},
                    "body": m.group(2), "has_fm": True})
    return out


def nodes(root):
    return {e["id"]: e for e in entries(root) if "x-zj-opm" in e["fm"]}


# --- derived rendering -------------------------------------------------------
# OPL subject direction per opm-contract (decision #24). The tuple is
# (sentence-formatter) keyed by edge type; source/target follow ISO 19450:2024
# direction in the graph, but the OPL subject follows the standard's sentence.
def _opl_for_edge(edge):
    """Return the OPL sentence for one edge, or None for an unknown type.

    Amendment (2026-12-24b) §E: standard OPL sentences per Dov Dori syntax
    (public equivalent source; NOT a clause-by-clause verification of the full
    ISO 19450:2024 text). `event`/`condition` are `control_modifier` values on
    a base link (§3.14), never standalone edge types.
    """
    src, tgt, typ = edge.get("source"), edge.get("target"), edge.get("type")
    if typ == "consumption":      # object -> process
        sent = f"{tgt} consumes {src}."
    elif typ == "result":         # process -> object
        sent = f"{src} yields {tgt}."
    elif typ == "effect":         # object -> process; state change carried by two fields
        sent = f"{tgt} changes {src} from state {edge.get('from_state')} to state {edge.get('to_state')}."
    elif typ == "agent":          # object -> process
        sent = f"{src} handles {tgt}."
    elif typ == "instrument":     # object -> process
        sent = f"{tgt} requires {src}."
    elif typ == "invocation":     # process -> process
        sent = f"{src} invokes {tgt}."
    elif typ == "exception":      # process -> process
        sent = f"{src} is interrupted by {tgt}."
    elif typ == "aggregation-participation":
        sent = f"{src} is a part of {tgt}."
    elif typ == "generalization-specialization":
        sent = f"{src} is a {tgt}."
    elif typ == "exhibition-characterization":
        sent = f"{src} is characterized by {tgt}."
    elif typ == "classification-instantiation":
        sent = f"{src} is an instance of {tgt}."
    else:
        return None

    control_modifier = edge.get("control_modifier")
    if control_modifier == "event":
        sent = (f"{src} triggers and handles {tgt}." if typ == "agent"
                else f"{src} triggers {tgt} occurs.")
    elif control_modifier == "condition":
        sent = (f"{src} occurs if {tgt} exists." if typ == "result"
                else f"{tgt} occurs if {src} exists.")

    extras = _format_extras(edge, style="opl")
    if extras:
        sent = sent[:-1] + " " + " ".join(extras) + "."
    return sent


def _format_extras(edge, *, style):
    """Single authority for extension-field presence and order in derived text.

    `style='opl'` renders `cardinality C` and `(AND|XOR|OR)`; `style='mermaid'`
    renders `[C]` and omits the logical operator (already in the OPL sentence).
    """
    parts = []
    if edge.get("state_spec"):
        parts.append(f"in state {edge['state_spec']}")
    if edge.get("cardinality"):
        parts.append(f"cardinality {edge['cardinality']}" if style == "opl"
                     else f"[{edge['cardinality']}]")
    if style == "opl" and edge.get("logical_operator"):
        parts.append(f"({edge['logical_operator']})")
    if edge.get("path_label"):
        parts.append(f"[path: {edge['path_label']}]")
    return parts


# Mermaid edge label per type (Amendment 2026-12-24b §E / opm-contract mapping).
_MERMAID_LABEL = {
    "consumption": "consumes", "result": "yields",
    "effect": None,  # from_state -> to_state, built inline
    "agent": "handles", "instrument": "requires",
    "invocation": "invokes", "exception": "interrupted by",
    "aggregation-participation": "part of",
    "generalization-specialization": "is a",
    "exhibition-characterization": "characterized by",
    "classification-instantiation": "instance of",
}


def _edge_mermaid_label(edge):
    """Single authority for a derived Mermaid edge label (Amendment 2026-12-24b)."""
    typ = edge.get("type")
    label = (f"{edge.get('from_state')} -> {edge.get('to_state')}" if typ == "effect"
             else _MERMAID_LABEL.get(typ))
    if label is None:
        return None
    parts = [label]
    if edge.get("control_modifier"):
        parts.insert(0, edge["control_modifier"])
    parts.extend(_format_extras(edge, style="mermaid"))
    return " ".join(parts)


def _opd_subgraph_line(opd):
    """Single authority for OPD subgraph header (§14 context management)."""
    oid = opd.get("id", "opd")
    ctx = opd.get("context_type")
    title = f"{oid} ({ctx} of {opd.get('context_of')})" if ctx else oid
    return f'  subgraph {oid}["{title}"]'


def _build_derived_lines(eid, kind, states, nearby, owning):
    """Single authority for every derived OPL/Mermaid formatting line.

    Amendment (2026-12-24c) #44: both render_derived (full scan) and
    graph_adj.render_derived_fast (adjacency lookup) delegate here; only the
    lookup strategy differs, so byte-equality is structural.
    """
    lines = ["<!-- zj-opm:derived:start -->"]
    if kind == "object":
        lines.append(f"An object named {eid} exists.")
        for s in (states or []):
            lines.append(f"{eid} is in state {s}.")
    else:
        lines.append(f"A process named {eid} occurs.")
    for edge in nearby:
        sentence = _opl_for_edge(edge)
        if sentence:
            lines.append(sentence)
    lines.append("")
    lines.append("```mermaid")
    lines.append("flowchart TD")
    indent = "  "
    if owning:
        lines.append(_opd_subgraph_line(owning[0]))
        indent = "    "
    shape = f'("{eid}")' if kind == "process" else f'["{eid}"]'
    lines.append(f"{indent}N_{eid.replace('/', '_')}{shape}")
    if states:
        lines.append(f'{indent}note for N_{eid.replace("/", "_")} "states: {", ".join(states)}"')
    for edge in nearby:
        src, tgt = edge.get("source"), edge.get("target")
        label = _edge_mermaid_label(edge)
        if label is None:
            continue
        other = tgt if src == eid else src
        lines.append(f"{indent}N_{eid.replace('/', '_')} -->|{label}| N_{other.replace('/', '_')}")
    if owning:
        lines.append("  end")
    lines.append("```")
    lines.append("<!-- zj-opm:derived:end -->")
    return "\n".join(lines) + "\n"


def render_derived(entry, graph):
    """Generate the OPL + Mermaid derived block from structured definitions.

    Full mapping per opm-contract (decision #24): object nodes square, process
    nodes round, typed edge labels, state notes, OPD subgraph; OPL sentences
    use the standard's subject direction and cover the four structural links.
    A block renders the local neighborhood: the entry itself plus edges where
    it is an endpoint — the OPD full graph is a separate concern (decision 6A).
    """
    fm = entry["fm"]
    opm = fm.get("x-zj-opm") or {}
    eid = entry["id"]
    kind = opm.get("kind", "object")
    states = opm.get("states") or []
    edges = graph.get("edges") or []
    opds = graph.get("opds") or []
    nearby = [e for e in edges if isinstance(e, dict)
              and (e.get("source") == eid or e.get("target") == eid)]
    owning = [o for o in opds if isinstance(o, dict) and eid in (o.get("members") or [])]
    return _build_derived_lines(eid, kind, states, nearby, owning)


def split_derived(body):
    """Return (user_body, derived_block_or_None)."""
    m = re.search(r"<!-- zj-opm:derived:start -->\n(.*?)<!-- zj-opm:derived:end -->\n?",
                  body, re.DOTALL)
    if not m:
        return body, None
    return body[:m.start()] + body[m.end():], m.group(0)


# --- trust / freshness -------------------------------------------------------
def _dt(s):
    from datetime import datetime, timezone
    # yaml.safe_load auto-converts an unquoted ISO timestamp into a datetime
    # instance; rejecting non-str inputs turned every hand-written entry with
    # an unquoted `at:` into a false not-fresh/unverified verdict (regression
    # 2026-12-17). Accept what yaml already parsed.
    if isinstance(s, datetime):
        return s
    if not isinstance(s, str):
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None


def current_events(fm):
    gen = _dt((fm.get("generated") or {}).get("at") if isinstance(fm.get("generated"), dict) else None)
    evs = fm.get("verified") or []
    if isinstance(evs, dict):
        evs = [evs]
    out = []
    for e in evs:
        if not isinstance(e, dict):
            continue
        at = _dt(e.get("at"))
        if at is None:
            continue
        if gen is None or at >= gen:
            out.append(e)
    return out


def trust_tier(fm):
    evs = current_events(fm)
    for e in evs:
        if str(e.get("scheme", "")).startswith("human:"):
            return "human-reviewed"
    for e in evs:
        if str(e.get("scheme", "")).startswith("team:"):
            return "machine-confirmed"
    return "unverified"


def freshness(fm, now=None):
    """Wall-clock freshness (design decision #22).

    `stale_after` is a duration from `generated.at`; the entry is `not-fresh`
    once generated + duration < now. Missing / empty stale_after makes no
    freshness claim -> `fresh`. An unparseable value, or a stale_after with no
    generated start point, cannot be honored -> `not-fresh`.

    `now` is injectable so tests are deterministic (R6: no --now public flag);
    when omitted it defaults to the current UTC time for the verify path.
    """
    import re
    from datetime import timedelta, datetime, timezone

    raw = fm.get("stale_after")
    if raw is None or raw == "" or raw == []:
        return "fresh"
    if not isinstance(raw, str) or not re.fullmatch(r"\d+[dwmh]", raw):
        return "not-fresh"
    gen = _dt((fm.get("generated") or {}).get("at") if isinstance(fm.get("generated"), dict) else None)
    if gen is None:
        return "not-fresh"
    amount, unit = int(raw[:-1]), raw[-1]
    delta = {
        "h": timedelta(hours=amount),
        "d": timedelta(days=amount),
        "w": timedelta(weeks=amount),
        "m": timedelta(days=30 * amount),
    }[unit]
    if now is None:
        now = datetime.now(timezone.utc)
    elif isinstance(now, str):
        now = _dt(now)
    if now is None:
        return "not-fresh"
    if gen.tzinfo is None:
        gen = gen.replace(tzinfo=timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    return "not-fresh" if gen + delta < now else "fresh"


# --- audit ------------------------------------------------------------------
EDGE_TYPES = set(EDGE_DIRECTION) | STRUCTURAL_TYPES


def audit_bundle(root, entries_fn=None):
    """Return (errors, warns, checked). Pure validation; no writes.

    entries_fn is an optional derived provider (P4 parse cache). Default is the
    authority scan `entries`; the byte-compare against render_derived is unchanged.
    """
    if entries_fn is None:
        entries_fn = entries
    errors, warns = [], []
    checked = 0

    # #19 non-git target
    if not (root / ".git").exists():
        errors.append("target is not a git repository; initialize it first")

    # #20 config
    try:
        cfg = load_config(root)
    except Exception as exc:
        errors.append(f"config problem: {exc}")
        cfg = {}
    else:
        for k in cfg:
            if k not in CONFIG_FIELDS:
                errors.append(f"unregistered config field: {k}")  # #26 / #25
        if str(cfg.get("schema_version")) != "4":
            errors.append(f"schema_version must be 4 (found {cfg.get('schema_version')!r})")  # #43

    graph = load_graph(root)

    # #30 no nodes field + graph field registry
    for k in graph:
        if k not in GRAPH_TOP_FIELDS:
            errors.append(f"unregistered graph field: {k}")

    nd = {e["id"]: e for e in entries_fn(root) if "x-zj-opm" in e["fm"]}
    checked += len(entries_fn(root)) + len(graph.get("edges") or []) + len(graph.get("opds") or [])

    # entries
    for e in entries_fn(root):
        fm = e["fm"]
        if not e["has_fm"] or "type" not in fm:
            errors.append(f"{e['id']}: missing type")  # #1
        for k in fm:
            if k not in OKF_TOP_FIELDS:
                errors.append(f"{e['id']}: unregistered entry field: {k}")  # #25
        if "attribution" in fm:
            errors.append(f"{e['id']}: attribution by position forbidden")  # #9
        if "x-zj-opm" in fm:
            opm = fm["x-zj-opm"]
            if not isinstance(opm, dict):
                errors.append(f"{e['id']}: x-zj-opm must be a mapping")
            else:
                for k in opm:
                    if k not in OPM_FIELDS:
                        errors.append(f"{e['id']}: unregistered x-zj-opm field: {k}")  # #25
                if opm.get("kind") not in ("object", "process"):
                    errors.append(f"{e['id']}: bad x-zj-opm.kind")
                # ISO 19450:2024 §3.3/§3.16/§3.69: state is an attribute of an
                # object, never of a process.
                if opm.get("kind") == "process" and "states" in opm:
                    errors.append(f"{e['id']}: process node cannot have states")  # #5
                # x-zj-opm.id MUST equal the entry path relative to the bundle root
                # minus .md (design §5.2 / opm-contract). Otherwise node identity
                # and edge endpoints diverge — a latent double-definition.
                if opm.get("id") != e["id"]:
                    errors.append(f"{e['id']}: x-zj-opm.id != entry path minus .md")
        # #4 attested claim without attester -> warn, never the word "attested" in report
        for ev in (fm.get("verified") or [] if isinstance(fm.get("verified"), list) else []):
            if isinstance(ev, dict) and ev.get("runtime") and not ev.get("attester"):
                warns.append(f"{e['id']}: unverified attestation claim")
        # #10 broken markdown link -> warn; #27 bundle-internal assets missing -> ERROR
        for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", e["body"]):
            if target.startswith(("http://", "https://", "#")):
                continue
            cand = (e["path"].parent / target).resolve()
            if not cand.exists():
                # An asset under a bundle-internal assets/ dir is our own durable
                # payload: losing it corrupts the archive -> ERROR (#27). External
                # links stay WARN (not under our control, decision #12 spirit).
                parts = Path(target).parts
                if "assets" in parts or any(part.endswith(".assets") for part in parts):
                    errors.append(f"{e['id']}: missing bundle asset {target}")
                else:
                    warns.append(f"{e['id']}: broken markdown link {target}")
        # #13/#14/#15 derived rendering conflicts: user body outside derived
        # region must not carry rendering artifacts.
        user_body, derived = split_derived(e["body"])
        for line in user_body.splitlines():
            if "```mermaid" in line:
                errors.append(f"{e['id']}: mermaid outside derived block")  # #15
            if OPL_LINE_RE.match(line) or "@@" in line or "HAND-EDIT" in line:
                errors.append(f"{e['id']}: hand-edited OPL outside derived block")  # #13/#14
        if "x-zj-opm" in fm and derived is not None:
            expected = render_derived(e, graph)
            if derived != expected:
                errors.append(f"{e['id']}: derived rendering conflicts with structure")  # #13

    # edges: registry, direction, state fields, missing node refs
    structural_edges = []
    for i, edge in enumerate(graph.get("edges") or []):
        if not isinstance(edge, dict):
            errors.append(f"edge[{i}]: not a mapping")
            continue
        for k in edge:
            if k not in EDGE_FIELDS:
                errors.append(f"edge[{i}]: unregistered field {k}")  # #25
        typ = edge.get("type")
        if typ not in EDGE_TYPES:
            errors.append(f"edge[{i}]: unknown type {typ}")
            continue
        src, tgt = edge.get("source"), edge.get("target")
        if src not in nd or tgt not in nd:
            errors.append(f"edge[{i}]: references missing node")  # #6
            continue
        skind = (nd[src]["fm"].get("x-zj-opm") or {}).get("kind")
        tkind = (nd[tgt]["fm"].get("x-zj-opm") or {}).get("kind")
        if typ in STRUCTURAL_TYPES:
            # Amendment (2026-12-24c) #43: §10.1 allows structural links between
            # object and/or process; §10.3 role direction is mechanically checked
            # via STRUCTURAL_ROLES (public equivalent source, NOT full text).
            if skind not in ("object", "process") or tkind not in ("object", "process"):
                errors.append(f"edge[{i}]: structural link endpoint kind invalid")
            exp_roles = STRUCTURAL_ROLES[typ]
            got_roles = (edge.get("source_role"), edge.get("target_role"))
            if got_roles != exp_roles:
                errors.append(f"edge[{i}]: invalid structural roles {got_roles!r} for {typ}")
            structural_edges.append((src, tgt, typ))
        elif typ in EDGE_DIRECTION:
            exp_s, exp_t = EDGE_DIRECTION[typ]
            if (skind, tkind) != (exp_s, exp_t):
                errors.append(f"edge[{i}]: wrong direction for {typ}")  # #27
            if "source_role" in edge or "target_role" in edge:
                errors.append(f"edge[{i}]: structural role on procedural edge")

        # Amendment (2026-12-24b) §D extension fields — fail loud on any bad value.
        control_modifier = edge.get("control_modifier")
        if control_modifier is not None:
            if control_modifier not in CONTROL_MODIFIERS or typ not in EDGE_DIRECTION:
                errors.append(f"edge[{i}]: invalid control_modifier {control_modifier!r}")
        logical_operator = edge.get("logical_operator")
        if logical_operator is not None:
            if logical_operator not in LOGICAL_OPERATORS or control_modifier is None:
                errors.append(f"edge[{i}]: invalid logical_operator {logical_operator!r}")
        cardinality = edge.get("cardinality")
        if cardinality is not None:
            if not isinstance(cardinality, str) or not CARDINALITY_RE.fullmatch(cardinality):
                errors.append(f"edge[{i}]: invalid cardinality {cardinality!r}")
        path_label = edge.get("path_label")
        if path_label is not None:
            if not isinstance(path_label, str) or not path_label.strip():
                errors.append(f"edge[{i}]: invalid path_label {path_label!r}")
        spec = edge.get("state_spec")
        if spec is not None:
            src_states = (nd[src]["fm"].get("x-zj-opm") or {}).get("states") or []
            if skind != "object" or spec not in src_states:
                errors.append(f"edge[{i}]: invalid state_spec {spec!r}")

        has_from, has_to = "from_state" in edge, "to_state" in edge
        if typ not in STATEFUL_TYPES:
            if has_from or has_to:
                errors.append(f"edge[{i}]: state field on non-effect edge")  # #28/#29
        else:
            if not (has_from and has_to):
                errors.append(f"edge[{i}]: effect edge needs both state fields")  # #28
            else:
                states = (nd[src]["fm"].get("x-zj-opm") or {}).get("states") or []
                if edge.get("from_state") not in states or edge.get("to_state") not in states:
                    errors.append(f"edge[{i}]: state value not in source states")  # #28
                # ISO 19450:2024 §3.16: effect is a change in state.
                if edge.get("from_state") == edge.get("to_state"):
                    errors.append(f"edge[{i}]: effect requires distinct from_state/to_state")

    # Amendment (2026-12-24c) #43: §10.3 structural direction consistency.
    # No reverse/duplicate edge on the same unordered pair; subgraph is a DAG.
    seen_pairs = set()
    structural_adj: dict[str, list[tuple[str, str]]] = {}
    for src, tgt, typ in structural_edges:
        pair = frozenset((src, tgt))
        if len(pair) == 2 and pair in seen_pairs:
            errors.append(f"structural edge: reverse or duplicate direction between {src} and {tgt}")
        seen_pairs.add(pair)
        structural_adj.setdefault(src, []).append((tgt, typ))
    color: dict[str, int] = {}
    for start in structural_adj:
        if color.get(start, 0) != 0:
            continue
        color[start] = 1
        stack = [(start, iter(structural_adj.get(start, [])))]
        while stack:
            node, it = stack[-1]
            nxt = next(it, None)
            if nxt is None:
                color[node] = 2
                stack.pop()
                continue
            child, _typ = nxt
            c = color.get(child, 0)
            if c == 1:
                errors.append(f"structural edge: directed cycle involving {child}")
                break
            if c == 0:
                color[child] = 1
                stack.append((child, iter(structural_adj.get(child, []))))
        else:
            continue
        break

    # opds: registry, cycle, dangling parent, member refs
    opds = graph.get("opds") or []
    ids = set()
    for o in opds:
        if isinstance(o, dict) and o.get("id"):
            ids.add(o["id"])
    for i, o in enumerate(opds):
        if not isinstance(o, dict):
            errors.append(f"opd[{i}]: not a mapping")
            continue
        for k in o:
            if k not in OPD_FIELDS:
                errors.append(f"opd[{i}]: unregistered field {k}")
        ctx = o.get("context_type")
        ctx_of = o.get("context_of")
        if ctx is not None:
            if ctx not in OPD_CONTEXT_TYPES or ctx_of is None:
                errors.append(f"opd[{i}]: invalid context_type/context_of")
        elif ctx_of is not None:
            errors.append(f"opd[{i}]: context_of without context_type")
        if ctx_of is not None and ctx_of not in nd and ctx_of not in ids:
            errors.append(f"opd[{i}]: dangling context_of")
        pid = o.get("parent_id")
        if pid is not None and pid not in ids:
            errors.append(f"opd[{i}]: dangling parent")  # #12
    # cycle detection
    parent = {o.get("id"): o.get("parent_id") for o in opds if isinstance(o, dict)}
    for start in parent:
        seen, cur = set(), start
        while cur is not None:
            if cur in seen:
                errors.append("opd parent cycle")  # #11
                break
            seen.add(cur)
            cur = parent.get(cur)

    if checked == 0:
        warns.append("checked == 0: nothing validated")
    return errors, warns, checked


# --- cache ------------------------------------------------------------------
def tree_digest(root, exclude_names=(CACHE_NAME,)):
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if not p.is_file() or is_process_path(root, p):
            continue
        if any(part.startswith(".") and part != CONFIG_NAME for part in rel.parts):
            continue
        if p.name in exclude_names:
            continue
        h.update(str(p.relative_to(root)).encode("utf-8"))
        h.update(p.read_bytes())
    return h.hexdigest()


def cache_dir(root):
    """Single authority for creating the gitignored inprogress/cache/ zone."""
    ensure_cache_ignored(root)
    d = root / CACHE_DIR
    d.mkdir(parents=True, exist_ok=True)
    return d


def cache_path(root):
    """Derived cache lives in the gitignored inprogress/cache/ process zone."""
    return cache_dir(root) / CACHE_NAME


def ensure_cache_ignored(root, *names):
    """Keep the process zone and derived caches out of git (design §1.4 / #9).

    Append relative entries to the bundle root's .gitignore, idempotently.
    Only relative paths are written — never an absolute path (ADR 0010).
    `inprogress/` is always ensured so every cache writer enforces Q8=B.
    """
    gi = root / ".gitignore"
    lines = gi.read_text(encoding="utf-8").splitlines() if gi.is_file() else []
    for entry in (PROCESS_DIR + "/", *names):
        if entry not in lines:
            lines.append(entry)
    gi.write_text("\n".join(lines) + "\n", encoding="utf-8")


def rebuild_cache(root):
    """Pure derived cache rebuild; never an authority, never audited."""
    ensure_cache_ignored(root)
    p = cache_path(root)
    con = sqlite3.connect(str(p))
    try:
        con.execute("DROP TABLE IF EXISTS entry")
        # tier/freshness are read-time computations, never persisted to a cache
        # column (SKILL.md / bundle-contract trust tiers; design §4). The cache
        # stores only the raw text so a consumer recomputes with current events.
        con.execute("CREATE TABLE entry (id TEXT PRIMARY KEY, body TEXT)")
        cfg = {}
        try:
            cfg = load_config(root)
        except Exception:
            pass
        for e in entries(root):
            con.execute(
                "INSERT OR REPLACE INTO entry VALUES (?,?)",
                (e["id"], e["body"]),
            )
        con.execute("DROP TABLE IF EXISTS meta")
        con.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)")
        con.execute("INSERT INTO meta VALUES ('tree_digest',?)", (tree_digest(root),))
        con.execute("INSERT INTO meta VALUES ('schema_version',?)", (str(cfg.get("schema_version", 0)),))
        con.commit()
    finally:
        con.close()


def main_entry(action, argv=None, allow_extra=False):
    """Shared arg parser + runtime exception mapping (exit 2, no ERROR: line).

    allow_extra lets a caller (e.g. audit --no-cache) parse its own flags after
    the shared --repo-root is extracted; default stays strict for all other CLIs.
    """
    import argparse
    ap = argparse.ArgumentParser(prog=action)
    ap.add_argument("--repo-root", required=True)
    ns = ap.parse_known_args(argv)[0] if allow_extra else ap.parse_args(argv)
    root = Path(ns.repo_root).resolve()
    if not root.is_dir():
        raise BundleError("repo-root is not a directory")
    return root
