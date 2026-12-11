# Architecture validator contract

`validate_architecture_docs.py` is read-only. It reads the selected map, the
architecture pages linked by that map, and ADR files only when a page names one
as an accepted authority. It checks source-map targets by path existence, not
content. `--audit-json` exposes the read set for tests and review.

Mechanical diagnostics have stable codes: `MAP_*`, `PAGE_*`, `AUTHORITY_*`,
`SOURCE_*`, and `ADR_*`. A diagnostic flagged as a signal (`signal=True`, which
includes the `SIGNAL_*` prefix codes) is a Human-review signal and does not make
the command fail. The command exits nonzero only for non-signal diagnostics.

Page-name stability is mechanical too, reported under `PAGE_NAME_*`:
`PAGE_NAME_PREFIX` (missing or unknown `ta-` / `ba-` / `pa-` prefix),
`PAGE_NAME_SHAPE` (not lowercase and hyphen-separated), `PAGE_NAME_DATE` (date,
bare year, or commit sha), and `PAGE_NAME_VERSION_OR_STATUS` (version number or
temporary-status word). A name is reported once per cause, and a date suppresses
the version report for the same name.

### The map declares the page role

issue #275 Fix 4 (L4): the contract entry is the map entry's explicit `role:`
declaration — `role: primary` applies the full primary contract, `role:
supporting` is fully exempt (only link existence is checked), and the map entry
is the only legal declaration position. The path substring judgment that
previously selected entries is gone; a page-role declaration inside page
frontmatter is not recognized and is reported as `ROLE_DECLARATION_OUT_OF_MAP`
(signal).

issue #367: `role: primary` is shared with `zj-docs-ontology`, where it means
authority binding — an ADR is a legitimate durable primary authority, not an
architecture view. Before the view contract is applied, the validator filters
on the page's declared `doc-kind`: only the `architecture-*` family gets
`PAGE_KIND_INVALID`, `PAGE_NAME_*`, `PAGE_CONTRACT_MISSING`,
`PAGE_VIEW_CONTRACT_MISSING`, and `PAGE_PROCESS_HEADING`. A primary page with
any other *known* doc-kind (`adr`, `plan`, `reference`, `agreement`, …) keeps
the authority layer (`AUTHORITY_ID_MISSING`, `AUTHORITY_ID_DUPLICATE`,
`AUTHORITY_MAP_BINDING`) and source-map checks, and is otherwise not a view.
A missing or unknown `doc-kind` still fires `PAGE_KIND_INVALID`, as does a kind
that claims the `architecture-` family but is absent from the inlined domain:
the exemption is by declared kind, not by absence of one. The split is keyed
on frontmatter, never on a path substring, so a `role: primary` ADR is a normal
ontology binding rather than a page the architecture validator must reject.

A linked page inside `docs/architecture/` without a role declaration fails
open: no contract is applied, and one `PAGE_ROLE_UNDECLARED` signal (per page)
reminds the author to declare. That detection never opens the page — the
bounded-read contract forbids reading pages outside the declared entries — so
it is scoped by the same directory anchor the empty-map check uses, not by any
substring. Declaration-missing is information to add, not an error fact.

A map may defer the architecture category until the repository has a concrete
architecture page. With no `docs/architecture/` Markdown page, no architecture
link is required. Once such a page exists, the map must link it; an empty
architecture map is then a mechanical failure.

Run the fixture suite with:

```sh
python3 skills/codebase-docs/zj-docs-architecture/tests/test_validator.py
```

Fixtures prove valid minimal and multi-view handbooks, missing contract fields,
duplicate authority, source-map drift, unaccepted ADR use, unstable page naming,
role declaration (supporting exemption, undeclared fail-open, out-of-map
residue), a primary ADR bound in the map alongside a real architecture view,
the no-read boundary for process/evidence files, and a repository laid out
unlike this one.

### The external-layout fixture

`tests/fixtures/valid-external-layout` is a synthetic repository, not a copy of a
real one — its `SOURCE.md` records which conventions it borrows and why. It has
no `docs/` tree at all, keeps its map at `handbook/map.md` (reachable only
through the root `docs-map:` pointer), nests architecture pages under
`handbook/architecture/subsystems/`, and mixes `ta-` / `pa-` / `ba-` prefixes.

It exists because seven same-shaped fixtures can only prove self-consistency.
Its value is entirely in *not* firing: a difference in layout is not a defect.
Two guards keep that from degrading into a fixture that passes by being
invisible:

