---
name: zj-to-plan
description: Turn a decided approach into a strong Plan — a seven-section work contract with verifiable acceptance anchors — that stays live through execution as two append-only logs. Use when the user asks 转成计划 / 写 plan / zj-to-plan, or has a decided approach that will span multiple sessions and wants execution drift and plan corrections captured before /zj-to-tickets, feeding /zj-debrief at close-out.
source: zagentic

---

# To Plan

A Plan is a **work contract**, not a discussion artifact. This skill turns a decided approach (from `/zj-grilling` / `/zj-to-spec`) into the strong P anchor of a PDCA loop: seven sections, Human-confirmed before execution, with two append-only logs that capture what happened so `/zj-debrief` has real material at C/A.

**Why this exists**: the old close-out relied on a post-hoc walkthrough with an optional grilling baseline — information was already lost by P/D. This skill front-loads the record: define the evaluation anchors in P, capture deltas in D, let C/A consume them. See the two-log model below.

The issue tracker and triage vocabulary should have been provided — run `/zj-repo-init` if not. `/zj-to-tickets` consumes the Plan this skill produces.

## Process

### 1. Gather the decided approach

Work from the conversation context. If the user passes a reference (a spec path, an issue number/URL, a grilling design tree), fetch it and read it fully. Do **not** re-interview — this skill synthesizes decisions already made; open questions belong back in `/zj-grilling`.

### 2. Write the seven-section Plan

Produce all seven sections below. **Missing any section ⇒ incomplete, do not hand off.** Non-goals and Verification are the least droppable. Write concrete, verifiable content — a Plan is a contract a fresh reviewer can execute and check.

<plan-template>

## Context / Background

Current state, constraints, prerequisites — only facts that cannot be inferred. Cite the source approach (spec / issue / design tree) by its stable ID where one exists.

## Goals

What this solves and the verifiable target. Each goal must be checkable — no "improve", no "make better".

## Non-goals

Explicitly out of scope. The brake against over-reach. The most important section to get right.

## Scope / Impacted Files

Concrete paths and interface contracts this work may create/modify/delete. Long-lived tracker-bound plans omit exact paths (they go stale) and name the module/interface boundary instead.

## Implementation Steps

Atomic `- [ ]` steps, each with its own verification (command + expected result). A new reviewer must be able to take any single step. No "implement the whole feature" items.

## Risks & Edge Cases

Breaking changes, concurrency, compatibility, boundary conditions.

## Verification / Test Plan

Explicit commands + expected results, or the exact human interaction to validate. This section is the C-stage anchor: `/zj-debrief` checks each item here against the evidence captured during execution.

</plan-template>

**Path granularity rule**: short-lived execution plans may use exact paths; long-lived plans published to a tracker must not (stale risk).

### 3. Confirm with the Human — then freeze

Present the draft. The Human confirms the work unit and may edit or reorder steps line by line. Write only after confirmation. Once confirmed, the Plan md is **frozen**: execution may not silently rewrite acceptance criteria. Corrections during execution are recorded in the modification log (next step), not applied in place — a Human may re-confirm a changed criterion explicitly.

### 4. Place the Plan and initialize two logs

Default location: a topic directory under the process-plans zone (`docs/plans/zj-to-plan/<topic>/`). The Human may specify a different target path at invocation — honor it and keep all three files together. Bifurcation note (ADR 0018 D-018-3): this default serves a type-1 plan (steps arranged ahead of a goal, meant to persist). A type-2 plan — the execution fixture of an already-decided action — may instead be placed under `docs/burn/<topic>/` when the Human names that destination; the skill never infers the bifurcation from context.

Create three files with the same stem:

| File | Role | Written by |
|---|---|---|
| `<topic>.md` | the confirmed seven-section Plan (frozen) | this skill, at step 3 |
| `<topic>.mod.jsonl` | Plan-modification log — append-only | the executor, during execution |
| `<topic>.diff.jsonl` | Execution-delta log — append-only | the executor, during execution |

Both logs start empty (zero lines is a valid state). Report all three paths.

### 5. Hand off

Tell the Human: run `/zj-to-tickets` to slice the Plan into tracker tickets, then execute. When the work ends, run `/zj-debrief` — it consumes the two logs before writing the debrief entry.

## The two-log model (the durable contract)

Two logs capture two **different** failures. Keep them separate — mixing them makes the debrief repair the wrong thing.

**`<topic>.mod.jsonl` — Plan modification log.** Each line is a correction to the Plan made during execution. Meaning: the Why/What → How step (spec/grilling → Plan) had a gap. One JSON object per line:

```json
{"old": "<the criterion as written>", "new": "<the corrected criterion>", "reason": "<why>", "source_why_what": "<stable ID of the originating spec/grilling decision>"}
```

`source_why_what` is a **stable ID** carried from the spec (e.g. a slug on a User Story or Implementation Decision). It must resolve to a real upstream decision — an unresolved ID is reported by `/zj-debrief` as an `UNRESOLVED_SOURCE_ID` signal. Do not invent IDs.

**`<topic>.diff.jsonl` — Execution delta log.** Each line is a deviation from the **final** Plan (the Plan as amended by all applied mod-log entries). Meaning: execution diverged from a settled contract. One JSON object per line:

```json
{"anchor": "<Verification or Implementation Step ID>", "actual": "<what happened>", "evidence": "<command output or observation>"}
```

The baseline is the final Plan, not the original — this keeps the two logs orthogonal: Plan quality goes to mod-log, execution quality goes to diff-log. A deviation caused by a Plan correction belongs to mod-log, not here.

**Recording discipline**: capture deltas against the anchors, do **not** judge their value during execution (value is unknowable mid-flight — a detail irrelevant now may be decisive later; recording everything drowns signal). Severity (`rework: bool`, number of affected Verification anchors) is computed by `/zj-debrief` at consumption time, not here.

## Consumption contract (for /zj-debrief)

At close-out, `/zj-debrief` consumes the logs in this order — the order is the Evolve priority:

1. **First `mod.jsonl`** — repair the upstream method (grilling/spec → Plan).
2. **Then `diff.jsonl`** — repair execution habit.

It writes two H2 entries, each with its own `extracted-to: pending` receipt:

- `## Plan 修改复盘` — gap list as a table whose columns are `old | new | reason | source_why_what` (plus computed `rework`/anchor-count severity), followed by Evolve actions for planning. **The `source_why_what` column is machine-read**: each value must be a spec ID of the form `US-<slug>` or `D-<slug>`, matching an ID declared in a local spec draft (`docs/specs/*.md`).
- `## 执行差分复盘` — delta list (`anchor`/`actual`/`evidence`) + Concepts + Evolve actions for execution.

After both md entries are written, delete the two jsonl files — the md fully carries their conclusions. An unresolved `source_why_what` ID (no matching spec draft ID) is reported by the ontology pass as `UNRESOLVED_SOURCE_ID` — signal-only, never a gate, never a delete trigger. Do not invent or renumber IDs.

## Trigger

Reach for this when a decided approach is about to become executable work that spans sessions. It is the P anchor of the PDCA loop; `/zj-debrief` is its C/A close.

## See also

- `/zj-grilling` — sharpens the idea; produces the design tree this skill consumes.
- `/zj-to-spec` — synthesizes the spec whose stable IDs `source_why_what` references.
- `/zj-to-tickets` — slices this Plan into blocking-aware tracer-bullet tickets.
- `/zj-debrief` — consumes the two logs and writes the two复盘 H2 entries.
