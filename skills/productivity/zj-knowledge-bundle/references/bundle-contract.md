# Bundle contract — OKF subset + `x-zj-opm`

The bundle is a Human-supplied external local git repository. Its directory tree
is the single source of truth. This contract defines the OKF field subset an
entry may use and the `x-zj-opm` extension that carries OPM semantics.

Authority: `design.knowledge-bundle-skill` §1.4 / §2.5 / §3.4 / §5.2 / §5.3.
`x-zj-opm` is a producer extension (`x-<producer>-<name>`); it is not part of the
OKF core spec and no external OKF tool is required to understand it. Consumers
must ignore unknown extension keys rather than reject an entry.

## Entry shape

An entry is a `.md` file under a topic directory. Its id is the path relative to
the bundle root with the `.md` suffix removed (e.g. `topic-a/entities/foo`).
`index.md` and `log.md` are reserved names and are never entries.

```yaml
---
# --- OKF subset ---
type: entity                 # the only required OKF field; unknown types are accepted
status: stable               # draft | stable | deprecated; unknown values are shown, not treated as stable
superseded_by: topic-a/entities/newer   # optional; follow when filtering current knowledge
tags: [example, note]        # scalar or list; a scalar is one element (never split on commas)
sources:
  - id: src-1                # stable footnote join key; attribute by id, never by array position
    url: https://example.org
generated:
  at: 2026-12-12T09:00:00Z
  by: zj-knowledge-bundle/curate
verified:
  - scheme: human            # human: | team: | process: | <producer>/<version>
    id: human:reviewer-1
    at: 2026-12-12T10:00:00Z
stale_after: 30d             # sole freshness input; unparseable values are NOT fresh
# --- x-zj-opm extension ---
x-zj-opm:
  kind: object               # object | process; other values -> audit ERROR
  id: topic-a/entities/foo   # MUST equal the entry path relative to repo root, minus .md
  opd_id: topic-a/opds/root  # owning OPD view
  states: [draft, confirmed] # inline on object only; state is an attribute, not a thing
---
```

## OKF field subset (adopted contracts)

| Field | Rule |
| --- | --- |
| `type` | Required; unknown values are accepted, never rejected. |
| `sources[].id` | Stable label for per-claim attribution; never use array position. |
| `generated` | Last material change. A verification event at or after `generated.at` is current; earlier events are history. |
| `verified[]` | Verification events; scalar is treated as a one-element list. |
| `status` | `deprecated` entries are excluded from current knowledge; `superseded_by` is followed; unknown status is shown verbatim and excluded. |
| `stale_after` | Sole freshness input; an unparseable value is not fresh. |
| `tags` | Scalar or list; scalar is one element. |

## Trust tiers (computed at read time, never stored)

Only current verification events count: an event is current when `generated` is
absent or `event.at >= generated.at`. Tiers are advisory signals, never access
control, and never persisted to a frontmatter field or cache column.

| Scheme | Tier |
| --- | --- |
| `human:` | `human-reviewed` |
| `team:` | `machine-confirmed` (a team name is not a specific person) |
| `process:` or other | non-human; no reviewed elevation |

A claim that presents itself as attested must carry both `runtime` and
`attester`; a missing `attester` is flagged and never shown as attested.
The same rule gates numeric verified claims (attestation chain is not otherwise
implemented in the first cut).

## Freshness, lifecycle, provenance

- Empty value, empty string, or empty list all count as missing.
- Broken markdown links resolve against the bundle root; a missing target only
  WARNs and never rejects the bundle.
- An edge referencing a missing node id is a structural integrity ERROR
  (see `opm-contract.md`) — distinct from a broken markdown link.
- Traversal resolves in-bundle relative paths and `/`-rooted paths (root =
  bundle root). A path escaping the root is never read from the local filesystem.
- `okf_version` is read from the bundle root `index.md` native frontmatter field,
  never from configuration and never invented here.

## Experiment declaration (bundle root, meta layer)

A valid bundle carries a standalone `experiment.yaml` at the bundle root. It
declares the conditions of the replay experiment — the **meta layer** — and is
deliberately NOT an entry frontmatter field: `raw/` is the quantitative input,
`decisions` the variable, and the experiment condition describes *which run*
produced them. Keeping it out of entry frontmatter avoids polluting the frozen
`persisted_fields` whitelist (drift between that list and §1.4 is itself an ERROR).

```yaml
target: raw-to-bundle            # required: experiment identifier
condition: deterministic-replay # required: replay condition label
raw_ref: topic-a/entities/foo   # optional: pointer to the quantitative input
```

`verify` requires the file to exist and carry `target` + `condition`; a missing
or malformed declaration is a business failure (exit 2, no `ERROR:` line).

Authority: b-deterministic-bundle Plan §S1 / V1 (strategic-discuss G6 handoff).
This declaration is a new contract surface, not a persisted entry field.

## Governance

Every persisted field must be registered in the frozen §1.4 table before use.
`graph.opm.yaml` has no `nodes` field; state changes only via `effect` edges.
See `references/opm-contract.md` for the `persisted_fields` whitelist and the
OPD/OPL/Mermaid templates.