- the mapped pages must actually appear in the read set, so a validator that
  silently stops recognising this layout fails instead of reporting nothing;
- `handbook/architecture/drafts/ta-checkout-v2.md` is a deliberate negative
  control. Its name is unstable, but nothing maps it, so it must produce no
  diagnostic. `ExternalLayoutTest` maps it in a throwaway copy and asserts the
  naming diagnostic appears — the rule fires on the map claiming the page, not
  on the file existing.

### One link base

Every relative path in a handbook resolves from the directory holding the file
that writes it, the way a Markdown link does. A map at `handbook/map.md` linking
`architecture/ta-billing-engine.md` means
`handbook/architecture/ta-billing-engine.md`; a page at
`handbook/architecture/subsystems/ta-billing-engine.md` citing
`../../src/billing/engine.rs` means `<root>/src/billing/engine.rs`.

It was not always one base: until #67, `## Source map` resolved from the
repository root. That is not Markdown's rule, so it was written the other way
routinely — and silently, because an upward path resolves outside the
repository and was dropped with no diagnostic at all (issue #69). The scan that
decided this found 86 such entries in this repository's own handbook: a Source
map section that was never actually checked, invisible behind an exit code of 0.
A green run could not tell "checked and clean" from "never checked", which is
why `LinkBaseTest` counts resolved entries rather than trusting the exit code.

Unifying the bases was a breaking change to existing handbooks and fixtures, not
a cleanup. `LinkBaseTest` pins the shared base by resolving the same target each
way and asserting which one is in force; see issue #67 before touching either
`source_paths()` or `map_entries()`.

### Two ways a source-map target is wrong

`SOURCE_TARGET_MISSING` means the path resolves inside the repository and the
file is not there — the page cites something that was moved or deleted.
`SOURCE_TARGET_OUTSIDE` means the path resolves *outside* the repository, so it
cannot mean anything: a page nested three levels deep citing
`../../../../src/billing/engine.rs` has climbed past its own root.

These are separate codes because the fixes differ: the first is a stale
reference, the second is a path that was never right. Until #69 the second was
dropped in silence, so a Source map entry could claim a citation that resolved
to nothing while the validator reported no defect.

An `http://`, `https://`, `mailto:`, or `#anchor` target is neither: a Source
map may cite a stable external reference, so those are skipped rather than
reported. Only a path that tries to name a repository file and misses is a
defect.

### Navigation maps are not views

A page declaring `doc-kind: architecture-map` is the handbook navigation layer:
it owns bound authorities, categories and pointer rules, not one bounded
question about the system. It remains a valid architecture page, so authority,
primary `authority-id` binding and source-map checks still apply; it is exempt
from view naming (`PAGE_NAME_*`), common sections, view sections and
process-heading checks, because those contracts describe a view. The exemption
is keyed on the declared kind, not on the filename: a page named `README.md`
that declares a view kind still receives naming diagnostics.
`docs/architecture/README.md` is the canonical example.

### Overlap with `zj-docs-ontology`

`zj-docs-ontology` governs a repository's whole document map; this validator
governs the architecture pages in it. Both must select a map first, so
`MAP_POINTER_BROKEN`, `MAP_AMBIGUOUS`, and `MAP_LINK_BROKEN` exist under the same
name in both. Run against one repository they are the same condition seen twice,
not two defects: de-duplicate on `(code, path)` and leave them to
`zj-docs-ontology`, which owns the whole map. Everything that needs a page's
contents — `PAGE_*`, `AUTHORITY_*`, `SOURCE_*`, `ADR_*` — is this validator's
alone.

Authority looks like duplication and is not. `MAP_AUTHORITY_CONFLICT`
(`zj-docs-ontology`) asks whether the *map* bound one id to two pages;
`AUTHORITY_ID_DUPLICATE` (here) asks whether two *pages* declared the same id.
One id can fire both, which is two defects: the map bound it twice and the pages
declared it twice.

Two seams are under test: `validate()` in-process for diagnostic codes, and the
command itself for exit codes — including a run against this repository, which
is the control for "the naming rule is not so strict that today's handbook
fails". The control locates that repository by walking up for an ancestor that
has both `.git` and `docs/`; an installed copy under `~/.codex/skills/…` has
neither, so the control skips there instead of pointing the validator at a home
directory.
