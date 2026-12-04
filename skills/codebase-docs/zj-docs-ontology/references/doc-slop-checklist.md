# Document slop checklist

Ten classes of documentation rot that a reader can spot by eye. Three of them —
`history-leak`, `status-annotation`, and `build-ledger` — are also emitted
mechanically by `docs_governance.py --validate` as coarse-filter **signals**
(`SLOP_HISTORY_LEAK`, `SLOP_STATUS_ANNOTATION` from issue #325, plus
`SLOP_BUILD_LEDGER` / `SLOP_BUILD_LEDGER_ADVISORY`, see `build-ledger` below):
a hit names path + line + matched text, and by default does not change the exit
code — a consumer escalates via `gate-rules.json`. The other seven remain a
**manual audit list**: no diagnostic code, no exit change. The list exists because
"the map is correct" and "the pages are healthy" are different claims — even the
signal classes are a coarse filter that says "look here", not "must change".

Run it on the pages a governance pass is about to propose changes to. A hit is
a proposal item, never a silent rewrite: it needs its own named confirmation
like any other mutation.

## duplicate-rule

The same rule or explanation stated in two places. It is the most expensive
class because the two copies drift, and then no reader can tell which one is
true.

- **Detect:** search the candidate rule's distinctive phrasing; if it appears in more than one page, and neither page links the other, it is duplicated.
- **Fix:** pick the home by [one home per fact](governance-contract.md#one-home-per-fact), keep it there, and replace the other with a pointer.
- **Scope:** all long-lived categories; a `reference` restating a `method` step is the usual case.

## history-leak

The page narrates how it got here — migration notes, old names, "previously
we…". History has a better home and a longer memory.

- **Detect:** past-tense narrative about the document's own evolution, or about a state that no longer exists.
- **Fix:** move it to the commit, PR, `adr`, or process closeout that produced it; leave the current state only.
- **Scope:** all pages; most common in `architecture-overview` and `method`.
- **Signal:** `SLOP_HISTORY_LEAK` — emitted by `--validate` as a coarse filter (path + line + matched text), signal-only; escalate via `gate-rules.json` (issue #325).

## status-annotation

Inline notes about implementation state: "implemented!", "future: …",
"TODO", "not yet wired". They are true when written and stale within a week,
and a reader cannot tell which.

- **Detect:** grep for the annotation vocabulary and modal hedges attached to a feature rather than a proposal.
- **Fix:** delete it. Shipped state belongs in the page's present-tense description; unshipped state belongs in a `plan` or `design`, not in an annotation.
- **Scope:** every page except `plan`, where stating status is the job. `design` is **no longer exempt** (Human ruling 2026-12-04): a design page's `[定稿·已实现]` markers surface under this signal too — advisory, since only the ship-standard pass blocks, and only on the build-ledger tier.
- **Signal:** `SLOP_STATUS_ANNOTATION` — emitted by `--validate` as a coarse filter (path + line + matched text), signal-only, exempt on `plan` only; escalate via `gate-rules.json` (issue #325; design exemption lifted 2026-12-04).

## build-ledger

The page reads like a changelog — "随 PR #306 落地", "Phase-4a shipped", struck-through
old decisions, bare issue numbers like `#347`. Legitimate while a design is being
written; fuel the moment the artifact ships. It is the *phase/PR ledger* sibling of
`history-leak` (which narrates rename/migration past tense).

- **Detect:** `Phase-\d`, `PR #NNN` or a bare `#NNN`, `随…落地`, `落点见 §`, `~~…~~`.
- **Fix:** at a ship sweep, strip the number / phase id and keep the behaviour or decision it names; move the full ledger to the design page's §10 landing index, an `adr`, or the process closeout.
- **Scope:** the **ship surface** — installed files (`SKILL.md`, `references/*.md`) — plus every map-covered page's prose.
- **Tier (ship standard):** `SLOP_BUILD_LEDGER` fires on `SKILL.md` (the model-invoked entry installed on every machine → the hard gate blocks there); `SLOP_BUILD_LEDGER_ADVISORY` fires on `references/*.md` and map-covered design/PRD pages — **soft by default** (listed, never blocked) and escalated **only** on an explicit ship-standard pass. Both are signals, never an ERROR.
- **Ledger home (exempt):** a page's designated landing-index section — a heading matching `实现回灌` / `回灌索引` / `落地索引` / `implementation ledger` / `landing index`, spanning to the next same-or-shallower heading — is the ledger's one sanctioned home; anchors and Phase refs inside it are NOT flagged, exactly as `adr` is exempt from `history-leak` and `plan` from `status-annotation`.

## hand-copied-restatement

Prose that restates something a generator or a source of truth already emits:
a directory listing, an API surface, a schema, a table of counts.

- **Detect:** the paragraph would go stale if the source changed, and no tool would tell anyone.
- **Fix:** replace with a link to the source, or mark the block as a [generated region](governance-contract.md#generated-regions) and let the generator own it.
- **Scope:** `reference`, `architecture-layers`, any page containing counts or enumerations.

## reasoning-aside

The page shows the author's thinking — "we considered…", "one might wonder…",
"the reason this is subtle is…" — where the reader needed the conclusion.

- **Detect:** first-person plural reasoning that does not end in a stated decision or fact.
- **Fix:** keep the conclusion; move the reasoning to the `design` or `adr` that owns it.
- **Scope:** `method`, `reference`, `architecture-*`.

## rationale-repeat

The same justification appears in both the decision record and the page
describing the outcome. Readers then maintain two versions of a reason.

- **Detect:** a "because" clause that also appears verbatim in an `adr` or `design`.
- **Fix:** state the outcome on the page and link the record for the why.
- **Scope:** `architecture-*`, `method`.

## paragraph-wall

A block of prose that carries several facts and no structure, so no single
part of it can be linked, scanned, or corrected.

- **Detect:** a paragraph longer than about eight lines, or one that answers more than one question.
- **Fix:** split by question; give each part a heading or a list item that can be pointed at.
- **Scope:** all pages; matters most where agents read the page, because a wall cannot be loaded selectively.

## emphasis-inflation

Bold, italics, or callouts on so much text that emphasis stops discriminating,
and the reader has to re-read everything to find what actually matters.

- **Detect:** emphasis density high enough that a skim finds no unmarked text.
- **Fix:** mark only the constraint or the failure mode; let the rest be plain.
- **Scope:** all pages; especially `method` steps and anything consumed by an agent.

## spec-speak

Normative language used loosely — "should", "must", "always", "never" — where
no one can say what happens if it is violated, or who checks.

- **Detect:** a modal with no owner, no exception, and no consequence.
- **Fix:** either make it a real rule with an owner and a consequence, or downgrade it to guidance and say so.
- **Scope:** `agreement`, `reference`, `architecture-cross-cutting`.
