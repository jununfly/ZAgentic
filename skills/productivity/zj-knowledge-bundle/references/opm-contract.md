# OPM contract — nodes, edges, OPD, OPL/Mermaid, field whitelist

OPM (ISO 19450:2024) is the semantic layer: one model expresses both structure and
behavior. Authority: `design.knowledge-bundle-skill` §1.4 / §2.5 / §5.2 / §5.3.
Every persisted field is registered in §1.4; this page is the machine-readable
whitelist and the rendering templates derived from it.

## Nodes

A node is defined **once**, in an entry's `x-zj-opm` frontmatter:

- `kind`: `object` or `process` (other values → audit ERROR). An entry with no
  `x-zj-opm` is still a valid plain OKF entry.
- `id`: MUST equal the entry path relative to the bundle root minus `.md`.
- `opd_id`: the owning OPD view id.
- `states`: inline list on an object only; a state is an object attribute, not a thing (ISO 19450:2024 §3.3/§3.16/§3.69). A process node must not carry `states`.

The node set is obtained by scanning entries for `x-zj-opm`. There is no separate
node-list field in `opm-finished-products/graph.opm.yaml`; adding one is an unregistered-field ERROR.

## Edges — direction and state (ISO 19450:2024)

Edges live **only** in `opm-finished-products/graph.opm.yaml`, under `edges[]`. An edge
has no owner; `source`/`target` are directed by `type`:

| `type` | Direction | state fields |
| --- | --- | --- |
| `consumption` | object → process | forbidden (existence change) |
| `result` | process → object | forbidden (existence change) |
| `effect` | object → process | `from_state` + `to_state` required; values from source object's `states` |
| `agent` | object → process | forbidden |
| `instrument` | object → process | forbidden |
| `exception` | process → process | forbidden |
| `event` | object → process (§3.20 event link) | forbidden |
| `condition` | object → process (§3.10 condition link) | forbidden |

Existence and state are orthogonal: there is no `non-existent` state. `effect`
carries both ends of a state change in one edge; `consumption`/`result` carry
none. `from_state`/`to_state` on any non-`effect` edge is an ERROR; a missing
pair or identical `from_state`/`to_state` on an `effect` edge is an ERROR
(§3.16: effect is a change in state).

## OPD views

OPDs live in `opm-finished-products/graph.opm.yaml` under `opds[]`: `id`, `parent_id` (null for root),
`members` (node ids). A parent cycle or a dangling parent is an audit ERROR.
An entry's Mermaid block is the derived rendering of its OPD.

## Derived renderings (never hand-authored)

`curate` generates these from the structured definitions per the templates below
and stores them in the entry body. Hand edits that conflict with structure are
an audit ERROR; rebuild from structure. A `schema_version` bump regenerates all
derived text and rebuilds the cache.

### OPL sentence templates

- object: `An object named <id> exists.`
- process: `A process named <id> occurs.`
- state: `<object id> is in state <state>.`
- consumption: `<process> consumes <object>.`
- result: `<process> yields <object>.`
- effect: `<process> changes <object> from state <from_state> to <to_state>.`
- agent: `<object> triggers <process>.`
- instrument: `<process> is performed with <instrument>.`
- event: `<object> triggers <process>.`
- condition: `<process> occurs if <object> exists.`
- exception: `<trigger process> is interrupted by <exception process>.`
- aggregation-participation: `<part> is a part of <whole>.`
- generalization-specialization: `<specific> is a <general>.`
- characterization: `<object> is characterized by <feature>.`
- classification-instantiation: `<instance> is an instance of <class>.`

The four structural links follow ISO 19450:2024 (decision #24; semantically
identical to GB/T 39470-2020 / ISO/PAS 19450:2015). They are typed `type` values on
`edges[]`, both endpoints are objects, and their direction is the OPL semantic
order (`part→whole`, `specific→general`, `object→feature`, `instance→class`) —
audit special-cases them to "both endpoints object" rather than applying the
`EDGE_DIRECTION` kind-pair rule.

### OPD → Mermaid mapping

- OPD → `flowchart TD`; object → `["<id>"]`; process → `("<id>")`.
- `effect` → `-->|from_state → to_state|`; `consumption` → `-->|consumes|`;
  `result` → `-->|yields|`; `agent` → `-->|agent|`; control links get their
  type as the edge label.
- A state renders as a note on its object node; OPD nesting maps to a Mermaid
  `subgraph` keyed by `opd_id`.

## `persisted_fields` whitelist (machine-readable)

Closed list of every persisted field name, byte-for-byte aligned with the §1.4
registry. Any persisted field not in this list is an audit ERROR, and a drift
between this list and §1.4 is itself an ERROR.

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
  - parent_id
  - members
  - schema_version
  - topics
  - okf_version
```

By design this whitelist has no node-list field: `opm-finished-products/graph.opm.yaml` must not
declare the node set; it is derived by scanning entry frontmatter.
