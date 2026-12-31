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

> Design authority: `design.knowledge-bundle-skill` (#1–#36 historical settled decisions)
> + `## Amendment (2026-12-23)` for the three-layer layout, source/product
> definitions and `inprogress/` isolation
> + `## Amendment (2026-12-24)` for ISO 19450:2024 terminology and OPM semantic
> conformance
> + `## Amendment (2026-12-24b)` for the full-conformance contract (#37–#42,
> 23-field registry, standard full structural names, `control_modifier`,
> `schema_version` 3; Evidence = public equivalent sources, **not** a
> clause-by-clause verification against the full ISO text)
> + `## Amendment (2026-12-24c)` for §10.3 structural role direction mechanical
> checks (#43: `source_role`/`target_role`, 25-field registry, `schema_version` 4,
> structural-subgraph DAG/no-reverse-edge) and the single-authority fast-render
> contract (#44: `graph_adj.py` reuses `_core` helpers, byte-equal locked). The bundle root is
> passed at runtime via `--repo-root` — never hardcoded, never defaulted into
> this repo, never written as an absolute path into any tracked file.

## Layout at a glance (2026-12-23 Amendment)

```
<bundle-root>/
├── opm-finished-products/   # [制品] graph.opm.yaml + <topic>/*.md + <topic>/<slug>.fulltext.md
├── source-raw/              # [源] <slug>.raw.md + <slug>.assets/
├── inprogress/              # [过程/临时] root-internal, gitignored, excluded from entry scan
└── index.md / .gitignore / .zj-knowledge-bundle.json
```

Source (`source-raw/`) is immutable upstream fact sufficient to rebuild; product
(`opm-finished-products/`) is recompiled from source and bound by `raw_ref` +
`sha256` over `_core.normalize_prose()`. Layout B puts fulltext under its topic
directory with `../../source-raw/<slug>.assets/` image links. Authoritative
definitions, decision IDs and rationale live in `design.knowledge-bundle-skill`
Amendment (2026-12-23); entry identity and exclusion rules live in
`references/bundle-contract.md`.

## Trigger

When the user invokes this skill with a single URL (e.g. `/zj-knowledge-bundle <url>`),
run the **full ingestion chain** — the `orchestrate` action, which covers stages
S1b–S7 of the webpage lifecycle: `check-input → [GATE image] → ingest --emit-raw →
[GATE model] → curate → verify → audit → rebuild_index`. Stop at the two Human
gates (image A/B/C, OPM modeling) and at the audit report; do **not** commit (S8
is Human's explicit choice — never automatic).

Scope boundaries (what the trigger does NOT include):
- **S0 locate**: resolve the bundle root from local memory. If local memory has no
  bundle path, ask the Human once and record it in memory; otherwise use it directly.
  Never write the path into a tracked file (decision #14).
- **S1 fetch**: fetching is done by a generic tool (WebFetch/curl), not by the skill
  (decision #26). Produce clean md + local HTML + `images/v1` manifest in a material
  dir outside the bundle before invoking `orchestrate`.
- **S8 version**: commit is opt-in by the Human, never part of the trigger.

**How to stop at the image gate — MANDATORY path (decision #35):**
When `images.json` has images, do NOT ask the Human to type A/B/C decisions in chat.
Instead: read `references/image-annotation-workflow.md`, fill
`references/templates/annotation-template.html` with the manifest, open the filled
HTML for the Human, and wait for the **exported decision string**. `check-input`
prints this same routing on stdout — follow it. The exported string (pasted by the
Human) is the sole durable hand-off; DOM checkbox state is never read back
(TC-A8-02). Write the string to `<material>/image-decisions.txt` before continuing.
Skipping this path — including soliciting decisions as plain chat text — is a gate
violation.

The orchestrator then **applies** the decisions (decision #32/#35 step 4): a B-class
decision needs the image bytes at the manifest's `thumb` path inside the material
dir (they are copied into the bundle and a relative body reference is inserted);
a C-class decision needs an `img-N.md` transcription in the material dir's
`transcriptions/` folder (agent transcription + Human review) before the table
can enter the body. A decision string alone is not
"applied" — missing bytes/transcription blocks with exit 2 + fix hint.

A single URL therefore means "run S1b–S7 with the two gates"; it does not mean
"fetch the web" or "commit".

## Do What — the seven actions

| Action | Input | Output | Does NOT |
| --- | --- | --- | --- |
| `orchestrate` | `--repo-root` + `--material-dir` + `--url` + optional `--slug` | default ingestion chain via subprocess: `check-input → [GATE image] → apply A/B/C (B copies assets + body refs, A drops, C waits for Human-reviewed transcription) → ingest --emit-raw → [GATE model] → curate → verify → audit → rebuild_index`; blocked gate -> exit 2 + fix hint, no `ERROR:` (#36/#32/#35) | fetch web, auto-label images, auto-transcribe C tables, auto-model nodes, persist gate state, emit `ERROR:` |
| `check-input` | material dir (generic-tool-produced clean md + assets) | mechanical preflight: exit 2 + `<path>: <problem> -> <fix>` on stderr; semantic items -> stdout 待确认 checklist | auto-fix, emit `ERROR:`, judge semantics, mutate material |
| `ingest` | clean md + assets + `--repo-root` + optional `--slug`/`--topic`; modes: default / `--emit-raw` / `--from-raw <id>` | `opm-finished-products/<topic>/<slug>.fulltext.md` + `source-raw/<slug>.assets/` at bundle-internal relative paths; `--emit-raw` also writes `source-raw/<slug>.raw.md` (source layer, #30); `--from-raw` rebuilds artifact from source (#31) | fetch web, judge semantics, upload, rewrite git history |
| `curate` | already-landed entries + `opm-finished-products/graph.opm.yaml` + `--repo-root` | re-render derived OPL/Mermaid from structure into entry bodies | upload, export, rewrite git history, model nodes, read web/raw material directly |
| `verify` | entries + confirm events | `generated`/`verified` events; recomputed trust tier; `STALE:` advisory when a fulltext artifact's raw source drifted (#31) | persist tier as a field or cache column; emit `ERROR:` for stale |
| `audit` | `--repo-root` | validation report with `checked > 0`; `ERROR:` + exit 1 on failure; missing bundle-internal asset -> ERROR, external broken link -> WARN | auto-fix, skip silently, inspect cache |
| `rebuild_index` | `--repo-root` | rebuild optional sqlite cache + status line | overwrite the tree, emit `ERROR:` |

**Exit codes** (callers branch on code, never on prose): `0` success;
`1` validation failure (only `audit`, always with an `ERROR:` report);
`2` runtime exception (any action, no `ERROR:`). `curate`/`verify`/`ingest`/`check-input`/`orchestrate`
business failures exit `2` (a blocked gate in `orchestrate` is a business failure: fix hint, no `ERROR:`).

### Execution-time extension (B route, in progress)

Not part of the seven public actions: `scripts/provider.py` is the **Provider
replaceable adapter** for the deterministic-bundle execution route
(B-route S2; contract in `references/bundle-contract.md` §Decisions envelope).
It turns `raw/ + experiment.yaml + Harness
rules → decisions`. The decisions schema is framework-owned and fixed
(`DECISION_FIELDS`); a provider fills values only, so swapping providers on
identical input yields identical schema (V2). Replay loads the persisted envelope
without ever calling a provider (V5). See `references/bundle-contract.md` §Decisions
envelope. This is a library surface consumed by the execution route, not a CLI
action — do not expose it as an additional user-facing action.

`scripts/harness_rules.py` is the **seed Harness rule library** (S3): Human
knowledge distilled into reusable judgment rules, each anchored to a real signed
baseline decision (`source = {file, decision}`). `validate_traceability` rejects
fabricated rules (V3: no rule without a Human basis). The seed library is
S2-compatible (`id` + `rule`) and feeds `ProviderInput.harness_rules`.

`scripts/evaluate.py` is the **AB test evaluator** (S4): given two provider
decision envelopes + a Human-supplied baseline, it computes node-level recall and
optional fact-level sampling. It is a pure function of its inputs (deterministic)
and consumes only the persisted envelope, never a live provider (V5). Hard
boundary: it reports numbers only — `threshold: null` / `calibrated: false`
always; V4 (the recall threshold) is a Human judgment point, never filled by the
machine. No baseline ⇒ error, never a fabricated ground truth.

`scripts/e2e.py` closes the chain (S5): `generate()` runs the provider once on a
fixed bundle and writes a canonically-serialized decisions envelope to an
explicit `out` path (zero Human-input parameters, bundle tree untouched);
`replay()` has NO provider parameter at all — it reads the persisted envelope
and re-serializes it byte-identically. Two canonically-serialized runs of fixed
raw are byte-equal, and replay never invokes a provider (V5). All B-route scripts
(`provider` / `harness_rules` / `evaluate` / `e2e`) are internal library surfaces
for the execution route, not user-facing CLI actions.

## Know Why — hard boundaries

- **One fact, one home.** Nodes are defined once in entry `x-zj-opm`; edges and
  OPD views once in `opm-finished-products/graph.opm.yaml`; OPL/Mermaid are derived
  renderings, never hand-edited (a conflicting hand edit is an audit ERROR).
- **No `nodes[]`** in the graph file — the node set is scanned from entries.
- **过程材料走燃烧区，不落 plans。** 本 skill 自身产生的草稿、执行夹具与一次性报告落
  `docs/burn/zj-knowledge-bundle/<topic>/`：预设为空、收摊即烧——有价值部分按判据 fork 进
  决策承载层后 safe-delete；不落 `docs/plans/`（该区只存一型进行中计划，ADR 0018；
  设计页 `docs/designs/zj-knowledge-bundle/design.md` §落点段同一句话的 skill 侧镜像）。
- **Existence ≠ state.** `consumption`/`result` carry no state fields; only
  `effect` edges carry `from_state`/`to_state`, taken from the source object's
  `states` (ISO 19450:2024). `state_spec` is a condition qualifier, not a state
  change, and does not relax this rule.
- **Control modifiers are fields, not edge types.** `event` / `condition` live
  in `edges[].control_modifier` (§3.14); structural links use the four full
  standard names (`aggregation-participation`, `exhibition-characterization`,
  `generalization-specialization`, `classification-instantiation`).
- **Every persisted field must be registered** in the frozen contract table
  (25 fields, Amendment 2026-12-24c §C) before use; unregistered fields and
  whitelist/table drift are audit errors.
- **Structural role direction is mechanically checked** (§10.3, Amendment
  2026-12-24c #43): structural links must carry `source_role` / `target_role`
  matching `STRUCTURAL_ROLES`, and the structural subgraph has no reverse edge
  or directed cycle. An isolated, semantically inverted edge still needs human
  review.
- **Single-authority rendering** (Amendment 2026-12-24c #44): `curate`'s
  adjacency fast path delegates formatting to `_core._build_derived_lines`;
  `graph_adj.py` must never assemble formatting lines itself.
- No export action, no WorkBuddy library integration, no client adapters, no
  visualization renderer. sqlite is never the SoT or an audit target.
- A markdown broken link only WARNs; an edge referencing a missing node is an
  ERROR — these are deliberately different. Exception (decision #27): a broken
  link into a bundle-internal `<slug>.assets/` dir is an ERROR (durable asset lost),
  while external http(s)/`#` links stay WARN.
- Binary assets are appendages of the text tree, not entries: files under
  `source-raw/<slug>.assets/` are never scanned as OPM nodes (only `.md` is), but
  their bytes are covered by the cache `tree_digest`. `ingest` never fetches the
  web and never judges which images are meaningful — that is a Human/Agent act.
- `inprogress/` is physically inside the bundle root, gitignored, and excluded
  from entry scans by `_core.is_entry_path()` and full-tree digests by
  `_core.is_process_path()` (Q8=B overturns decision #30's "every `.md` under
  root is an entry").
- Mechanical input failures exit `2` with a `<path>: <problem> -> <fix>` hint
  (`check-input`); they never emit `ERROR:` — only `audit` owns that token.
- **Local HTML → images/v1 is deterministic (#34):** `scripts/build_images_manifest.py`
  reads an already-fetched local HTML file and emits an ordered `images.json`
  (`imgIndex`/`url`/`context`/`thumb`); it never fetches the network, never runs
  `sips`/Pillow, and adds no schema field. Parsing a local file is not fetching —
  the fetch side still reports "原文 N 图 / 已含 M 图" itself (P1), because a
  silent drop cannot be detected from the extracted text. This is an opt-in
  material-prep step, NOT a seventh action.
- The raw material is a source, not disposable (#30/#31): `source-raw/<slug>.raw.md`
  (`type: source-raw`) is a first-class entry, so a fulltext artifact can be
  rebuilt after a producer upgrade or a material correction. `verify` reports
  source/artifact sha256 drift as a `STALE:` advisory (never `ERROR:`, never a
  persisted field). Source material itself stays outside the bundle root.

## Contracts (load on demand)

- `references/bundle-contract.md` — OKF field subset + the `x-zj-opm` extension
  key, entry shape, trust tiers, freshness, lifecycle, provenance.
- `references/opm-contract.md` — node/edge/OPD/OPL/Mermaid templates and the
  `persisted_fields` whitelist (must match the frozen §1.4 registry exactly).
- `references/image-annotation-workflow.md` — agent-side procedure for Human
  A/B/C image annotation (#32/#33); the machine-checked `images.json` schema
  lives in `bundle-contract.md` and is validated by `check-input`.

Read the contract that matches the action before editing entries or the graph file.
