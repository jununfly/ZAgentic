---
doc-kind: plan
status: draft
source-why-what: design.knowledge-bundle-skill
---

# zj-knowledge-bundle — spec draft

> Status: **draft** (generate step only). Not published to any tracker. Stable IDs below are the durable
> anchors for `/zj-to-plan` modification logs (`source_why_what`) and must never be renumbered after
> publication. Source approach: `design.knowledge-bundle-skill` (20 settled decisions, commit `90ca88c`).

## Problem Statement

The user wants a reusable "knowledge library" skill that turns scattered material (web pages, documents,
spreadsheets) into durable, trustable, agent-consumable knowledge — but the obvious paths all fail:

- WorkBuddy's native library only works inside WorkBuddy, so anything built on it cannot be a portable,
  git-versioned skill.
- A naive "just use sqlite" design puts the authority in a binary file that git cannot diff, and loses the
  provenance/trust/freshness signals that make agent-maintained knowledge trustworthy.
- Repeated design iterations kept reintroducing the same class of bug: the same fact defined in more than
  one place (OPL as both authoritative and derived, node lists duplicated, sqlite as both index and
  authority). Five review rounds were needed to root this out.

The result is a design that is settled but not yet executable: a skill must be built that faithfully
implements the 20 decisions without silently reintroducing the rejected alternatives.

## Solution

A platform-neutral skill that compiles raw material into an **external git repository's text tree**:
OPM nodes live in OKF-tagged markdown entries; OPM edges and OPD views live in a single graph file;
OPL and Mermaid text are derived renderings; sqlite is an optional cache, never an authority. Four CLI
actions — `curate`, `verify`, `audit`, `rebuild_index` — cover authoring, trust, validation, and optional
performance. Every persisted field must be registered in a single frozen contract table; a mechanical
whitelist check rejects unregistered fields. Exit codes distinguish validation failure from runtime
crash so callers never parse prose to decide what happened.

## User Stories

