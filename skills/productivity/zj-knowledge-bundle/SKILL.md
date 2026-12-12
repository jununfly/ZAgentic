---
name: zj-knowledge-bundle
description: Curate scattered material (web pages, documents, spreadsheets) into a portable, git-versioned local knowledge bundle. One OPM graph unifies structure and behavior; OPM nodes live in OKF-tagged entries, edges and OPD views live in a single graph file, and sqlite is only an optional cache. Use when asked to build, verify, audit, or reindex a durable agent-consumable knowledge library in an external local git repository.
source: zagentic
---

# zj-knowledge-bundle

A platform-neutral knowledge curation layer: it compiles raw material into a
**Human-supplied external local git repository's text tree**. One OPM model
expresses both structure and behavior; the repository directory tree is the
single source of truth, git gives diff/blame/history, and sqlite is an optional
cache that is rebuilt when stale.

> Design authority: `design.knowledge-bundle-skill` (frozen, 20 settled decisions).
> The bundle root is passed at runtime via `--repo-root` — never hardcoded, never
> defaulted into this repo, never written as an absolute path into any tracked file.

## Do What — the four actions

| Action | Input | Output | Does NOT |
| --- | --- | --- | --- |
| `curate` | raw material + `--repo-root` + topic | entry `.md` (node + derived OPL/Mermaid) + single `graph.opm.yaml` (edges/OPD) | upload, export, rewrite git history |
| `verify` | entries + confirm events | `generated`/`verified` events; recomputed trust tier | persist tier as a field or cache column |
| `audit` | `--repo-root` | validation report with `checked > 0`; `ERROR:` + exit 1 on failure | auto-fix, skip silently, inspect cache |
| `rebuild_index` | `--repo-root` | rebuild optional sqlite cache + status line | overwrite the tree, emit `ERROR:` |

**Exit codes** (callers branch on code, never on prose): `0` success;
`1` validation failure (only `audit`, always with an `ERROR:` report);
`2` runtime exception (any action, no `ERROR:`). `curate`/`verify` business
failures exit `2`.

## Know Why — hard boundaries

- **One fact, one home.** Nodes are defined once in entry `x-zj-opm`; edges and
  OPD views once in the single root `graph.opm.yaml`; OPL/Mermaid are derived
  renderings, never hand-edited (a conflicting hand edit is an audit ERROR).
- **No `nodes[]`** in the graph file — the node set is scanned from entries.
- **Existence ≠ state.** `consumption`/`result` carry no state fields; only
  `effect` edges carry `from_state`/`to_state`, taken from the source object's
  `states` (ISO 19450).
- **Every persisted field must be registered** in the frozen contract table
  before use; unregistered fields and whitelist/table drift are audit errors.
- No export action, no WorkBuddy library integration, no client adapters, no
  visualization renderer. sqlite is never the SoT or an audit target.
- A markdown broken link only WARNs; an edge referencing a missing node is an
  ERROR — these are deliberately different.

## Contracts (load on demand)

- `references/bundle-contract.md` — OKF field subset + the `x-zj-opm` extension
  key, entry shape, trust tiers, freshness, lifecycle, provenance.
- `references/opm-contract.md` — node/edge/OPD/OPL/Mermaid templates and the
  `persisted_fields` whitelist (must match the frozen §1.4 registry exactly).

Read the contract that matches the action before editing entries or the graph file.
