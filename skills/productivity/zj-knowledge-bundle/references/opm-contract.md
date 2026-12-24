# OPM contract — nodes, edges, OPD, OPL/Mermaid, field whitelist

OPM (ISO 19450:2024) is the semantic layer: one model expresses both structure and
behavior. Authority: `design.knowledge-bundle-skill` §1.4 / §2.5 / §5.2 / §5.3 +
`## Amendment (2026-12-24b)` (supersedes decision #24's frozen contract).
Every persisted field is registered in §1.4 / Amendment §D; this page is the
machine-readable whitelist and the rendering templates derived from it.

**Evidence boundary**: public equivalent sources (Dov Dori OPL syntax, public OPM
specification summaries, ISO 19450:2024 official §3 terms and clause outline) —
**NOT a clause-by-clause verification against the full ISO 19450:2024 text**.

## Nodes

A node is defined **once**, in an entry's `x-zj-opm` frontmatter:

- `kind`: `object` or `process` (other values → audit ERROR). An entry with no
  `x-zj-opm` is still a valid plain OKF entry.
- `id`: MUST equal the entry path relative to the bundle root minus `.md`.
- `opd_id`: the owning OPD view id.
- `states`: inline list on an object only; a state is an object attribute, not a thing (ISO 19450:2024 §3.3/§3.16/§3.69). A process node must not carry `states`.

The node set is obtained by scanning entries for `x-zj-opm`. There is no separate
node-list field in `opm-finished-products/graph.opm.yaml`; adding one is an unregistered-field ERROR.

## Edges — direction, control modifiers and state (ISO 19450:2024)

Edges live **only** in `opm-finished-products/graph.opm.yaml`, under `edges[]`. An edge
has no owner; `source`/`target` are directed by `type`:

### Procedural links (`EDGE_DIRECTION`)

| `type` | Direction | state fields |
| --- | --- | --- |
| `consumption` | object → process | forbidden (existence change) |
| `result` | process → object | forbidden (existence change) |
| `effect` | object → process | `from_state` + `to_state` required; values from source object's `states`, distinct |
| `agent` | object → process | forbidden |
| `instrument` | object → process | forbidden |
| `invocation` | process → process | forbidden |
| `exception` | process → process | forbidden |

`event` and `condition` are **not** edge `type` values (unknown type → ERROR).
Per §3.14 they are `control_modifier` values on a procedural base link.

### Structural links (`STRUCTURAL_TYPES`, four full standard names)

`aggregation-participation`, `exhibition-characterization`,
`generalization-specialization`, `classification-instantiation`. Both endpoints
may be object or process (§10.1, public equivalent source). Direction is
**mechanically checked** (Amendment 2026-12-24c #43, §10.3 public equivalent
source, NOT full-text verification):

| `type` | required `source_role` | required `target_role` |
| --- | --- | --- |
| `aggregation-participation` | `part` | `whole` |
| `generalization-specialization` | `specific` | `general` |
| `exhibition-characterization` | `object` | `feature` |
| `classification-instantiation` | `instance` | `class` |

Legal role pairs are the single authority `_core.STRUCTURAL_ROLES`. Structural
edges must carry both `source_role` and `target_role` matching their `type`;
missing, mismatched or unknown roles are ERROR. Procedural edges carrying either
role field are ERROR. The structural subgraph must have no reverse edge between
the same unordered node pair and no directed cycle. Audit does not apply the
`EDGE_DIRECTION` kind-pair rule to these four. The abbreviated legacy enum
`characterization` is rejected (`unknown type`). Note the mechanical boundary:
an isolated, semantically inverted edge with self-consistent role declarations
still requires human review.

### Extension fields on `edges[]`

| Field | Allowed values | Constraint |
| --- | --- | --- |
| `control_modifier` | `event`, `condition` | procedural `type` only (§3.14) |
| `state_spec` | string | state-specified procedural links; value must belong to the source object's `states` |
| `cardinality` | `0..1`, `1`, `1..*`, `N`, `N..*`, `*` | invalid value → ERROR (§11) |
| `path_label` | non-empty string | execution path label (§13) |
| `logical_operator` | `AND`, `XOR`, `OR` | requires `control_modifier` (§12) |

Existence and state are orthogonal: there is no `non-existent` state. `effect`
carries both ends of a state change in one edge; `consumption`/`result` carry
none. `from_state`/`to_state` on any non-`effect` edge is an ERROR; a missing
pair or identical `from_state`/`to_state` on an `effect` edge is an ERROR
(§3.16: effect is a change in state). `state_spec` is a condition qualifier,
not a state change, so it does not relax the `effect`-only rule.

## OPD views

OPDs live in `opm-finished-products/graph.opm.yaml` under `opds[]`: `id`, `parent_id` (null for root),
`members` (node ids), plus optional §14 context management fields:

- `context_type`: `in-zooming` or `unfolding`; requires `context_of`.
- `context_of`: node id or parent OPD id; dangling reference or presence without `context_type` → ERROR.

A parent cycle or a dangling parent is an audit ERROR. An entry's Mermaid block
is the derived rendering of its OPD.

## Derived renderings (never hand-authored)

`curate` generates these from the structured definitions per the templates below
and stores them in the entry body. Hand edits that conflict with structure are
an audit ERROR; rebuild from structure. `OPL_LINE_RE` protects all sentence
forms below. `schema_version` is an external config marker (4); renderer does
not dispatch on it, while the cache `meta` mirrors it.

**Single-authority fast-render contract (Amendment 2026-12-24c #44):** `curate`
uses `graph_adj.render_derived_fast` / `render_all`, which replaces only the
adjacency lookups. It must delegate all formatting to `_core._build_derived_lines`
(and its `_opl_for_edge` / `_edge_mermaid_label` / `_opd_subgraph_line` helpers)
and never assemble formatting lines itself.
`tests/test_graph_adj.py` locks byte-equality across all edge types, extension
fields and structural role fields.

### OPL sentence templates (public equivalent sources)

- object: `An object named <id> exists.`
- process: `A process named <id> occurs.`
- state: `<object id> is in state <state>.`
- consumption: `<process> consumes <object>.`
- result: `<process> yields <object>.`
- effect: `<process> changes <object> from state <from_state> to state <to_state>.`
- agent: `<agent> handles <process>.`
- instrument: `<process> requires <instrument>.`
- invocation: `<process1> invokes <process2>.`
- exception: `<process1> is interrupted by <process2>.`
- event modifier on agent: `<agent> triggers and handles <process>.`
- event modifier on other procedural links: `<source> triggers <target> occurs.`
- condition modifier: `<process> occurs if <object> exists.`
- aggregation-participation: `<part> is a part of <whole>.`
- generalization-specialization: `<specific> is a <general>.`
- exhibition-characterization: `<object> is characterized by <feature>.`
- classification-instantiation: `<instance> is an instance of <class>.`

Extension fields append `in state <state_spec>`, `cardinality <card>`, `(AND|XOR|OR)`,
and `[path: <path_label>]` to the generated sentence where present.

### OPD → Mermaid mapping

- OPD → `flowchart TD`; object → `["<id>"]`; process → `("<id>")`.
- `effect` → `-->|from_state -> to_state|`; procedural and structural labels
  follow `_MERMAID_LABEL` (`consumes`, `yields`, `handles`, `requires`, `invokes`,
  `interrupted by`, `part of`, `is a`, `characterized by`, `instance of`), with
  `control_modifier`, `state_spec`, `cardinality` and `path_label` appended.
- A state renders as a note on its object node; OPD nesting maps to a Mermaid
  `subgraph` keyed by `opd_id`, with `(<context_type> of <context_of>)` when
  §14 context fields are present.

## `persisted_fields` whitelist (machine-readable)

Closed list of every persisted field name, byte-for-byte aligned with the §1.4 /
Amendment (2026-12-24c) §C registry (25 fields). Any persisted field not in this
list is an audit ERROR, and a drift between this list and §1.4 is itself an ERROR.

```yaml
persisted_fields:
  - kind
  - id
  - opd_id
  - states
  - edges
  - opds
  - type
  - source
  - target
  - from_state
  - to_state
  - control_modifier
  - state_spec
  - cardinality
  - path_label
  - logical_operator
  - source_role
  - target_role
  - parent_id
  - members
  - context_type
  - context_of
  - schema_version
  - topics
  - okf_version
```

By design this whitelist has no node-list field: `opm-finished-products/graph.opm.yaml` must not
declare the node set; it is derived by scanning entry frontmatter.