1. `[US-author-curate] As a knowledge curator, I want to turn a web page or document into an OKF-tagged entry with OPM node metadata, so that the material becomes an addressable node in my library.`
2. `[US-author-graph] As a knowledge curator, I want relations between entries stored in one graph file, so that cross-topic links have no owner ambiguity and the whole model stays in one place.`
3. `[US-author-cross-topic] As a knowledge curator, I want an edge to connect entries in different topics, so that my knowledge is a graph rather than isolated folders.`
4. `[US-author-state] As a knowledge curator, I want an object's permissible states listed inline on that object, so that state changes can reference a single source of truth.`
5. `[US-author-existence] As a knowledge curator, I want consumption and result expressed as existence changes without state fields, so that my model matches ISO 19450 semantics.`
6. `[US-author-effect] As a knowledge curator, I want an effect edge to carry from_state and to_state, so that a state transition is captured as one edge with both ends of the change.`
7. `[US-author-opd] As a knowledge curator, I want OPD parent/child structure recorded with members, so that I can navigate the model by zoom.`
8. `[US-author-render] As a knowledge curator, I want OPL and Mermaid text generated from the structured model, so that I never have to keep two hand-written copies in sync.`
9. `[US-author-derived-edit] As a knowledge curator, I want hand edits to derived OPL/Mermaid flagged as errors, so that nobody mistakes a rendering for the authority.`
10. `[US-trust-human] As a reviewer, I want a human verification event to raise an entry's trust tier, so that consumers can tell reviewed knowledge from machine-confirmed knowledge.`
11. `[US-trust-rewrite] As a reviewer, I want an agent rewrite after human sign-off to demote the trust tier, so that stale approval is never silently reused.`
12. `[US-trust-compute] As a consumer, I want trust tier computed from current verification events at read time, so that no stored field can go stale.`
13. `[US-freshness] As a consumer, I want an unparseable stale_after treated as not fresh, so that bad data never looks current.`
14. `[US-lifecycle] As a consumer, I want deprecated entries excluded and superseded_by followed, so that I do not answer from retired knowledge.`
15. `[US-provenance] As a consumer, I want each claim attributed by sources[].id footnote labels, so that attribution stays correct when agents reorder source lists.`
16. `[US-audit-schema] As a maintainer, I want audit to reject a missing type with a non-zero exit, so that malformed entries cannot pass.`
17. `[US-audit-field] As a maintainer, I want any unregistered persisted field rejected, so that the single-definition rule is mechanical rather than advisory.`
18. `[US-audit-whitelist] As a maintainer, I want the machine-readable field whitelist checked against the frozen contract table, so that the two cannot drift apart.`
19. `[US-audit-edge] As a maintainer, I want edge direction validated against its type, so that an effect edge cannot silently reverse ISO semantics.`
20. `[US-audit-state] As a maintainer, I want state fields rejected on non-effect edges and validated against the object's states on effect edges, so that existence changes never masquerade as state changes.`
21. `[US-audit-broken] As a maintainer, I want a broken markdown link to warn but not reject the bundle, so that knowledge not yet written is allowed.`
22. `[US-audit-integrity] As a maintainer, I want an edge referencing a missing node to be a hard error, so that the typed graph stays structurally complete.`
23. `[US-audit-opd] As a maintainer, I want OPD cycles and dangling parents rejected, so that zoom navigation cannot loop.`
24. `[US-exit-code] As an automation caller, I want exit 0 for success, 1 for validation failure with ERROR report, and 2 for runtime exception without ERROR, so that I can branch on code rather than parse text.`
25. `[US-rebuild] As a maintainer, I want rebuild_index to silently rebuild a stale cache and report a status line, so that a cache problem never becomes an audit problem.`
26. `[US-no-cache] As a consumer with a small library, I want to skip sqlite entirely and still get correct answers, so that the core tool has no mandatory binary dependency.`
27. `[US-cache-equivalence] As a consumer, I want cached and uncached query results identical, so that enabling performance cannot change correctness.`
28. `[US-portable-root] As a user, I want to pass an external git repository root at runtime, so that my library is portable and never hardcoded into the skill.`
29. `[US-git-gate] As a maintainer, I want a non-git target rejected, so that I never end up with an unversioned "library".`
30. `[US-config] As a user, I want a self-describing config file inside the external repo, so that paths stay relative and the library moves as a unit.`
31. `[US-okf-version] As a consumer, I want okf_version read from the root index.md native field, so that no second authority for format version is invented.`
32. `[US-schema-migration] As a maintainer, I want a schema_version bump to regenerate all derived renderings, so that template changes propagate everywhere.`
33. `[US-install] As a maintainer, I want the skill installable by directory alone with no source-repo dependency, so that runtime closure holds on arbitrary devices.`
34. `[US-tested] As a maintainer, I want all 31 acceptance checks expressed as red/green tests through the CLI seam, so that behavior is verifiable by a fresh reviewer.`
35. `[US-debrief-source] As a process owner, I want every stable US/D ID resolvable from the local spec, so that debrief does not report unresolved source references.`

## Implementation Decisions

