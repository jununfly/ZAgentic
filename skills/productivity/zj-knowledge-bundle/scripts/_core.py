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

# §1.4 frozen field registry (machine-readable mirror of opm-contract.md).
PERSISTED_FIELDS = frozenset({
    "kind", "id", "opd_id", "states", "edges", "opds", "type", "source",
    "target", "from_state", "to_state", "parent_id", "members",
    "schema_version", "topics", "okf_version",
})
OPM_FIELDS = {"kind", "id", "opd_id", "states"}
GRAPH_TOP_FIELDS = {"edges", "opds"}
EDGE_FIELDS = {"type", "source", "target", "from_state", "to_state"}
OPD_FIELDS = {"id", "parent_id", "members"}
CONFIG_FIELDS = {"schema_version", "topics"}
OKF_TOP_FIELDS = {
    "type", "status", "superseded_by", "tags", "sources", "generated",
    "verified", "stale_after", "x-zj-opm", "x-zj-image-semantics",
}

# ISO 19450:2024 edge direction by type (design §1.4 table; §3.10/§3.20/§9.1/§9.2/§9.5).
EDGE_DIRECTION = {
    "consumption": ("object", "process"),
    "result": ("process", "object"),
    "effect": ("object", "process"),
    "agent": ("object", "process"),
    "instrument": ("object", "process"),
    "event": ("object", "process"),
    "condition": ("object", "process"),
    "exception": ("process", "process"),
}
STATEFUL_TYPES = {"effect"}
# ISO 19450:2024 structural links (decision #24; semantically identical to
# GB/T 39470-2020): four kinds, both ends object, directed by OPL semantic
# order (part->whole etc.), NOT by EDGE_DIRECTION kinds.
STRUCTURAL_TYPES = {
    "aggregation-participation", "generalization-specialization",
    "characterization", "classification-instantiation",
}
DERIVED_START = "<!-- zj-opm:derived:start -->"
DERIVED_END = "<!-- zj-opm:derived:end -->"
OPL_LINE_RE = re.compile(
    r"^\s*(?:An?\s+)?(?:object|process)\b.*\b(?:exists|occurs|consumes|yields|changes)\b",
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
    """Return the OPL sentence for one edge, or None for an unknown type."""
    src, tgt, typ = edge.get("source"), edge.get("target"), edge.get("type")
    if typ == "consumption":      # object -> process; OPL: <process> consumes <object>
        return f"{tgt} consumes {src}."
    if typ == "result":           # process -> object; OPL: <process> yields <object>
        return f"{src} yields {tgt}."
    if typ == "effect":           # object -> process; OPL: <process> changes <object> ...
        return f"{tgt} changes {src} from state {edge.get('from_state')} to state {edge.get('to_state')}."
    if typ == "agent":            # object -> process; OPL: <object> triggers <process>
        return f"{src} triggers {tgt}."
    if typ == "instrument":       # object -> process; OPL: <process> is performed with <instrument>
        return f"{tgt} is performed with {src}."
    if typ == "exception":        # process -> process
        return f"{src} is interrupted by {tgt}."
    if typ == "aggregation-participation":
        return f"{src} is a part of {tgt}."
    if typ == "generalization-specialization":
        return f"{src} is a {tgt}."
    if typ == "characterization":
        return f"{src} is characterized by {tgt}."
    if typ == "classification-instantiation":
        return f"{src} is an instance of {tgt}."
    if typ == "event":            # object -> process; OPL: <object> triggers <process>
        return f"{src} triggers {tgt}."
    if typ == "condition":        # object -> process; OPL: <process> occurs if <object> exists
        return f"{tgt} occurs if {src} exists."
    return None


# Mermaid edge label per type (decision #24 / opm-contract mapping).
_MERMAID_LABEL = {
    "consumption": "consumes", "result": "yields",
    "effect": None,  # from_state -> to_state, built inline
    "agent": "agent", "instrument": "instrument", "exception": "exception",
    "aggregation-participation": "part of",
    "generalization-specialization": "is a",
    "characterization": "characterized by",
    "classification-instantiation": "instance of",
    "event": "event", "condition": "condition",
}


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
    edges = graph.get("edges") or []
    opds = graph.get("opds") or []
    nearby = [e for e in edges if isinstance(e, dict)
              and (e.get("source") == eid or e.get("target") == eid)]

    lines = ["<!-- zj-opm:derived:start -->"]
    if kind == "object":
        lines.append(f"An object named {eid} exists.")
        for s in (opm.get("states") or []):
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
    owning = [o for o in opds if isinstance(o, dict) and eid in (o.get("members") or [])]
    indent = "  "
    if owning:
        lines.append(f'  subgraph {owning[0].get("id", "opd")}["{owning[0].get("id", "opd")}"]')
        indent = "    "
    shape = f'("{eid}")' if kind == "process" else f'["{eid}"]'
    lines.append(f"{indent}N_{eid.replace('/', '_')}{shape}")
    states = opm.get("states") or []
    if states:
        lines.append(f'{indent}note for N_{eid.replace("/", "_")} "states: {", ".join(states)}"')
    for edge in nearby:
        src, tgt, typ = edge.get("source"), edge.get("target"), edge.get("type")
        if typ == "effect":
            label = f"{edge.get('from_state')} -> {edge.get('to_state')}"
        else:
            label = _MERMAID_LABEL.get(typ)
        if label is None:
            continue
        other = tgt if src == eid else src
        lines.append(f"{indent}N_{eid.replace('/', '_')} -->|{label}| N_{other.replace('/', '_')}")
    if owning:
        lines.append("  end")
    lines.append("```")
    lines.append("<!-- zj-opm:derived:end -->")
    return "\n".join(lines) + "\n"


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
EDGE_TYPES = set(EDGE_DIRECTION) | {"event", "condition"} | STRUCTURAL_TYPES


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
            # structural link: both endpoints must be objects; direction is the
            # OPL semantic order (source->target), not an EDGE_DIRECTION kind pair.
            if (skind, tkind) != ("object", "object"):
                errors.append(f"edge[{i}]: structural link endpoints must both be objects")
        elif typ in EDGE_DIRECTION:
            exp_s, exp_t = EDGE_DIRECTION[typ]
            if (skind, tkind) != (exp_s, exp_t):
                errors.append(f"edge[{i}]: wrong direction for {typ}")  # #27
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
