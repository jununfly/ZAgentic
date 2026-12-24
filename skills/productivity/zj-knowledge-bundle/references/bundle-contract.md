# Bundle contract — OKF subset + `x-zj-opm`

The bundle is a Human-supplied external local git repository. Its directory tree
is the single source of truth. This contract defines the OKF field subset an
entry may use and the `x-zj-opm` extension that carries OPM semantics.

Authority: `design.knowledge-bundle-skill` §1.4 / §2.5 / §3.4 / §5.2 / §5.3 +
`## Amendment (2026-12-23)` (layering and decision IDs: `Q7′=B`, `Q8=B`, `Q9=A`, `Q10=A`).
`x-zj-opm` is a producer extension (`x-<producer>-<name>`); it is not part of the
OKF core spec and no external OKF tool is required to understand it. Consumers
must ignore unknown extension keys rather than reject an entry.

## Three-layer layout & entry identity (2026-12-23 Amendment)

- `[制品] opm-finished-products/`: `graph.opm.yaml`, `<topic>/{entities,processes}/*.md`
  (OPM entries), and `<topic>/<slug>.fulltext.md` (Layout B). Everything here can
  be recompiled from source.
- `[源] source-raw/`: `<slug>.raw.md` (`type: source-raw`) and `<slug>.assets/`
  (assets directly referenced by fulltext). Immutable upstream facts.
- `[过程/临时] inprogress/`: physically inside the bundle root, gitignored,
  excluded from entry scanning and full-tree digests; no `.md` inside is an entry.
- Root `index.md`, `.gitignore` and `.zj-knowledge-bundle.json` are configuration,
  not entries.

Single authority for entry identity is `_core.is_entry_path(root, p)`: exclude
`index.md`/`log.md`/`decisions.md`, any dot-leading path segment, and the
`inprogress/` first segment. All five `*.md` scanners (`_core.entries`,
`parse_cache`, `index_store`, `provider`, `orchestrate._model_gate`) call it;
`tree_digest`, `reproducible.authority_digest` and `fastpath.stat_signature`
exclude `inprogress/` via `_core.is_process_path` on the same rule. This
**overturns decision #30's "every `.md` under root is an entry"** (explicitly
registered as `Q8=B`); no legacy path or id mapping exists.

## Entry shape

An entry is a `.md` file accepted by `_core.is_entry_path`. Its id is the path
relative to the bundle root with the `.md` suffix removed (e.g.
`opm-finished-products/topic-a/entities/foo`). `index.md` and `log.md` are
reserved names and are never entries.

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
  - scheme: "human:"          # tier keys off the prefix: "human:" | "team:" | "process:"/other; the trailing colon is REQUIRED (startswith match) and needs YAML quotes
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
| `x-zj-image-semantics` | Optional, B-class source entries only. Searchable image description: `{caption, description, category, reviewed_by}`. AI may draft in scratch; `reviewed_by` is MANDATORY — an unconfirmed draft must never be in the authority source. Never influences A/B/C treatment. (Amendment 2026-12-22, grilling Q2=B.) |

## Trust tiers (computed at read time, never stored)

Only current verification events count: an event is current when `generated` is
absent or `event.at >= generated.at`. Tiers are advisory signals, never access
control, and never persisted to a frontmatter field or cache column.

| Scheme | Tier |
| --- | --- |
| `human:` | `human-reviewed` |
| `team:` | `machine-confirmed` (a team name is not a specific person) |
| `process:` or other | non-human; no reviewed elevation |

Scheme matching is a **prefix match** (`startswith`), so the value must carry the
trailing colon — `scheme: "human:"` elevates, bare `human` does not (and is the
only valid spelling in YAML; quote it).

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

## Source archive / fulltext entry (decision #25/#26)

A fetched-and-cleaned web page is durable: `ingest` registers it as a first-class
entry at `opm-finished-products/<topic>/<slug>.fulltext.md` (`type: source-fulltext`,
no `x-zj-opm` — it is not an OPM node). Meaningful images are binary assets under
`source-raw/<slug>.assets/`, referenced from the fulltext body by markdown image
syntax (alt text + `../../source-raw/<slug>.assets/img-N.png` under Layout B). Assets are appendages of
the text tree, **not entries**: `entries()` scans only `.md`, so an asset file is
never a node; its bytes still feed the cache `tree_digest`.

Which images are meaningful, their alt text, and whether the body was truncated
are **semantic judgments left to Human/Agent** — `ingest` never fetches the web
and never decides them. Mechanical facts are persisted in the entry body, not
as frontmatter fields (so the frozen `persisted_fields` whitelist is untouched):

```markdown
---
type: source-fulltext
sources: [{id: src-<slug>, url: <clean-url>}]
generated: {at: <iso>, by: zj-knowledge-bundle/ingest}
stale_after: 365d
---

> source ingest
> url: <clean-url>
> fetched_at: <iso>
> sha256: <64-hex of _core.normalize_prose(source)>
> raw_ref: source-raw/<slug>.raw

# <title>

(cleaned body, with `../../source-raw/<slug>.assets/` image references)
```