1. `[D-name-bucket] Skill is named zj-knowledge-bundle and lives in the productivity bucket — it is a daily non-code workflow, not a research method.`
2. `[D-bundle-root] The bundle is the single external git repository root passed at runtime via --repo-root; topics are namespaces under it, not separate bundles.` (Decision #2)
3. `[D-cross-topic-id] Entry ids are paths relative to the repository root with the .md suffix removed; edges resolve against the root, so cross-topic links stay in-bundle.` (Decision #3)
4. `[D-workbuddy-out] WorkBuddy library is out of scope: no import, no export, no client adapter.` (Decision #4)
5. `[D-export-removed] There is no export action or export contract surface at all.` (Decision #5)
6. `[D-authority-shape] OPM nodes are defined once in OKF-tagged entry frontmatter; edges and OPD views live once in a single root graph file; each fact has exactly one home.` (Decision #6)
7. `[D-state-inline] States are an inline list on the object, not separate files or independent things.` (Decision #7)
8. `[D-derived-render] OPL and Mermaid are derived renderings from the structured model; hand edits that conflict with structure are errors.` (Decision #8)
9. `[D-sqlite-cache] sqlite is an optional cache: not in git, not audited, silently rebuilt when digest mismatches; no tampered state, no state machine, no blocked-reason.` (Decision #9)
10. `[D-okf-version] okf_version is read from the root index.md native frontmatter field.` (Decision #10)
11. `[D-schema-version] schema_version authority is the git-tracked config file; the cache copy is derived.` (Decision #11)
12. `[D-link-vs-integrity] A missing markdown link target warns; an edge referencing a missing node errors.` (Decision #12)
13. `[D-exit-codes] Exit codes are 0 success, 1 validation failure (audit only, with ERROR report), 2 runtime exception (any action, no ERROR report).` (Decision #13)
14. `[D-external-path] The external repo root is a runtime parameter only, never written into skill files or tracked repo files.` (Decision #14)
15. `[D-opm-scope] First cut implements full OPD hierarchy and generated OPL with consistency checking; no visualization renderer.` (Decision #15)
16. `[D-search] Core works without sqlite via on-demand computation; sqlite with FTS5 is an optional cache only.` (Decision #16)
17. `[D-field-registry] Any persisted field must be registered in the frozen contract table before use; unregistered fields and whitelist/table drift are audit errors.` (Decision #17)
18. `[D-edge-direction] Edge source/target follow ISO 19450 direction by type: consumption object→process, result process→object, effect/agent/instrument object→process, exception process→process. from_state/to_state are valid only on effect edges and must come from the source object's states. Consumption and result are existence changes with no state fields.` (Decision #18)

   Schema fragment (decision-rich, from the design prototype):

```yaml
edges:
  - type: consumption
    source: topic-a/entities/raw-material   # object, ceases at start
    target: topic-a/processes/assemble      # process
  - type: result
    source: topic-a/processes/assemble
    target: topic-a/entities/product        # object, comes into existence at end
  - type: effect
    source: topic-a/entities/order          # object, states: [draft, confirmed]
    target: topic-a/processes/confirm
    from_state: draft
    to_state: confirmed
```
19. `[D-no-nodes-list] The graph file has no nodes field; the node set is obtained by scanning entry files for the OPM extension key. A nodes field is an unregistered-field error.` (Decision #19)
20. `[D-exit-table] Callers branch on exit code, not on parsing status text; rebuild success emits a status line plus exit 0.` (Decision #20, expands #13)
21. `[D-test-seam] The single external test seam is the four CLI entry points; tests drive them against temporary external git repositories.` (agreed seam A)

## Testing Decisions

- **What makes a good test**: assert observable behavior only — exit code, stdout status line, files written to the temporary git repository, and audit report contents. Never assert internal function calls or private data structures.
- **Modules tested**: the four CLI actions (`curate`, `verify`, `audit`, `rebuild_index`) through subprocess invocation; the temporary git repository fixture (entries + single graph file + config + root index) as the only input surface.
- **Prior art**: this repo already tests skills through their CLI with unittest fixtures and golden files (e.g. research and docs-ontology skill test suites); reuse that shape rather than inventing a new harness.
- **Acceptance set**: the 31 numbered checks in the design document §5.4 are the contract. They are grouped into contract / OPM graph and rendering / cache / boundary and governance; one assertion theme per test so a failure localizes.
- **Red first**: write the tests before any implementation action and confirm they fail; then implement to green. A test that passes before implementation is not a valid red state.

## Out of Scope

- Export of any kind, and any WorkBuddy library integration.
- OPM diagram rendering or a visual UI; only Mermaid and OPL text sources are produced.
- Treating sqlite as authoritative, auditing the cache, or adding tampered/blocked-reason semantics.
- A nodes list in the graph file, or any other unregistered persisted field.
- Publishing this spec to an issue tracker; that requires an explicit Human request.
- Running `/zj-to-tickets` or any tracker mutation as part of this spec.

## Further Notes

- Stable IDs are intentionally author-written and frozen. Never renumber on insert or reorder; append new IDs with new slugs.
- `source_why_what` in a future plan's modification log must use one of these US/D IDs verbatim.
- This spec lives at a Human-specified path under `docs/plans/`; the consuming debrief contract normally reads `docs/specs/*.md`, so if unresolved-ID signals appear later, relocate rather than renumber.
- The design document remains the authority for trade-offs and rationale; this spec only restates decisions as testable stories and contracts.
