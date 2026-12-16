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
stale_after: 30d             # freshness duration from generated.at; elapsed -> not-fresh; unparseable -> not-fresh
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
| `stale_after` | Sole freshness input — a duration from `generated.at` (`h`/`d`/`w`/`m`, m=30d). Elapsed (`generated.at + stale_after < now`) → not-fresh; unparseable or no `generated.at` → not-fresh; missing/empty → fresh. `now` is injectable for tests; no `--now` CLI flag. |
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

- Freshness is wall-clock (decision #22): an entry is `not-fresh` once
  `generated.at + stale_after < now`; otherwise `fresh`. `stale_after` parses as
  `<int><unit>` with unit `h`/`d`/`w`/`m` (m = 30 days). Missing/empty
  `stale_after` → `fresh` (no claim); an unparseable value, or a `stale_after`
  without `generated.at`, → `not-fresh`. `now` is injectable for deterministic
  tests; the verify path uses system UTC. Freshness is orthogonal to trust tier
  (which anchors on current verification events, not `generated.at`).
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

**Gate ownership (revised by contract-hardening decision #21):** the public
`verify` action does **not** read this file — it verifies any OKF bundle. The
declaration is required only by the B-route library surface:
`provider.load_provider_input` / `e2e` demand `target` + `condition` and raise
`E_PROVIDER_INPUT` on a missing or malformed declaration. Do not delete
`experiment.yaml` from a bundle that runs the deterministic route.

Authority: this section is the contract itself (B-route S1 / V1, from the
strategic-discuss G6 handoff; gate ownership revised by decision #21 — see
`docs/plans/zj-to-plan/zj-kb-contract-hardening/`). This declaration is a new
contract surface, not a persisted entry field.

## Decisions envelope (provider-generated, S2)

A Provider consumes three inputs — `raw/` entries + the experiment declaration +
the Harness rule library — and emits a versioned `decisions` envelope. The
**decisions schema is framework-owned**: `scripts/provider.py` fixes the ordered
field set `DECISION_FIELDS = (id, verdict, basis, harness_ref)` and rejects any
record with extra/missing fields (`E_PROVIDER_SCHEMA`). A provider fills values
only, never the shape — this is what makes providers swappable without touching
generation logic (Plan V2: two providers, identical schema on identical input).

```json
{
  "schema_version": "decisions/v1",
  "experiment": {"target": "...", "condition": "...", "raw_ref": "..."},
  "harness_refs": ["H1"],
  "decisions": [
    {"id": "topic-a/entities/foo", "verdict": "keep", "basis": "...", "harness_ref": "H1"}
  ]
}
```

The envelope is a distinct contract surface, **not** an entry frontmatter field —
it never touches the frozen `persisted_fields` whitelist. Replay loads the
persisted envelope verbatim (`load_decisions`) and never invokes a provider:
provider is generation-time only, never replay-time (Plan V5 determinism boundary).
At S2 an empty Harness rule library is a legal input; the seed library lands in S3.

Authority: this section is the contract itself (B-route S2 / V2 / V5; frozen
execution Plan retired at closeout).

## Harness rule library (S3, traceable)

`scripts/harness_rules.py` holds the seed Harness rules: Human judgments distilled
into reusable rules. Each rule is **reference-style** — it names a real `resolved`
decision in a signed snapshot (`source: {file, decision}`) — so `validate_traceability`
mechanically rejects a fabricated rule (`E_HARNESS_UNTRACEABLE`, V3). The machine
never invents a rule without a Human basis; expanding the library is a Human act
anchored to new signed decisions.

```yaml
id: H-dri-human-only
rule: DRI 必须是 Human，Agent 不担任 DRI、不签发 decisions
source: {file: p2_route_signed.json, decision: P2-dri-owner}
```

Shape is S2-compatible: `id` + `rule` feed `ProviderInput.harness_rules`; the extra
`source` is provenance, not a persisted entry field (stays out of the frozen
`persisted_fields` whitelist). Seed rules anchor slice3 signed decisions
(`p1_signed.json` / `p2_route_signed.json` / `g5_g6_signed.json`), gitignored
process zone — the rules ship inside the skill; the raw snapshots do not.

## Provenance manifest (decision #23, clean-install V3)

`references/provenance.json` (`provenance/v1`) is a build-time-generated,
git-tracked manifest that ships inside the skill. Each entry is
`{file, decision, status, signed_by, signed_at, sha256}` — `signed_by`/`signed_at`
are inherited from the signed snapshot's top level (individual decisions carry
only status/verdict/value), and `sha256` is over the canonical decision JSON.
The repo-side generator `scripts/gen_provenance.py` (NOT shipped with the skill)
reads the gitignored snapshots and rewrites the manifest byte-identically on
every run; changing any decision changes its hash.

`validate_traceability(rules, manifest=..., strict=...)` reads ONLY this manifest
— `snapshot_dir` is accepted but never read, so the gate passes in a clean
install with no snapshots. A rule resolves only if its `(file, decision)` has
`status: resolved`, a non-empty `signed_by` (the Human-basis boundary), and a
well-formed 64-hex `sha256`; anything else is `E_UNTRACEABLE`. Content-tamper
detection is the generator's byte-equal canary, not a re-hash at validate time
(the manifest deliberately does not carry the raw decision text).

Authority: this section is the contract itself (decision #23, contract-hardening
slice #6; B-route S3 / V3 baseline).

## AB evaluation (S4)

`scripts/evaluate.py` compares provider decision envelopes against a **Human-
supplied baseline** (`baseline-decisions/v1`: `decisions` maps node id →
`{verdict}`). It reports node-level recall (baseline `keep` set ∩ generated
`keep` set) and optional fact-level sampling, deterministically. `evaluate_ab`
runs several provider envelopes against the same baseline side by side.

```yaml
threshold: null        # always — V4 is a Human judgment point, never machine-filled
calibrated: false      # always
node_level: {true_positive: 1, baseline_positive: 2, recall_pct: 50.0}
fact_level: {sampled: 2, agreed: 1}
```

`threshold` is null and `calibrated` false by contract: the evaluator computes
and reports, it never judges pass/fail. A missing/invalid baseline is an error
(`E_EVAL_BASELINE`) — ground truth is never fabricated. Recall is `null` when
there are no baseline positives (missing datum ≠ 0). Replay reads the persisted
decisions envelope only (V5), no live provider.

Authority: this section is the contract itself (B-route S4 / V2 / V4 / V5;
frozen execution Plan retired at closeout).

## End-to-end replay (S5)

`scripts/e2e.py` closes the chain: `generate(root, provider, harness_rules, out)`
reads raw + experiment + rules, calls the provider once, and writes a canonically
serialized decisions envelope (`sort_keys`, fixed indent, trailing newline) to the
explicit `out` path. `replay(root, decisions_path, out)` takes NO provider parameter
— it reads the persisted envelope and re-serializes it with the same canonical
form, so replay output is byte-equal to generation output. Two generate runs on
fixed raw are byte-equal too (determinism).

Guarantees: zero Human-input parameters (generation is zero-intervention); the
bundle tree is never mutated (artifacts go only to `out`); replay never calls a
provider (V5 — enforced structurally by the absent parameter, not by a prompt).
Canonical serialization is the single source of byte-equality — no ad-hoc
formatting at either phase. The decisions artifact is a process output; place
`out` in gitignored process zone (`tmp/skills-outputs/zj-knowledge-bundle/<topic>/`),
never inside the durable bundle tree.

Authority: this section is the contract itself (B-route S5 / V5; frozen
execution Plan retired at closeout).

## Governance

Every persisted field must be registered in the frozen §1.4 table before use.
`graph.opm.yaml` has no `nodes` field; state changes only via `effect` edges.
See `references/opm-contract.md` for the `persisted_fields` whitelist and the
OPD/OPL/Mermaid templates.