A `source-raw/<slug>.md` source-of-record entry (metadata/summary, `type: source`)
may coexist with its `.fulltext.md`; they are distinct facts (one fact one home).

## Source layer / recompile (decision #30/#31, F-A1)

The fetched-and-cleaned material is kept as a **source** so the fulltext artifact
can be regenerated after a producer upgrade or a material correction (zj's
three reasons). The source is a first-class entry, not an excluded non-entry:

```markdown
---
type: source-raw
sources: [{id: src-<slug>, url: <clean-url>}]
generated: {at: <iso>, by: zj-knowledge-bundle/ingest}
stale_after: 365d
---

> 原始物料（源）
> url: <clean-url>

(lightly cleaned prose: ads/nav removed, NO OPM splitting)
```

`type: source-raw` is legal without any audit change — `audit` only requires a
present `type` and that field names be in the whitelist; unknown type *values*
are accepted. F-A1 (a bare material `.md` under the bundle root tripping
`missing type`) is resolved because the source now lands at
`source-raw/<slug>.raw.md` with legal frontmatter. Note the 2026-12-23 `Q8=B`
Amendment overturns the old "every `.md` under root is an entry" invariant:
`inprogress/` is excluded via `_core.is_entry_path()`.

The fulltext artifact binds to its source by sharing `sources[].id` (`src-<slug>`)
plus a `raw_ref: source-raw/<slug>.raw` line in its **body** meta block (not a
frontmatter field — whitelist stays frozen at 16). `ingest --emit-raw` writes the
source + artifact in one pass; `ingest --from-raw <raw-id>` rebuilds the artifact
from the source. `_core.normalize_prose()` is the single sha256 canonicalization
(raw keeps `> ` citation lines in place; fulltext hoists them into the meta block;
asset URIs are normalized to `<slug>.assets/`). `verify` compares the raw prose
sha256 with the artifact's recorded `sha256` and prints a `STALE:` advisory hint
on mismatch (never an `ERROR:`, never a persisted field/cache column —
trust-tier discipline). The
hint is two-way: aligned raw ⇒ no hint; edited raw ⇒ hint with the exact rebuild
command. `--from-raw` is a mode of `ingest`, not a new public action.

Source material itself lives **outside** the bundle root; only the source-raw
entry lands inside (one fact one home: the entry is the source, the temp
material is the scratch input).

## Images manifest (decision #32/#33)

The generic tool that fetches a web page may emit an `images.json` manifest
(**outside** the bundle root, in the runtime material dir) listing the page's
images for Human annotation. `check-input` mechanically validates it; the skill never
fetches images itself (#26) and never pre-labels the A/B/C decision (#32/Q3 —
no `suggested_label` driving A/B/C: having AI decide image treatment has low ROI).
Amendment 2026-12-22 (Q2=B): after the Human keeps a B-class image, an AI-drafted
description may be confirmed by a Human into `x-zj-image-semantics` on the source
entry — the description layer is searchable; the decision layer stays Human-only.

```json
{
  "schema": "images/v1",
  "images": [
    {"imgIndex": 2, "url": "https://…", "context": "nearby prose", "thumb": "local-thumb.png"}
  ]
}
```

`schema` must be `images/v1`; each image needs `imgIndex`, `url`, `context`,
`thumb`; `imgIndex` values must be unique. Missing/invalid → `check-input`
exit 2 + fix hint (decision #28). An absent `images.json` is legal (text-only
article). This is the **only** machine-checked contract here.

The A/B/C judgment, the interactive presentation, and C-class table
transcription are agent/Human procedure documented in
`references/image-annotation-workflow.md` — they are guidance, not a CLI
interface. The annotation result is applied to the body *before*
`ingest --emit-raw`; it is **not** persisted as an annotations file, entry, or
frontmatter field (decision #32/Q8). The annotated body becomes the source-raw
entry; `--from-raw` recompilation is annotation-free (#31).

## check-input failure semantics (decision #28)

`check-input <material-dir>` preflights generic-tool output before `ingest`:

- **Mechanical** failures (missing dir, missing/empty `fulltext.md`, unreadable
  input) → exit `2`, never the `ERROR:` token (that is `audit`'s sole ownership,
  #13), with one line per problem on stderr in the form
  `<path>: <problem> -> <fix>`. A caller can always tell what failed and how to fix it.
- **Semantic** items (meaningful images, truncation) → a `待确认` checklist on
  stdout, exit `0`; never auto-judged.

This splits "source material quality" from "bundle structural integrity" (the
latter is `audit`'s job). Both failure paths are exit `2`, distinct from
`audit`'s exit `1` + `ERROR:` (decision #20).

## Asset link semantics (decision #27)

A markdown link whose target lies under a bundle-internal `assets/` or
`<slug>.assets/` dir and is missing is an **ERROR** (durable payload lost).
External `http(s)` / `#` targets stay WARN/skip — not under our control
(decision #12 spirit).

## Governance

Every persisted field must be registered in the frozen §1.4 table before use.
`opm-finished-products/graph.opm.yaml` has no `nodes` field; state changes only
via `effect` edges.
See `references/opm-contract.md` for the `persisted_fields` whitelist and the
OPD/OPL/Mermaid templates.
